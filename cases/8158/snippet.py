def prepare(nx):
    graph = nx.wheel_graph(100)
    return lambda: nx.harmonic_centrality(graph)


def check(output):
    assert len(output) == 100 and round(output[0], 8) == 99
    return {node: round(score, 9) for node, score in output.items()}


WORKLOADS = {"harmonic_centrality": (prepare, check)}
