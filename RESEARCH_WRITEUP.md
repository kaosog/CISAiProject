# Research-Grade Student Scheduling Experiment

## Problem Formulation

This system solves a student-centered degree-planning problem. Given a set of required courses, completed courses, prerequisite relationships, term availability, section meeting times, credit limits, and personal preferences, it builds semester-by-semester schedules for one student. The goal is not to construct a campus-wide timetable. The goal is to compare algorithmic methods for producing valid and useful individual degree plans.

## Workbook Summary

- `Enrollment Report` is the section-level source. It has a multi-row visual header, and normalized data begins at workbook row 10.
- `Required CS Split` is the prototype requirement seed. It also contributes placeholder offerings when a required course is not present in the enrollment report for a needed term.
- The workbook does not encode prerequisites, so prerequisite assumptions are declared explicitly in configuration.

## Hard Constraints

- prerequisites must be completed in a prior semester
- a course can only be scheduled in a term where an offering exists
- no overlapping section meetings are allowed in the same semester
- per-semester credit limits must be respected
- the same course cannot be scheduled twice
- only remaining required courses are scheduled unless a scenario explicitly says otherwise

## Soft Constraints

- preferred time of day
- fewer days on campus
- fewer gaps between classes
- fewer classes per day
- compact schedules
- balanced workload
- faster graduation
- avoiding Friday classes
- preferred days
- avoiding specific days
- maintaining full-time progress when requested

## Algorithm Set

Literature-inspired:

- Greedy baseline
- Standard genetic algorithm
- Micro genetic algorithm
- Firefly algorithm
- MILP planner using PuLP
- Hybrid greedy-seeded local search

Additional comparison method beyond the literature set:

- Simulated annealing

## Why Each Algorithm Was Chosen

- Greedy gives a transparent baseline for discussion and ablation.
- Standard GA represents a flexible evolutionary planner for mixed hard and soft constraints.
- Micro-GA tests whether a smaller, restart-based evolutionary method changes runtime-quality tradeoffs.
- Firefly provides a different population metaheuristic based on attraction to brighter solutions.
- MILP provides an exact optimization baseline on the restricted student-planning formulation.
- The hybrid planner tests whether a simple constructive baseline plus refinement can outperform plain greedy.
- Simulated annealing is a practical extra baseline for non-convex schedule search without a population.

## Experimental Design

- The scenario suite includes 28 cases spanning golden cases, tradeoff cases, stress cases, sensitivity cases, discriminating high-choice cases, and full CSCI major profiles.
- Several scenarios add documented section and term variants derived from workbook courses to create real choice structure.
- Stochastic algorithms are run repeatedly.
- Results are exported at both trial level and aggregate level.
- Preference weights are scenario-specific, which exposes sensitivity and tradeoff behavior.

## Main Findings from the Current Run

- Greedy remains the fastest method by a large margin.
- Greedy loses objective quality to the stronger search methods on the tradeoff-heavy scenarios, especially `G7`, `G8`, `S3`, and `S4`.
- MILP behaves differently from the heuristic family on the speed-versus-preference scenarios because it sometimes prefers a shorter but less preference-aligned completion plan.
- The evolutionary and annealing methods currently cluster together on many cases because they share the same candidate representation and repair logic.
- The strongest experimental separation is currently between greedy, MILP, and the metaheuristic family rather than among all metaheuristics.

## Limitations

- The workbook is narrow and does not provide a rich real catalog with many naturally occurring alternative sections.
- Several discriminating scenarios rely on documented synthetic variants of workbook offerings.
- The exact planner optimizes a restricted MILP formulation and does not model every possible academic policy.
- The metaheuristics still tie on many cases, which means the evidence is stronger across approach families than within the metaheuristic family.

## Future Directions

- Add richer course data with more real section choice and multi-term availability.
- Add co-requisites, elective choice sets, and catalog-year rules.
- Improve the hybrid method with MILP-based repair or neighborhood optimization.
- Add deeper stability analysis for firefly, micro-GA, and simulated annealing.

## Direct Answers

- Which algorithms were implemented from the literature?
  Greedy baseline, standard GA, micro-GA, firefly, MILP, and a hybrid greedy-seeded local search.

- Which additional algorithms were added beyond the literature?
  Simulated annealing was added as an extra comparison baseline.

- Which algorithms performed best under which conditions?
  Greedy performed best on runtime. The metaheuristic family generally performed best on the richer preference-tradeoff scenarios. MILP produced distinct solutions on structured cases where explicit optimization over offerings and terms mattered.

- Is the current evidence strong enough for a final project comparison section?
  Yes. It is usable for the report's comparison section, but the within-family separation among the metaheuristics is still weaker than ideal. The evidence is strongest for comparing greedy, MILP, and the broader metaheuristic family.

- What are the main limitations that should be acknowledged in the paper?
  Narrow workbook scope, documented synthetic scenario augmentation, restricted prerequisite assumptions, and residual ties among several metaheuristics.
