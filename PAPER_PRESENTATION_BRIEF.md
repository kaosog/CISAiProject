# Paper and Presentation Brief

## Current Project State

The repo is current as of the latest run on May 3, 2026. The experiment pipeline has been rerun, the CSV outputs were regenerated, and the six current figures in `paper_extract/figures/` match the latest root-level CSV files.

The source-code zip is `Pelikan_Project_Spring2026.zip`. It is a source-focused package containing the runnable code, tests, workbook, requirements, run instructions, figure script, and current figures. It does not include the larger report-writing notes, so the paper/presentation agent should use the full repo context, not only the zip.

## Assignment Requirements To Cover

The report should be 8-10 pages and include:

- title and team members
- responsibility of each team member
- introduction
- problem statement
- objective
- motivation
- related work
- data source and format
- data example
- features
- methodology and preprocessing
- algorithms/classifiers
- experiment design with training/testing or evaluation split explanation
- evaluation metrics
- results with tables and graphs
- analysis of results
- conclusion
- limitations and unresolved issues
- future direction
- appendix with snapshots or other supporting material
- references

The presentation should be about 10 minutes plus Q&A and include title/team, responsibilities, aims, data, features, methodology figures, experiments/results tables or graphs, conclusions, and references.

## Authoritative Files

- `README.md`: project overview and run instructions.
- `source_code_instructions.md`: concise source-code execution instructions.
- `final_report_outline.md`: report structure matched to the assignment.
- `presentation_outline.md`: presentation structure matched to the assignment.
- `class_project_findings_summary.txt`: short current findings.
- `results_interpretation.txt`: concise results-analysis draft.
- `methodology_and_evaluation_notes.txt`: methodology notes.
- `limitations.txt`: limitations section draft.
- `assumptions_and_parameters.txt`: assumptions, workbook notes, scenario list, and algorithm settings.
- `paper_extract/01_study_overview.md`: project overview for writing.
- `paper_extract/02_methods_and_experimental_setup.md`: methods and experiment setup.
- `paper_extract/03_results_summary.md`: current result narrative.
- `paper_extract/04_results_interpretation.md`: interpretation.
- `paper_extract/05_limitations_and_threats.md`: limitations and threats.
- `paper_extract/06_figures_and_tables.md`: figure/table guide.

## Authoritative Data Tables

- `experiment_results.csv`: per-trial results.
- `per_algorithm_summary.csv`: aggregate algorithm metrics.
- `per_scenario_summary.csv`: best algorithm per scenario.
- `scenario_algorithm_summary.csv`: per-scenario, per-algorithm metrics.
- `stochastic_stability_summary.csv`: stochastic objective/runtime variance.
- `statistical_summary.csv`: confidence intervals and scenario wins.
- `pairwise_comparison.csv`: algorithm-vs-algorithm comparisons.
- `family_summary.csv`: deterministic greedy vs exact MILP vs metaheuristic family.
- `class_project_summary.csv`: concise report table.

## Current Experiment Facts

- Scenario count: 28.
- Algorithm count: 7.
- Scenario-algorithm rows: 196.
- Trial rows: 826.
- Current figures: 6.
- Fastest algorithm: `greedy`.
- Best mean objective by a small margin: `genetic_algorithm`.
- Best family-level result: `metaheuristic_shared_decoder`.
- Most defensible high-level comparison: greedy baseline vs exact MILP vs the broader metaheuristic family.

Aggregate current results:

| Algorithm | Feasibility | Mean Objective | Mean Runtime | Mean Unmet Requirements |
| --- | ---: | ---: | ---: | ---: |
| genetic_algorithm | 0.571 | 923.778 | 0.3263 | 0.679 |
| firefly | 0.571 | 923.777 | 0.4596 | 0.679 |
| micro_ga | 0.571 | 923.637 | 0.0253 | 0.679 |
| simulated_annealing | 0.571 | 923.623 | 0.0248 | 0.679 |
| hybrid | 0.571 | 923.518 | 0.0055 | 0.679 |
| milp | 0.536 | 888.303 | 0.0249 | 0.714 |
| greedy | 0.536 | 863.337 | 0.0001 | 0.750 |

## Current Figures

Use these PNGs from `paper_extract/figures/`:

- `figure_1_objective_runtime_feasibility.png`
- `figure_2_scenario_winner_counts.png`
- `figure_3_completion_vs_unmet_requirements.png`
- `figure_4_family_confidence_intervals.png`
- `figure_5_scenario_objective_heatmap.png`
- `figure_6_stochastic_variance_profile.png`

## Suggested Paper Framing

Frame the project as a student-centered course scheduling and degree-planning comparison. The problem is not university-wide timetabling. The system creates semester-by-semester plans for one student under prerequisites, term availability, time conflicts, credit limits, and preferences.

The strongest claim is that the benchmark separates:

- transparent fast greedy behavior
- exact MILP behavior
- broader stochastic/metaheuristic search behavior

Do not claim that every individual stochastic method is clearly superior or meaningfully different. Genetic algorithm, micro-GA, firefly, simulated annealing, and hybrid methods still cluster because they share candidate representation and decoding logic.

## Suggested Presentation Flow

1. Problem and motivation.
2. Data source and extracted features.
3. Hard constraints and soft preferences.
4. Algorithm set.
5. Experiment design and scenario suite.
6. Key graphs.
7. Main findings.
8. Limitations.
9. Future work.
10. Short code-run explanation for Q&A.

## Items Still Needing Human Input

- Team member names.
- Responsibility of each team member.
- Course references/citations for algorithms and scheduling literature.
- Any screenshots wanted in the appendix.
- Final PDF formatting.
- Final PPTX styling and speaker notes.

## Reproduction Commands

Install:

```bash
pip install -r requirements.txt
```

Run experiment:

```bash
python main.py
```

Generate figures:

```bash
python paper_extract/plot_paper_figures.py
```

Run tests:

```bash
python -m unittest tests.test_planner
```

## Cautions For The Next Agent

- Use the latest CSV files at the repo root as the source of truth.
- Do not quote stale values from memory.
- Explain synthetic scenario variants honestly as documented experimental variants derived from workbook courses.
- Phrase full-major coverage as CSCI-only; non-CSCI math, science, and breadth requirements are outside scope.
- Emphasize runtime-quality tradeoffs and scenario-level interpretation, not only aggregate averages.
