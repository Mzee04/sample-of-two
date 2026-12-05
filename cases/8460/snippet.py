def prepare(nx):
    graph = nx.grid_2d_graph(10, 10)
    return lambda: sum(1 for _ in nx.all_shortest_paths(graph, (0, 0), (9, 9)))


def check(output):
    assert output == 48_620
    return output


WORKLOADS = {"all_shortest_paths": (prepare, check)}
