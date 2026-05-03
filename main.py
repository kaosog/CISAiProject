from __future__ import annotations

from pathlib import Path

from planner.config import PlanningConfig
from planner.data_loader import load_planning_context
from planner.evaluation import PlannerSpec
from planner.experiment_runner import run_experiments
from planner.extra_baseline import simulated_annealing_planner
from planner.firefly_planner import firefly_planner
from planner.ga_planner import genetic_algorithm_planner
from planner.greedy_planner import greedy_planner
from planner.hybrid_planner import hybrid_planner
from planner.micro_ga_planner import micro_ga_planner
from planner.milp_planner import milp_planner
from planner.report_generator import export_reports, render_demo_results
from planner.scenarios import build_default_cases


def main() -> None:
    config = PlanningConfig()
    context = load_planning_context(config)
    cases = build_default_cases(context, config)
    planners = (
        PlannerSpec("greedy", greedy_planner, False, "Literature-inspired baseline", "Deterministic prerequisite-first rule-based planner."),
        PlannerSpec("genetic_algorithm", genetic_algorithm_planner, True, "Literature-inspired", "Standard population GA with crossover and mutation."),
        PlannerSpec("micro_ga", micro_ga_planner, True, "Literature-inspired", "Small-population GA with restart behavior."),
        PlannerSpec("firefly", firefly_planner, True, "Literature-inspired", "Firefly-style movement toward brighter candidate schedules."),
        PlannerSpec("milp", milp_planner, False, "Literature-inspired exact method", "PuLP MILP with hard constraints modeled explicitly."),
        PlannerSpec("hybrid", hybrid_planner, True, "Literature-inspired hybrid", "Greedy-seeded local search refinement."),
        PlannerSpec("simulated_annealing", simulated_annealing_planner, True, "Additional baseline beyond the literature set", "Simulated annealing over the shared candidate representation."),
    )
    report = run_experiments(cases, planners, config)
    export_reports(report, cases, planners, Path("."), context)
    print(render_demo_results(report, cases, planners, context))


if __name__ == "__main__":
    main()
