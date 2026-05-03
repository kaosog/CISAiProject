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
    light_repair_candidate,
    mutate_candidate,
    random_candidate,
    repair_candidate,
)


@dataclass(frozen=True)
class RankedCandidate:
    score: float
    encoding: CandidateEncoding


def run_micro_genetic_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    rng = Random(config.experiments.random_seed + 17)
    start = perf_counter()
    objective = config.objective

    pop_size = max(4, config.micro_ga.population_size)
    population = _initial_population(context, student, config, rng, pop_size)
    best: RankedCandidate | None = None

    for generation in range(max(1, config.micro_ga.generations)):
        scored = [_score(context, student, encoding, objective) for encoding in population]
        scored.sort(key=lambda item: item.score, reverse=True)
        if scored and (best is None or scored[0].score > best.score):
            best = scored[0]

        elites = [item.encoding for item in scored[:2]]
        next_population = list(elites)
        while len(next_population) < pop_size:
            parent_a = _roulette_or_best(scored, rng)
            parent_b = _roulette_or_best(scored, rng)
            child = crossover_candidate(parent_a, parent_b, rng) if rng.random() < config.micro_ga.crossover_rate else parent_a
            child = mutate_candidate(child, context, student, rng, config.micro_ga.mutation_rate)
            child = light_repair_candidate(context, student, child)
            next_population.append(child)

        if config.micro_ga.restart_interval > 0 and (generation + 1) % config.micro_ga.restart_interval == 0:
            restart_count = max(1, int(pop_size * config.micro_ga.restart_fraction))
            next_population[-restart_count:] = [
                light_repair_candidate(context, student, random_candidate(context, student, rng))
                for _ in range(restart_count)
            ]

        population = next_population

    assert best is not None
    runtime = perf_counter() - start
    return candidate_result(
        "micro_ga",
        context,
        student,
        best.encoding,
        runtime_seconds=runtime,
        objective=objective,
        extra_metrics={
            "best_score": round(best.score, 4),
            "population_size": pop_size,
            "restart_interval": config.micro_ga.restart_interval,
        },
    )


def micro_ga_planner(context: PlanningContext, student: StudentProfile, config: PlanningConfig | None = None) -> AlgorithmResult:
    return run_micro_genetic_planner(context, student, config)


def _initial_population(context: PlanningContext, student: StudentProfile, config: PlanningConfig, rng: Random, pop_size: int) -> list[CandidateEncoding]:
    objective = config.objective
    population = []
    for _ in range(pop_size):
        candidate = random_candidate(context, student, rng)
        candidate = light_repair_candidate(context, student, candidate)
        population.append(candidate)
    return population


def _score(context: PlanningContext, student: StudentProfile, candidate: CandidateEncoding, objective) -> RankedCandidate:
    result = candidate_result("micro_ga", context, student, candidate, runtime_seconds=0.0, objective=objective)
    return RankedCandidate(score=float(result.metrics.get("objective_score", 0.0)), encoding=candidate)


def _roulette_or_best(scored: list[RankedCandidate], rng: Random) -> CandidateEncoding:
    if len(scored) == 1:
        return scored[0].encoding
    top = scored[: max(2, len(scored) // 2)]
    if rng.random() < 0.4:
        return top[0].encoding
    min_score = min(item.score for item in scored)
    weights = [max(1.0, item.score - min_score + 1.0) for item in top]
    total = sum(weights)
    pick = rng.random() * total
    running = 0.0
    for item, weight in zip(top, weights):
        running += weight
        if running >= pick:
            return item.encoding
    return top[0].encoding
