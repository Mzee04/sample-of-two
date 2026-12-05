import numpy as np
import pytest

from sot.bench.stats import analyze, bootstrap, mini_experiment


def samples(effect, size=40, sigma=0.015, seed=5):
    rng = np.random.default_rng(seed)
    return rng.lognormal(0, sigma, size=(size, 2)) * [1, 1 - effect]


@pytest.mark.parametrize(("effect", "claim", "verdict"), [
    (0.4, 0.4, "CONFIRMED"),
    (0.2, 0.4, "OVERSTATED"),
    (-0.2, 0.4, "REGRESSION"),
    (0, 0.4, "NOT_DETECTABLE"),
])
def test_verdicts(effect, claim, verdict):
    result = analyze(samples(effect), samples(0, seed=10), claim)
    assert result["verdict"] == verdict
    assert abs(result["effect"] - effect) < 0.016


def test_null_calibration():
    statuses = [analyze(samples(0, seed=i), samples(0, seed=i + 200), 0.1,
                        diagnostics=False)["verdict"] for i in range(80)]
    assert statuses.count("NOT_DETECTABLE") / len(statuses) >= 0.95


def test_fixed_look_percentile_coverage():
    covered = 0
    for seed in range(100):
        population = samples(0.2, size=60, sigma=0.1, seed=seed)
        interval = np.quantile(bootstrap(population, seed=seed + 1000), [0.025, 0.975])
        covered += interval[0] <= 0.2 <= interval[1]
    assert 0.88 <= covered / 100 <= 0.99


def test_sequential_budget_and_two_run():
    ab, aa = samples(0.4, size=100), samples(0, seed=9)
    for pairs in range(10, 101, 10):
        final = analyze(ab[:pairs], aa, 0.4)
        if final["verdict"] != "NOT_DETECTABLE":
            break
    assert pairs < 100
    outcome, samples_of_agreement = mini_experiment(ab[:pairs], final, 0.4, draws=300)
    assert outcome["mini_experiments"] == pairs * (pairs - 1) // 2
    assert 0 <= outcome["flip_rate"] <= 1
    assert len(samples_of_agreement) == 300
    assert analyze(ab[:pairs], aa, 0.4, noisy=True)["verdict"] == "NOT_DETECTABLE"
