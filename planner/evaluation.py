from __future__ import annotations

from dataclasses import dataclass
from statistics import mean, pstdev
from typing import Callable

from planner.models import AlgorithmResult
from planner.scenarios import ScenarioCase


PlannerFn = Callable[..., AlgorithmResult]


@dataclass(frozen=True)
class PlannerSpec:
    name: str
    planner_fn: PlannerFn
    stochastic: bool
    origin: str
    description: str


@dataclass(frozen=True)
class TrialResult:
    case_id: str
    algorithm: str
    trial_index: int
    result: AlgorithmResult


@dataclass(frozen=True)
class ScenarioAlgorithmSummary:
    case_id: str
    algorithm: str
    trials: tuple[TrialResult, ...]
    representative: AlgorithmResult
    metrics: dict[str, float | str]


@dataclass(frozen=True)
class EvaluationReport:
    per_trial: tuple[TrialResult, ...]
    per_case_algorithm: tuple[ScenarioAlgorithmSummary, ...]
    per_algorithm_summary: dict[str, dict[str, float | str]]
    per_scenario_summary: tuple[dict[str, float | str], ...]
    pairwise_summary: tuple[dict[str, float | str], ...]


def summarize_case_algorithm(case: ScenarioCase, algorithm: str, trials: list[TrialResult]) -> ScenarioAlgorithmSummary:
    best = _representative_result(trials)
    metrics = {
        "feasibility_rate": _safe_mean(1.0 if trial.result.constraint_result.feasible else 0.0 for trial in trials),
        "mean_runtime": _safe_mean(trial.result.runtime_seconds for trial in trials),
        "runtime_std": _safe_std(trial.result.runtime_seconds for trial in trials),
        "mean_soft_score": _safe_mean(trial.result.constraint_result.soft_score for trial in trials),
        "soft_score_std": _safe_std(trial.result.constraint_result.soft_score for trial in trials),
        "mean_objective_score": _safe_mean(float(trial.result.metrics.get("objective_score", 0.0)) for trial in trials),
        "objective_score_std": _safe_std(float(trial.result.metrics.get("objective_score", 0.0)) for trial in trials),
        "mean_semesters_to_completion": _safe_mean(float(trial.result.metrics.get("semesters_to_completion", 0.0)) for trial in trials),
        "mean_unmet_requirements": _safe_mean(float(trial.result.metrics.get("unmet_requirements", 0.0)) for trial in trials),
        "mean_hard_violations": _safe_mean(float(trial.result.metrics.get("hard_violations", 0.0)) for trial in trials),
        "representative_feasible": str(best.constraint_result.feasible),
        "representative_objective_score": float(best.metrics.get("objective_score", 0.0)),
        "representative_soft_score": best.constraint_result.soft_score,
        "representative_credits_per_semester": str(best.metrics.get("credits_per_semester", "")),
        "representative_empty_semesters": float(best.metrics.get("empty_semesters", 0.0)),
        "preference_breakdown": "; ".join(f"{k}={v:.2f}" for k, v in sorted(best.constraint_result.soft_breakdown.items())),
        "infeasibility_explanation": str(best.metrics.get("infeasibility_reasons", "")),
    }
    return ScenarioAlgorithmSummary(case.case_id, algorithm, tuple(trials), best, metrics)


def aggregate_algorithm_summaries(summaries: list[ScenarioAlgorithmSummary]) -> dict[str, dict[str, float | str]]:
    grouped: dict[str, list[ScenarioAlgorithmSummary]] = {}
    for summary in summaries:
        grouped.setdefault(summary.algorithm, []).append(summary)

    aggregates: dict[str, dict[str, float | str]] = {}
    for algorithm, rows in grouped.items():
        aggregates[algorithm] = {
            "feasibility_rate": _safe_mean(float(row.metrics["feasibility_rate"]) for row in rows),
            "avg_semesters_to_completion": _safe_mean(float(row.metrics["mean_semesters_to_completion"]) for row in rows),
            "avg_runtime": _safe_mean(float(row.metrics["mean_runtime"]) for row in rows),
            "avg_soft_score": _safe_mean(float(row.metrics["mean_soft_score"]) for row in rows),
            "avg_objective_score": _safe_mean(float(row.metrics["mean_objective_score"]) for row in rows),
            "avg_unmet_requirements": _safe_mean(float(row.metrics["mean_unmet_requirements"]) for row in rows),
            "avg_hard_violations": _safe_mean(float(row.metrics["mean_hard_violations"]) for row in rows),
            "avg_empty_semesters": _safe_mean(float(row.metrics["representative_empty_semesters"]) for row in rows),
        }
    return aggregates


