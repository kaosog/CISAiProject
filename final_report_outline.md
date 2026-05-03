# Final Report Outline

## Title and Team Members
Intelligent Student Course Scheduling Using Heuristic, Metaheuristic, and Exact Optimization Methods.

## Responsibility of Each Team Member
List each team member and the work completed: data preparation, algorithm implementation, experiment execution, graph creation, report writing, and presentation preparation.

## Introduction
This project studies how automated scheduling algorithms can build semester-by-semester course plans for an individual computer science student while respecting prerequisites, term availability, time conflicts, and credit limits.

## Problem Statement
Manual degree planning is difficult when required courses, prerequisites, limited offerings, section times, and student preferences interact. The project asks which algorithmic approach produces the best feasible student schedule under those constraints.

## Objective
Compare greedy, evolutionary, swarm-inspired, hybrid, simulated annealing, and MILP-based planners using the same workbook-derived scheduling data and scenario suite.

## Motivation
A student-facing planner can reduce advising friction, expose infeasible plans earlier, and make tradeoffs such as faster graduation versus preferred meeting times explicit.

## Related Work
Discuss academic course timetabling, degree planning, genetic algorithms, local search, swarm optimization, simulated annealing, and mixed-integer linear programming.

## Data
- Sheets: Enrollment Report, Required CS Split
- Enrollment Report: 1806 rows x 15 cols | headers: subject, number, section, title, time_begin, time_end, days, date_begin, date_end, credit, enrolled
- Required CS Split: 15 rows x 10 cols | headers: Subject, Nbr, Title, Credits, Found in Original Schedule, Assigned Term, Meeting Days, Time Begin, Time End, Notes
- Enrollment Report uses a multi-row visual header; normalized section data begins at row 10 in the workbook.
- Required CS Split includes placeholder fall offerings for some required courses that were absent in the original report.
- Prerequisites are not present in the workbook and are supplied in planner.config.DEFAULT_PREREQUISITES.

## Features
- Course identifier, term availability, credit value, prerequisite relationships, section meeting days/times, completed courses, required courses, min/max credits, and student preferences.

## Methodology
- Preprocess the workbook into normalized course and offering objects.
- Build benchmark scenarios covering golden checks, stress cases, sensitivity cases, high-choice tradeoffs, and full-major planning profiles.
- Run deterministic algorithms once and stochastic algorithms across repeated trials.
- Evaluate feasibility, objective score, soft preference score, runtime, unmet requirements, hard violations, and semesters to completion.

## Algorithms
- greedy: Deterministic prerequisite-first rule-based planner.
- genetic_algorithm: Standard population GA with crossover and mutation.
- micro_ga: Small-population GA with restart behavior.
- firefly: Firefly-style movement toward brighter candidate schedules.
- milp: PuLP MILP with hard constraints modeled explicitly.
- hybrid: Greedy-seeded local search refinement.
- simulated_annealing: Simulated annealing over the shared candidate representation.

## Design of Experiments
- Scenario count: 28
- Deterministic planners are run once per scenario.
- Stochastic planners use the scenario trial count and seeded random configurations for repeatability.

## Evaluation Metrics
- Feasibility rate, objective score, soft preference score, runtime, unmet requirements, hard violations, semesters to completion, scenario wins/ties, family-level confidence intervals.

## Results
- Best mean objective in the current run: genetic_algorithm.
- Fastest mean runtime in the current run: greedy.
- Use `class_project_summary.csv`, `statistical_summary.csv`, `family_summary.csv`, and the PNGs in `paper_extract/figures` for tables and graphs.

## Analysis of Results
Results Interpretation
The revised experiment suite creates measurable separation across scheduling approach families.
The strongest average objective quality in the current run is achieved by genetic_algorithm, while greedy remains the fastest method by runtime.
Greedy remains a defensible transparent baseline, but it loses objective quality on the denser tradeoff scenarios where section choice, campus-day clustering, and gap penalties interact.
MILP behaves as a distinct exact baseline: it often returns structured solutions quickly, but its weighted formulation can prefer shorter completion patterns that are not always the highest-scoring soft-preference schedules.
The stochastic search family still clusters on many high-choice scenarios because the methods share the same candidate representation and decoder; the strongest current evidence is at the approach-family level rather than between every individual metaheuristic.
For the CIS 605 final report, the most defensible comparison is the triangulation of aggregate objective score, scenario-level win/tie counts, family-level summaries, and confidence intervals rather than a single average table.
genetic_algorithm is the best-scoring representative algorithm on 2 scenarios.
milp is the best-scoring representative algorithm on 2 scenarios.

## Conclusion
The system demonstrates that multiple AI/optimization techniques can solve the same student scheduling problem, with different tradeoffs in speed, feasibility, and preference quality.

## Limitations
Limitations
The workbook contains a narrow CS-focused offering set with limited natural section diversity, so several discriminating scenarios rely on documented synthetic augmentation of workbook-derived courses.
Prerequisites are assumed rather than encoded in the workbook itself.
Several stochastic metaheuristics still cluster on average quality because they share the same underlying candidate encoding and decoder, even after the final refinement pass.
The MILP model is a restricted student-planning formulation rather than a full institutional timetabling model.
The current evidence is strongest for comparing greedy, MILP, and the broader metaheuristic family, and weaker for claiming strong differences among all population-based methods.

## Future Direction
- Add richer real catalog data, co-requisites, elective groups, advisor overrides, more institutions, and a user interface for interactive schedule comparison.

## Appendix
- Include selected screenshots, generated figures, source-code excerpts, and run instructions from `source_code_instructions.md`.

## References
Add references for course timetabling, genetic algorithms, firefly optimization, simulated annealing, and mixed-integer linear programming.