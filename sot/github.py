"""Narrow access to public GitHub PR data and an approval-gated comment endpoint."""

import os
import re

import httpx

API = "https://api.github.com"
PERFORMANCE = re.compile(r"faster|speed|performance|optimi[sz]|times faster", re.I)
EVIDENCE = re.compile(
    r"```(?:python|py)\b|\btimeit\b|\d\s*(?:ms|[µμu]s|sec(?:onds)?|±|×)\b|"
    r"\basv\s+compare\b|\b\d+(?:\.\d+)?\s*x\b|benchmark\S*\.py\b", re.I)


class GitHub:
    def __init__(self, token=None):
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        self.token = token or os.getenv("GITHUB_TOKEN")
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        self.client = httpx.Client(base_url=API, headers=headers, timeout=25, trust_env=False)

    def get(self, path, **kwargs):
        response = self.client.get(path, **kwargs)
        response.raise_for_status()
        return response.json()

    def pr(self, number):
        return self.get(f"/repos/networkx/networkx/pulls/{int(number)}")

    def changed_files(self, number):
        return self.get(f"/repos/networkx/networkx/pulls/{int(number)}/files",
                        params={"per_page": 100})

    def candidates(self, since, limit):
        ids = set()
        found = []
        for wording in ("faster", "speed", "performance", "optimize", "optimise"):
            query = f"repo:networkx/networkx is:pr is:merged merged:>={since} {wording} in:title,body"
            response = self.get("/search/issues", params={"q": query, "per_page": 50})
            for item in response["items"]:
                number = item["number"]
                body = item.get("body") or ""
                if number in ids or not PERFORMANCE.search(item["title"] + "\n" + body):
                    continue
                if not EVIDENCE.search(body):
                    continue
                ids.add(number)
                found.append(self.pr(number))
                if len(found) == limit:
                    return found
        return found

    def post(self, number, body):
        if not self.token:
            raise RuntimeError("GitHub token required to post")
        response = self.client.post(
            f"/repos/networkx/networkx/issues/{int(number)}/comments", json={"body": body})
        response.raise_for_status()
        return response.json()["html_url"]
