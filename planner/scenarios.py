from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import time
from typing import Iterable

from planner.config import Assumptions, CATALOG_CSCI_CORE_REQUIREMENTS, FULL_MAJOR_ELECTIVE_PACKAGE, ObjectiveConfig, PlanningConfig, SoftConstraintWeights
from planner.models import Course, MeetingTime, Offering, PlanningContext, Requirement, StudentPreferences, StudentProfile


@dataclass(frozen=True)
class ScenarioCase:
    case_id: str
    title: str
    description: str
    student: StudentProfile
    context: PlanningContext
    expected_behavior: str
    interpretation: str
    tags: tuple[str, ...]
    objective: ObjectiveConfig
    stochastic_trials: int = 1


def build_golden_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        _golden_prerequisite_chain(base_context, config),
        _golden_fall_spring_dependency(base_context, config),
        _golden_section_preference(base_context, config),
        _golden_near_graduation(base_context, config),
        _golden_impossible(base_context, config),
        _golden_tradeoff_preference(base_context, config),
        _golden_fast_vs_time(base_context, config),
        _golden_days_vs_availability(base_context, config),
    )


def build_stress_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        _stress_tight_credit(base_context, config),
        _stress_heavy_chain(base_context, config),
        _stress_near_infeasible(base_context, config),
        _stress_balance_vs_speed(base_context, config),
        _stress_dense_section_portfolio(base_context, config),
        _stress_speed_vs_compactness(base_context, config),
        _stress_day_clustering_vs_gaps(base_context, config),
    )


def build_sensitivity_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        _sensitivity_weight_shift(base_context, config),
        _sensitivity_credit_shift(base_context, config),
        _sensitivity_term_tightening(base_context, config),
    )


def build_discriminating_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        _discriminating_local_choice_trap(base_context, config),
        _discriminating_preference_heavy_portfolio(base_context, config),
        _discriminating_stochastic_dense_conflicts(base_context, config),
    )


def build_full_major_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        _full_csci_major_horizon(base_context, config),
        _full_csci_major_transfer_profile(base_context, config),
        _full_csci_major_part_time_profile(base_context, config),
        _full_csci_major_evening_preference(base_context, config),
        _full_csci_major_tight_credit_profile(base_context, config),
        _full_csci_major_senior_completion_profile(base_context, config),
        _full_csci_major_alternate_electives_profile(base_context, config),
    )


def build_default_cases(base_context: PlanningContext, config: PlanningConfig | None = None) -> tuple[ScenarioCase, ...]:
    config = config or PlanningConfig()
    return (
        build_golden_cases(base_context, config)
        + build_stress_cases(base_context, config)
        + build_sensitivity_cases(base_context, config)
        + build_discriminating_cases(base_context, config)
        + build_full_major_cases(base_context, config)
    )


def describe_assumptions() -> tuple[str, ...]:
    return tuple(Assumptions().description)


def workbook_summary_lines(context: PlanningContext) -> list[str]:
    summary = context.workbook_summary
    lines = [f"Sheets: {', '.join(summary.sheets)}"]
    for sheet in summary.sheets:
        rows, cols = summary.sheet_shapes[sheet]
        headers = ", ".join(summary.inferred_headers.get(sheet, []))
        lines.append(f"{sheet}: {rows} rows x {cols} cols | headers: {headers}")
    lines.extend(summary.notes)
    return lines


