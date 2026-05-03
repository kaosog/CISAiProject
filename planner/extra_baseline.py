from __future__ import annotations

from dataclasses import dataclass
from math import exp
from random import Random
from time import perf_counter

from planner.config import PlanningConfig
from planner.models import AlgorithmResult, PlanningContext, StudentProfile
from planner.planner_utils import (
    CandidateEncoding,
    candidate_result,
    local_improve,
    mutate_candidate,
    random_candidate,
    repair_candidate,
)


@dataclass(frozen=True)
class AnnealedCandidate:
    score: float
    candidate: CandidateEncoding


def run_simulated_annealing_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    rng = Random(config.experiments.random_seed + 53)
    start = perf_counter()
    objective = config.objective

    current = repair_candidate(context, student, random_candidate(context, student, rng), objective)
    current_score = _score(context, student, current, objective)
    best = AnnealedCandidate(score=current_score, candidate=current)
    temperature = config.annealing.start_temperature

    for iteration in range(max(1, config.annealing.iterations)):
        neighbor = mutate_candidate(current, context, student, rng, mutation_rate=0.22)
        if iteration % 15 == 0:
            neighbor = local_improve(context, student, neighbor, objective, iterations=4)
        neighbor = repair_candidate(context, student, neighbor, objective)
        neighbor_score = _score(context, student, neighbor, objective)
        delta = neighbor_score - current_score
        if delta >= 0 or rng.random() < exp(delta / max(0.001, temperature)):
            current = neighbor
            current_score = neighbor_score
        if current_score > best.score:
            best = AnnealedCandidate(score=current_score, candidate=current)
        temperature *= config.annealing.cooling_rate
        if temperature < 0.15 and config.annealing.reheats > 0 and (iteration + 1) % max(1, config.annealing.iterations // (config.annealing.reheats + 1)) == 0:
            temperature = config.annealing.start_temperature * 0.5

    runtime = perf_counter() - start
    return candidate_result(
        "simulated_annealing",
        context,
        student,
        best.candidate,
        runtime_seconds=runtime,
        objective=objective,
        extra_metrics={
            "best_score": round(best.score, 4),
            "iterations": config.annealing.iterations,
            "start_temperature": config.annealing.start_temperature,
            "cooling_rate": config.annealing.cooling_rate,
        },
    )


def simulated_annealing_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    return run_simulated_annealing_planner(context, student, config)


def _score(context: PlanningContext, student: StudentProfile, candidate: CandidateEncoding, objective) -> float:
    result = candidate_result("simulated_annealing", context, student, candidate, runtime_seconds=0.0, objective=objective)
    return float(result.metrics.get("objective_score", 0.0))
