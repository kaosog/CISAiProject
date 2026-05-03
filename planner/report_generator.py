from __future__ import annotations

import csv
from math import sqrt
from pathlib import Path
from statistics import mean, pstdev

from planner.evaluation import EvaluationReport, PlannerSpec
from planner.scenarios import ScenarioCase, describe_assumptions, workbook_summary_lines


def export_reports(
    report: EvaluationReport,
    cases: tuple[ScenarioCase, ...],
    planners: tuple[PlannerSpec, ...],
    output_dir: Path,
    workbook_context,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_experiment_results_csv(report, output_dir / "experiment_results.csv")
    _write_algorithm_summary_csv(report, output_dir / "per_algorithm_summary.csv")
    _write_scenario_summary_csv(report, output_dir / "per_scenario_summary.csv")
    _write_scenario_algorithm_summary_csv(report, output_dir / "scenario_algorithm_summary.csv")
    _write_stochastic_stability_csv(report, planners, output_dir / "stochastic_stability_summary.csv")
    _write_statistical_summary_csv(report, output_dir / "statistical_summary.csv")
    _write_pairwise_comparison_csv(report, output_dir / "pairwise_comparison.csv")
    _write_family_summary_csv(report, planners, output_dir / "family_summary.csv")
    _write_class_project_summary_csv(report, output_dir / "class_project_summary.csv")
    _write_demo_results(report, cases, planners, output_dir / "demo_results.txt", workbook_context)
    _write_findings(report, planners, output_dir / "class_project_findings_summary.txt")
    _write_results_interpretation(report, planners, output_dir / "results_interpretation.txt")
    _write_methodology_notes(report, planners, output_dir / "methodology_and_evaluation_notes.txt")
    _write_limitations(output_dir / "limitations.txt")
    _write_assumptions(cases, planners, output_dir / "assumptions_and_parameters.txt", workbook_context)
    _write_final_report_outline(report, cases, planners, output_dir / "final_report_outline.md", workbook_context)
    _write_presentation_outline(report, cases, planners, output_dir / "presentation_outline.md")
    _write_source_code_instructions(output_dir / "source_code_instructions.md")


def render_demo_results(report: EvaluationReport, cases: tuple[ScenarioCase, ...], planners: tuple[PlannerSpec, ...], workbook_context) -> str:
    lines = []
    lines.append("Workbook Summary")
    for line in workbook_summary_lines(workbook_context):
        lines.append(f"- {line}")
    lines.append("")
    lines.append("Algorithms")
    for planner in planners:
        lines.append(f"- {planner.name}: {planner.origin} | {planner.description}")
    lines.append("")
    lines.append("Scenario Results")
    by_case = {}
    for summary in report.per_case_algorithm:
        by_case.setdefault(summary.case_id, []).append(summary)
    for case in cases:
        lines.append(f"- {case.case_id}: {case.title}")
        lines.append(f"  Description: {case.description}")
        lines.append(f"  Expected: {case.expected_behavior}")
        lines.append(f"  Interpretation: {case.interpretation}")
        for summary in sorted(by_case.get(case.case_id, []), key=lambda item: item.algorithm):
            lines.append(
                f"  {summary.algorithm}: feasibility_rate={float(summary.metrics['feasibility_rate']):.2f}, "
                f"objective={float(summary.metrics['mean_objective_score']):.2f}, soft={float(summary.metrics['mean_soft_score']):.2f}, "
                f"semesters={float(summary.metrics['mean_semesters_to_completion']):.2f}, runtime={float(summary.metrics['mean_runtime']):.4f}s, "
                f"unmet={float(summary.metrics['mean_unmet_requirements']):.2f}, hard_violations={float(summary.metrics['mean_hard_violations']):.2f}"
            )
            if summary.metrics["preference_breakdown"]:
                lines.append(f"    preference_breakdown: {summary.metrics['preference_breakdown']}")
            if summary.metrics["infeasibility_explanation"]:
                lines.append(f"    infeasibility: {summary.metrics['infeasibility_explanation']}")
    lines.append("")
    lines.append("Aggregate Summary")
    for algorithm, metrics in sorted(report.per_algorithm_summary.items()):
        text = ", ".join(f"{key}={value:.3f}" for key, value in metrics.items() if isinstance(value, float))
        lines.append(f"- {algorithm}: {text}")
    lines.append("")
    lines.append("Pairwise Comparison")
    for row in report.pairwise_summary:
        lines.append(f"- {row['left']} vs {row['right']}: {row['left_wins']} / {row['right_wins']} wins, ties={row['ties']}")
    lines.append("")
    lines.append("Family-Level Comparison")
    for row in _family_summary_rows(report, planners):
        lines.append(
            f"- {row['family']}: objective={row['mean_objective']:.3f}, runtime={row['mean_runtime']:.4f}s, "
            f"scenario_wins={row['scenario_wins']}, scenario_ties={row['scenario_ties']}"
        )
    return "\n".join(lines)


def render_findings(report: EvaluationReport, planners: tuple[PlannerSpec, ...]) -> str:
    lines = []
    aggregates = report.per_algorithm_summary
    if not aggregates:
        return ""
    best_feasibility = max(aggregates.items(), key=lambda item: item[1]["feasibility_rate"])[0]
    best_runtime = min(aggregates.items(), key=lambda item: item[1]["avg_runtime"])[0]
    best_quality = max(aggregates.items(), key=lambda item: item[1]["avg_objective_score"])[0]
    best_completion = min(aggregates.items(), key=lambda item: item[1]["avg_semesters_to_completion"])[0]
    lines.append("Class Project Findings Summary")
    lines.append(f"- Best aggregate feasibility: {best_feasibility}")
    lines.append(f"- Best aggregate runtime: {best_runtime}")
    lines.append(f"- Best aggregate objective quality: {best_quality}")
    lines.append(f"- Fastest average completion: {best_completion}")
    lines.append("- Evaluation note: confidence intervals are computed across scenario-level means and should be interpreted as benchmark-level evidence, not population-level inference from independent institutions.")
    for row in _family_summary_rows(report, planners):
        lines.append(
            f"- Family {row['family']}: objective={row['mean_objective']:.3f}, runtime={row['mean_runtime']:.4f}s, "
            f"scenario_wins={row['scenario_wins']}, scenario_ties={row['scenario_ties']}"
        )
    for planner in planners:
        metrics = aggregates.get(planner.name, {})
        if not metrics:
            continue
        lines.append(
            f"- {planner.name}: feasibility={metrics['feasibility_rate']:.3f}, objective={metrics['avg_objective_score']:.3f}, "
            f"runtime={metrics['avg_runtime']:.4f}s, semesters={metrics['avg_semesters_to_completion']:.3f}"
        )
    return "\n".join(lines)


def render_results_interpretation(report: EvaluationReport, planners: tuple[PlannerSpec, ...]) -> str:
    aggregates = report.per_algorithm_summary
    win_counts = _win_counts(report)
    lines = []
    lines.append("Results Interpretation")
    lines.append("The revised experiment suite creates measurable separation across scheduling approach families.")
    if aggregates:
        best_objective = max(aggregates.items(), key=lambda item: item[1]["avg_objective_score"])[0]
        fastest = min(aggregates.items(), key=lambda item: item[1]["avg_runtime"])[0]
        lines.append(f"The strongest average objective quality in the current run is achieved by {best_objective}, while {fastest} remains the fastest method by runtime.")
    lines.append("Greedy remains a defensible transparent baseline, but it loses objective quality on the denser tradeoff scenarios where section choice, campus-day clustering, and gap penalties interact.")
    lines.append("MILP behaves as a distinct exact baseline: it often returns structured solutions quickly, but its weighted formulation can prefer shorter completion patterns that are not always the highest-scoring soft-preference schedules.")
    lines.append("The stochastic search family still clusters on many high-choice scenarios because the methods share the same candidate representation and decoder; the strongest current evidence is at the approach-family level rather than between every individual metaheuristic.")
    lines.append("For the CIS 605 final report, the most defensible comparison is the triangulation of aggregate objective score, scenario-level win/tie counts, family-level summaries, and confidence intervals rather than a single average table.")
    for planner in planners:
        if planner.name in win_counts and win_counts[planner.name] > 0:
            lines.append(f"{planner.name} is the best-scoring representative algorithm on {win_counts[planner.name]} scenarios.")
    return "\n".join(lines)


def render_limitations() -> str:
    lines = []
    lines.append("Limitations")
    lines.append("The workbook contains a narrow CS-focused offering set with limited natural section diversity, so several discriminating scenarios rely on documented synthetic augmentation of workbook-derived courses.")
    lines.append("Prerequisites are assumed rather than encoded in the workbook itself.")
    lines.append("Several stochastic metaheuristics still cluster on average quality because they share the same underlying candidate encoding and decoder, even after the final refinement pass.")
    lines.append("The MILP model is a restricted student-planning formulation rather than a full institutional timetabling model.")
    lines.append("The current evidence is strongest for comparing greedy, MILP, and the broader metaheuristic family, and weaker for claiming strong differences among all population-based methods.")
    return "\n".join(lines)


def _write_experiment_results_csv(report: EvaluationReport, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "algorithm", "trial_index", "feasible", "objective_score", "soft_score", "runtime_seconds", "semesters_to_completion", "unmet_requirements", "hard_violations", "credits_per_semester"])
        for trial in report.per_trial:
            writer.writerow(
                [
                    trial.case_id,
                    trial.algorithm,
                    trial.trial_index,
                    trial.result.constraint_result.feasible,
                    trial.result.metrics.get("objective_score", ""),
                    trial.result.constraint_result.soft_score,
                    trial.result.runtime_seconds,
                    trial.result.metrics.get("semesters_to_completion", ""),
                    trial.result.metrics.get("unmet_requirements", ""),
                    trial.result.metrics.get("hard_violations", ""),
                    trial.result.metrics.get("credits_per_semester", ""),
                ]
            )


