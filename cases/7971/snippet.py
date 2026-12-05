def prepare(nx):
    graph = nx.complete_graph(100)
    return lambda: list(nx.connected_components(graph))


def check(output):
    assert output == [set(range(100))]
    return sorted(output[0])


WORKLOADS = {"connected_components": (prepare, check)}
