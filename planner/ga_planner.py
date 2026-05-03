from __future__ import annotations

from dataclasses import dataclass
from random import Random
from time import perf_counter

from planner.config import PlanningConfig
from planner.models import AlgorithmResult, PlanningContext, StudentProfile
from planner.planner_utils import (
    CandidateEncoding,
    candidate_result,
    crossover_candidate,
    local_improve,
    mutate_candidate,
    random_candidate,
    repair_candidate,
    required_courses_for_student,
)


@dataclass(frozen=True)
class ScoredCandidate:
    score: float
    encoding: CandidateEncoding
    result: AlgorithmResult


def run_genetic_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    rng = Random(config.experiments.random_seed)
    start = perf_counter()
    objective = config.objective

    population = _initial_population(context, student, config, rng)
    best: ScoredCandidate | None = None

    for _ in range(max(1, config.ga.generations)):
        scored = [_evaluate(context, student, candidate, objective) for candidate in population]
        scored.sort(key=lambda item: item.score, reverse=True)
        if scored and (best is None or scored[0].score > best.score):
            best = scored[0]

        elites = [item.encoding for item in scored[: max(1, config.ga.elite_count)]]
        next_population = list(elites)
        while len(next_population) < config.ga.population_size:
            parent_a = _tournament_select(scored, rng, config.ga.tournament_size)
            parent_b = _tournament_select(scored, rng, config.ga.tournament_size)
            child = crossover_candidate(parent_a, parent_b, rng) if rng.random() < config.ga.crossover_rate else parent_a
            child = mutate_candidate(child, context, student, rng, config.ga.mutation_rate)
            child = repair_candidate(context, student, child, objective)
            next_population.append(child)
        population = next_population

    assert best is not None
    improved = local_improve(context, student, best.encoding, objective, iterations=8)
    runtime = perf_counter() - start
    final = candidate_result(
        "genetic_algorithm",
        context,
        student,
        improved,
        runtime_seconds=runtime,
        objective=objective,
        extra_metrics={
            "best_score": round(best.score, 4),
            "population_size": config.ga.population_size,
            "generations": config.ga.generations,
        },
    )
    return final


def genetic_algorithm_planner(context: PlanningContext, student: StudentProfile, config: PlanningConfig | None = None) -> AlgorithmResult:
    return run_genetic_planner(context, student, config)


def _initial_population(context: PlanningContext, student: StudentProfile, config: PlanningConfig, rng: Random) -> list[CandidateEncoding]:
    base = random_candidate(context, student, rng)
    required = required_courses_for_student(context, student)
    population = [repair_candidate(context, student, base, config.objective)]
    while len(population) < config.ga.population_size:
        candidate = random_candidate(context, student, rng)
        candidate = mutate_candidate(candidate, context, student, rng, config.ga.mutation_rate)
        if required:
            candidate = repair_candidate(context, student, candidate, config.objective)
        population.append(candidate)
    return population


def _evaluate(
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
    objective,
) -> ScoredCandidate:
    result = candidate_result("genetic_algorithm", context, student, candidate, runtime_seconds=0.0, objective=objective)
    score = float(result.metrics.get("objective_score", 0.0))
    return ScoredCandidate(score=score, encoding=candidate, result=result)


def _tournament_select(scored: list[ScoredCandidate], rng: Random, size: int) -> CandidateEncoding:
    if not scored:
        raise ValueError("Tournament selection requires a non-empty population.")
    sample = [scored[rng.randrange(0, len(scored))] for _ in range(min(size, len(scored)))]
    sample.sort(key=lambda item: item.score, reverse=True)
    return sample[0].encoding