def _write_algorithm_summary_csv(report: EvaluationReport, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        headers = ["algorithm"] + list(next(iter(report.per_algorithm_summary.values())).keys()) if report.per_algorithm_summary else ["algorithm"]
        writer.writerow(headers)
        for algorithm, metrics in sorted(report.per_algorithm_summary.items()):
            writer.writerow([algorithm] + [metrics[key] for key in headers[1:]])


def _write_scenario_summary_csv(report: EvaluationReport, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if not report.per_scenario_summary:
            writer.writerow(["case_id"])
            return
        headers = list(report.per_scenario_summary[0].keys())
        writer.writerow(headers)
        for row in report.per_scenario_summary:
            writer.writerow([row.get(header, "") for header in headers])


def _write_scenario_algorithm_summary_csv(report: EvaluationReport, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        rows = list(report.per_case_algorithm)
        if not rows:
            writer.writerow(["case_id", "algorithm"])
            return
        headers = ["case_id", "algorithm"] + list(rows[0].metrics.keys())
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row.case_id, row.algorithm] + [row.metrics.get(header, "") for header in headers[2:]])


def _write_class_project_summary_csv(report: EvaluationReport, path: Path) -> None:
    win_counts = _win_counts(report)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["algorithm", "feasibility_rate", "mean_objective", "mean_runtime", "mean_unmet_requirements", "where_performs_best"])
        for algorithm, metrics in sorted(report.per_algorithm_summary.items()):
            writer.writerow(
                [
                    algorithm,
                    metrics["feasibility_rate"],
                    metrics["avg_objective_score"],
                    metrics["avg_runtime"],
                    metrics["avg_unmet_requirements"],
                    _best_case_tags(report, algorithm, win_counts.get(algorithm, 0)),
                ]
            )