def summarize_scenarios(cases: tuple[ScenarioCase, ...], summaries: list[ScenarioAlgorithmSummary]) -> tuple[dict[str, float | str], ...]:
    by_case: dict[str, list[ScenarioAlgorithmSummary]] = {}
    for summary in summaries:
        by_case.setdefault(summary.case_id, []).append(summary)
    rows = []
    for case in cases:
        case_rows = by_case.get(case.case_id, [])
        best_feasible = sorted(case_rows, key=lambda row: (float(row.metrics["feasibility_rate"]), float(row.metrics["mean_objective_score"])), reverse=True)
        best_label = ""
        best_score = 0.0
        best_feasibility = 0.0
        if best_feasible:
            best_score = float(best_feasible[0].metrics["mean_objective_score"])
            best_feasibility = float(best_feasible[0].metrics["feasibility_rate"])
            tied = [
                row.algorithm
                for row in best_feasible
                if abs(float(row.metrics["mean_objective_score"]) - best_score) < 1e-6
                and abs(float(row.metrics["feasibility_rate"]) - best_feasibility) < 1e-6
            ]
            best_label = tied[0] if len(tied) == 1 else f"tie:{','.join(sorted(tied))}"
        row = {
            "case_id": case.case_id,
            "title": case.title,
            "tags": ",".join(case.tags),
            "best_algorithm": best_label,
            "best_objective_score": best_score,
            "best_feasibility_rate": best_feasibility,
        }
        rows.append(row)
    return tuple(rows)


def pairwise_wins(summaries: list[ScenarioAlgorithmSummary]) -> tuple[dict[str, float | str], ...]:
    by_case: dict[str, list[ScenarioAlgorithmSummary]] = {}
    for summary in summaries:
        by_case.setdefault(summary.case_id, []).append(summary)
    algorithms = sorted({summary.algorithm for summary in summaries})
    rows = []
    for left_index in range(len(algorithms)):
        for right_index in range(left_index + 1, len(algorithms)):
            left_name = algorithms[left_index]
            right_name = algorithms[right_index]
            left_wins = right_wins = ties = 0
            for case_rows in by_case.values():
                lookup = {row.algorithm: row for row in case_rows}
                if left_name not in lookup or right_name not in lookup:
                    continue
                left_score = (float(lookup[left_name].metrics["feasibility_rate"]), float(lookup[left_name].metrics["mean_objective_score"]))
                right_score = (float(lookup[right_name].metrics["feasibility_rate"]), float(lookup[right_name].metrics["mean_objective_score"]))
                if left_score > right_score:
                    left_wins += 1
                elif right_score > left_score:
                    right_wins += 1
                else:
                    ties += 1
            rows.append({"left": left_name, "right": right_name, "left_wins": left_wins, "right_wins": right_wins, "ties": ties})
    return tuple(rows)


def _representative_result(trials: list[TrialResult]) -> AlgorithmResult:
    ranked = sorted(
        trials,
        key=lambda trial: (
            1 if trial.result.constraint_result.feasible else 0,
            float(trial.result.metrics.get("objective_score", 0.0)),
            trial.result.constraint_result.soft_score,
            -trial.result.runtime_seconds,
        ),
        reverse=True,
    )
    return ranked[0].result


def _safe_mean(values) -> float:
    values = tuple(values)
    return mean(values) if values else 0.0


def _safe_std(values) -> float:
    values = tuple(values)
    return pstdev(values) if len(values) > 1 else 0.0
