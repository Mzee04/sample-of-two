from pathlib import Path

from sot.claim.route import route
from sot.io import read_json

FIXTURE = read_json(Path(__file__).parent / "fixtures/mock_sie.json")
CANDIDATES = [
    {"id": "is_connected", "kind": "reviewed", "text": "is_connected checks graph connectivity"},
    {"id": "bridges", "kind": "reviewed", "text": "bridges finds edges that disconnect a graph"},
    {"id": "astar_path", "kind": "asv", "text": "A star route find path via heuristic"},
]


class MockSIE:
    def encode(self, items, *, query=False):
        assert items
        return FIXTURE["encode_query" if query else "encode_documents"]

    def rerank(self, query, items):
        assert query and items[0]["id"] == "is_connected"
        return FIXTURE["rerank"]


def test_retrieval_uses_encodings_and_reranking():
    query = "is_connected checks connectivity of a graph"
    actual = route(query, CANDIDATES, MockSIE())
    assert [result["id"] for result in actual] == ["is_connected", "bridges", "astar_path"]
    assert actual[0]["cosine"] > 0.99
    assert route(query, CANDIDATES)[0]["id"] == "is_connected"