def _golden_prerequisite_chain(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(
        base_context,
        ["CSCI 231", "CSCI 242", "CSCI 340"],
        term_map={"CSCI 231": ["Fall 2026"], "CSCI 242": ["Spring 2027"], "CSCI 340": ["Spring 2027"]},
        prereq_map={"CSCI 242": ("CSCI 231",), "CSCI 340": ("CSCI 231",)},
    )
    student = StudentProfile("G1", "Fall 2026", frozenset(), frozenset(context.courses), 6, 12, StudentPreferences(fastest_graduation=True), 2)
    return ScenarioCase("G1", "Prerequisite Chain", "A must precede two dependent courses.", student, context, "231 first, then 242/340.", "Manual verification case for prerequisite ordering.", ("golden", "prerequisite"), config.objective)


def _golden_fall_spring_dependency(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(
        base_context,
        ["CSCI 242", "CSCI 355", "CSCI 370"],
        term_map={"CSCI 242": ["Spring 2026"], "CSCI 355": ["Fall 2026"], "CSCI 370": ["Spring 2027"]},
        prereq_map={"CSCI 355": ("CSCI 242",), "CSCI 370": ("CSCI 355",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 370", "010", "Spring 2027", "MW", "09:30", "10:45"),
        ],
    )
    student = StudentProfile("G2", "Spring 2026", frozenset({"CSCI 241", "CSCI 245"}), frozenset(context.courses), 6, 9, StudentPreferences(fastest_graduation=True), 3)
    return ScenarioCase("G2", "Fall/Spring Dependency", "Spring-only then Fall-only then Spring-only dependency chain.", student, context, "242 in Spring 2026, 355 in Fall 2026, 370 in Spring 2027.", "Checks term-availability enforcement across alternating semesters.", ("golden", "term-availability"), config.objective)


def _golden_section_preference(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(
        base_context,
        ["CSCI 476"],
        term_map={"CSCI 476": ["Spring 2027"]},
        prereq_map={"CSCI 476": ("CSCI 475",)},
        allow_all_sections={"CSCI 476"},
    )
    student = StudentProfile("G3", "Spring 2027", frozenset({"CSCI 475"}), frozenset({"CSCI 476"}), 3, 6, StudentPreferences(preferred_time_of_day="late", fastest_graduation=True), 1)
    return ScenarioCase("G3", "Section-Time Preference", "Two sections exist; one is later and should be preferred.", student, context, "Choose 476 section 002 at 6:30 PM.", "Validates section-level preference handling.", ("golden", "preference", "section"), config.objective)


def _golden_near_graduation(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(
        base_context,
        ["CSCI 475", "CSCI 476"],
        term_map={"CSCI 475": ["Fall 2026"], "CSCI 476": ["Spring 2027"]},
        prereq_map={"CSCI 476": ("CSCI 475",)},
    )
    student = StudentProfile("G4", "Fall 2026", frozenset({"CSCI 340"}), frozenset(context.courses), 3, 6, StudentPreferences(fastest_graduation=True), 2)
    return ScenarioCase("G4", "Near Graduation", "Only two courses remain with an obvious shortest path.", student, context, "475 then 476 in two terms.", "Should expose whether planners preserve the shortest valid completion path.", ("golden", "near-graduation"), config.objective)


def _golden_impossible(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(base_context, ["CSCI 495"], term_map={"CSCI 495": ["Spring 2026"]}, prereq_map={"CSCI 495": ()})
    student = StudentProfile("G5", "Fall 2026", frozenset(), frozenset({"CSCI 495"}), 3, 6, StudentPreferences(fastest_graduation=True), 1)
    return ScenarioCase("G5", "Impossible Case", "Required course exists only outside the planning horizon.", student, context, "Report infeasibility and leave 495 unmet.", "Checks explicit infeasibility reporting.", ("golden", "infeasible"), config.objective)


def _golden_tradeoff_preference(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, fewer_days_on_campus=12.0, compact_schedule=10.0, preferred_time_of_day=9.0))
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 380", "CSCI 495"],
        term_map={"CSCI 309": ["Spring 2027"], "CSCI 380": ["Spring 2027"], "CSCI 495": ["Spring 2027"]},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "011", "Spring 2027", "TR", "09:30", "10:45"),
            _variant(base_context, "CSCI 495", "011", "Spring 2027", "TR", "11:00", "11:50"),
        ],
        allow_all_sections={"CSCI 309", "CSCI 380", "CSCI 495"},
    )
    student = StudentProfile(
        "G6",
        "Spring 2027",
        frozenset({"CSCI 242"}),
        frozenset(context.courses),
        6,
        9,
        StudentPreferences(preferred_time_of_day="morning", fewer_days_on_campus=True, compact_schedule=True, minimize_gaps=True, preferred_days=frozenset({"T", "R"}), fastest_graduation=True),
        1,
    )
    return ScenarioCase("G6", "Multiple Feasible Schedules", "Several valid one-term plans exist, but one clusters classes on TR mornings with fewer gaps.", student, context, "Prefer the compact TR schedule over the spread MW/TR schedule.", "Separates algorithms that optimize beyond simple feasibility.", ("golden", "tradeoff"), objective, stochastic_trials=5)


def _golden_fast_vs_time(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, preferred_time_of_day=16.0, fastest_graduation=8.0))
    context = _scenario_context(
        base_context,
        ["CSCI 333", "CSCI 380"],
        term_map={"CSCI 333": ["Fall 2026", "Spring 2027"], "CSCI 380": ["Fall 2026", "Spring 2027"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 380": ("CSCI 242",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 333", "101", "Spring 2027", "TR", "09:00", "10:15"),
            _variant(base_context, "CSCI 380", "101", "Spring 2027", "TR", "10:30", "11:45"),
        ],
    )
    student = StudentProfile(
        "G7",
        "Fall 2026",
        frozenset({"CSCI 242"}),
        frozenset(context.courses),
        6,
        9,
        StudentPreferences(preferred_time_of_day="morning", fewer_days_on_campus=True, compact_schedule=True, fastest_graduation=True),
        2,
    )
    return ScenarioCase("G7", "Fastest Graduation vs Time Preference", "The student can finish in Fall with late offerings or delay to Spring for better morning sections.", student, context, "Methods should expose the speed-versus-preference tradeoff instead of collapsing both options.", "Strong test for objective-weight sensitivity.", ("golden", "tradeoff", "sensitivity"), objective, stochastic_trials=5)


def _golden_days_vs_availability(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, fewer_days_on_campus=14.0, preferred_time_of_day=12.0))
    context = _scenario_context(
        base_context,
        ["CSCI 476", "CSCI 495"],
        term_map={"CSCI 476": ["Spring 2027"], "CSCI 495": ["Spring 2027"]},
        prereq_map={"CSCI 476": ("CSCI 475",), "CSCI 495": ()},
        synthetic_offerings=[
            _variant(base_context, "CSCI 495", "012", "Spring 2027", "T", "18:30", "19:20"),
            _variant(base_context, "CSCI 495", "013", "Spring 2027", "MW", "12:00", "12:50"),
        ],
        allow_all_sections={"CSCI 476", "CSCI 495"},
    )
    student = StudentProfile(
        "G8",
        "Spring 2027",
        frozenset({"CSCI 475"}),
        frozenset(context.courses),
        5,
        8,
        StudentPreferences(preferred_time_of_day="morning", fewer_days_on_campus=True, avoid_friday=True, compact_schedule=True, fastest_graduation=True),
        1,
    )
    return ScenarioCase("G8", "Fewer Campus Days vs Section Availability", "One combination gives a single long Tuesday campus day; another gives two daytime campus days.", student, context, "Algorithms should reveal whether they prefer fewer campus days or better daytime distribution.", "Good paper case for conflicting student preferences.", ("golden", "tradeoff", "days"), objective, stochastic_trials=5)


def _stress_tight_credit(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, balanced_workload=14.0))
    context = _scenario_context(
        base_context,
        ["CSCI 231", "CSCI 241", "CSCI 245", "CSCI 309", "CSCI 355"],
        term_map={"CSCI 231": ["Fall 2026"], "CSCI 241": ["Fall 2026"], "CSCI 245": ["Spring 2027"], "CSCI 309": ["Spring 2027"], "CSCI 355": ["Fall 2027"]},
        prereq_map={"CSCI 241": ("CSCI 231",), "CSCI 245": ("CSCI 241",), "CSCI 355": ("CSCI 245",)},
    )
    student = StudentProfile("S1", "Fall 2026", frozenset(), frozenset(context.courses), 5, 6, StudentPreferences(balanced_workload=True, fastest_graduation=True), 4)
    return ScenarioCase("S1", "Tight Credit Caps", "Low term credit caps force sequencing decisions and expose completion-speed tradeoffs.", student, context, "Methods should differ on how they distribute credits and avoid empty terms.", "Greedy often becomes myopic under tight credit caps.", ("stress", "credits"), objective, stochastic_trials=5)


