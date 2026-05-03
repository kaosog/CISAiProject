from __future__ import annotations

import json
from time import perf_counter

import pulp

from planner.config import MILPParameters, ObjectiveConfig, PlanningConfig
from planner.constraints import evaluate_plan, offerings_conflict
from planner.models import AlgorithmResult, DegreePlan, Offering, PlanningContext, SemesterPlan, StudentProfile
from planner.planner_utils import trim_semesters
from planner.prerequisites import prerequisite_map
from planner.scoring import objective_score, offering_preference_score
from planner.utils import next_terms


def run_milp_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    config = config or PlanningConfig()
    start = perf_counter()
    objective = config.objective
    prerequisites = prerequisite_map(context)
    terms = next_terms(student.starting_term, student.max_semesters)
    term_index = {term: index for index, term in enumerate(terms)}

    required_courses = [course_id for course_id in student.required_courses if course_id in context.courses]
    eligible_offerings = _collect_eligible_offerings(context, required_courses, term_index)

    model = pulp.LpProblem("StudentCenteredSchedulingMILP", pulp.LpMaximize)
    x = {
        offering.offering_id: pulp.LpVariable(f"x_{_safe_name(offering.offering_id)}", lowBound=0, upBound=1, cat=pulp.LpBinary)
        for offering in eligible_offerings
    }
    course_selected = {
        course_id: pulp.LpVariable(f"course_{_safe_name(course_id)}", lowBound=0, upBound=1, cat=pulp.LpBinary)
        for course_id in required_courses
    }
    semester_used = {
        idx: pulp.LpVariable(f"used_{idx}", lowBound=0, upBound=1, cat=pulp.LpBinary)
        for idx in range(len(terms))
    }
    semester_credits = {
        idx: pulp.LpVariable(f"credits_{idx}", lowBound=0, cat=pulp.LpContinuous)
        for idx in range(len(terms))
    }
    credit_deviation_pos = {
        idx: pulp.LpVariable(f"credit_dev_pos_{idx}", lowBound=0, cat=pulp.LpContinuous)
        for idx in range(len(terms))
    }
    credit_deviation_neg = {
        idx: pulp.LpVariable(f"credit_dev_neg_{idx}", lowBound=0, cat=pulp.LpContinuous)
        for idx in range(len(terms))
    }

    offering_by_course: dict[str, list[Offering]] = {course_id: [] for course_id in required_courses}
    offerings_by_term: dict[int, list[Offering]] = {idx: [] for idx in range(len(terms))}
    for offering in eligible_offerings:
        offering_by_course.setdefault(offering.course_id, []).append(offering)
        offerings_by_term[term_index[offering.term]].append(offering)

    for course_id in required_courses:
        course_offerings = offering_by_course.get(course_id, [])
        model += pulp.lpSum(x[off.offering_id] for off in course_offerings) == course_selected[course_id]
        if not course_offerings:
            model += course_selected[course_id] == 0
        else:
            model += pulp.lpSum(x[off.offering_id] for off in course_offerings) <= 1

    for term_idx, term in enumerate(terms):
        current_offerings = offerings_by_term.get(term_idx, [])
        model += semester_credits[term_idx] == pulp.lpSum(
            off.credits * x[off.offering_id] for off in current_offerings
        )
        model += semester_credits[term_idx] <= student.max_credits_per_term * semester_used[term_idx]
        if student.preferences.full_time_only:
            model += semester_credits[term_idx] >= student.min_credits_per_term * semester_used[term_idx]
        else:
            model += semester_credits[term_idx] >= 0
        for offering in current_offerings:
            model += semester_used[term_idx] >= x[offering.offering_id]

        target_load = (student.min_credits_per_term + student.max_credits_per_term) / 2.0
        model += (
            semester_credits[term_idx]
            - target_load * semester_used[term_idx]
            == credit_deviation_pos[term_idx] - credit_deviation_neg[term_idx]
        )

    for course_id, prereq_list in prerequisites.items():
        if course_id not in course_selected:
            continue
        for offering in offering_by_course.get(course_id, []):
            course_term_idx = term_index.get(offering.term)
            if course_term_idx is None:
                continue
            for prereq in prereq_list:
                if prereq in student.completed_courses:
                    continue
                earlier_offerings = [
                    x[pre.offering_id]
                    for pre in offering_by_course.get(prereq, [])
                    if term_index.get(pre.term, len(terms)) < course_term_idx
                ]
                if not earlier_offerings:
                    model += x[offering.offering_id] == 0
                else:
                    model += pulp.lpSum(earlier_offerings) >= x[offering.offering_id]

    for term_idx, term_offerings in offerings_by_term.items():
        for left_idx in range(len(term_offerings)):
            left = term_offerings[left_idx]
            for right in term_offerings[left_idx + 1 :]:
                if left.course_id == right.course_id:
                    continue
                if offerings_conflict(left, right):
                    model += x[left.offering_id] + x[right.offering_id] <= 1

    objective_terms = []
    for course_id in required_courses:
        priority = context.requirements.get(course_id).priority if course_id in context.requirements else 0
        objective_terms.append(course_selected[course_id] * (objective.weights.completion_bonus * 10.0 + priority * 25.0))

    for offering in eligible_offerings:
        term_idx = term_index[offering.term]
        preference_bonus = offering_preference_score(offering, student, objective)
        earlier_bonus = objective.weights.fastest_graduation * (len(terms) - term_idx)
        objective_terms.append(x[offering.offering_id] * (preference_bonus + earlier_bonus))

    for idx in range(len(terms)):
        objective_terms.append(-objective.weights.empty_semester_penalty * semester_used[idx])
        objective_terms.append(-objective.weights.balanced_workload * (credit_deviation_pos[idx] + credit_deviation_neg[idx]))
        if student.preferences.full_time_only:
            objective_terms.append(objective.weights.full_time_progress * semester_credits[idx])

    model += pulp.lpSum(objective_terms)

    solver = _build_solver(config.milp)
    status_code = model.solve(solver)
    status = pulp.LpStatus.get(status_code, "Unknown")

    selected_offerings = [
        offering
        for offering in eligible_offerings
        if pulp.value(x[offering.offering_id]) is not None and pulp.value(x[offering.offering_id]) > 0.5
    ]
    selected_offerings.sort(key=lambda item: (term_index[item.term], item.course_id, item.section))

    semesters = []
    for term_idx, term in enumerate(terms):
        term_offerings = [off for off in selected_offerings if term_index[off.term] == term_idx]
        semesters.append(
            SemesterPlan(
                term=term,
                offerings=tuple(term_offerings),
                credits=sum(off.credits for off in term_offerings),
            )
        )

    plan = DegreePlan(
        semesters=tuple(trim_semesters(semesters)),
        completed_courses=frozenset(student.completed_courses | {off.course_id for off in selected_offerings}),
        unmet_requirements=tuple(sorted(set(student.required_courses) - set(student.completed_courses) - {off.course_id for off in selected_offerings})),
    )

    constraint_result = evaluate_plan(plan, student, prerequisites, objective=objective)
    final_score, soft_breakdown = objective_score(plan, student, constraint_result.hard_violations, objective)
    runtime_seconds = perf_counter() - start
    infeasibility_reasons = []
    if not constraint_result.feasible:
        from planner.constraints import explain_infeasibility

        infeasibility_reasons = explain_infeasibility(plan, student, prerequisites, objective=objective)

    metrics: dict[str, float | int | str] = {
        "solver_status": status,
        "selected_courses": len(selected_offerings),
        "semesters_to_completion": sum(1 for semester in plan.semesters if semester.offerings),
        "empty_semesters": sum(1 for semester in plan.semesters if not semester.offerings),
        "hard_violations": len(constraint_result.hard_violations),
        "unmet_requirements": len(plan.unmet_requirements),
        "objective_score": round(final_score, 4),
        "credits_per_semester": "|".join(str(semester.credits) for semester in plan.semesters),
        "soft_breakdown": json.dumps({k: round(v, 4) for k, v in soft_breakdown.items()}, sort_keys=True),
        "infeasibility_reasons": " | ".join(infeasibility_reasons),
    }
    return AlgorithmResult(
        algorithm="milp",
        plan=plan,
        constraint_result=constraint_result,
        runtime_seconds=runtime_seconds,
        metrics=metrics,
    )


