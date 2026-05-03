from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from planner.config import Assumptions
from planner.models import Course, Offering, PlanningContext, Requirement, StudentPreferences, StudentProfile


@dataclass(frozen=True)
class ScenarioCase:
    case_id: str
    title: str
    description: str
    student: StudentProfile
    context: PlanningContext
    prerequisites: dict[str, tuple[str, ...]]
    expected_behavior: str
    tags: tuple[str, ...] = ()


def build_golden_cases(base_context: PlanningContext) -> tuple[ScenarioCase, ...]:
    """Return the four core golden cases used in the research prototype.

    The cases intentionally mix workbook-backed offerings with explicit
    assumptions about term sequencing and prerequisite structure so that the
    examples stay small and human-verifiable.
    """

    cases = [
        _case_a_simple_prerequisite_chain(base_context),
        _case_b_preference_sensitive_section_choice(base_context),
        _case_c_impossible_case(base_context),
        _case_d_near_graduation(base_context),
    ]
    return tuple(cases)


def build_comparison_cases(base_context: PlanningContext) -> tuple[ScenarioCase, ...]:
    """Return additional stress/comparison cases for side-by-side evaluation."""

    cases = [
        _case_preference_tradeoff(base_context),
        _case_stress_chain(base_context),
        _case_limited_term_availability(base_context),
    ]
    return tuple(cases)


def build_default_cases(base_context: PlanningContext) -> tuple[ScenarioCase, ...]:
    """Return all built-in scenarios in a stable order."""

    return build_golden_cases(base_context) + build_comparison_cases(base_context)


def case_summary(cases: Iterable[ScenarioCase]) -> list[dict[str, str]]:
    """Create a compact, serializable case summary for logging or demos."""

    return [
        {
            "case_id": case.case_id,
            "title": case.title,
            "description": case.description,
            "expected_behavior": case.expected_behavior,
            "tags": ", ".join(case.tags),
        }
        for case in cases
    ]


def _case_a_simple_prerequisite_chain(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 231", "CSCI 242", "CSCI 340")
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 231": "Fall 2026",
            "CSCI 242": "Spring 2027",
            "CSCI 340": "Spring 2027",
        },
        prerequisite_overrides={
            "CSCI 242": ("CSCI 231",),
            "CSCI 340": ("CSCI 231",),
        },
    )
    prerequisites = {
        "CSCI 242": ("CSCI 231",),
        "CSCI 340": ("CSCI 231",),
    }
    student = StudentProfile(
        student_id="A-simple-chain",
        starting_term="Fall 2026",
        completed_courses=frozenset(),
        required_courses=frozenset(course_ids),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(fastest_graduation=True),
        max_semesters=2,
    )
    return ScenarioCase(
        case_id="A",
        title="Simple prerequisite chain",
        description="Course 231 must occur before 242 and 340; the valid plan is 231 in Fall 2026 and the dependents in Spring 2027.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Schedule 231 first; allow 242 and 340 only after 231 is complete.",
        tags=("golden", "prerequisites", "minimal"),
    )


def _case_b_preference_sensitive_section_choice(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 475", "CSCI 476")
    context = _subset_context(
        base_context,
        course_ids,
        offering_filter={
            "CSCI 476": {"001", "002"},
        },
        term_overrides={
            "CSCI 475": "Fall 2026",
            "CSCI 476": "Spring 2027",
        },
        prerequisite_overrides={
            "CSCI 476": ("CSCI 475",),
        },
    )
    prerequisites = {"CSCI 476": ("CSCI 475",)}
    student = StudentProfile(
        student_id="B-late-preference",
        starting_term="Spring 2027",
        completed_courses=frozenset({"CSCI 475"}),
        required_courses=frozenset({"CSCI 476"}),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(preferred_time_of_day="late", fastest_graduation=True),
        max_semesters=1,
    )
    return ScenarioCase(
        case_id="B",
        title="Preference-sensitive section choice",
        description="Two valid sections exist for 476; the student prefers later classes, so the 6:30 PM section should be favored.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Choose the later 476 section when all hard constraints are satisfied.",
        tags=("golden", "preference", "section-choice"),
    )


def _case_c_impossible_case(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 495",)
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 495": "Spring 2026",
        },
        prerequisite_overrides={
            "CSCI 495": (),
        },
    )
    prerequisites = {"CSCI 495": ()}
    student = StudentProfile(
        student_id="C-impossible",
        starting_term="Fall 2026",
        completed_courses=frozenset(),
        required_courses=frozenset(course_ids),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(fastest_graduation=True),
        max_semesters=1,
    )
    return ScenarioCase(
        case_id="C",
        title="Impossible case",
        description="The only required course is offered outside the student's remaining planning window, so completion is infeasible.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Mark the plan infeasible or incomplete and explain the missing remaining-term availability.",
        tags=("golden", "infeasible", "term-availability"),
    )