def _stress_heavy_chain(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    context = _scenario_context(
        base_context,
        ["CSCI 231", "CSCI 241", "CSCI 245", "CSCI 242", "CSCI 340", "CSCI 475", "CSCI 476", "CSCI 495"],
        term_map={
            "CSCI 231": ["Fall 2026"],
            "CSCI 241": ["Spring 2027"],
            "CSCI 245": ["Spring 2027"],
            "CSCI 242": ["Fall 2027"],
            "CSCI 340": ["Spring 2028"],
            "CSCI 475": ["Fall 2028"],
            "CSCI 476": ["Spring 2029"],
            "CSCI 495": ["Spring 2029"],
        },
    )
    student = StudentProfile("S2", "Fall 2026", frozenset(), frozenset(context.courses), 6, 12, StudentPreferences(fastest_graduation=True, minimize_gaps=True, balanced_workload=True), 6)
    return ScenarioCase("S2", "Heavy Prerequisite Chain", "Long dependency chain with limited term availability.", student, context, "Respect the chain and avoid impossible early placements.", "Useful for feasibility and runtime separation.", ("stress", "chain"), config.objective, stochastic_trials=5)


def _stress_near_infeasible(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, preferred_time_of_day=12.0, compact_schedule=12.0))
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380"],
        term_map={course_id: ["Fall 2026"] for course_id in ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "021", "Fall 2026", "MW", "09:00", "10:15"),
            _variant(base_context, "CSCI 333", "021", "Fall 2026", "MW", "10:30", "11:45"),
            _variant(base_context, "CSCI 380", "021", "Fall 2026", "TR", "09:00", "10:15"),
        ],
        allow_all_sections={"CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380"},
    )
    student = StudentProfile("S3", "Fall 2026", frozenset({"CSCI 242"}), frozenset(context.courses), 6, 9, StudentPreferences(compact_schedule=True, minimize_gaps=True, preferred_time_of_day="morning", fastest_graduation=True), 1)
    return ScenarioCase("S3", "Near-Infeasible Conflict Set", "Several required courses compete in one term with overlapping times and a strict credit cap.", student, context, "Exact and stronger metaheuristics should find higher-quality feasible subsets when full completion is impossible.", "Designed to create quality separation under partial completion.", ("stress", "conflict"), objective, stochastic_trials=5)


def _stress_balance_vs_speed(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(config.objective, weights=replace(config.objective.weights, balanced_workload=18.0, fastest_graduation=6.0))
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"],
        term_map={
            "CSCI 309": ["Spring 2027", "Fall 2026"],
            "CSCI 333": ["Fall 2026", "Spring 2027"],
            "CSCI 355": ["Fall 2026"],
            "CSCI 380": ["Spring 2027", "Fall 2026"],
            "CSCI 495": ["Spring 2027"],
        },
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",), "CSCI 495": ()},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "031", "Fall 2026", "MW", "15:30", "16:45"),
            _variant(base_context, "CSCI 380", "031", "Fall 2026", "TR", "15:30", "16:45"),
        ],
        allow_all_sections={"CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"},
    )
    student = StudentProfile("S4", "Fall 2026", frozenset({"CSCI 242"}), frozenset(context.courses), 5, 9, StudentPreferences(balanced_workload=True, preferred_time_of_day="morning", fastest_graduation=True, fewer_days_on_campus=True), 2)
    return ScenarioCase("S4", "Balanced Workload vs Shortest Completion", "One solution finishes quickly but with lopsided loads; another spreads work more evenly.", student, context, "Algorithms should differ depending on how well they optimize the weighted objective.", "Useful for comparing exact, greedy, and stochastic methods.", ("stress", "tradeoff"), objective, stochastic_trials=5)


def _stress_dense_section_portfolio(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(
        config.objective,
        weights=replace(
            config.objective.weights,
            preferred_time_of_day=14.0,
            fewer_days_on_campus=14.0,
            compact_schedule=12.0,
            minimize_gaps=11.0,
            preferred_days=8.0,
        ),
    )
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 380", "CSCI 476", "CSCI 495"],
        term_map={course_id: ["Spring 2027"] for course_id in ["CSCI 309", "CSCI 380", "CSCI 476", "CSCI 495"]},
        prereq_map={"CSCI 476": ("CSCI 475",), "CSCI 380": ("CSCI 242",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "041", "Spring 2027", "TR", "08:00", "09:15"),
            _variant(base_context, "CSCI 309", "042", "Spring 2027", "T", "18:30", "19:45"),
            _variant(base_context, "CSCI 380", "041", "Spring 2027", "MW", "15:30", "16:45"),
            _variant(base_context, "CSCI 495", "041", "Spring 2027", "TR", "12:00", "12:50"),
            _variant(base_context, "CSCI 495", "042", "Spring 2027", "T", "19:30", "20:20"),
        ],
        allow_all_sections={"CSCI 309", "CSCI 380", "CSCI 476", "CSCI 495"},
    )
    student = StudentProfile(
        "S5",
        "Spring 2027",
        frozenset({"CSCI 242", "CSCI 475"}),
        frozenset(context.courses),
        8,
        11,
        StudentPreferences(
            preferred_time_of_day="morning",
            fewer_days_on_campus=True,
            minimize_gaps=True,
            compact_schedule=True,
            preferred_days=frozenset({"T", "R"}),
            avoid_friday=True,
            fastest_graduation=True,
        ),
        1,
    )
    return ScenarioCase("S5", "Dense Section Portfolio", "Many section combinations are feasible in one term, with competing choices on days, gaps, and time of day.", student, context, "Metaheuristics should separate on objective quality and stability because the feasible schedule set is large.", "Designed specifically to reduce tie rates among stochastic planners.", ("stress", "high-choice", "tradeoff"), objective, stochastic_trials=7)