def _write_stochastic_stability_csv(report: EvaluationReport, planners: tuple[PlannerSpec, ...], path: Path) -> None:
    stochastic_names = {planner.name for planner in planners if planner.stochastic}
    rows = [row for row in report.per_case_algorithm if row.algorithm in stochastic_names]
    grouped: dict[str, list] = {}
    for row in rows:
        grouped.setdefault(row.algorithm, []).append(row)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["algorithm", "mean_objective", "mean_objective_variance", "mean_runtime", "mean_runtime_variance"])
        for algorithm, values in sorted(grouped.items()):
            objective_vars = [float(row.metrics.get("objective_score_std", 0.0)) ** 2 for row in values]
            runtime_vars = [float(row.metrics.get("runtime_std", 0.0)) ** 2 for row in values]
            mean_objective = sum(float(row.metrics.get("mean_objective_score", 0.0)) for row in values) / len(values)
            mean_runtime = sum(float(row.metrics.get("mean_runtime", 0.0)) for row in values) / len(values)
            writer.writerow(
                [
                    algorithm,
                    mean_objective,
                    sum(objective_vars) / len(objective_vars) if objective_vars else 0.0,
                    mean_runtime,
                    sum(runtime_vars) / len(runtime_vars) if runtime_vars else 0.0,
                ]
            )


