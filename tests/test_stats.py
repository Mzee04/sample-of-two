import numpy as np
import pytest

from sot.bench.stats import analyze, bootstrap, distinguish, mini_experiment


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


def test_claim_threshold():
    assert distinguish(0.12, 0.17, 0.15, 0.02) == "CONFIRMED"
    assert distinguish(0.08, 0.12, 0.15, 0.02) == "MAGNITUDE_UNRESOLVED"
    assert distinguish(0.08, 0.11, 0.15, 0.02) == "OVERSTATED"


def test_precision_cap_applies_to_improvements():
    aa = samples(0, seed=10)
    ab = [[1.0, value] for value in (1.5, 2.0) * 5]
    regression = analyze(ab, aa, 0.2)
    assert regression["verdict"] == "REGRESSION"
    assert regression["precision_met"] is False
    assert "slowdown detected" in regression["reason"]
    assert "5-point half-width" in regression["reason"]
    improvement = analyze([[1.0, 0.7 * row[1] - 0.7] for row in ab], aa, 0.2)
    assert improvement["verdict"] == "NOT_DETECTABLE"
    assert improvement["precision_met"] is False


def test_unresolved_magnitude_compares_with_confirmed_point_verdict():
    ab = [[1.0, value] for value in (0.82, 0.91) * 5]
    decision = analyze(ab, samples(0, seed=10), 0.16)
    assert decision["verdict"] == "MAGNITUDE_UNRESOLVED"
    assert decision["precision_met"] is True
    outcome, draws = mini_experiment(ab, decision, 0.16, draws=100)
    confirmed, confirmed_draws = mini_experiment(ab, decision | {"verdict": "CONFIRMED"},
                                                 0.16, draws=100)
    assert 0 < outcome["agreement"] < 1
    assert outcome == confirmed
    np.testing.assert_array_equal(draws, confirmed_draws)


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
