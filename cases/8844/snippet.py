def prepare(nx):
    graph = nx.grid_2d_graph(8, 8)
    return lambda: sum(1 for _ in nx.all_shortest_paths(graph, (0, 0), (7, 7)))


def check(output):
    assert output == 3432
    return output


WORKLOADS = {"all_shortest_paths": (prepare, check)}
