from random import Random


def prepare(nx):
    graph = nx.gnp_random_graph(100, 0.1, seed=42)
    rng = Random(42)
    for u, v in graph.edges:
        graph[u][v]["weight"] = rng.randint(1, len(graph))
    return lambda: nx.single_source_dijkstra_path(graph, 0, weight="weight")


def check(output):
    assert len(output) == 100 and all(path[-1] == node for node, path in output.items())
    return output


WORKLOADS = {"single_source_dijkstra_path": (prepare, check)}
