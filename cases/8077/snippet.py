def prepare(nx):
    left, right = nx.complete_graph(1000), nx.complete_graph(1000)
    return lambda: nx.utils.edges_equal(left.edges(), right.edges())


def check(output):
    assert output is True
    return output


WORKLOADS = {"edges_equal": (prepare, check)}
