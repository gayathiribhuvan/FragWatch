"""
FragWatch Intelligence Engine
─────────────────────────────
Three smart systems built on live session data:

1. WorkloadClassifier   — analyzes allocation patterns → recommends best strategy
2. FragmentationPredictor — extrapolates frag% trend → predicts future state
3. AutoCompactionEngine  — monitors frag threshold → triggers compaction warnings
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
import math


# ─── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class StrategyRecommendation:
    strategy: str
    confidence: float          # 0.0 - 1.0
    reason: str
    workload_type: str
    scores: dict               # all 4 strategy scores for comparison


@dataclass
class FragmentationForecast:
    current_frag: float
    predicted_frag: list       # frag% for next N steps
    steps_to_critical: int     # -1 if never
    trend: str                 # "rising", "stable", "falling"
    slope: float               # rate of change per operation
    warning_level: str         # "safe", "warning", "critical"


@dataclass
class CompactionDecision:
    should_compact: bool
    urgency: str               # "none", "soon", "now"
    reason: str
    predicted_frag_if_ignored: float
    ops_until_critical: int


# ─── 1. Workload Classifier + Strategy Recommender ────────────────────────────

class WorkloadClassifier:
    """
    Analyzes the session's allocation history to classify the workload
    and score each strategy.

    Workload Types:
      - uniform_small    → processes are similar small sizes
      - uniform_large    → processes are similar large sizes
      - high_variance    → wildly different process sizes
      - sequential       → allocations come in bursts, then frees
      - churn_heavy      → lots of alloc+free cycles (high turnover)
      - mixed            → no dominant pattern

    Scoring Heuristics (decision tree logic):
      Best Fit   → wins when sizes are uniform (minimizes tiny holes)
      Worst Fit  → wins when variance is high (big blocks handle unpredictable futures)
      Next Fit   → wins when churn is high (spreads wear evenly)
      First Fit  → wins as safe default for mixed/unknown patterns
    """

    THRESHOLDS = {
        "uniform_cv":    0.25,   # coefficient of variation below this = uniform
        "high_var_cv":   0.75,   # above this = high variance
        "churn_ratio":   0.5,    # deallocations / allocations above this = churn heavy
        "seq_run_len":   3,      # N+ consecutive allocs before a free = sequential
        "min_history":   4,      # minimum ops needed for a reliable recommendation
    }

    def analyze(self, history: list) -> StrategyRecommendation:
        alloc_ops = [h for h in history if h["operation"] == "ALLOCATE"]
        free_ops  = [h for h in history if h["operation"] == "DEALLOCATE"]

        if len(alloc_ops) < self.THRESHOLDS["min_history"]:
            return StrategyRecommendation(
                strategy="first_fit",
                confidence=0.4,
                reason="Not enough data yet. First Fit is the safest default for unknown workloads.",
                workload_type="unknown",
                scores={"first_fit": 0.6, "best_fit": 0.5, "worst_fit": 0.4, "next_fit": 0.5},
            )

        sizes = [h["size"] for h in alloc_ops]
        workload_type = self._classify_workload(alloc_ops, free_ops, sizes)
        scores = self._score_strategies(workload_type, sizes, alloc_ops, free_ops)
        best = max(scores, key=scores.get)
        confidence = self._compute_confidence(scores, workload_type, len(alloc_ops))
        reason = self._build_reason(workload_type, best, sizes, alloc_ops, free_ops)

        return StrategyRecommendation(
            strategy=best,
            confidence=round(confidence, 2),
            reason=reason,
            workload_type=workload_type,
            scores={k: round(v, 3) for k, v in scores.items()},
        )

    def _classify_workload(self, alloc_ops, free_ops, sizes) -> str:
        if not sizes:
            return "unknown"

        mean = sum(sizes) / len(sizes)
        variance = sum((s - mean) ** 2 for s in sizes) / len(sizes)
        std = math.sqrt(variance)
        cv = std / mean if mean > 0 else 0  # Coefficient of Variation

        churn = len(free_ops) / len(alloc_ops) if alloc_ops else 0

        # Detect sequential bursts: N+ consecutive allocs
        ops_sequence = [h["operation"] for h in (alloc_ops + free_ops)]
        ops_sequence.sort(key=lambda x: x)  # sort by time implicitly via list order
        max_run = self._max_consecutive_allocs(alloc_ops + free_ops)

        if churn > self.THRESHOLDS["churn_ratio"] and len(free_ops) >= 3:
            return "churn_heavy"
        if cv < self.THRESHOLDS["uniform_cv"]:
            return "uniform_small" if mean < 150 else "uniform_large"
        if cv > self.THRESHOLDS["high_var_cv"]:
            return "high_variance"
        if max_run >= self.THRESHOLDS["seq_run_len"]:
            return "sequential"
        return "mixed"

    def _max_consecutive_allocs(self, all_ops: list) -> int:
        """Find longest run of consecutive allocations"""
        max_run = current = 0
        for op in all_ops:
            if op["operation"] == "ALLOCATE":
                current += 1
                max_run = max(max_run, current)
            else:
                current = 0
        return max_run

    def _score_strategies(self, workload_type: str, sizes: list, alloc_ops: list, free_ops: list) -> dict:
        """
        Decision tree scoring — each strategy gets a 0.0-1.0 score.
        Scores are computed from workload characteristics, not hardcoded.
        """
        scores = {"first_fit": 0.5, "best_fit": 0.5, "worst_fit": 0.5, "next_fit": 0.5}

        mean = sum(sizes) / len(sizes) if sizes else 100
        variance = sum((s - mean) ** 2 for s in sizes) / len(sizes) if sizes else 0
        std = math.sqrt(variance)
        cv = std / mean if mean > 0 else 0
        churn = len(free_ops) / len(alloc_ops) if alloc_ops else 0

        # ── Uniformity factor: low CV favors Best Fit ──
        uniformity = max(0, 1 - cv)
        scores["best_fit"]  += 0.3 * uniformity
        scores["worst_fit"] -= 0.2 * uniformity

        # ── High variance favors Worst Fit ──
        variance_factor = min(cv, 1.0)
        scores["worst_fit"] += 0.3 * variance_factor
        scores["best_fit"]  -= 0.1 * variance_factor

        # ── High churn favors Next Fit ──
        scores["next_fit"]   += 0.3 * min(churn, 1.0)
        scores["first_fit"]  -= 0.1 * min(churn, 0.5)

        # ── Large average sizes favor Worst Fit (leaves useful remainders) ──
        size_factor = min(mean / 512, 1.0)
        scores["worst_fit"] += 0.15 * size_factor

        # ── Small sizes favor Best Fit ──
        small_factor = max(0, 1 - mean / 256)
        scores["best_fit"]  += 0.1 * small_factor

        # ── First Fit is always a reliable baseline ──
        scores["first_fit"] += 0.05

        # Clamp to [0.1, 1.0]
        return {k: max(0.1, min(1.0, v)) for k, v in scores.items()}

    def _compute_confidence(self, scores: dict, workload_type: str, n_ops: int) -> float:
        """Confidence = spread between best and second best score + data volume factor"""
        sorted_scores = sorted(scores.values(), reverse=True)
        spread = sorted_scores[0] - sorted_scores[1]
        data_factor = min(n_ops / 20, 1.0)  # more data = more confident
        base = 0.5 + spread * 0.8
        return min(base * (0.6 + 0.4 * data_factor), 0.98)

    def _build_reason(self, workload_type: str, best: str, sizes, alloc_ops, free_ops) -> str:
        mean = round(sum(sizes) / len(sizes)) if sizes else 0
        churn = round(len(free_ops) / len(alloc_ops) * 100) if alloc_ops else 0

        explanations = {
            "uniform_small": (
                f"Your processes average **{mean}KB** with low size variance. "
                f"**Best Fit** minimizes wasted space when sizes are predictable — "
                f"it finds the tightest fitting block, leaving fewer tiny unusable holes."
            ),
            "uniform_large": (
                f"Your processes are large and consistent (~{mean}KB avg). "
                f"**Best Fit** works well here — large uniform blocks split cleanly "
                f"without creating fragmented remainders."
            ),
            "high_variance": (
                f"Process sizes vary wildly (avg {mean}KB but high spread). "
                f"**Worst Fit** is recommended — picking the largest block leaves big "
                f"remainders that can accommodate your unpredictably sized future allocations."
            ),
            "churn_heavy": (
                f"High turnover detected: {churn}% of allocations are followed by frees. "
                f"**Next Fit** distributes allocations evenly across memory, preventing "
                f"the start of RAM from becoming a hotspot under rapid alloc/free cycles."
            ),
            "sequential": (
                f"Burst pattern detected — multiple allocations before any frees. "
                f"**Next Fit** handles sequential bursts efficiently by continuing from "
                f"where it left off rather than rescanning from the start each time."
            ),
            "mixed": (
                f"No dominant pattern detected yet (avg {mean}KB, {len(alloc_ops)} ops). "
                f"**First Fit** is the safest default — fast, well-understood, and performs "
                f"reasonably well across all workload types."
            ),
        }
        return explanations.get(workload_type, f"Based on {len(alloc_ops)} operations, {best.replace('_',' ').title()} is recommended.")


# ─── 2. Fragmentation Predictor ───────────────────────────────────────────────

class FragmentationPredictor:
    """
    Uses the session's fragmentation history to extrapolate future frag%.

    Method: Weighted Linear Regression on recent frag% values.
    Recent operations are weighted more heavily (recency bias).
    Projects forward N steps using the computed slope.

    Critical threshold: 70% fragmentation
    Warning threshold:  45% fragmentation
    """

    CRITICAL_THRESHOLD = 70.0
    WARNING_THRESHOLD  = 45.0
    FORECAST_STEPS     = 10
    MIN_HISTORY        = 3

    def predict(self, history: list) -> Optional[FragmentationForecast]:
        frag_history = [h["frag_after"] for h in history if "frag_after" in h]

        if len(frag_history) < self.MIN_HISTORY:
            return None

        # Use last 15 data points max
        recent = frag_history[-15:]
        n = len(recent)
        current = recent[-1]

        # Weighted linear regression (recent points weighted higher)
        weights = [math.exp(0.15 * i) for i in range(n)]
        slope = self._weighted_slope(recent, weights)

        # Project forward
        predicted = []
        for step in range(1, self.FORECAST_STEPS + 1):
            projected = current + slope * step
            projected = max(0.0, min(100.0, projected))
            predicted.append(round(projected, 1))

        # Find steps to critical
        steps_to_critical = -1
        for i, val in enumerate(predicted):
            if val >= self.CRITICAL_THRESHOLD:
                steps_to_critical = i + 1
                break

        # Determine trend
        if slope > 1.5:
            trend = "rising_fast"
        elif slope > 0.3:
            trend = "rising"
        elif slope < -1.5:
            trend = "falling_fast"
        elif slope < -0.3:
            trend = "falling"
        else:
            trend = "stable"

        # Warning level
        if current >= self.CRITICAL_THRESHOLD or (steps_to_critical != -1 and steps_to_critical <= 3):
            warning_level = "critical"
        elif current >= self.WARNING_THRESHOLD or (steps_to_critical != -1 and steps_to_critical <= 6):
            warning_level = "warning"
        else:
            warning_level = "safe"

        return FragmentationForecast(
            current_frag=round(current, 1),
            predicted_frag=predicted,
            steps_to_critical=steps_to_critical,
            trend=trend,
            slope=round(slope, 3),
            warning_level=warning_level,
        )

    def _weighted_slope(self, values: list, weights: list) -> float:
        """
        Weighted least squares slope.
        slope = Σw(x-x̄)(y-ȳ) / Σw(x-x̄)²
        """
        n = len(values)
        x = list(range(n))

        total_w = sum(weights)
        x_mean = sum(w * xi for w, xi in zip(weights, x)) / total_w
        y_mean = sum(w * yi for w, yi in zip(weights, values)) / total_w

        numerator   = sum(weights[i] * (x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum(weights[i] * (x[i] - x_mean) ** 2 for i in range(n))

        return numerator / denominator if denominator != 0 else 0.0


# ─── 3. Auto-Compaction Engine ────────────────────────────────────────────────

class AutoCompactionEngine:
    """
    Decides whether memory compaction should be triggered based on:
    1. Current fragmentation level
    2. Predicted fragmentation trajectory
    3. Available free memory
    4. Number of free blocks (scatter metric)

    Returns a CompactionDecision with urgency level and reasoning.
    """

    CRITICAL_FRAG    = 70.0
    WARNING_FRAG     = 45.0
    MIN_FREE_RATIO   = 0.15   # at least 15% free to bother compacting
    SCATTER_THRESHOLD = 4     # more than N free blocks = scattered

    def evaluate(
        self,
        current_frag: float,
        free_memory: int,
        total_memory: int,
        num_free_blocks: int,
        forecast: Optional[FragmentationForecast],
    ) -> CompactionDecision:

        free_ratio = free_memory / total_memory if total_memory > 0 else 0
        predicted_frag = forecast.predicted_frag[4] if forecast and len(forecast.predicted_frag) > 4 else current_frag
        ops_until_critical = forecast.steps_to_critical if forecast else -1

        # ── Decision logic ──────────────────────────────────────────────────

        # Case 1: Already critical
        if current_frag >= self.CRITICAL_FRAG:
            return CompactionDecision(
                should_compact=True,
                urgency="now",
                reason=(
                    f"🚨 Fragmentation is at **{current_frag:.1f}%** — critically high. "
                    f"Memory is severely scattered across {num_free_blocks} free blocks. "
                    f"Compaction will consolidate them into one contiguous block immediately."
                ),
                predicted_frag_if_ignored=round(min(predicted_frag, 100), 1),
                ops_until_critical=0,
            )

        # Case 2: Trending toward critical fast
        if forecast and forecast.trend in ("rising_fast", "rising") and ops_until_critical != -1 and ops_until_critical <= 5:
            return CompactionDecision(
                should_compact=True,
                urgency="now",
                reason=(
                    f"⚠️ Fragmentation is **{current_frag:.1f}%** and rising fast "
                    f"(+{forecast.slope:.1f}%/op). At this rate, memory will be critically "
                    f"fragmented in **{ops_until_critical} operations**. Compact now to prevent failure."
                ),
                predicted_frag_if_ignored=round(predicted_frag, 1),
                ops_until_critical=ops_until_critical,
            )

        # Case 3: Warning zone with scatter
        if current_frag >= self.WARNING_FRAG and num_free_blocks >= self.SCATTER_THRESHOLD:
            return CompactionDecision(
                should_compact=True,
                urgency="soon",
                reason=(
                    f"Free memory is split across **{num_free_blocks} separate blocks** "
                    f"with {current_frag:.1f}% fragmentation. Large allocations may fail "
                    f"even though {free_memory}KB total is available. Consider compacting soon."
                ),
                predicted_frag_if_ignored=round(predicted_frag, 1),
                ops_until_critical=ops_until_critical if ops_until_critical != -1 else 99,
            )

        # Case 4: Approaching warning, trending up
        if forecast and forecast.trend in ("rising_fast", "rising") and current_frag > 25:
            return CompactionDecision(
                should_compact=False,
                urgency="soon",
                reason=(
                    f"Fragmentation is moderate at **{current_frag:.1f}%** but trending upward. "
                    f"No immediate action needed, but monitor closely."
                ),
                predicted_frag_if_ignored=round(predicted_frag, 1),
                ops_until_critical=ops_until_critical if ops_until_critical != -1 else 99,
            )

        # Case 5: Healthy
        return CompactionDecision(
            should_compact=False,
            urgency="none",
            reason=(
                f"Memory is healthy. Fragmentation at **{current_frag:.1f}%** with "
                f"free memory well distributed. No compaction needed."
            ),
            predicted_frag_if_ignored=round(predicted_frag, 1),
            ops_until_critical=-1,
        )


# ─── Unified Intelligence Interface ───────────────────────────────────────────

class FragWatchIntelligence:
    """Single entry point for all three intelligence systems."""

    def __init__(self):
        self.classifier  = WorkloadClassifier()
        self.predictor   = FragmentationPredictor()
        self.compaction  = AutoCompactionEngine()

    def full_analysis(self, history: list, current_frag: float,
                      free_memory: int, total_memory: int,
                      num_free_blocks: int) -> dict:
        """Run all three systems and return combined analysis."""

        recommendation = self.classifier.analyze(history)
        forecast       = self.predictor.predict(history)
        compaction     = self.compaction.evaluate(
            current_frag, free_memory, total_memory,
            num_free_blocks, forecast
        )

        return {
            "recommendation": recommendation,
            "forecast":        forecast,
            "compaction":      compaction,
        }
