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
    light_repair_candidate,
    local_improve,
    mutate_candidate,
    random_candidate,
    repair_candidate,
)


@dataclass(frozen=True)
class FireflyState:
    score: float
    candidate: CandidateEncoding


def run_firefly_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    rng = Random(config.experiments.random_seed + 31)
    start = perf_counter()
    objective = config.objective

    population = [
        repair_candidate(context, student, random_candidate(context, student, rng), objective)
        for _ in range(max(4, config.firefly.population_size))
    ]
    best: FireflyState | None = None

    for _ in range(max(1, config.firefly.generations)):
        ranked = sorted((_score(context, student, candidate, objective) for candidate in population), key=lambda item: item.score, reverse=True)
        if ranked and (best is None or ranked[0].score > best.score):
            best = ranked[0]

        next_population: list[CandidateEncoding] = []
        for index, firefly in enumerate(ranked):
            moved = firefly.candidate
            for brighter in ranked[:index]:
                moved = _move_toward(moved, brighter.candidate, rng, config.firefly, student)
                moved = light_repair_candidate(context, student, moved)
            if rng.random() < config.firefly.mutation_probability:
                moved = mutate_candidate(moved, context, student, rng, config.firefly.mutation_probability)
                moved = light_repair_candidate(context, student, moved)
            if rng.random() < 0.2:
                moved = local_improve(context, student, moved, objective, iterations=3)
            next_population.append(moved)
        population = next_population

    assert best is not None
    runtime = perf_counter() - start
    return candidate_result(
        "firefly",
        context,
        student,
        best.candidate,
        runtime_seconds=runtime,
        objective=objective,
        extra_metrics={
            "best_score": round(best.score, 4),
            "population_size": len(population),
            "alpha": config.firefly.alpha,
            "beta0": config.firefly.beta0,
            "gamma": config.firefly.gamma,
        },
    )


def firefly_planner(context: PlanningContext, student: StudentProfile, config: PlanningConfig | None = None) -> AlgorithmResult:
    return run_firefly_planner(context, student, config)


def _score(context: PlanningContext, student: StudentProfile, candidate: CandidateEncoding, objective) -> FireflyState:
    repaired = repair_candidate(context, student, candidate, objective)
    result = candidate_result("firefly", context, student, repaired, runtime_seconds=0.0, objective=objective)
    return FireflyState(score=float(result.metrics.get("objective_score", 0.0)), candidate=candidate)


def _move_toward(
    source: CandidateEncoding,
    target: CandidateEncoding,
    rng: Random,
    params,
    student: StudentProfile,
) -> CandidateEncoding:
    semester_pref = dict(source.semester_pref)
    section_pref = dict(source.section_pref)
    course_bias = dict(source.course_bias)

    for course_id in set(source.semester_pref) | set(target.semester_pref):
        s_sem = semester_pref.get(course_id, 0)
        t_sem = target.semester_pref.get(course_id, s_sem)
        s_sec = section_pref.get(course_id, 0)
        t_sec = target.section_pref.get(course_id, s_sec)
        s_bias = course_bias.get(course_id, 0.0)
        t_bias = target.course_bias.get(course_id, s_bias)

        distance = abs(s_sem - t_sem) + abs(s_sec - t_sec) + abs(s_bias - t_bias)
        attractiveness = params.beta0 * exp(-params.gamma * distance)
        semester_pref[course_id] = _blend_int(s_sem, t_sem, attractiveness, rng)
        section_pref[course_id] = _blend_int(s_sec, t_sec, attractiveness, rng)
        course_bias[course_id] = _blend_float(s_bias, t_bias, attractiveness, rng)

    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)


def _blend_int(left: int, right: int, attractiveness: float, rng: Random) -> int:
    if rng.random() < attractiveness:
        return right
    step = 1 if right > left else -1
    if left == right:
        return left
    if rng.random() < attractiveness:
        return left + step
    return left


def _blend_float(left: float, right: float, attractiveness: float, rng: Random) -> float:
    jitter = rng.uniform(-0.5, 0.5) * (1.0 - attractiveness)
    return left + attractiveness * (right - left) + jitter