def milp_planner(
    context: PlanningContext,
    student: StudentProfile,
    config: PlanningConfig | None = None,
) -> AlgorithmResult:
    return run_milp_planner(context, student, config)


def _collect_eligible_offerings(
    context: PlanningContext,
    required_courses: list[str],
    term_index: dict[str, int],
) -> list[Offering]:
    offerings: list[Offering] = []
    for course_id in required_courses:
        for offering in context.offerings_by_course.get(course_id, []):
            if offering.term in term_index:
                offerings.append(offering)
    offerings.sort(key=lambda item: (term_index[item.term], item.course_id, item.section, item.offering_id))
    return offerings


def _safe_name(value: str) -> str:
    cleaned = [
        ch if ch.isalnum() or ch == "_" else "_"
        for ch in value
    ]
    text = "".join(cleaned)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_") or "var"


def _build_solver(milp_config: MILPParameters) -> pulp.LpSolver:
    solver_cls = getattr(pulp, milp_config.solver_name, pulp.PULP_CBC_CMD)
    if solver_cls is pulp.PULP_CBC_CMD:
        return solver_cls(msg=False, timeLimit=milp_config.time_limit_seconds, gapRel=milp_config.mip_gap)
    try:
        return solver_cls(msg=False, timeLimit=milp_config.time_limit_seconds)
    except TypeError:
        return solver_cls()
