from __future__ import annotations

from time import perf_counter

from planner.config import PlanningConfig
from planner.constraints import evaluate_plan, offerings_conflict
from planner.models import AlgorithmResult, DegreePlan, Offering, PlanningContext, SemesterPlan, StudentProfile
from planner.planner_utils import trim_semesters
from planner.prerequisites import descendant_counts, prerequisite_map
from planner.scoring import objective_score, offering_preference_score
from planner.utils import next_terms


def greedy_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    start = perf_counter()
    prerequisites = prerequisite_map(context)
    descendants = descendant_counts(prerequisites)
    completed = set(student.completed_courses)
    remaining = set(student.required_courses - student.completed_courses)
    semesters = []

    for term in next_terms(student.starting_term, student.max_semesters):
        current_offerings: list[Offering] = []
        current_credits = 0
        term_completed: set[str] = set()
        candidates = sorted(
            remaining,
            key=lambda course_id: _priority(course_id, context, descendants),
            reverse=True,
        )
        progress = True
        while progress:
            progress = False
            for course_id in list(candidates):
                if course_id not in remaining:
                    continue
                if not set(prerequisites.get(course_id, ())).issubset(completed):
                    continue
                options = [off for off in context.offerings_by_course.get(course_id, []) if off.term == term]
                if not options:
                    continue
                offering = _best_local_offering(options, current_offerings, student, config)
                if offering is None:
                    continue
                if current_credits + offering.credits > student.max_credits_per_term:
                    continue
                current_offerings.append(offering)
                current_credits += offering.credits
                term_completed.add(course_id)
                remaining.remove(course_id)
                progress = True
        completed.update(term_completed)
        semesters.append(SemesterPlan(term=term, offerings=tuple(current_offerings), credits=current_credits))
        if not remaining:
            break

    plan = DegreePlan(
        semesters=tuple(trim_semesters(semesters)),
        completed_courses=frozenset(completed),
        unmet_requirements=tuple(sorted(remaining)),
    )
    constraint_result = evaluate_plan(plan, student, prerequisites, objective=config.objective)
    score, _ = objective_score(plan, student, constraint_result.hard_violations, config.objective)
    runtime = perf_counter() - start
    return AlgorithmResult(
        algorithm="greedy",
        plan=plan,
        constraint_result=constraint_result,
        runtime_seconds=runtime,
        metrics={
            "semesters_to_completion": sum(1 for semester in plan.semesters if semester.offerings),
            "empty_semesters": sum(1 for semester in plan.semesters if not semester.offerings),
            "unmet_requirements": len(plan.unmet_requirements),
            "hard_violations": len(constraint_result.hard_violations),
            "objective_score": round(score, 4),
            "credits_per_semester": "|".join(str(semester.credits) for semester in plan.semesters),
        },
    )


def _priority(course_id: str, context: PlanningContext, descendants: dict[str, int]) -> tuple[int, int, int]:
    terms = len(context.courses[course_id].terms_offered)
    return (
        descendants.get(course_id, 0),
        context.courses[course_id].priority,
        -terms,
    )


def _best_local_offering(
    options: list[Offering],
    current_offerings: list[Offering],
    student: StudentProfile,
    config: PlanningConfig,
) -> Offering | None:
    feasible = []
    for offering in options:
        if any(offerings_conflict(offering, existing) for existing in current_offerings):
            continue
        feasible.append((offering_preference_score(offering, student, config.objective), offering))
    if not feasible:
        return None
    feasible.sort(key=lambda item: (item[0], item[1].section), reverse=True)
    return feasible[0][1]
