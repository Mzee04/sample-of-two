def prepare(nx):
    graph = nx.path_graph(10_000)
    return lambda: nx.single_source_dijkstra(graph, 0, target=len(graph) - 1)


def check(output):
    assert output == (9999, list(range(10_000)))
    return output


WORKLOADS = {"single_source_dijkstra": (prepare, check)}
