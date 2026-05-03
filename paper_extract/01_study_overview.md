# Study Overview

## Problem

This project studies student-centered course scheduling and degree planning for a single student. The task is to generate semester-by-semester schedules that respect:
- remaining degree requirements
- previously completed courses
- prerequisite ordering
- Fall and Spring availability
- section meeting-time conflicts
- semester credit limits
- student preferences

The system is intentionally not an institution-wide master timetable generator. It optimizes one student's academic progression.

## Dataset Basis

Primary workbook:
- `Schedule_Data_updated_v3.xlsx`

Workbook use:
- `Enrollment Report` provides the main section-level offering data.
- `Required CS Split` provides the prototype requirement seed and placeholder offering information.

Because the workbook does not encode prerequisites, the prototype uses explicit prerequisite assumptions documented in the main configuration and in `assumptions_and_parameters.txt`.

The current requirement set is catalog-aligned for CSCI major courses. The expanded full-major test suite covers the 13 required CSCI core courses plus four-course CSCI elective packages selected from workbook-available CSCI electives. Non-CSCI math, science, and breadth requirements are intentionally outside the current pass.

## Research Goal

The core research goal is to compare multiple scheduling approaches under the same student-planning formulation and report:
- feasibility
- unmet requirements
- objective quality
- runtime
- preference handling
- scenario-specific strengths and weaknesses

## Algorithms Included

Literature-inspired:
- Greedy baseline
- Genetic algorithm
- Micro genetic algorithm
- Firefly algorithm
- MILP planner
- Hybrid greedy-seeded local search

Additional comparison baseline:
- Simulated annealing

## Main Experimental Finding

The strongest evidence in the current prototype is not that every stochastic method is clearly different from every other one. The strongest evidence is:
- greedy is the most transparent and fastest baseline
- the shared-decoder metaheuristic family has the strongest current aggregate objective and feasibility results
- MILP behaves as a distinct fast exact baseline, but is more restrictive on some expanded full-major variants
- individual metaheuristic methods still cluster because they share similar candidate representation and decoding
