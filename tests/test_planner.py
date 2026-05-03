from __future__ import annotations

import unittest
from dataclasses import replace
from pathlib import Path

from planner.config import PlanningConfig
from planner.constraints import evaluate_plan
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
from planner.report_generator import export_reports
from planner.scenarios import build_default_cases, build_golden_cases


class PlannerResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = PlanningConfig()
        cls.context = load_planning_context(cls.config)
        cls.golden_cases = {case.case_id: case for case in build_golden_cases(cls.context, cls.config)}
        cls.all_cases = build_default_cases(cls.context, cls.config)

    def test_golden_chain_case_is_feasible(self) -> None:
        case = self.golden_cases["G1"]
        result = greedy_planner(case.context, case.student, self.config)
        self.assertTrue(result.constraint_result.feasible)
        self.assertEqual(result.plan.semesters[0].course_ids, ("CSCI 231",))
        self.assertEqual(set(result.plan.semesters[1].course_ids), {"CSCI 242", "CSCI 340"})

    def test_section_preference_case_chooses_late_section(self) -> None:
        case = self.golden_cases["G3"]
        result = milp_planner(case.context, case.student, self.config)
        self.assertTrue(result.constraint_result.feasible)
        self.assertEqual(result.plan.semesters[0].offerings[0].section, "002")

    def test_impossible_case_reports_unmet_requirement(self) -> None:
        case = self.golden_cases["G5"]
        result = genetic_algorithm_planner(case.context, case.student, self.config)
        self.assertFalse(result.constraint_result.feasible)
        self.assertIn("CSCI 495", result.plan.unmet_requirements)

    def test_tradeoff_case_separates_greedy_and_metaheuristic_scores(self) -> None:
        case = self.golden_cases["G8"]
        case_config = replace(self.config, objective=case.objective)
        greedy = greedy_planner(case.context, case.student, case_config)
        annealed = simulated_annealing_planner(case.context, case.student, case_config)
        self.assertGreater(float(annealed.metrics["objective_score"]), float(greedy.metrics["objective_score"]))

    def test_milp_and_constraints_agree_on_hard_feasibility(self) -> None:
        case = self.golden_cases["G4"]
        result = milp_planner(case.context, case.student, self.config)
        validated = evaluate_plan(result.plan, case.student, {course_id: tuple(course.prerequisites) for course_id, course in case.context.courses.items()}, objective=case.objective)
        self.assertEqual(result.constraint_result.feasible, validated.feasible)
        self.assertEqual(len(result.constraint_result.hard_violations), len(validated.hard_violations))

    def test_experiment_runner_exports_required_files(self) -> None:
        planners = (
            PlannerSpec("greedy", greedy_planner, False, "baseline", "greedy"),
            PlannerSpec("genetic_algorithm", genetic_algorithm_planner, True, "literature", "ga"),
            PlannerSpec("micro_ga", micro_ga_planner, True, "literature", "micro-ga"),
            PlannerSpec("firefly", firefly_planner, True, "literature", "firefly"),
            PlannerSpec("milp", milp_planner, False, "literature", "milp"),
            PlannerSpec("hybrid", hybrid_planner, True, "hybrid", "hybrid"),
            PlannerSpec("simulated_annealing", simulated_annealing_planner, True, "extra", "sa"),
        )
        report = run_experiments(self.all_cases[:4], planners, self.config)
        tmp_dir = Path(".tmp_test_exports")
        if tmp_dir.exists():
            for path in tmp_dir.iterdir():
                path.unlink()
        else:
            tmp_dir.mkdir()
        export_reports(report, self.all_cases[:4], planners, tmp_dir, self.context)
        expected = {
            "experiment_results.csv",
            "per_algorithm_summary.csv",
            "per_scenario_summary.csv",
            "demo_results.txt",
            "class_project_findings_summary.txt",
            "final_report_outline.md",
            "presentation_outline.md",
            "source_code_instructions.md",
            "assumptions_and_parameters.txt",
        }
        self.assertTrue(expected.issubset({path.name for path in tmp_dir.iterdir()}))


if __name__ == "__main__":
    unittest.main()
