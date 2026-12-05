from random import Random


def prepare(nx):
    graph = nx.gnp_random_graph(300, 0.05, seed=42)
    rng = Random(42)
    for u, v in graph.edges:
        graph[u][v]["capacity"] = rng.randint(1, 100)
    return lambda: nx.gomory_hu_tree(graph)


def check(tree):
    assert len(tree) == 300 and tree.number_of_edges() == 299
    limits = []
    for source in sorted(tree):
        seen = {source}
        stack = [(source, float("inf"))]
        cuts = {}
        while stack:
            node, capacity = stack.pop()
            for adjacent, edge in tree[node].items():
                if adjacent not in seen:
                    seen.add(adjacent)
                    cut = min(capacity, edge["weight"])
                    cuts[adjacent] = cut
                    stack.append((adjacent, cut))
        assert len(seen) == 300
        limits.extend(cuts[node] for node in sorted(cuts) if node > source)
    return limits


WORKLOADS = {"gomory_hu_tree": (prepare, check)}
