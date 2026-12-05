"""Route to reviewed workloads using BM25 or SIE encode plus cross-encoder reranking."""

import ast
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
from sie_sdk.types import Item

TOKEN = re.compile(r"[a-zA-Z]+|[0-9]+")


def tokens(text):
    return TOKEN.findall(text.lower())


def query_for(title, body, files, claim):
    text = " ".join((title, body[:4200], " ".join(files),
                     " ".join(claim.get("apis") or []), claim.get("workload") or ""))
    return text[:6000]


def catalog(cases, repo=None):
    # Reproducers are the executable candidates. ASV and API entries also serve as
    # retrieval candidates so selection mistakes remain observable in evaluation.
    reviewed = {}
    for case in cases:
        if case.get("reviewed"):
            benchmark = case["benchmark"]
            text = f"NetworkX {benchmark}. {case['workload']}. {' '.join(case['files'])}"
            reviewed.setdefault(benchmark, []).append(text)
    candidates = [
        {"id": benchmark, "text": " ".join(sorted(descriptions)), "kind": "reviewed"}
        for benchmark, descriptions in sorted(reviewed.items())
    ]
    if repo is None:
        return candidates
    files = sorted(Path(repo).glob("benchmarks/benchmarks/*.py"))
    for file in files:
        source = file.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for child in tree.body:
            for method in getattr(child, "body", []) if isinstance(child, ast.ClassDef) else []:
                if not isinstance(method, ast.FunctionDef) or not method.name.startswith("time_"):
                    continue
                ident = f"{file.stem}.{child.name}.{method.name}"
                snippet = ast.get_source_segment(source, method) or ""
                candidates.append({"id": ident, "kind": "asv", "text": f"{ident} {snippet}"})
    return candidates


def bm25(query, candidates):
    terms = Counter(tokens(query))
    docs = [Counter(tokens(candidate["text"])) for candidate in candidates]
    mean_length = sum(doc.total() for doc in docs) / max(len(docs), 1) or 1
    frequencies = Counter(term for doc in docs for term in doc)
    scores = []
    for candidate, doc in zip(candidates, docs, strict=True):
        score = 0
        for term, count in terms.items():
            frequency = doc[term]
            if frequency:
                df = frequencies[term]
                weight = math.log1p((len(docs) - df + 0.5) / (df + 0.5))
                norm = 1.2 * (0.25 + 0.75 * doc.total() / mean_length)
                score += weight * frequency * 2.2 / (frequency + norm) * (1 + math.log(count))
        scores.append({"id": candidate["id"], "score": score, "kind": candidate["kind"]})
    return sorted(scores, key=lambda item: (-item["score"], item["id"]))


def cosine(query_vector, doc_vector):
    left, right = np.asarray(query_vector), np.asarray(doc_vector)
    denominator = np.linalg.norm(left) * np.linalg.norm(right)
    return float(np.dot(left, right) / denominator) if denominator else 0.0


def route(query, candidates, sie=None):
    if sie is None:
        return bm25(query, candidates)
    vector = sie.encode([Item(id="query", text=query)], query=True)[0]["dense"]
    encoded = []
    for offset in range(0, len(candidates), 24):
        items = [Item(id=row["id"], text=row["text"]) for row in candidates[offset:offset + 24]]
        encoded.extend(sie.encode(items))
    scores = {row["id"]: cosine(vector, row["dense"]) for row in encoded}
    shortlist = sorted(candidates, key=lambda row: (-scores[row["id"]], row["id"]))[:12]
    documents = [Item(id=row["id"], text=row["text"]) for row in shortlist]
    result = sie.rerank(query, documents)["scores"]
    by_id = {row["id"]: row for row in shortlist}
    seen, ranked = set(), []
    for entry in sorted(result, key=lambda item: item["rank"]):
        ident = entry["item_id"]
        if ident in by_id and ident not in seen:
            ranked.append({"id": ident, "score": entry["score"], "kind": by_id[ident]["kind"],
                           "cosine": scores[ident]})
            seen.add(ident)
    return ranked