def _case_d_near_graduation(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 241", "CSCI 242")
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 241": "Fall 2026",
            "CSCI 242": "Spring 2027",
        },
        prerequisite_overrides={
            "CSCI 241": ("CSCI 231",),
            "CSCI 242": ("CSCI 241",),
        },
    )
    prerequisites = {
        "CSCI 241": ("CSCI 231",),
        "CSCI 242": ("CSCI 241",),
    }
    student = StudentProfile(
        student_id="D-near-grad",
        starting_term="Fall 2026",
        completed_courses=frozenset({"CSCI 231"}),
        required_courses=frozenset(course_ids),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(fastest_graduation=True, balanced_workload=True),
        max_semesters=2,
    )
    return ScenarioCase(
        case_id="D",
        title="Near-graduation case",
        description="Only two core courses remain, and the shortest valid completion path is obvious: 241 then 242.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Return the minimal valid two-semester completion plan.",
        tags=("golden", "near-graduation", "minimal"),
    )


def _case_preference_tradeoff(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 476", "CSCI 495")
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 476": "Spring 2027",
            "CSCI 495": "Spring 2027",
        },
        prerequisite_overrides={
            "CSCI 476": ("CSCI 475",),
            "CSCI 495": (),
        },
    )
    prerequisites = {
        "CSCI 476": ("CSCI 475",),
        "CSCI 495": (),
    }
    student = StudentProfile(
        student_id="X-preference-tradeoff",
        starting_term="Spring 2027",
        completed_courses=frozenset({"CSCI 475"}),
        required_courses=frozenset(course_ids),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(
            preferred_time_of_day="morning",
            balanced_workload=False,
            fastest_graduation=True,
            fewer_days_on_campus=True,
            avoid_friday=True,
        ),
        max_semesters=1,
    )
    return ScenarioCase(
        case_id="X1",
        title="Preference tradeoff",
        description="The student has a valid one-term completion path but section choice changes campus days and time-of-day quality.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Prefer the valid section combination that improves campus-day and time preferences without violating hard constraints.",
        tags=("comparison", "soft-constraints", "tradeoff"),
    )


def _case_stress_chain(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 231", "CSCI 241", "CSCI 242", "CSCI 340", "CSCI 475", "CSCI 476", "CSCI 495")
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 231": "Fall 2026",
            "CSCI 241": "Spring 2027",
            "CSCI 242": "Fall 2027",
            "CSCI 340": "Spring 2028",
            "CSCI 475": "Fall 2028",
            "CSCI 476": "Spring 2029",
            "CSCI 495": "Fall 2029",
        },
        prerequisite_overrides={
            "CSCI 241": ("CSCI 231",),
            "CSCI 242": ("CSCI 241",),
            "CSCI 340": ("CSCI 242",),
            "CSCI 475": ("CSCI 340",),
            "CSCI 476": ("CSCI 475",),
            "CSCI 495": ("CSCI 476",),
        },
    )
    prerequisites = {
        "CSCI 241": ("CSCI 231",),
        "CSCI 242": ("CSCI 241",),
        "CSCI 340": ("CSCI 242",),
        "CSCI 475": ("CSCI 340",),
        "CSCI 476": ("CSCI 475",),
        "CSCI 495": ("CSCI 476",),
    }
    student = StudentProfile(
        student_id="X-stress-chain",
        starting_term="Fall 2026",
        completed_courses=frozenset(),
        required_courses=frozenset(course_ids),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(
            fastest_graduation=True,
            balanced_workload=True,
            minimize_gaps=True,
        ),
        max_semesters=7,
    )
    return ScenarioCase(
        case_id="X2",
        title="Stress chain",
        description="A longer prerequisite chain exercises feasibility, sequencing, and credit distribution over several semesters.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Respect the chain and avoid premature scheduling even when the course set is large.",
        tags=("comparison", "stress", "prerequisites"),
    )