def _write_statistical_summary_csv(report: EvaluationReport, path: Path) -> None:
    rows = _statistical_summary_rows(report)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "algorithm",
                "case_count",
                "mean_objective",
                "objective_std",
                "objective_ci95_low",
                "objective_ci95_high",
                "mean_runtime",
                "runtime_std",
                "feasibility_rate",
                "unique_scenario_wins",
                "tied_best_scenarios",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def _write_pairwise_comparison_csv(report: EvaluationReport, path: Path) -> None:
    rows = _pairwise_comparison_rows(report)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "left",
                "right",
                "left_wins",
                "right_wins",
                "ties",
                "mean_objective_delta_left_minus_right",
                "mean_feasibility_delta_left_minus_right",
                "mean_runtime_delta_left_minus_right",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def _write_family_summary_csv(report: EvaluationReport, planners: tuple[PlannerSpec, ...], path: Path) -> None:
    rows = _family_summary_rows(report, planners)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "family",
                "algorithms",
                "mean_feasibility_rate",
                "mean_objective",
                "objective_ci95_low",
                "objective_ci95_high",
                "mean_runtime",
                "mean_unmet_requirements",
                "scenario_wins",
                "scenario_ties",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def _write_demo_results(report: EvaluationReport, cases: tuple[ScenarioCase, ...], planners: tuple[PlannerSpec, ...], path: Path, workbook_context) -> None:
    path.write_text(render_demo_results(report, cases, planners, workbook_context), encoding="utf-8")


def _write_findings(report: EvaluationReport, planners: tuple[PlannerSpec, ...], path: Path) -> None:
    path.write_text(render_findings(report, planners), encoding="utf-8")


def _write_results_interpretation(report: EvaluationReport, planners: tuple[PlannerSpec, ...], path: Path) -> None:
    path.write_text(render_results_interpretation(report, planners), encoding="utf-8")


def _write_methodology_notes(report: EvaluationReport, planners: tuple[PlannerSpec, ...], path: Path) -> None:
    path.write_text(render_methodology_notes(report, planners), encoding="utf-8")


def _write_limitations(path: Path) -> None:
    path.write_text(render_limitations(), encoding="utf-8")


