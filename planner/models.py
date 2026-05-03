from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time


DAY_CODES = ("M", "T", "W", "R", "F", "S", "U")


@dataclass(frozen=True)
class MeetingTime:
    days: tuple[str, ...]
    start_time: time | None
    end_time: time | None

    @property
    def is_async(self) -> bool:
        return not self.days or self.start_time is None or self.end_time is None


@dataclass(frozen=True)
class Course:
    course_id: str
    subject: str
    number: str
    title: str
    credits: int
    priority: int = 0
    prerequisites: tuple[str, ...] = ()
    terms_offered: tuple[str, ...] = ()


@dataclass(frozen=True)
class Offering:
    offering_id: str
    course_id: str
    section: str
    term: str
    title: str
    credits: int
    meetings: tuple[MeetingTime, ...]
    source: str
    start_date: date | None = None
    end_date: date | None = None
    notes: str | None = None


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    course_id: str
    title: str
    credits: int
    priority: int = 0


@dataclass(frozen=True)
class StudentPreferences:
    preferred_time_of_day: str | None = None
    full_time_only: bool = False
    fewer_days_on_campus: bool = False
    balanced_workload: bool = False
    fastest_graduation: bool = True
    fewer_classes_per_day: bool = False
    avoid_friday: bool = False
    minimize_gaps: bool = False
    compact_schedule: bool = False
    preferred_days: frozenset[str] = field(default_factory=frozenset)
    avoid_days: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class StudentProfile:
    student_id: str
    starting_term: str
    completed_courses: frozenset[str]
    required_courses: frozenset[str]
    min_credits_per_term: int
    max_credits_per_term: int
    preferences: StudentPreferences = field(default_factory=StudentPreferences)
    max_semesters: int = 6


@dataclass(frozen=True)
class SemesterPlan:
    term: str
    offerings: tuple[Offering, ...]
    credits: int

    @property
    def course_ids(self) -> tuple[str, ...]:
        return tuple(offering.course_id for offering in self.offerings)


@dataclass(frozen=True)
class DegreePlan:
    semesters: tuple[SemesterPlan, ...]
    completed_courses: frozenset[str]
    unmet_requirements: tuple[str, ...]


@dataclass(frozen=True)
class ConstraintViolation:
    category: str
    message: str
    term: str | None = None
    course_id: str | None = None


@dataclass(frozen=True)
class ConstraintResult:
    feasible: bool
    hard_violations: tuple[ConstraintViolation, ...]
    soft_score: float
    soft_breakdown: dict[str, float]


@dataclass(frozen=True)
class AlgorithmResult:
    algorithm: str
    plan: DegreePlan
    constraint_result: ConstraintResult
    runtime_seconds: float
    metrics: dict[str, float | int | str]


@dataclass(frozen=True)
class WorkbookSummary:
    sheets: tuple[str, ...]
    inferred_headers: dict[str, list[str]]
    sheet_shapes: dict[str, tuple[int, int]]
    notes: tuple[str, ...]


@dataclass(frozen=True)
class PlanningContext:
    courses: dict[str, Course]
    offerings_by_course: dict[str, list[Offering]]
    requirements: dict[str, Requirement]
    workbook_summary: WorkbookSummary
