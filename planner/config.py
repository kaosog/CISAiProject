from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


WORKBOOK_PATH = Path("Schedule_Data_updated_v3.xlsx")


CATALOG_CSCI_CORE_REQUIREMENTS: tuple[str, ...] = (
    "CSCI 231",
    "CSCI 241",
    "CSCI 242",
    "CSCI 245",
    "CSCI 309",
    "CSCI 333",
    "CSCI 340",
    "CSCI 355",
    "CSCI 370",
    "CSCI 380",
    "CSCI 475",
    "CSCI 476",
    "CSCI 495",
)


CATALOG_CSCI_ELECTIVE_OPTIONS: tuple[str, ...] = (
    "CSCI 323",
    "CSCI 324",
    "CSCI 405",
    "CSCI 410",
    "CSCI 411",
    "CSCI 412",
    "CSCI 415",
    "CSCI 420",
    "CSCI 421",
    "CSCI 424",
    "CSCI 431",
    "CSCI 435",
    "CSCI 440",
    "CSCI 444",
    "CSCI 445",
    "CSCI 467",
    "CSCI 477",
    "CSCI 478",
    "CSCI 479",
    "CSCI 480",
    "CSCI 490",
)


FULL_MAJOR_ELECTIVE_PACKAGE: tuple[str, ...] = (
    "CSCI 324",
    "CSCI 405",
    "CSCI 411",
    "CSCI 435",
)


CATALOG_CSCI_CORE_TITLES: dict[str, str] = {
    "CSCI 231": "Discrete Mathematics",
    "CSCI 241": "Computer Science I",
    "CSCI 242": "Computer Science II",
    "CSCI 245": "Assembly Language Programming",
    "CSCI 309": "Probability and Statistics",
    "CSCI 333": "Programming Languages",
    "CSCI 340": "Data Structures and Algorithm Design",
    "CSCI 355": "Computer Architecture",
    "CSCI 370": "Operating Systems",
    "CSCI 380": "Database Management Systems",
    "CSCI 475": "Software Engineering Principles and Practice I",
    "CSCI 476": "Software Engineering Principles and Practice II",
    "CSCI 495": "Computer Science Seminar",
}


@dataclass(frozen=True)
class SoftConstraintWeights:
    completion_bonus: float = 200.0
    fastest_graduation: float = 24.0
    balanced_workload: float = 10.0
    fewer_days_on_campus: float = 9.0
    preferred_time_of_day: float = 9.0
    avoid_friday: float = 7.0
    minimize_gaps: float = 7.0
    fewer_classes_per_day: float = 6.0
    compact_schedule: float = 6.0
    preferred_days: float = 5.0
    avoid_days: float = 5.0
    full_time_progress: float = 6.0
    empty_semester_penalty: float = 5.0


@dataclass(frozen=True)
class ObjectiveConfig:
    hard_violation_penalty: float = 1000.0
    unmet_requirement_penalty: float = 350.0
    infeasible_penalty: float = 500.0
    weights: SoftConstraintWeights = field(default_factory=SoftConstraintWeights)


@dataclass(frozen=True)
class GAParameters:
    population_size: int = 48
    generations: int = 80
    mutation_rate: float = 0.18
    crossover_rate: float = 0.82
    elite_count: int = 4
    tournament_size: int = 3


@dataclass(frozen=True)
class MicroGAParameters:
    population_size: int = 8
    generations: int = 40
    mutation_rate: float = 0.3
    crossover_rate: float = 0.9
    restart_interval: int = 8
    restart_fraction: float = 0.75


@dataclass(frozen=True)
class FireflyParameters:
    population_size: int = 28
    generations: int = 50
    alpha: float = 0.28
    beta0: float = 1.0
    gamma: float = 0.35
    mutation_probability: float = 0.15


@dataclass(frozen=True)
class AnnealingParameters:
    iterations: int = 220
    start_temperature: float = 18.0
    cooling_rate: float = 0.96
    reheats: int = 1


@dataclass(frozen=True)
class MILPParameters:
    solver_name: str = "PULP_CBC_CMD"
    time_limit_seconds: int = 20
    mip_gap: float = 0.0


@dataclass(frozen=True)
class HybridParameters:
    local_search_iterations: int = 60
    accept_worse_probability: float = 0.08


@dataclass(frozen=True)
class ExperimentConfig:
    stochastic_trials: int = 5
    random_seed: int = 7
    export_dir: Path = Path(".")


@dataclass(frozen=True)
class PlanningConfig:
    workbook_path: Path = WORKBOOK_PATH
    required_sheet_name: str = "Required CS Split"
    enrollment_sheet_name: str = "Enrollment Report"
    start_term: str = "Spring 2026"
    max_semesters: int = 6
    min_credits_per_term: int = 6
    max_credits_per_term: int = 12
    allow_async_courses: bool = True
    objective: ObjectiveConfig = field(default_factory=ObjectiveConfig)
    ga: GAParameters = field(default_factory=GAParameters)
    micro_ga: MicroGAParameters = field(default_factory=MicroGAParameters)
    firefly: FireflyParameters = field(default_factory=FireflyParameters)
    annealing: AnnealingParameters = field(default_factory=AnnealingParameters)
    milp: MILPParameters = field(default_factory=MILPParameters)
    hybrid: HybridParameters = field(default_factory=HybridParameters)
    experiments: ExperimentConfig = field(default_factory=ExperimentConfig)


@dataclass(frozen=True)
class Assumptions:
    description: list[str] = field(
        default_factory=lambda: [
            "The workbook's 'Enrollment Report' is treated as the authoritative section/offering source.",
            "The workbook's 'Required CS Split' is treated as the prototype's core degree requirement list.",
            "Missing prerequisite data is supplied explicitly in configuration to support research experiments.",
            "Rows without meeting times are treated as asynchronous and conflict-free unless a scenario overrides them.",
            "When an enrollment term has both numeric and non-numeric section codes for the same required course, numeric sections are treated as the primary schedulable options.",
            "The planning horizon is built from the student's starting term forward, alternating Spring and Fall.",
            "Placeholder offerings in 'Required CS Split' are added only when a required course is absent from the original report for that term.",
            "Scenario files may add documented synthetic section or term variants derived from workbook courses to create discriminating research cases.",
            "The prototype remains student-centered: only the single student's degree progression is optimized, not institution-wide room or instructor assignment.",
        ]
    )


DEFAULT_PREREQUISITES: dict[str, list[str]] = {
    "CSCI 241": [],
    "CSCI 245": ["CSCI 241"],
    "CSCI 242": ["CSCI 241"],
    "CSCI 309": ["CSCI 231"],
    "CSCI 333": ["CSCI 242"],
    "CSCI 340": ["CSCI 242"],
    "CSCI 355": ["CSCI 242"],
    "CSCI 370": ["CSCI 355"],
    "CSCI 380": ["CSCI 242"],
    "CSCI 475": ["CSCI 340"],
    "CSCI 476": ["CSCI 475"],
    "CSCI 495": ["CSCI 476"],
}


DEFAULT_REQUIREMENT_PRIORITY: dict[str, int] = {
    "CSCI 231": 10,
    "CSCI 241": 10,
    "CSCI 245": 10,
    "CSCI 242": 10,
    "CSCI 340": 9,
    "CSCI 355": 8,
    "CSCI 370": 7,
    "CSCI 333": 7,
    "CSCI 380": 7,
    "CSCI 309": 6,
    "CSCI 475": 9,
    "CSCI 476": 9,
    "CSCI 495": 5,
}
