from __future__ import annotations

from dataclasses import dataclass
from random import Random

from planner.config import ObjectiveConfig
from planner.constraints import evaluate_plan, offerings_conflict
from planner.models import AlgorithmResult, DegreePlan, Offering, PlanningContext, SemesterPlan, StudentProfile
from planner.prerequisites import descendant_counts, prerequisite_map, topological_depth
from planner.scoring import objective_score, offering_preference_score
from planner.utils import next_terms


@dataclass(frozen=True)
class CandidateEncoding:
    semester_pref: dict[str, int]
    section_pref: dict[str, int]
    course_bias: dict[str, float]


def required_courses_for_student(context: PlanningContext, student: StudentProfile) -> list[str]:
    prerequisites = prerequisite_map(context)
    descendants = descendant_counts(prerequisites)
    return sorted(
        [course_id for course_id in student.required_courses if course_id in context.courses],
        key=lambda course_id: (
            -descendants.get(course_id, 0),
            -context.courses[course_id].priority,
            topological_depth(course_id, prerequisites),
            course_id,
        ),
    )


def random_candidate(context: PlanningContext, student: StudentProfile, rng: Random) -> CandidateEncoding:
    terms = next_terms(student.starting_term, student.max_semesters)
    semester_pref = {}
    section_pref = {}
    course_bias = {}
    for course_id in required_courses_for_student(context, student):
        semester_pref[course_id] = rng.randrange(0, max(1, len(terms)))
        section_pref[course_id] = rng.randrange(0, max(1, len(context.offerings_by_course.get(course_id, [None]))))
        course_bias[course_id] = rng.random()
    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)


def mutate_candidate(candidate: CandidateEncoding, context: PlanningContext, student: StudentProfile, rng: Random, mutation_rate: float) -> CandidateEncoding:
    semester_pref = dict(candidate.semester_pref)
    section_pref = dict(candidate.section_pref)
    course_bias = dict(candidate.course_bias)
    term_count = len(next_terms(student.starting_term, student.max_semesters))
    for course_id in required_courses_for_student(context, student):
        if rng.random() < mutation_rate:
            semester_pref[course_id] = rng.randrange(0, max(1, term_count))
        if rng.random() < mutation_rate:
            offerings = context.offerings_by_course.get(course_id, [])
            section_pref[course_id] = rng.randrange(0, max(1, len(offerings)))
        if rng.random() < mutation_rate:
            course_bias[course_id] = rng.random()
    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)


def crossover_candidate(left: CandidateEncoding, right: CandidateEncoding, rng: Random) -> CandidateEncoding:
    semester_pref = {}
    section_pref = {}
    course_bias = {}
    keys = set(left.semester_pref) | set(right.semester_pref)
    for key in keys:
        if rng.random() < 0.5:
            semester_pref[key] = left.semester_pref.get(key, right.semester_pref.get(key, 0))
            section_pref[key] = left.section_pref.get(key, right.section_pref.get(key, 0))
            course_bias[key] = left.course_bias.get(key, right.course_bias.get(key, 0.0))
        else:
            semester_pref[key] = right.semester_pref.get(key, left.semester_pref.get(key, 0))
            section_pref[key] = right.section_pref.get(key, left.section_pref.get(key, 0))
            course_bias[key] = right.course_bias.get(key, left.course_bias.get(key, 0.0))
    return CandidateEncoding(semester_pref=semester_pref, section_pref=section_pref, course_bias=course_bias)


def decode_candidate(
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
    objective: ObjectiveConfig | None = None,
) -> DegreePlan:
    objective = objective or ObjectiveConfig()
    terms = next_terms(student.starting_term, student.max_semesters)
    prerequisites = prerequisite_map(context)
    completed = set(student.completed_courses)
    remaining = set(student.required_courses - student.completed_courses)
    semesters: list[SemesterPlan] = []

    for term_index, term in enumerate(terms):
        offerings: list[Offering] = []
        credits = 0
        term_completed: set[str] = set()
        available = []
        for course_id in remaining:
            if not set(prerequisites.get(course_id, ())).issubset(completed):
                continue
            term_options = [off for off in context.offerings_by_course.get(course_id, []) if off.term == term]
            if not term_options:
                continue
            available.append(course_id)
        available.sort(key=lambda course_id: _candidate_order(course_id, term_index, candidate, context))
        for course_id in available:
            options = [off for off in context.offerings_by_course.get(course_id, []) if off.term == term]
            offering = choose_offering(course_id, options, offerings, student, objective, candidate.section_pref.get(course_id, 0))
            if offering is None:
                continue
            if credits + offering.credits > student.max_credits_per_term:
                continue
            offerings.append(offering)
            credits += offering.credits
            term_completed.add(course_id)
        completed.update(term_completed)
        remaining.difference_update(term_completed)
        semesters.append(SemesterPlan(term=term, offerings=tuple(offerings), credits=credits))

    trimmed = trim_semesters(semesters)
    return DegreePlan(
        semesters=tuple(trimmed),
        completed_courses=frozenset(completed),
        unmet_requirements=tuple(sorted(remaining)),
    )


