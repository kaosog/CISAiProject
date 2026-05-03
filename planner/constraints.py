from __future__ import annotations

from planner.config import ObjectiveConfig
from planner.models import ConstraintResult, ConstraintViolation, DegreePlan, MeetingTime, Offering, StudentProfile
from planner.scoring import soft_breakdown
from planner.utils import time_to_minutes


def meetings_conflict(left: MeetingTime, right: MeetingTime) -> bool:
    if left.is_async or right.is_async:
        return False
    if not set(left.days).intersection(right.days):
        return False
    left_start = time_to_minutes(left.start_time)
    left_end = time_to_minutes(left.end_time)
    right_start = time_to_minutes(right.start_time)
    right_end = time_to_minutes(right.end_time)
    if None in (left_start, left_end, right_start, right_end):
        return False
    return left_start < right_end and right_start < left_end


def offerings_conflict(left: Offering, right: Offering) -> bool:
    return any(meetings_conflict(a, b) for a in left.meetings for b in right.meetings)


def evaluate_plan(
    plan: DegreePlan,
    student: StudentProfile,
    prerequisites: dict[str, tuple[str, ...]] | dict[str, list[str]],
    objective: ObjectiveConfig | None = None,
) -> ConstraintResult:
    objective = objective or ObjectiveConfig()
    violations: list[ConstraintViolation] = []
    seen_courses = set(student.completed_courses)
    planned_courses = set()
    required = set(student.required_courses)

    for semester in plan.semesters:
        if semester.credits > student.max_credits_per_term:
            violations.append(
                ConstraintViolation(
                    category="max_credits",
                    message=f"{semester.term} exceeds max credits with {semester.credits}.",
                    term=semester.term,
                )
            )
        if student.preferences.full_time_only and semester.offerings and semester.credits < student.min_credits_per_term:
            violations.append(
                ConstraintViolation(
                    category="min_credits",
                    message=f"{semester.term} is below the student's full-time minimum with {semester.credits} credits.",
                    term=semester.term,
                )
            )
        for index, offering in enumerate(semester.offerings):
            if offering.course_id in planned_courses:
                violations.append(
                    ConstraintViolation(
                        category="duplicate_course",
                        message=f"{offering.course_id} is scheduled more than once.",
                        term=semester.term,
                        course_id=offering.course_id,
                    )
                )
            if offering.course_id not in required:
                violations.append(
                    ConstraintViolation(
                        category="non_required_course",
                        message=f"{offering.course_id} is not in the student's remaining required set.",
                        term=semester.term,
                        course_id=offering.course_id,
                    )
                )
            if offering.term != semester.term:
                violations.append(
                    ConstraintViolation(
                        category="wrong_term",
                        message=f"{offering.course_id} section {offering.section} is assigned to {semester.term} but offered in {offering.term}.",
                        term=semester.term,
                        course_id=offering.course_id,
                    )
                )
            missing_prereqs = [pre for pre in prerequisites.get(offering.course_id, ()) if pre not in seen_courses]
            if missing_prereqs:
                violations.append(
                    ConstraintViolation(
                        category="prerequisite",
                        message=f"{offering.course_id} is missing prerequisites: {', '.join(missing_prereqs)}.",
                        term=semester.term,
                        course_id=offering.course_id,
                    )
                )
            for other in semester.offerings[index + 1 :]:
                if offerings_conflict(offering, other):
                    violations.append(
                        ConstraintViolation(
                            category="time_conflict",
                            message=f"{offering.course_id} conflicts with {other.course_id} in {semester.term}.",
                            term=semester.term,
                            course_id=offering.course_id,
                        )
                    )
            planned_courses.add(offering.course_id)
        seen_courses.update(off.course_id for off in semester.offerings)

    breakdown = soft_breakdown(plan, student, objective)
    feasible = not violations and not plan.unmet_requirements
    return ConstraintResult(
        feasible=feasible,
        hard_violations=tuple(violations),
        soft_score=sum(breakdown.values()),
        soft_breakdown=breakdown,
    )


def explain_infeasibility(
    plan: DegreePlan,
    student: StudentProfile,
    prerequisites: dict[str, tuple[str, ...]] | dict[str, list[str]],
    objective: ObjectiveConfig | None = None,
) -> list[str]:
    result = evaluate_plan(plan, student, prerequisites, objective=objective)
    reasons = [violation.message for violation in result.hard_violations]
    if plan.unmet_requirements:
        reasons.append(f"Unmet requirements: {', '.join(plan.unmet_requirements)}.")
    if not reasons and not result.feasible:
        reasons.append("Plan is infeasible for unspecified reasons.")
    return reasons
