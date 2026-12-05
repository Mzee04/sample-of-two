def prepare(nx):
    graph = nx.path_graph(30_000)
    return lambda: nx.is_connected(graph)


def check(output):
    assert output is True
    return output


WORKLOADS = {"is_connected": (prepare, check)}