def choose_offering(
    course_id: str,
    options: list[Offering],
    current_offerings: list[Offering],
    student: StudentProfile,
    objective: ObjectiveConfig,
    preferred_index: int = 0,
) -> Offering | None:
    ranked = sorted(
        enumerate(options),
        key=lambda item: (
            abs(item[0] - preferred_index),
            -offering_preference_score(item[1], student, objective),
            item[1].section,
        ),
    )
    for _, offering in ranked:
        if any(offerings_conflict(offering, existing) for existing in current_offerings):
            continue
        return offering
    return None


def candidate_result(
    algorithm: str,
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
    runtime_seconds: float,
    objective: ObjectiveConfig | None = None,
    extra_metrics: dict[str, float | int | str] | None = None,
) -> AlgorithmResult:
    objective = objective or ObjectiveConfig()
    prerequisites = prerequisite_map(context)
    plan = decode_candidate(context, student, candidate, objective=objective)
    constraint_result = evaluate_plan(plan, student, prerequisites, objective=objective)
    total_score, _ = objective_score(plan, student, constraint_result.hard_violations, objective)
    metrics: dict[str, float | int | str] = {
        "semesters_to_completion": sum(1 for semester in plan.semesters if semester.offerings),
        "empty_semesters": sum(1 for semester in plan.semesters if not semester.offerings),
        "hard_violations": len(constraint_result.hard_violations),
        "unmet_requirements": len(plan.unmet_requirements),
        "objective_score": round(total_score, 4),
        "credits_per_semester": "|".join(str(semester.credits) for semester in plan.semesters),
    }
    if extra_metrics:
        metrics.update(extra_metrics)
    return AlgorithmResult(
        algorithm=algorithm,
        plan=plan,
        constraint_result=constraint_result,
        runtime_seconds=runtime_seconds,
        metrics=metrics,
    )


def repair_candidate(
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
    objective: ObjectiveConfig | None = None,
) -> CandidateEncoding:
    objective = objective or ObjectiveConfig()
    terms = next_terms(student.starting_term, student.max_semesters)
    prerequisites = prerequisite_map(context)
    repaired = CandidateEncoding(
        semester_pref=dict(candidate.semester_pref),
        section_pref=dict(candidate.section_pref),
        course_bias=dict(candidate.course_bias),
    )
    depths = {course_id: topological_depth(course_id, prerequisites) for course_id in student.required_courses}
    for course_id, depth in depths.items():
        repaired.semester_pref[course_id] = max(repaired.semester_pref.get(course_id, 0), depth)
        feasible_terms = [index for index, term in enumerate(terms) if any(off.term == term for off in context.offerings_by_course.get(course_id, []))]
        if feasible_terms:
            repaired.semester_pref[course_id] = min(feasible_terms, key=lambda idx: abs(idx - repaired.semester_pref[course_id]))
    return repaired


def light_repair_candidate(
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
) -> CandidateEncoding:
    terms = next_terms(student.starting_term, student.max_semesters)
    repaired = CandidateEncoding(
        semester_pref=dict(candidate.semester_pref),
        section_pref=dict(candidate.section_pref),
        course_bias=dict(candidate.course_bias),
    )
    for course_id in student.required_courses:
        feasible_terms = [index for index, term in enumerate(terms) if any(off.term == term for off in context.offerings_by_course.get(course_id, []))]
        if feasible_terms:
            repaired.semester_pref[course_id] = min(
                feasible_terms,
                key=lambda idx: abs(idx - repaired.semester_pref.get(course_id, feasible_terms[0])),
            )
        else:
            repaired.semester_pref[course_id] = repaired.semester_pref.get(course_id, 0)
    return repaired


def local_improve(
    context: PlanningContext,
    student: StudentProfile,
    candidate: CandidateEncoding,
    objective: ObjectiveConfig,
    iterations: int,
) -> CandidateEncoding:
    best = repair_candidate(context, student, candidate, objective)
    best_result = candidate_result("local", context, student, best, 0.0, objective)
    best_score = float(best_result.metrics["objective_score"])
    for _ in range(iterations):
        improved = CandidateEncoding(
            semester_pref=dict(best.semester_pref),
            section_pref=dict(best.section_pref),
            course_bias=dict(best.course_bias),
        )
        for course_id in list(improved.semester_pref)[:]:
            improved.semester_pref[course_id] = max(0, improved.semester_pref[course_id] - 1)
        improved = repair_candidate(context, student, improved, objective)
        result = candidate_result("local", context, student, improved, 0.0, objective)
        score = float(result.metrics["objective_score"])
        if score > best_score:
            best = improved
            best_score = score
    return best


def trim_semesters(semesters: list[SemesterPlan]) -> list[SemesterPlan]:
    last_non_empty = -1
    for index, semester in enumerate(semesters):
        if semester.offerings:
            last_non_empty = index
    if last_non_empty < 0:
        return semesters[:1]
    return semesters[: last_non_empty + 1]


def _candidate_order(course_id: str, term_index: int, candidate: CandidateEncoding, context: PlanningContext) -> tuple[int, int, float, str]:
    course = context.courses[course_id]
    preferred_term = candidate.semester_pref.get(course_id, 0)
    return (
        abs(term_index - preferred_term),
        -course.priority,
        -candidate.course_bias.get(course_id, 0.0),
        course_id,
    )
