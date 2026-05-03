from __future__ import annotations

from collections import defaultdict
from statistics import pstdev

from planner.config import ObjectiveConfig, SoftConstraintWeights
from planner.models import ConstraintViolation, DegreePlan, Offering, StudentProfile
from planner.utils import time_to_minutes


def soft_breakdown(
    plan: DegreePlan,
    student: StudentProfile,
    objective: ObjectiveConfig,
) -> dict[str, float]:
    weights = objective.weights
    scores: dict[str, float] = defaultdict(float)
    active_terms = [semester for semester in plan.semesters if semester.offerings]
    if not plan.semesters:
        return {}

    completed = len(student.required_courses) - len(plan.unmet_requirements)
    scores["completion_bonus"] = completed * weights.completion_bonus

    if student.preferences.fastest_graduation:
        used_terms = len(active_terms)
        scores["fastest_graduation"] = max(0.0, weights.fastest_graduation * max(0, student.max_semesters - used_terms + 1))

    if student.preferences.balanced_workload and len(active_terms) > 1:
        loads = [semester.credits for semester in active_terms]
        dispersion = pstdev(loads) if len(loads) > 1 else 0.0
        scores["balanced_workload"] = max(0.0, weights.balanced_workload * (1.5 - min(1.5, dispersion / 3.0)))

    if student.preferences.fewer_days_on_campus:
        total_unique_days = sum(len(_semester_days(semester.offerings)) for semester in active_terms)
        scores["fewer_days_on_campus"] = max(0.0, weights.fewer_days_on_campus * (5 * len(active_terms) - total_unique_days))

    if student.preferences.avoid_friday:
        friday_count = sum(1 for semester in active_terms for offering in semester.offerings if any("F" in meeting.days for meeting in offering.meetings))
        scores["avoid_friday"] = max(0.0, weights.avoid_friday * (len(active_terms) * 2 - friday_count))

    if student.preferences.preferred_time_of_day:
        scores["preferred_time_of_day"] = _time_of_day_score(plan, student.preferences.preferred_time_of_day, weights)

    if student.preferences.minimize_gaps:
        scores["minimize_gaps"] = _gap_score(plan, weights)

    if student.preferences.fewer_classes_per_day:
        scores["fewer_classes_per_day"] = _classes_per_day_score(plan, weights)

    if student.preferences.compact_schedule:
        scores["compact_schedule"] = _compact_schedule_score(plan, weights)

    if student.preferences.preferred_days:
        preferred_hits = 0
        total_meetings = 0
        for semester in active_terms:
            for offering in semester.offerings:
                for meeting in offering.meetings:
                    if meeting.days:
                        total_meetings += len(meeting.days)
                        preferred_hits += sum(1 for day in meeting.days if day in student.preferences.preferred_days)
        if total_meetings:
            scores["preferred_days"] = weights.preferred_days * (preferred_hits / total_meetings) * 10.0

    if student.preferences.avoid_days:
        avoid_hits = 0
        total_meetings = 0
        for semester in active_terms:
            for offering in semester.offerings:
                for meeting in offering.meetings:
                    if meeting.days:
                        total_meetings += len(meeting.days)
                        avoid_hits += sum(1 for day in meeting.days if day in student.preferences.avoid_days)
        if total_meetings:
            scores["avoid_days"] = max(0.0, weights.avoid_days * (10.0 - (avoid_hits / total_meetings) * 10.0))

    if student.preferences.full_time_only:
        full_time_terms = sum(1 for semester in active_terms if semester.credits >= student.min_credits_per_term)
        scores["full_time_progress"] = weights.full_time_progress * full_time_terms

    empty_terms = sum(1 for semester in plan.semesters if not semester.offerings)
    scores["empty_semester_penalty"] = -weights.empty_semester_penalty * empty_terms
    return dict(scores)


def objective_score(
    plan: DegreePlan,
    student: StudentProfile,
    hard_violations: tuple[ConstraintViolation, ...],
    objective: ObjectiveConfig,
) -> tuple[float, dict[str, float]]:
    breakdown = soft_breakdown(plan, student, objective)
    total = sum(breakdown.values())
    total -= objective.hard_violation_penalty * len(hard_violations)
    total -= objective.unmet_requirement_penalty * len(plan.unmet_requirements)
    if hard_violations or plan.unmet_requirements:
        total -= objective.infeasible_penalty
    return total, breakdown


