"""Paired timing bootstrap and deterministic decision rules."""

from dataclasses import asdict, dataclass
from itertools import combinations
from math import ceil

import numpy as np
from scipy.stats import mannwhitneyu

RESAMPLES = 10_000
BATCH = 10
TARGET_HALF_WIDTH = 0.05
MIN_CLAIM_TOLERANCE = 0.03


@dataclass(frozen=True)
class Decision:
    verdict: str
    effect: float
    speed_ratio: float
    ci95: list
    decision_ci: list
    half_width: float
    aa_noise_floor: float
    min_detectable_effect: float
    extra_pairs: int | None
    mann_whitney_p: float
    rank_biserial: float
    reason: str


def checked_pairs(pairs, minimum=2):
    values = np.asarray(pairs, dtype=float)
    if (
        values.ndim != 2
        or values.shape[1] != 2
        or len(values) < minimum
        or not np.isfinite(values).all()
        or (values <= 0).any()
    ):
        raise ValueError("paired timings must be positive and finite")
    return values


def reduction(values):
    medians = np.median(values, axis=-2)
    return 1 - medians[..., 1] / medians[..., 0]


def bootstrap(values, *, seed, resamples=RESAMPLES):
    rng = np.random.default_rng(seed)
    indexes = rng.integers(0, len(values), size=(resamples, len(values)))
    return reduction(values[indexes])


def distinguish(lower, upper, claimed, noise):
    if upper < -noise:
        return "REGRESSION"
    if lower <= noise:
        return "NOT_DETECTABLE"
    if upper < claimed - MIN_CLAIM_TOLERANCE:
        return "OVERSTATED"
    return "CONFIRMED"


def analyze(pairs, aa, claimed, *, max_pairs=100, seed=17, diagnostics=True, noisy=False):
    values, control = checked_pairs(pairs), checked_pairs(aa)
    if not -10 < claimed < 1 or not BATCH <= max_pairs <= 100:
        raise ValueError("invalid claim or pair budget")
    distribution = bootstrap(values, seed=seed)
    ci = np.quantile(distribution, [0.025, 0.975])
    alpha = 0.05 / ceil(max_pairs / BATCH)
    decision_ci = np.quantile(distribution, [alpha / 2, 1 - alpha / 2])
    noise = float(np.quantile(np.abs(bootstrap(control, seed=seed + 1)), 0.95))
    half_width = float((ci[1] - ci[0]) / 2)
    effect = float(reduction(values))
    verdict = distinguish(*decision_ci, claimed, noise)
    reason = "the adjusted interval clears the measured A/A noise floor"
    if noisy:
        verdict, reason = "NOT_DETECTABLE", "host load exceeded the measurement threshold"
    elif len(values) < BATCH:
        verdict, reason = "NOT_DETECTABLE", "fewer than ten complete pairs"
    elif half_width > TARGET_HALF_WIDTH:
        verdict, reason = "NOT_DETECTABLE", "the 95% interval is too wide"
    elif verdict == "NOT_DETECTABLE":
        reason = "the adjusted interval overlaps the measured A/A noise band"
    radius = max(effect - decision_ci[0], decision_ci[1] - effect)
    # For an inconclusive estimate, quantify sensitivity to the advertised effect
    # if the observed effect is inside the control band.
    target = abs(effect) if abs(effect) > noise else abs(claimed)
    margin = min(TARGET_HALF_WIDTH, target - noise)
    extra = None
    if verdict == "NOT_DETECTABLE" and margin > 0 and not noisy:
        projected = ceil(len(values) * (max(radius, half_width) / margin) ** 2)
        extra = max(BATCH, BATCH * ceil((projected - len(values)) / BATCH))
    test = mannwhitneyu(values[:, 0], values[:, 1], alternative="two-sided") if diagnostics else None
    return asdict(Decision(
        verdict, effect, 1 / (1 - effect), ci.tolist(), decision_ci.tolist(),
        half_width, noise, float(noise + radius), extra,
        float(test.pvalue) if test else 1.0,
        float(2 * test.statistic / len(values) ** 2 - 1) if test else 0.0,
        reason,
    ))


def mini_experiment(pairs, decision, claimed, *, seed=419, draws=4000):
    values = checked_pairs(pairs)
    all_draws = np.asarray(list(combinations(range(len(values)), 2)))
    # Use the optimistic point verdict usually inferred from a pasted microbenchmark.
    # Exact enumeration avoids sampling error in the agreement point estimate.
    effects = reduction(values[all_draws])
    noise = decision["aa_noise_floor"]
    classifications = np.array([distinguish(x, x, claimed, noise) for x in effects])
    agreement = classifications == decision["verdict"]
    probability = float(agreement.mean())
    # Resample complete pairs and repeat the two-draw comparison. Hold the
    # full-sample verdict and noise floor fixed to measure conditional sensitivity.
    rng = np.random.default_rng(seed)
    indexes = rng.integers(0, len(values), size=(draws, len(values)))
    agreements = []
    for batch in np.array_split(indexes, ceil(draws / 50)):
        sampled = reduction(values[batch[:, all_draws]])
        mini = np.full(sampled.shape, "NOT_DETECTABLE", dtype="U14")
        mini[sampled < -noise] = "REGRESSION"
        mini[(sampled > noise) & (sampled < claimed - MIN_CLAIM_TOLERANCE)] = "OVERSTATED"
        mini[(sampled > noise) & (sampled >= claimed - MIN_CLAIM_TOLERANCE)] = "CONFIRMED"
        agreements.extend((mini == decision["verdict"]).mean(axis=1))
    bootstrap_agreement = np.asarray(agreements)
    return {
        "agreement": probability,
        "flip_rate": 1 - probability,
        "agreement_ci95": np.quantile(bootstrap_agreement, [0.025, 0.975]).tolist(),
        "mini_experiments": len(all_draws),
    }, bootstrap_agreement