def _stress_speed_vs_compactness(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(
        config.objective,
        weights=replace(
            config.objective.weights,
            preferred_time_of_day=15.0,
            compact_schedule=12.0,
            balanced_workload=12.0,
            fastest_graduation=10.0,
        ),
    )
    context = _scenario_context(
        base_context,
        ["CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"],
        term_map={"CSCI 333": ["Fall 2026", "Spring 2027"], "CSCI 355": ["Fall 2026", "Spring 2027"], "CSCI 380": ["Fall 2026", "Spring 2027"], "CSCI 495": ["Fall 2026", "Spring 2027"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",), "CSCI 495": ()},
        synthetic_offerings=[
            _variant(base_context, "CSCI 333", "051", "Spring 2027", "TR", "08:30", "09:45"),
            _variant(base_context, "CSCI 355", "051", "Spring 2027", "TR", "10:00", "11:15"),
            _variant(base_context, "CSCI 380", "051", "Spring 2027", "TR", "11:30", "12:45"),
            _variant(base_context, "CSCI 495", "051", "Spring 2027", "TR", "13:00", "13:50"),
            _variant(base_context, "CSCI 333", "052", "Fall 2026", "MW", "17:00", "18:15"),
            _variant(base_context, "CSCI 380", "052", "Fall 2026", "MW", "18:30", "19:45"),
        ],
        allow_all_sections={"CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"},
    )
    student = StudentProfile(
        "S6",
        "Fall 2026",
        frozenset({"CSCI 242"}),
        frozenset(context.courses),
        6,
        9,
        StudentPreferences(
            preferred_time_of_day="morning",
            compact_schedule=True,
            balanced_workload=True,
            fewer_days_on_campus=True,
            fastest_graduation=True,
        ),
        2,
    )
    return ScenarioCase("S6", "Graduation Speed vs Compactness", "A student can finish quickly with evening fall sections or delay into spring for a dense TR daytime block.", student, context, "Algorithms should expose a visible tradeoff between finishing early and achieving a compact daytime schedule.", "High-choice two-term scenario intended to separate search quality.", ("stress", "high-choice", "tradeoff"), objective, stochastic_trials=7)


def _stress_day_clustering_vs_gaps(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = replace(
        config.objective,
        weights=replace(
            config.objective.weights,
            fewer_days_on_campus=13.0,
            minimize_gaps=13.0,
            compact_schedule=11.0,
            preferred_days=7.0,
        ),
    )
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 380"],
        term_map={"CSCI 309": ["Spring 2027"], "CSCI 333": ["Spring 2027"], "CSCI 380": ["Spring 2027"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 380": ("CSCI 242",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "061", "Spring 2027", "TR", "08:00", "09:15"),
            _variant(base_context, "CSCI 333", "061", "Spring 2027", "TR", "13:30", "14:45"),
            _variant(base_context, "CSCI 333", "062", "Spring 2027", "MW", "10:00", "11:15"),
            _variant(base_context, "CSCI 380", "061", "Spring 2027", "TR", "15:00", "16:15"),
            _variant(base_context, "CSCI 380", "062", "Spring 2027", "MW", "11:30", "12:45"),
        ],
        allow_all_sections={"CSCI 309", "CSCI 333", "CSCI 380"},
    )
    student = StudentProfile(
        "S7",
        "Spring 2027",
        frozenset({"CSCI 242"}),
        frozenset(context.courses),
        6,
        9,
        StudentPreferences(
            fewer_days_on_campus=True,
            minimize_gaps=True,
            compact_schedule=True,
            preferred_days=frozenset({"T", "R"}),
            fastest_graduation=True,
        ),
        1,
    )
    return ScenarioCase("S7", "Day Clustering vs Gap Minimization", "A two-day TR schedule exists but with long idle gaps; an MW/TR mix uses more days but is tighter.", student, context, "Algorithms should rank clustering and gap penalties differently under repeated trials.", "Useful for exposing instability and search bias among stochastic methods.", ("stress", "high-choice", "gaps"), objective, stochastic_trials=7)


def _sensitivity_weight_shift(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    base = _golden_fast_vs_time(base_context, config)
    objective = replace(base.objective, weights=replace(base.objective.weights, fastest_graduation=20.0, preferred_time_of_day=8.0))
    student = replace(base.student, student_id="A1")
    return replace(base, case_id="A1", title="Sensitivity: Weight Shift", description="Same structure as G7, but completion speed receives more weight.", student=student, objective=objective, tags=("sensitivity", "weights"))


def _sensitivity_credit_shift(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    base = _stress_tight_credit(base_context, config)
    student = replace(base.student, student_id="A2", max_credits_per_term=9)
    return replace(base, case_id="A2", title="Sensitivity: Credit Limit Shift", description="Relaxed credit cap variant of S1.", student=student, tags=("sensitivity", "credits"))


def _sensitivity_term_tightening(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    base = _stress_balance_vs_speed(base_context, config)
    tightened_context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380"],
        term_map={"CSCI 309": ["Fall 2026"], "CSCI 333": ["Fall 2026"], "CSCI 355": ["Fall 2026"], "CSCI 380": ["Spring 2027"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",)},
    )
    student = replace(base.student, student_id="A3", required_courses=frozenset(tightened_context.courses), max_semesters=2)
    return ScenarioCase("A3", "Sensitivity: Tighter Availability", "Term flexibility is reduced to make the scheduling problem more brittle.", student, tightened_context, "Completion should become harder and preference quality should degrade.", "Used for sensitivity analysis on term scarcity.", ("sensitivity", "availability"), base.objective, stochastic_trials=5)


def _discriminating_objective(config: PlanningConfig, **weight_overrides: float) -> ObjectiveConfig:
    weights = replace(
        config.objective.weights,
        completion_bonus=125.0,
        fastest_graduation=10.0,
        balanced_workload=18.0,
        fewer_days_on_campus=20.0,
        preferred_time_of_day=24.0,
        minimize_gaps=18.0,
        compact_schedule=18.0,
        preferred_days=12.0,
        avoid_days=12.0,
        empty_semester_penalty=12.0,
    )
    weights = replace(weights, **weight_overrides)
    return replace(config.objective, unmet_requirement_penalty=425.0, weights=weights)


def _discriminating_local_choice_trap(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = _discriminating_objective(config, preferred_time_of_day=28.0, compact_schedule=20.0)
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 340", "CSCI 380"],
        term_map={course_id: ["Spring 2027"] for course_id in ["CSCI 309", "CSCI 333", "CSCI 340", "CSCI 380"]},
        prereq_map={"CSCI 309": ("CSCI 231",), "CSCI 333": ("CSCI 242",), "CSCI 340": ("CSCI 242",), "CSCI 380": ("CSCI 242",)},
        synthetic_offerings=[
            _variant(base_context, "CSCI 340", "701", "Spring 2027", "MW", "09:00", "11:45"),
            _variant(base_context, "CSCI 340", "702", "Spring 2027", "TR", "18:00", "19:15"),
            _variant(base_context, "CSCI 333", "701", "Spring 2027", "MW", "09:30", "10:45"),
            _variant(base_context, "CSCI 333", "702", "Spring 2027", "TR", "10:00", "11:15"),
            _variant(base_context, "CSCI 380", "701", "Spring 2027", "MW", "10:30", "11:45"),
            _variant(base_context, "CSCI 380", "702", "Spring 2027", "TR", "11:30", "12:45"),
            _variant(base_context, "CSCI 309", "701", "Spring 2027", "MW", "12:00", "13:15"),
            _variant(base_context, "CSCI 309", "702", "Spring 2027", "F", "09:00", "11:45"),
        ],
        synthetic_only={"CSCI 309", "CSCI 333", "CSCI 340", "CSCI 380"},
    )
    student = StudentProfile(
        "D1",
        "Spring 2027",
        frozenset({"CSCI 231", "CSCI 242"}),
        frozenset(context.courses),
        6,
        9,
        StudentPreferences(preferred_time_of_day="morning", compact_schedule=True, minimize_gaps=True, fastest_graduation=True, avoid_friday=True),
        1,
    )
    return ScenarioCase(
        "D1",
        "Discriminating Local Choice Trap",
        "A high-priority morning section blocks multiple lower-priority courses, while a lower-preference section enables broader completion.",
        student,
        context,
        "Stronger search should sacrifice a locally attractive section when it improves total completion or objective quality.",
        "Designed to reduce ties caused by greedy section choice and expose objective-aware search behavior.",
        ("discriminating", "greedy-trap", "conflict"),
        objective,
        stochastic_trials=13,
    )


def _discriminating_preference_heavy_portfolio(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = _discriminating_objective(config, completion_bonus=90.0, fastest_graduation=4.0, fewer_days_on_campus=28.0, minimize_gaps=26.0, compact_schedule=24.0, preferred_days=18.0)
    context = _scenario_context(
        base_context,
        ["CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"],
        term_map={course_id: ["Fall 2026", "Spring 2027"] for course_id in ["CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"]},
        prereq_map={"CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",), "CSCI 495": ()},
        synthetic_offerings=[
            _variant(base_context, "CSCI 333", "711", "Fall 2026", "MW", "17:00", "18:15"),
            _variant(base_context, "CSCI 355", "711", "Fall 2026", "TR", "18:30", "19:45"),
            _variant(base_context, "CSCI 380", "711", "Fall 2026", "MW", "18:30", "19:45"),
            _variant(base_context, "CSCI 495", "711", "Fall 2026", "F", "16:00", "18:45"),
            _variant(base_context, "CSCI 333", "721", "Spring 2027", "TR", "08:30", "09:45"),
            _variant(base_context, "CSCI 355", "721", "Spring 2027", "TR", "10:00", "11:15"),
            _variant(base_context, "CSCI 380", "721", "Spring 2027", "TR", "11:30", "12:45"),
            _variant(base_context, "CSCI 495", "721", "Spring 2027", "TR", "13:00", "13:50"),
            _variant(base_context, "CSCI 495", "722", "Spring 2027", "MW", "09:00", "09:50"),
        ],
        synthetic_only={"CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"},
    )
    student = StudentProfile(
        "D2",
        "Fall 2026",
        frozenset({"CSCI 242"}),
        frozenset(context.courses),
        6,
        12,
        StudentPreferences(
            preferred_time_of_day="morning",
            fewer_days_on_campus=True,
            minimize_gaps=True,
            compact_schedule=True,
            preferred_days=frozenset({"T", "R"}),
            avoid_friday=True,
            fastest_graduation=True,
        ),
        2,
    )
    return ScenarioCase(
        "D2",
        "Discriminating Preference-Heavy Portfolio",
        "The student can finish quickly with weak evening/Friday options or delay for a compact TR daytime block under a preference-sensitive objective.",
        student,
        context,
        "Algorithms should expose whether they preserve earliest completion or search for the stronger preference bundle.",
        "Uses a lower completion bonus so soft-constraint quality has enough weight to separate algorithms.",
        ("discriminating", "preference-heavy", "sensitivity"),
        objective,
        stochastic_trials=13,
    )


def _discriminating_stochastic_dense_conflicts(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    objective = _discriminating_objective(config, preferred_time_of_day=26.0, fewer_days_on_campus=24.0, minimize_gaps=24.0, compact_schedule=22.0, preferred_days=16.0)
    context = _scenario_context(
        base_context,
        ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"],
        term_map={course_id: ["Spring 2027"] for course_id in ["CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"]},
        prereq_map={"CSCI 309": ("CSCI 231",), "CSCI 333": ("CSCI 242",), "CSCI 355": ("CSCI 242",), "CSCI 380": ("CSCI 242",), "CSCI 495": ()},
        synthetic_offerings=[
            _variant(base_context, "CSCI 309", "731", "Spring 2027", "TR", "08:00", "09:15"),
            _variant(base_context, "CSCI 309", "732", "Spring 2027", "MW", "12:00", "13:15"),
            _variant(base_context, "CSCI 333", "731", "Spring 2027", "TR", "09:30", "10:45"),
            _variant(base_context, "CSCI 333", "732", "Spring 2027", "MW", "10:30", "11:45"),
            _variant(base_context, "CSCI 355", "731", "Spring 2027", "TR", "11:00", "12:15"),
            _variant(base_context, "CSCI 355", "732", "Spring 2027", "MW", "09:00", "10:15"),
            _variant(base_context, "CSCI 380", "731", "Spring 2027", "TR", "12:30", "13:45"),
            _variant(base_context, "CSCI 380", "732", "Spring 2027", "MW", "11:30", "12:45"),
            _variant(base_context, "CSCI 495", "731", "Spring 2027", "T", "14:00", "14:50"),
            _variant(base_context, "CSCI 495", "732", "Spring 2027", "F", "09:00", "11:45"),
        ],
        synthetic_only={"CSCI 309", "CSCI 333", "CSCI 355", "CSCI 380", "CSCI 495"},
    )
    student = StudentProfile(
        "D3",
        "Spring 2027",
        frozenset({"CSCI 231", "CSCI 242"}),
        frozenset(context.courses),
        6,
        12,
        StudentPreferences(
            preferred_time_of_day="morning",
            fewer_days_on_campus=True,
            minimize_gaps=True,
            compact_schedule=True,
            preferred_days=frozenset({"T", "R"}),
            avoid_friday=True,
            fastest_graduation=True,
        ),
        1,
    )
    return ScenarioCase(
        "D3",
        "Discriminating Dense Conflict Portfolio",
        "Five one-term requirements create many section combinations, but credit and conflict limits force search to choose a high-quality feasible subset.",
        student,
        context,
        "Repeated stochastic trials should show quality or stability differences rather than identical outcomes.",
        "Constructed to enlarge the feasible neighborhood and reduce deterministic ties among shared-encoding metaheuristics.",
        ("discriminating", "high-choice", "stochastic"),
        objective,
        stochastic_trials=17,
    )


def _full_csci_major_horizon(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    return _full_major_case(
        base_context,
        config,
        "F1",
        "Full CSCI Major Horizon",
        FULL_MAJOR_ELECTIVE_PACKAGE,
        completed_courses=(),
        start_term="Fall 2026",
        min_credits=6,
        max_credits=15,
        max_semesters=8,
        preferences=StudentPreferences(fastest_graduation=True, balanced_workload=True, compact_schedule=True),
        description="A full-program CSCI-only major requirement test using the 13 catalog CSCI core requirements plus a documented four-course elective package.",
        interpretation="This scenario tests the student's full CSCI major path rather than only one-semester or near-graduation cases; non-CSCI math/science/breadth requirements are intentionally excluded.",
        tags=("full-major", "catalog", "multi-semester", "csci-only"),
    )


def _full_csci_major_transfer_profile(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    return _full_major_case(
        base_context,
        config,
        "F2",
        "Full CSCI Transfer Profile",
        ("CSCI 324", "CSCI 411", "CSCI 479", "CSCI 490"),
        completed_courses=("CSCI 231", "CSCI 241", "CSCI 242"),
        start_term="Fall 2026",
        min_credits=6,
        max_credits=12,
        max_semesters=7,
        preferences=StudentPreferences(fastest_graduation=True, preferred_time_of_day="morning", avoid_friday=True, compact_schedule=True),
        description="A transfer-style CSCI-only full-major case where introductory CSCI and discrete mathematics are already completed.",
        interpretation="Adds evidence for a non-freshman profile without changing the objective function or algorithm set.",
        tags=("full-major", "transfer", "catalog", "csci-only"),
        term_map={
            "CSCI 245": ["Fall 2026"],
            "CSCI 309": ["Fall 2026"],
            "CSCI 324": ["Fall 2026"],
            "CSCI 333": ["Spring 2027"],
            "CSCI 340": ["Spring 2027"],
            "CSCI 411": ["Spring 2027"],
            "CSCI 355": ["Fall 2027"],
            "CSCI 380": ["Fall 2027"],
            "CSCI 479": ["Fall 2027"],
            "CSCI 370": ["Spring 2028"],
            "CSCI 475": ["Spring 2028"],
            "CSCI 490": ["Spring 2028"],
            "CSCI 476": ["Fall 2028"],
            "CSCI 495": ["Spring 2029"],
        },
    )


def _full_csci_major_part_time_profile(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    electives = ("CSCI 405", "CSCI 435", "CSCI 479", "CSCI 490")
    return _full_major_case(
        base_context,
        config,
        "F3",
        "Full CSCI Part-Time Profile",
        electives,
        completed_courses=(),
        start_term="Fall 2026",
        min_credits=3,
        max_credits=9,
        max_semesters=10,
        preferences=StudentPreferences(balanced_workload=True, fastest_graduation=True, avoid_friday=True),
        description="A part-time full-major CSCI-only case with a lower credit cap and a longer planning horizon.",
        interpretation="Tests whether planners still complete the same CSCI requirement set when full-time credit loads are not allowed.",
        tags=("full-major", "part-time", "catalog", "csci-only"),
        term_map=_part_time_full_major_term_map(electives),
    )


def _full_csci_major_evening_preference(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    electives = ("CSCI 324", "CSCI 405", "CSCI 479", "CSCI 490")
    return _full_major_case(
        base_context,
        config,
        "F4",
        "Full CSCI Evening Preference Profile",
        electives,
        completed_courses=("CSCI 231", "CSCI 241"),
        start_term="Spring 2027",
        min_credits=6,
        max_credits=12,
        max_semesters=8,
        preferences=StudentPreferences(preferred_time_of_day="late", fewer_days_on_campus=True, minimize_gaps=True, fastest_graduation=True),
        description="A full-major CSCI-only case for a student who prefers late-day sections and fewer campus days.",
        interpretation="Adds a preference-oriented full-horizon case where the algorithms can trade speed against schedule shape.",
        tags=("full-major", "evening", "preference", "csci-only"),
        term_map={
            "CSCI 242": ["Spring 2027"],
            "CSCI 245": ["Spring 2027"],
            "CSCI 309": ["Spring 2027"],
            "CSCI 324": ["Spring 2027"],
            "CSCI 333": ["Fall 2027"],
            "CSCI 340": ["Fall 2027"],
            "CSCI 405": ["Fall 2027"],
            "CSCI 479": ["Fall 2027"],
            "CSCI 355": ["Spring 2028"],
            "CSCI 380": ["Spring 2028"],
            "CSCI 490": ["Spring 2028"],
            "CSCI 370": ["Fall 2028"],
            "CSCI 475": ["Fall 2028"],
            "CSCI 476": ["Spring 2029"],
            "CSCI 495": ["Fall 2029"],
        },
        synthetic_offerings=[
            _variant(base_context, "CSCI 333", "841", "Fall 2027", "MW", "18:00", "19:15"),
            _variant(base_context, "CSCI 340", "841", "Fall 2027", "MW", "19:30", "20:45"),
            _variant(base_context, "CSCI 355", "841", "Fall 2027", "TR", "18:00", "19:15"),
            _variant(base_context, "CSCI 380", "841", "Fall 2027", "TR", "19:30", "20:45"),
        ],
    )


def _full_csci_major_tight_credit_profile(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    return _full_major_case(
        base_context,
        config,
        "F5",
        "Full CSCI Tight-Credit Profile",
        ("CSCI 324", "CSCI 405", "CSCI 411", "CSCI 490"),
        completed_courses=(),
        start_term="Fall 2026",
        min_credits=6,
        max_credits=12,
        max_semesters=9,
        preferences=StudentPreferences(balanced_workload=True, compact_schedule=True, fastest_graduation=True),
        description="A full-major CSCI-only case with a tighter maximum credit load than the baseline full-major case.",
        interpretation="Tests whether algorithms preserve completion quality when the schedule cannot use 14-15 credit terms.",
        tags=("full-major", "tight-credit", "catalog", "csci-only"),
        term_map={
            "CSCI 231": ["Fall 2026"],
            "CSCI 241": ["Fall 2026"],
            "CSCI 324": ["Fall 2026"],
            "CSCI 242": ["Spring 2027"],
            "CSCI 245": ["Spring 2027"],
            "CSCI 309": ["Spring 2027"],
            "CSCI 405": ["Spring 2027"],
            "CSCI 333": ["Fall 2027"],
            "CSCI 340": ["Fall 2027"],
            "CSCI 411": ["Fall 2027"],
            "CSCI 355": ["Spring 2028"],
            "CSCI 380": ["Spring 2028"],
            "CSCI 490": ["Spring 2028"],
            "CSCI 370": ["Fall 2028"],
            "CSCI 475": ["Fall 2028"],
            "CSCI 476": ["Spring 2029"],
            "CSCI 495": ["Fall 2029"],
        },
    )


def _full_csci_major_senior_completion_profile(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    completed = ("CSCI 231", "CSCI 241", "CSCI 242", "CSCI 245", "CSCI 309", "CSCI 333", "CSCI 340", "CSCI 355", "CSCI 380")
    return _full_major_case(
        base_context,
        config,
        "F6",
        "Full CSCI Senior Completion Profile",
        ("CSCI 405", "CSCI 411", "CSCI 435", "CSCI 479"),
        completed_courses=completed,
        start_term="Fall 2027",
        min_credits=3,
        max_credits=9,
        max_semesters=6,
        preferences=StudentPreferences(fastest_graduation=True, compact_schedule=True, avoid_friday=True),
        description="A senior-style CSCI-only full-major case focused on remaining upper-division, capstone, and elective work.",
        interpretation="Adds evidence for late-program planning rather than only beginning-of-program planning.",
        tags=("full-major", "senior", "near-completion", "csci-only"),
        term_map={
            "CSCI 405": ["Fall 2027"],
            "CSCI 411": ["Fall 2027"],
            "CSCI 435": ["Fall 2027"],
            "CSCI 370": ["Spring 2028"],
            "CSCI 475": ["Spring 2028"],
            "CSCI 479": ["Spring 2028"],
            "CSCI 476": ["Fall 2028"],
            "CSCI 495": ["Spring 2029"],
        },
    )


def _full_csci_major_alternate_electives_profile(base_context: PlanningContext, config: PlanningConfig) -> ScenarioCase:
    return _full_major_case(
        base_context,
        config,
        "F7",
        "Full CSCI Alternate Electives Profile",
        ("CSCI 324", "CSCI 435", "CSCI 479", "CSCI 490"),
        completed_courses=(),
        start_term="Fall 2026",
        min_credits=6,
        max_credits=15,
        max_semesters=8,
        preferences=StudentPreferences(preferred_time_of_day="morning", preferred_days=frozenset({"T", "R"}), fewer_days_on_campus=True, minimize_gaps=True, fastest_graduation=True),
        description="A baseline-load full-major CSCI-only case using a different available CSCI elective package.",
        interpretation="Tests whether the full-major result is stable under a different catalog-valid elective package from the workbook.",
        tags=("full-major", "alternate-electives", "catalog", "csci-only"),
    )


def _full_major_case(
    base_context: PlanningContext,
    config: PlanningConfig,
    case_id: str,
    title: str,
    electives: tuple[str, str, str, str],
    *,
    completed_courses: tuple[str, ...],
    start_term: str,
    min_credits: int,
    max_credits: int,
    max_semesters: int,
    preferences: StudentPreferences,
    description: str,
    interpretation: str,
    tags: tuple[str, ...],
    term_map: dict[str, list[str]] | None = None,
    synthetic_offerings: list[Offering] | None = None,
) -> ScenarioCase:
    required_courses = tuple(CATALOG_CSCI_CORE_REQUIREMENTS + electives)
    actual_term_map = term_map or _default_full_major_term_map(electives)
    context = _scenario_context(
        base_context,
        required_courses,
        term_map=actual_term_map,
        synthetic_offerings=[
            *_full_major_safe_offerings(base_context, required_courses, actual_term_map, case_id),
            *(synthetic_offerings or []),
        ],
        synthetic_only={"CSCI 245", "CSCI 380"},
    )
    student = StudentProfile(
        case_id,
        start_term,
        frozenset(completed_courses),
        frozenset(required_courses),
        min_credits,
        max_credits,
        preferences,
        max_semesters,
    )
    return ScenarioCase(
        case_id,
        title,
        description,
        student,
        context,
        "Schedule the complete CSCI core and selected CSCI electives across a multi-semester horizon while respecting prerequisite order.",
        interpretation,
        tags,
        config.objective,
        stochastic_trials=5,
    )


def _default_full_major_term_map(electives: tuple[str, str, str, str]) -> dict[str, list[str]]:
    return {
        "CSCI 231": ["Fall 2026"],
        "CSCI 241": ["Fall 2026"],
        electives[0]: ["Fall 2026"],
        electives[1]: ["Fall 2026"],
        "CSCI 245": ["Spring 2027"],
        "CSCI 309": ["Spring 2027"],
        "CSCI 242": ["Spring 2027"],
        electives[2]: ["Spring 2027"],
        electives[3]: ["Spring 2027"],
        "CSCI 333": ["Fall 2027"],
        "CSCI 340": ["Fall 2027"],
        "CSCI 355": ["Fall 2027"],
        "CSCI 380": ["Fall 2027"],
        "CSCI 370": ["Spring 2028"],
        "CSCI 475": ["Spring 2028"],
        "CSCI 476": ["Fall 2028"],
        "CSCI 495": ["Spring 2029"],
    }


def _full_major_safe_offerings(
    base_context: PlanningContext,
    required_courses: tuple[str, ...],
    term_map: dict[str, list[str]],
    case_id: str,
) -> list[Offering]:
    slots = (
        ("MW", "08:00", "09:15"),
        ("TR", "08:00", "09:15"),
        ("MW", "09:30", "10:45"),
        ("TR", "09:30", "10:45"),
        ("MW", "11:00", "12:15"),
        ("TR", "11:00", "12:15"),
        ("MW", "13:00", "14:15"),
        ("TR", "13:00", "14:15"),
        ("MW", "14:30", "15:45"),
        ("TR", "14:30", "15:45"),
    )
    terms: dict[str, list[str]] = {}
    for course_id in required_courses:
        for term in term_map.get(course_id, []):
            terms.setdefault(term, []).append(course_id)

    variants: list[Offering] = []
    for term, course_ids in terms.items():
        for index, course_id in enumerate(course_ids):
            days, start, end = slots[index % len(slots)]
            variants.append(_variant(base_context, course_id, f"{case_id}{index + 1:02d}", term, days, start, end))
    return variants


def _part_time_full_major_term_map(electives: tuple[str, str, str, str]) -> dict[str, list[str]]:
    return {
        "CSCI 231": ["Fall 2026"],
        "CSCI 241": ["Fall 2026"],
        "CSCI 242": ["Spring 2027"],
        "CSCI 245": ["Spring 2027"],
        "CSCI 309": ["Fall 2027"],
        electives[0]: ["Fall 2027"],
        "CSCI 333": ["Spring 2028"],
        "CSCI 340": ["Spring 2028"],
        "CSCI 355": ["Fall 2028"],
        electives[1]: ["Fall 2028"],
        "CSCI 370": ["Spring 2029"],
        "CSCI 380": ["Spring 2029"],
        "CSCI 475": ["Fall 2029"],
        electives[2]: ["Fall 2029"],
        "CSCI 476": ["Spring 2030"],
        electives[3]: ["Spring 2030"],
        "CSCI 495": ["Fall 2030"],
    }


def _scenario_context(
    base_context: PlanningContext,
    course_ids: Iterable[str],
    *,
    term_map: dict[str, list[str]] | None = None,
    prereq_map: dict[str, tuple[str, ...]] | None = None,
    synthetic_offerings: list[Offering] | None = None,
    allow_all_sections: set[str] | None = None,
    synthetic_only: set[str] | None = None,
) -> PlanningContext:
    term_map = term_map or {}
    prereq_map = prereq_map or {}
    synthetic_offerings = synthetic_offerings or []
    allow_all_sections = allow_all_sections or set()
    synthetic_only = synthetic_only or set()

    selected_ids = tuple(dict.fromkeys(course_ids))
    requirements: dict[str, Requirement] = {}
    offerings_by_course: dict[str, list[Offering]] = {}
    courses: dict[str, Course] = {}
    synthetic_by_course: dict[str, list[Offering]] = {}
    for offering in synthetic_offerings:
        synthetic_by_course.setdefault(offering.course_id, []).append(offering)

    for course_id in selected_ids:
        requirements[course_id] = base_context.requirements[course_id]
        base_offerings = list(base_context.offerings_by_course.get(course_id, []))
        if course_id in synthetic_only:
            base_offerings = []
        if course_id not in allow_all_sections:
            base_offerings = [off for off in base_offerings if off.section.isdigit() or off.section == "REQ"]
        scenario_offerings: list[Offering] = []
        terms = term_map.get(course_id)
        if terms:
            for index, term in enumerate(terms):
                for offering in base_offerings:
                    scenario_offerings.append(replace(offering, term=term, offering_id=f"{offering.course_id}:{offering.section}:{term}:{index}"))
        else:
            scenario_offerings.extend(base_offerings)
        scenario_offerings.extend(synthetic_by_course.get(course_id, []))
        deduped = {(off.section, off.term): off for off in scenario_offerings}
        offerings_by_course[course_id] = sorted(deduped.values(), key=lambda item: (item.term, item.section))
        base_course = base_context.courses[course_id]
        courses[course_id] = replace(
            base_course,
            prerequisites=prereq_map.get(course_id, base_course.prerequisites),
            terms_offered=tuple(dict.fromkeys(off.term for off in offerings_by_course[course_id])),
        )

    return PlanningContext(courses=courses, offerings_by_course=offerings_by_course, requirements=requirements, workbook_summary=base_context.workbook_summary)


def _variant(base_context: PlanningContext, course_id: str, section: str, term: str, days: str, start: str, end: str) -> Offering:
    base_offering = base_context.offerings_by_course[course_id][0]
    meeting = MeetingTime(days=tuple(days), start_time=_parse_clock(start), end_time=_parse_clock(end))
    return replace(base_offering, offering_id=f"{course_id}:{section}:{term}", section=section, term=term, meetings=(meeting,), source=f"{base_offering.source} + scenario variant")


def _parse_clock(value: str) -> time:
    hour_text, minute_text = value.split(":")
    return time(int(hour_text), int(minute_text))
