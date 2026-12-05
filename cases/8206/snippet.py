from random import Random


def prepare(nx):
    graph = nx.gnp_random_graph(1000, 0.5, seed=42)
    rng = Random(42)
    for u, v in graph.edges:
        graph[u][v]["weight"] = rng.randint(1, len(graph))
    return lambda: nx.shortest_path(graph, 0, 999, weight="weight")


def check(output):
    assert output[0] == 0 and output[-1] == 999
    return output


WORKLOADS = {"shortest_path": (prepare, check)}
