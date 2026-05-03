# Figures And Tables For The Final Project

## Recommended Core Figures

### Figure 1: Objective, Runtime, And Feasibility
- Type: bubble scatter plot
- Source: `per_algorithm_summary.csv`
- Point: compares quality, speed, and feasibility in one chart

### Figure 2: Scenario Winner Counts
- Type: horizontal bar chart
- Source: `per_scenario_summary.csv`
- Point: shows how often each algorithm is best or tied-best across scenarios

### Figure 3: Completion Speed Versus Unmet Requirements
- Type: scatter plot
- Source: `per_algorithm_summary.csv`
- Point: shows whether faster completion comes with more unfinished requirements

### Figure 4: Family-Level Confidence Intervals
- Type: point plot with confidence intervals
- Source: `family_summary.csv`
- Point: supports the report's strongest comparison level: greedy, exact MILP, and metaheuristics

### Figure 5: Scenario Objective Heatmap
- Type: heatmap
- Source: `scenario_algorithm_summary.csv`
- Point: shows which scenarios actually separate the algorithms

### Figure 6: Stochastic Stability Profile
- Type: variance scatter plot
- Source: `stochastic_stability_summary.csv`
- Point: compares repeated-run runtime variance and objective variance

## Recommended Core Tables

### Table 1: Problem Formulation Summary
- Include student-centered objective, hard constraints, soft constraints, planning horizon, dataset source, and CSCI-only scope.

### Table 2: Algorithm Summary
- Include algorithm family, deterministic/stochastic status, representation, feasibility handling, and stopping rule.

### Table 3: Aggregate Experimental Results
- Source: `class_project_summary.csv`
- Include feasibility rate, mean objective, runtime, unmet requirements, and where each algorithm performs best.

### Table 4: Scenario-Level Results
- Source: `per_scenario_summary.csv`
- Include scenario, title, tags, best algorithm, best objective score, and feasibility rate.

## What To Avoid Overemphasizing

- Do not overclaim that every stochastic method is clearly different from every other one.
- Do not present synthetic scenario variants as real catalog records.
- Do center the report on constraint handling, runtime-quality tradeoffs, and scenario-level interpretation.