def _write_assumptions(cases: tuple[ScenarioCase, ...], planners: tuple[PlannerSpec, ...], path: Path, workbook_context) -> None:
    lines = []
    lines.append("Assumptions")
    lines.extend(f"- {line}" for line in describe_assumptions())
    lines.append("")
    lines.append("Workbook Summary")
    lines.extend(f"- {line}" for line in workbook_summary_lines(workbook_context))
    lines.append("")
    lines.append("Algorithms")
    for planner in planners:
        lines.append(f"- {planner.name}: {planner.origin} | {planner.description}")
    lines.append("")
    lines.append("Scenarios")
    for case in cases:
        lines.append(f"- {case.case_id}: {case.title} | tags={','.join(case.tags)} | trials={case.stochastic_trials}")
    path.write_text("\n".join(lines), encoding="utf-8")


def _win_counts(report: EvaluationReport) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in report.per_scenario_summary:
        algorithm = str(row.get("best_algorithm", ""))
        if not algorithm or algorithm.startswith("tie:"):
            continue
        counts[algorithm] = counts.get(algorithm, 0) + 1
    return counts


def _best_case_tags(report: EvaluationReport, algorithm: str, wins: int) -> str:
    if wins == 0:
        return "No scenario wins in current run"
    tags = []
    for row in report.per_scenario_summary:
        if row.get("best_algorithm") == algorithm:
            tags.append(str(row.get("tags", "")))
    unique = sorted({tag for tag in tags if tag})
    return f"{wins} wins | {'; '.join(unique[:3])}"


def render_methodology_notes(report: EvaluationReport, planners: tuple[PlannerSpec, ...]) -> str:
    lines = []
    lines.append("Methodology and Evaluation Notes")
    lines.append("Use the aggregate algorithm table as a descriptive benchmark summary, not as the only evidence for the results section.")
    lines.append("The statistical summary reports 95% confidence intervals over scenario-level mean objective scores. These intervals describe uncertainty across the constructed benchmark scenarios; they are not a substitute for multi-institution external validation.")
    lines.append("The family-level table is important because several stochastic methods share the same candidate encoding and decoder, which causes persistent ties among GA, micro-GA, firefly, and simulated annealing.")
    lines.append("The strongest defensible claim is that the refined benchmark separates exact optimization, greedy baseline behavior, and the broader metaheuristic family. Claims that one stochastic metaheuristic dominates another should be avoided unless the algorithm implementations are further diversified.")
    family_rows = _family_summary_rows(report, planners)
    if family_rows:
        best_family = max(family_rows, key=lambda row: (row["mean_objective"], row["scenario_wins"]))
        lines.append(f"Best family by mean objective in this run: {best_family['family']} ({best_family['mean_objective']:.3f}).")
    return "\n".join(lines)


