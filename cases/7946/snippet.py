def prepare(nx):
    return lambda: nx.center(nx.path_graph(5000))


def check(output):
    assert sorted(output) == [2499, 2500]
    return sorted(output)


WORKLOADS = {"center": (prepare, check)}