def _case_limited_term_availability(base_context: PlanningContext) -> ScenarioCase:
    course_ids = ("CSCI 495",)
    context = _subset_context(
        base_context,
        course_ids,
        term_overrides={
            "CSCI 495": "Spring 2026",
        },
        prerequisite_overrides={
            "CSCI 495": (),
        },
    )
    prerequisites = {"CSCI 495": ()}
    student = StudentProfile(
        student_id="X-limited-availability",
        starting_term="Fall 2026",
        completed_courses=frozenset(),
        required_courses=frozenset({"CSCI 495"}),
        min_credits_per_term=6,
        max_credits_per_term=12,
        preferences=StudentPreferences(fastest_graduation=True),
        max_semesters=1,
    )
    return ScenarioCase(
        case_id="X3",
        title="Limited term availability",
        description="The required course only exists in a term that is outside the student's planning horizon.",
        student=student,
        context=context,
        prerequisites=prerequisites,
        expected_behavior="Report infeasibility or an incomplete plan with a term-availability explanation.",
        tags=("comparison", "stress", "infeasible"),
    )


def _subset_context(
    base_context: PlanningContext,
    course_ids: Iterable[str],
    *,
    term_overrides: dict[str, str] | None = None,
    offering_filter: dict[str, set[str]] | None = None,
    prerequisite_overrides: dict[str, tuple[str, ...]] | None = None,
) -> PlanningContext:
    selected_ids = tuple(dict.fromkeys(course_ids))
    term_overrides = term_overrides or {}
    offering_filter = offering_filter or {}
    prerequisite_overrides = prerequisite_overrides or {}

    requirements: dict[str, Requirement] = {}
    offerings_by_course: dict[str, list[Offering]] = {}
    courses: dict[str, Course] = {}

    for course_id in selected_ids:
        requirement = base_context.requirements[course_id]
        requirements[course_id] = requirement
        base_offerings = base_context.offerings_by_course.get(course_id, [])
        selected_offerings: list[Offering] = []
        allowed_sections = offering_filter.get(course_id)
        for offering in base_offerings:
            if allowed_sections is not None and offering.section not in allowed_sections:
                continue
            selected_offerings.append(
                replace(
                    offering,
                    term=term_overrides.get(course_id, offering.term),
                    offering_id=f"{offering.course_id}:{offering.section}:{term_overrides.get(course_id, offering.term)}",
                )
            )
        if not selected_offerings:
            raise ValueError(f"No offerings available for scenario course {course_id!r}.")
        offerings_by_course[course_id] = selected_offerings
        base_course = base_context.courses[course_id]
        courses[course_id] = replace(
            base_course,
            prerequisites=prerequisite_overrides.get(course_id, base_course.prerequisites),
            terms_offered=tuple(dict.fromkeys(off.term for off in selected_offerings)),
        )

    return PlanningContext(
        courses=courses,
        offerings_by_course=offerings_by_course,
        requirements=requirements,
        workbook_summary=base_context.workbook_summary,
    )


def describe_assumptions() -> tuple[str, ...]:
    """Expose the documented assumptions used by the scenario builder."""

    return tuple(Assumptions().description)
