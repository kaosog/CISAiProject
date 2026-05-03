from __future__ import annotations

from dataclasses import dataclass
from math import exp
from random import Random
from time import perf_counter

from planner.config import PlanningConfig
from planner.greedy_planner import greedy_planner
from planner.models import AlgorithmResult, PlanningContext, StudentProfile
from planner.planner_utils import (
    CandidateEncoding,
    candidate_result,
    mutate_candidate,
    repair_candidate,
)


@dataclass(frozen=True)
class SearchState:
    score: float
    candidate: CandidateEncoding


def run_hybrid_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    rng = Random(config.experiments.random_seed + 71)
    start = perf_counter()
    objective = config.objective

    greedy_result = greedy_planner(context, student, config)
    seed = _candidate_from_plan(context, student, greedy_result.plan)
    seed = repair_candidate(context, student, seed, objective)

    current = seed
    current_score = _score(context, student, current, objective)
    best = SearchState(score=current_score, candidate=current)
    temperature = config.annealing.start_temperature

    for step in range(max(1, config.hybrid.local_search_iterations)):
        neighbor = mutate_candidate(current, context, student, rng, mutation_rate=0.18)
        if step % 4 == 0:
            neighbor = _nudge_toward_greedy(neighbor, seed, rng)
        neighbor = repair_candidate(context, student, neighbor, objective)
        neighbor_score = _score(context, student, neighbor, objective)
        delta = neighbor_score - current_score
        if delta >= 0 or rng.random() < (config.hybrid.accept_worse_probability * exp(delta / max(0.001, temperature))):
            current = neighbor
            current_score = neighbor_score
        if current_score > best.score:
            best = SearchState(score=current_score, candidate=current)
        temperature *= config.annealing.cooling_rate
        if temperature < 0.2:
            temperature = config.annealing.start_temperature * 0.4

    runtime = perf_counter() - start
    return candidate_result(
        "hybrid",
        context,
        student,
        best.candidate,
        runtime_seconds=runtime,
        objective=objective,
        extra_metrics={
            "best_score": round(best.score, 4),
            "local_search_iterations": config.hybrid.local_search_iterations,
            "greedy_seeded": 1,
        },
    )


def hybrid_planner(context: PlanningContext, student: StudentProfile, config: PlanningConfig | None = None) -> AlgorithmResult:
    return run_hybrid_planner(context, student, config)


def _candidate_from_plan(context: PlanningContext, student: StudentProfile, plan) -> CandidateEncoding:
    semester_pref: dict[str, int] = {}
    section_pref: dict[str, int] = {}
    course_bias: dict[str, float] = {}
    for semester_index, semester in enumerate(plan.semesters):
        for offering in semester.offerings:
            semester_pref[offering.course_id] = semester_index
            options = context.offerings_by_course.get(offering.course_id, [])
            try:
                section_pref[offering.course_id] = next(index for index, option in enumerate(options) if option.section == offering.section and option.term == offering.term)
            except StopIteration:
                section_pref[offering.course_id] = 0
            course_bias[offering.course_id] = 1.0
    for course_id in student.required_courses:
        semester_pref.setdefault(course_id, 0)
        section_pref.setdefault(course_id, 0)
        course_bias.setdefault(course_id, 0.0)
    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)


def _score(context: PlanningContext, student: StudentProfile, candidate: CandidateEncoding, objective) -> float:
    result = candidate_result("hybrid", context, student, candidate, runtime_seconds=0.0, objective=objective)
    return float(result.metrics.get("objective_score", 0.0))


def _nudge_toward_greedy(candidate: CandidateEncoding, greedy_seed: CandidateEncoding, rng: Random) -> CandidateEncoding:
    semester_pref = dict(candidate.semester_pref)
    section_pref = dict(candidate.section_pref)
    course_bias = dict(candidate.course_bias)
    for course_id in semester_pref:
        if rng.random() < 0.5:
            semester_pref[course_id] = greedy_seed.semester_pref.get(course_id, semester_pref[course_id])
        if rng.random() < 0.5:
            section_pref[course_id] = greedy_seed.section_pref.get(course_id, section_pref[course_id])
        if rng.random() < 0.5:
            course_bias[course_id] = min(1.0, course_bias.get(course_id, 0.0) + 0.2)
    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)
