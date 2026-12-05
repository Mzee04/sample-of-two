def prepare(nx):
    graph = nx.gnm_random_graph(100, 300, seed=42)
    return lambda: list(nx.bridges(graph))


def check(output):
    return sorted(tuple(sorted(edge)) for edge in output)


WORKLOADS = {"bridges": (prepare, check)}
