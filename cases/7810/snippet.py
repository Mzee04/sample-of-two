def prepare(nx):
    graph = nx.gnp_random_graph(5000, 0.001, seed=42)
    return lambda: nx.square_clustering(graph)


def check(output):
    return {node: round(score, 12) for node, score in output.items()}


WORKLOADS = {"square_clustering": (prepare, check)}