def offering_preference_score(offering: Offering, student: StudentProfile, objective: ObjectiveConfig) -> float:
    weights = objective.weights
    score = 0.0
    for meeting in offering.meetings:
        minutes = time_to_minutes(meeting.start_time)
        if student.preferences.preferred_time_of_day == "late" and minutes is not None:
            score += weights.preferred_time_of_day * (minutes / (18 * 60))
        elif student.preferences.preferred_time_of_day == "morning" and minutes is not None:
            score += weights.preferred_time_of_day * ((18 * 60 - minutes) / (18 * 60))
        if student.preferences.avoid_friday and "F" not in meeting.days:
            score += weights.avoid_friday
        if student.preferences.fewer_days_on_campus:
            score -= 0.5 * weights.fewer_days_on_campus * len(set(meeting.days))
        if student.preferences.preferred_days:
            score += sum(weights.preferred_days for day in meeting.days if day in student.preferences.preferred_days)
        if student.preferences.avoid_days:
            score -= sum(weights.avoid_days for day in meeting.days if day in student.preferences.avoid_days)
    return score


def _time_of_day_score(plan: DegreePlan, preference: str, weights: SoftConstraintWeights) -> float:
    values = []
    for semester in plan.semesters:
        for offering in semester.offerings:
            for meeting in offering.meetings:
                minutes = time_to_minutes(meeting.start_time)
                if minutes is not None:
                    values.append(minutes)
    if not values:
        return 0.0
    average_start = sum(values) / len(values)
    if preference == "late":
        return weights.preferred_time_of_day * max(0.0, (average_start - 8 * 60) / 180.0)
    if preference == "morning":
        return weights.preferred_time_of_day * max(0.0, (18 * 60 - average_start) / 180.0)
    return 0.0


def _gap_score(plan: DegreePlan, weights: SoftConstraintWeights) -> float:
    gap_penalty = 0
    for semester in plan.semesters:
        day_windows: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for offering in semester.offerings:
            for meeting in offering.meetings:
                start = time_to_minutes(meeting.start_time)
                end = time_to_minutes(meeting.end_time)
                if start is None or end is None:
                    continue
                for day in meeting.days:
                    day_windows[day].append((start, end))
        for windows in day_windows.values():
            ordered = sorted(windows)
            for (_, previous_end), (next_start, _) in zip(ordered, ordered[1:]):
                gap_penalty += max(0, next_start - previous_end)
    return max(0.0, weights.minimize_gaps * max(0.0, 8.0 - gap_penalty / 45.0))


def _classes_per_day_score(plan: DegreePlan, weights: SoftConstraintWeights) -> float:
    overload = 0
    for semester in plan.semesters:
        day_counts: dict[str, int] = defaultdict(int)
        for offering in semester.offerings:
            for meeting in offering.meetings:
                for day in set(meeting.days):
                    day_counts[day] += 1
        overload += sum(max(0, count - 2) for count in day_counts.values())
    return max(0.0, weights.fewer_classes_per_day * max(0.0, 6.0 - overload))


def _compact_schedule_score(plan: DegreePlan, weights: SoftConstraintWeights) -> float:
    total_span = 0
    active_days = 0
    for semester in plan.semesters:
        by_day: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for offering in semester.offerings:
            for meeting in offering.meetings:
                start = time_to_minutes(meeting.start_time)
                end = time_to_minutes(meeting.end_time)
                if start is None or end is None:
                    continue
                for day in meeting.days:
                    by_day[day].append((start, end))
        for windows in by_day.values():
            active_days += 1
            ordered = sorted(windows)
            total_span += ordered[-1][1] - ordered[0][0]
    if not active_days:
        return 0.0
    average_span = total_span / active_days
    return max(0.0, weights.compact_schedule * max(0.0, 8.0 - average_span / 90.0))


def _semester_days(offerings: tuple[Offering, ...]) -> set[str]:
    return {day for offering in offerings for meeting in offering.meetings for day in meeting.days}
