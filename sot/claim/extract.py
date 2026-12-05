"""Normalize published speed claims to an elapsed-time reduction."""

import re
from dataclasses import asdict, dataclass

NUMBER = r"(?:\d[\d,]*(?:\.\d+)?)"
UNIT = r"(?:ns|[μµu]s|ms|s|sec(?:ond)?s?|minutes?|mins?)"
TIMES = re.compile(
    rf"({NUMBER})\s*({UNIT})\s*(?:to|->|→|down to)\s*({NUMBER})\s*({UNIT})\b", re.I)
FACTOR = re.compile(rf"({NUMBER})\s*(?:x\b|×|times\b)", re.I)
PERCENT = re.compile(rf"({NUMBER})\s*%", re.I)
APIS = re.compile(r"\bnx\.([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)")


@dataclass(frozen=True)
class Claim:
    text: str
    metric: str
    magnitude: str | None
    effect: float | None
    apis: list[str]
    workload: str | None
    classification: object


def numeric(value):
    return float(value.replace(",", ""))


def seconds(value, unit):
    scale = {"ns": 1e-9, "us": 1e-6, "µs": 1e-6, "μs": 1e-6, "ms": 1e-3}
    return numeric(value) * scale.get(unit.lower(), 60 if unit.lower().startswith("min") else 1)


def normalize(text):
    if match := TIMES.search(text):
        before, after = seconds(*match.groups()[:2]), seconds(*match.groups()[2:])
        return 1 - after / before if before > 0 and after > 0 else None
    if match := FACTOR.search(text):
        factor = numeric(match[1])
        if factor > 0:
            return 1 - (factor if re.search(r"slower", text, re.I) else 1 / factor)
    if match := PERCENT.search(text):
        percent = numeric(match[1]) / 100
        if re.search(r"slower|increase in.*time", text, re.I):
            return -percent
        # A documented convention for ambiguous "X% faster" without a time pair.
        return percent if percent < 1 else None
    return None


def extract(text, sie=None):
    if sie is None:
        matches = list(filter(None, (pattern.search(text) for pattern in (TIMES, FACTOR, PERCENT))))
        magnitude = min(matches, key=lambda match: match.start())[0] if matches else None
        return asdict(Claim(text, "elapsed_time", magnitude, normalize(magnitude or ""),
                            sorted(set(APIS.findall(text))), None, None))
    classification = sie.classify(text)
    ranked = classification.get("classifications") or []
    grouped = classification.get("data") or {}
    categories = {"performance claim", "no performance claim"}
    categories_seen = [item for item in ranked if item.get("label") in categories]
    decision = grouped.get("performance") if isinstance(grouped, dict) else None
    if not decision and categories_seen:
        decision = max(categories_seen, key=lambda item: item.get("score", 0)).get("label")
    if isinstance(decision, dict):
        decision = decision.get("label")
    if decision == "no performance claim":
        return asdict(Claim(text, "non_performance", None, None, [], None, classification))
    result = sie.extract(text)
    groups = {}
    for entity in result.get("entities", []):
        groups.setdefault(entity["label"], []).append(entity["text"])
    magnitudes = groups.get("magnitude", [])
    magnitude = next((value for value in magnitudes if normalize(value) is not None), None)
    return asdict(Claim(
        text, next(iter(groups.get("metric", [])), "unknown"), magnitude,
        normalize(magnitude or ""), groups.get("function", []),
        " ".join(groups.get("workload", [])) or None, classification,
    ))