def _write_final_report_outline(
    report: EvaluationReport,
    cases: tuple[ScenarioCase, ...],
    planners: tuple[PlannerSpec, ...],
    path: Path,
    workbook_context,
) -> None:
    aggregates = report.per_algorithm_summary
    best_quality = max(aggregates.items(), key=lambda item: item[1]["avg_objective_score"])[0] if aggregates else "n/a"
    fastest = min(aggregates.items(), key=lambda item: item[1]["avg_runtime"])[0] if aggregates else "n/a"
    lines = [
        "# Final Report Outline",
        "",
        "## Title and Team Members",
        "Intelligent Student Course Scheduling Using Heuristic, Metaheuristic, and Exact Optimization Methods.",
        "",
        "## Responsibility of Each Team Member",
        "List each team member and the work completed: data preparation, algorithm implementation, experiment execution, graph creation, report writing, and presentation preparation.",
        "",
        "## Introduction",
        "This project studies how automated scheduling algorithms can build semester-by-semester course plans for an individual computer science student while respecting prerequisites, term availability, time conflicts, and credit limits.",
        "",
        "## Problem Statement",
        "Manual degree planning is difficult when required courses, prerequisites, limited offerings, section times, and student preferences interact. The project asks which algorithmic approach produces the best feasible student schedule under those constraints.",
        "",
        "## Objective",
        "Compare greedy, evolutionary, swarm-inspired, hybrid, simulated annealing, and MILP-based planners using the same workbook-derived scheduling data and scenario suite.",
        "",
        "## Motivation",
        "A student-facing planner can reduce advising friction, expose infeasible plans earlier, and make tradeoffs such as faster graduation versus preferred meeting times explicit.",
        "",
        "## Related Work",
        "Discuss academic course timetabling, degree planning, genetic algorithms, local search, swarm optimization, simulated annealing, and mixed-integer linear programming.",
        "",
        "## Data",
    ]
    lines.extend(f"- {line}" for line in workbook_summary_lines(workbook_context))
    lines.extend(
        [
            "",
            "## Features",
            "- Course identifier, term availability, credit value, prerequisite relationships, section meeting days/times, completed courses, required courses, min/max credits, and student preferences.",
            "",
            "## Methodology",
            "- Preprocess the workbook into normalized course and offering objects.",
            "- Build benchmark scenarios covering golden checks, stress cases, sensitivity cases, high-choice tradeoffs, and full-major planning profiles.",
            "- Run deterministic algorithms once and stochastic algorithms across repeated trials.",
            "- Evaluate feasibility, objective score, soft preference score, runtime, unmet requirements, hard violations, and semesters to completion.",
            "",
            "## Algorithms",
        ]
    )
    lines.extend(f"- {planner.name}: {planner.description}" for planner in planners)
    lines.extend(
        [
            "",
            "## Design of Experiments",
            f"- Scenario count: {len(cases)}",
            "- Deterministic planners are run once per scenario.",
            "- Stochastic planners use the scenario trial count and seeded random configurations for repeatability.",
            "",
            "## Evaluation Metrics",
            "- Feasibility rate, objective score, soft preference score, runtime, unmet requirements, hard violations, semesters to completion, scenario wins/ties, family-level confidence intervals.",
            "",
            "## Results",
            f"- Best mean objective in the current run: {best_quality}.",
            f"- Fastest mean runtime in the current run: {fastest}.",
            "- Use `class_project_summary.csv`, `statistical_summary.csv`, `family_summary.csv`, and the PNGs in `paper_extract/figures` for tables and graphs.",
            "",
            "## Analysis of Results",
            render_results_interpretation(report, planners),
            "",
            "## Conclusion",
            "The system demonstrates that multiple AI/optimization techniques can solve the same student scheduling problem, with different tradeoffs in speed, feasibility, and preference quality.",
            "",
            "## Limitations",
            render_limitations(),
            "",
            "## Future Direction",
            "- Add richer real catalog data, co-requisites, elective groups, advisor overrides, more institutions, and a user interface for interactive schedule comparison.",
            "",
            "## Appendix",
            "- Include selected screenshots, generated figures, source-code excerpts, and run instructions from `source_code_instructions.md`.",
            "",
            "## References",
            "Add references for course timetabling, genetic algorithms, firefly optimization, simulated annealing, and mixed-integer linear programming.",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_presentation_outline(
    report: EvaluationReport,
    cases: tuple[ScenarioCase, ...],
    planners: tuple[PlannerSpec, ...],
    path: Path,
) -> None:
    aggregates = report.per_algorithm_summary
    best_quality = max(aggregates.items(), key=lambda item: item[1]["avg_objective_score"])[0] if aggregates else "n/a"
    fastest = min(aggregates.items(), key=lambda item: item[1]["avg_runtime"])[0] if aggregates else "n/a"
    lines = [
        "# Presentation Outline",
        "",
        "1. Title and team members",
        "2. Team responsibilities",
        "3. Specific aims and overview",
        "4. Data source and feature examples",
        "5. Scheduling constraints and student preferences",
        "6. Methodology diagram: workbook -> normalized data -> scenarios -> algorithms -> evaluation",
        "7. Algorithms compared",
    ]
    lines.extend(f"   - {planner.name}" for planner in planners)
    lines.extend(
        [
            "8. Experiment design",
            f"   - {len(cases)} scenarios with deterministic and repeated stochastic trials",
            "9. Results graphs",
            "   - Objective/runtime tradeoff bubble chart",
            "   - Scenario winner counts",
            "   - Objective heatmap by scenario and algorithm",
            "   - Family confidence interval chart",
            "10. Key findings",
            f"   - Best mean objective: {best_quality}",
            f"   - Fastest runtime: {fastest}",
            "11. Limitations",
            "12. Future work",
            "13. References",
            "14. Q&A and code run-through",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_source_code_instructions(path: Path) -> None:
    lines = [
        "# Source Code Instructions",
        "",
        "## Requirements",
        "- Python 3.10 or newer",
        "- Packages listed in `requirements.txt`",
        "",
        "## Install",
        "```bash",
        "pip install -r requirements.txt",
        "```",
        "",
        "## Run the Experiment",
        "```bash",
        "python main.py",
        "```",
        "",
        "## Generate Figures",
        "```bash",
        "python paper_extract/plot_paper_figures.py",
        "```",
        "",
        "## Run Tests",
        "```bash",
        "python -m unittest tests.test_planner",
        "```",
        "",
        "## Main Outputs",
        "- `class_project_summary.csv`",
        "- `class_project_findings_summary.txt`",
        "- `final_report_outline.md`",
        "- `presentation_outline.md`",
        "- `source_code_instructions.md`",
        "- `paper_extract/figures/*.png`",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _statistical_summary_rows(report: EvaluationReport) -> list[dict[str, float | str | int]]:
    wins = _win_counts(report)
    tied_counts = _tied_best_counts(report)
    grouped: dict[str, list] = {}
    for row in report.per_case_algorithm:
        grouped.setdefault(row.algorithm, []).append(row)

    rows = []
    for algorithm, values in sorted(grouped.items()):
        objectives = [float(row.metrics["mean_objective_score"]) for row in values]
        runtimes = [float(row.metrics["mean_runtime"]) for row in values]
        feasibility = [float(row.metrics["feasibility_rate"]) for row in values]
        objective_mean = _mean(objectives)
        objective_std = _sample_std(objectives)
        half_width = _ci95_half_width(objectives)
        rows.append(
            {
                "algorithm": algorithm,
                "case_count": len(values),
                "mean_objective": objective_mean,
                "objective_std": objective_std,
                "objective_ci95_low": objective_mean - half_width,
                "objective_ci95_high": objective_mean + half_width,
                "mean_runtime": _mean(runtimes),
                "runtime_std": _sample_std(runtimes),
                "feasibility_rate": _mean(feasibility),
                "unique_scenario_wins": wins.get(algorithm, 0),
                "tied_best_scenarios": tied_counts.get(algorithm, 0),
            }
        )
    return rows


def _pairwise_comparison_rows(report: EvaluationReport) -> list[dict[str, float | str | int]]:
    by_case: dict[str, dict[str, object]] = {}
    for row in report.per_case_algorithm:
        by_case.setdefault(row.case_id, {})[row.algorithm] = row

    rows = []
    for pair in report.pairwise_summary:
        left = str(pair["left"])
        right = str(pair["right"])
        objective_deltas = []
        feasibility_deltas = []
        runtime_deltas = []
        for case_rows in by_case.values():
            if left not in case_rows or right not in case_rows:
                continue
            left_row = case_rows[left]
            right_row = case_rows[right]
            objective_deltas.append(float(left_row.metrics["mean_objective_score"]) - float(right_row.metrics["mean_objective_score"]))
            feasibility_deltas.append(float(left_row.metrics["feasibility_rate"]) - float(right_row.metrics["feasibility_rate"]))
            runtime_deltas.append(float(left_row.metrics["mean_runtime"]) - float(right_row.metrics["mean_runtime"]))
        rows.append(
            {
                "left": left,
                "right": right,
                "left_wins": pair["left_wins"],
                "right_wins": pair["right_wins"],
                "ties": pair["ties"],
                "mean_objective_delta_left_minus_right": _mean(objective_deltas),
                "mean_feasibility_delta_left_minus_right": _mean(feasibility_deltas),
                "mean_runtime_delta_left_minus_right": _mean(runtime_deltas),
            }
        )
    return rows


def _family_summary_rows(report: EvaluationReport, planners: tuple[PlannerSpec, ...]) -> list[dict[str, float | str | int]]:
    family_lookup = {planner.name: _planner_family(planner) for planner in planners}
    family_algorithms: dict[str, set[str]] = {}
    for planner in planners:
        family_algorithms.setdefault(family_lookup[planner.name], set()).add(planner.name)

    by_case_family: dict[str, dict[str, list]] = {}
    for row in report.per_case_algorithm:
        family = family_lookup.get(row.algorithm, "other")
        by_case_family.setdefault(row.case_id, {}).setdefault(family, []).append(row)

    family_representatives: dict[str, list] = {family: [] for family in family_algorithms}
    scenario_wins = {family: 0 for family in family_algorithms}
    scenario_ties = {family: 0 for family in family_algorithms}
    for family_rows in by_case_family.values():
        best_by_family = {}
        for family, rows in family_rows.items():
            best_by_family[family] = max(rows, key=lambda row: (float(row.metrics["feasibility_rate"]), float(row.metrics["mean_objective_score"])))
            family_representatives.setdefault(family, []).append(best_by_family[family])
        if not best_by_family:
            continue
        best_score = max((float(row.metrics["feasibility_rate"]), float(row.metrics["mean_objective_score"])) for row in best_by_family.values())
        winners = [family for family, row in best_by_family.items() if (float(row.metrics["feasibility_rate"]), float(row.metrics["mean_objective_score"])) == best_score]
        if len(winners) == 1:
            scenario_wins[winners[0]] = scenario_wins.get(winners[0], 0) + 1
        else:
            for family in winners:
                scenario_ties[family] = scenario_ties.get(family, 0) + 1

    rows = []
    for family, values in sorted(family_representatives.items()):
        if not values:
            continue
        objectives = [float(row.metrics["mean_objective_score"]) for row in values]
        objective_mean = _mean(objectives)
        half_width = _ci95_half_width(objectives)
        rows.append(
            {
                "family": family,
                "algorithms": ",".join(sorted(family_algorithms.get(family, set()))),
                "mean_feasibility_rate": _mean(float(row.metrics["feasibility_rate"]) for row in values),
                "mean_objective": objective_mean,
                "objective_ci95_low": objective_mean - half_width,
                "objective_ci95_high": objective_mean + half_width,
                "mean_runtime": _mean(float(row.metrics["mean_runtime"]) for row in values),
                "mean_unmet_requirements": _mean(float(row.metrics["mean_unmet_requirements"]) for row in values),
                "scenario_wins": scenario_wins.get(family, 0),
                "scenario_ties": scenario_ties.get(family, 0),
            }
        )
    return rows


def _planner_family(planner: PlannerSpec) -> str:
    if planner.name == "milp":
        return "exact_milp"
    if planner.name == "greedy":
        return "deterministic_greedy"
    return "metaheuristic_shared_decoder"


def _tied_best_counts(report: EvaluationReport) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in report.per_scenario_summary:
        label = str(row.get("best_algorithm", ""))
        if not label.startswith("tie:"):
            continue
        for algorithm in label.removeprefix("tie:").split(","):
            counts[algorithm] = counts.get(algorithm, 0) + 1
    return counts


def _mean(values) -> float:
    values = list(values)
    return mean(values) if values else 0.0


def _sample_std(values) -> float:
    values = list(values)
    if len(values) < 2:
        return 0.0
    return pstdev(values) * sqrt(len(values) / (len(values) - 1))


def _ci95_half_width(values) -> float:
    values = list(values)
    if len(values) < 2:
        return 0.0
    return 1.96 * _sample_std(values) / sqrt(len(values))
