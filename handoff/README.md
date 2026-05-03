# CIS 605 Final Project: Intelligent Student Course Scheduling

This project compares several AI and optimization methods for building a semester-by-semester course plan for one computer science student. It uses a real workbook of course offerings, explicit prerequisite assumptions, student preferences, and a benchmark scenario suite to evaluate how different algorithms handle the same scheduling problem.

The project is adapted for the CIS 605 Spring 2026 final project deliverables: source code, run instructions, report material, presentation outline, tables, graphs, limitations, and future work.

## What The System Does

Given:

- required courses
- completed courses
- prerequisite relationships
- term availability
- section meeting times
- semester credit limits
- student preferences

the program generates candidate degree plans, checks hard constraints, scores soft preferences, and exports comparison results.

## Data

Primary input:

- `Schedule_Data_updated_v3.xlsx`

Workbook interpretation:

- `Enrollment Report` is normalized into section-level course offerings.
- `Required CS Split` is used as the core requirement seed and as a fallback source for placeholder offerings.
- The workbook does not contain prerequisite rules, so prerequisites are declared in `planner/config.py`.

Some scenarios add documented synthetic variants of workbook-derived offerings so the algorithms face stronger tradeoffs. Those variants are used for experiment design only; they are not presented as new real catalog records.

## Algorithms Compared

- `greedy`: deterministic prerequisite-first baseline
- `genetic_algorithm`: population-based evolutionary search
- `micro_ga`: smaller restart-based genetic algorithm
- `firefly`: swarm-inspired search
- `milp`: exact mixed-integer linear programming planner using PuLP
- `hybrid`: greedy-seeded local search refinement
- `simulated_annealing`: additional stochastic baseline

## Project Structure

- `main.py`: runs the full experiment pipeline
- `planner/config.py`: assumptions, objective weights, algorithm parameters
- `planner/data_loader.py`: workbook parsing and normalization
- `planner/scenarios.py`: golden, stress, sensitivity, high-choice, and full-major cases
- `planner/evaluation.py`: experiment aggregation and comparisons
- `planner/report_generator.py`: CSV, text, report-outline, and presentation-outline exports
- `paper_extract/plot_paper_figures.py`: generates the revised class-project figures
- `tests/test_planner.py`: integration and export tests
- `assignment/`: rubric and final project guideline files

## Requirements

Install dependencies:

```bash
pip install -r requirements.txt
```

Main packages:

- `pandas`
- `openpyxl`
- `pulp`
- `matplotlib`

## How To Run

Run the full experiment suite:

```bash
python main.py
```

Generate graphs:

```bash
python paper_extract/plot_paper_figures.py
```

Run tests:

```bash
python -m unittest tests.test_planner
```

## Generated Outputs

Running `main.py` produces:

- `experiment_results.csv`: per-trial results
- `per_algorithm_summary.csv`: aggregate algorithm metrics
- `per_scenario_summary.csv`: best-per-scenario summary
- `scenario_algorithm_summary.csv`: per-scenario per-algorithm means and variances
- `stochastic_stability_summary.csv`: stability table for stochastic methods
- `statistical_summary.csv`: confidence intervals and scenario win counts
- `pairwise_comparison.csv`: algorithm-vs-algorithm comparisons
- `family_summary.csv`: grouped comparison of greedy, exact MILP, and metaheuristics
- `class_project_summary.csv`: concise table for the final report
- `class_project_findings_summary.txt`: short findings summary
- `results_interpretation.txt`: results-analysis draft
- `methodology_and_evaluation_notes.txt`: methodology notes for the report
- `limitations.txt`: limitations section draft
- `assumptions_and_parameters.txt`: assumptions and settings
- `final_report_outline.md`: final report structure matched to the assignment
- `presentation_outline.md`: 10-minute presentation structure
- `source_code_instructions.md`: instructions for the zipped source-code deliverable

Running the figure script writes PNG graphs to `paper_extract/figures/`.

## Final Report Sections Covered

The generated `final_report_outline.md` covers the required assignment sections:

- title and team members
- responsibility of each team member
- introduction
- problem statement
- objective
- motivation
- related work
- data source, format, example, and features
- methodology and preprocessing
- algorithms
- experiment design
- evaluation metrics
- results with tables/graphs
- analysis
- conclusion
- limitations
- unresolved issues
- future direction
- appendix and references

## Known Limitations

- The workbook is narrow and does not provide a rich multi-year catalog with many natural section alternatives.
- Several discriminating scenarios rely on documented synthetic variants of workbook offerings.
- Prerequisites are assumed rather than encoded directly in the workbook.
- The MILP model is a restricted student-planning formulation, not a complete institution-wide timetabling model.
- The strongest evidence is at the approach-family level: greedy baseline, exact MILP, and the broader metaheuristic family.
