# Results Summary

## Aggregate Results

Current aggregate results across the scenario suite:

| Algorithm | Feasibility Rate | Mean Objective | Mean Runtime (s) | Mean Unmet Requirements |
| --- | ---: | ---: | ---: | ---: |
| genetic_algorithm | 0.571 | 923.778 | 0.3263 | 0.679 |
| firefly | 0.571 | 923.777 | 0.4596 | 0.679 |
| micro_ga | 0.571 | 923.637 | 0.0253 | 0.679 |
| simulated_annealing | 0.571 | 923.623 | 0.0248 | 0.679 |
| hybrid | 0.571 | 923.518 | 0.0055 | 0.679 |
| milp | 0.536 | 888.303 | 0.0249 | 0.714 |
| greedy | 0.536 | 863.337 | 0.0001 | 0.750 |

## What The Aggregate Table Shows

- `greedy` is by far the fastest method.
- the shared-decoder metaheuristic family has the strongest aggregate objective score and feasibility rate after adding the full-major variants.
- `milp` remains fast, but it no longer has the strongest aggregate objective after expanding the benchmark.
- `firefly` and `genetic_algorithm` are the slowest methods in the current suite.
- The metaheuristic family, hybrid, and simulated annealing cluster on mean objective in this run.
- `greedy` scores lowest on aggregate objective but remains feasible and computationally cheapest.

The aggregate objective is positive because the latest run includes seven full-major CSCI-only scenarios with substantially more schedulable credits than the smaller controlled scenarios. Interpret the aggregate table together with scenario-level results.

## Scenario-Level Separation That Matters

The paper should emphasize the cases where actual decision differences appear:

### `G7`: Fastest Graduation vs Time Preference
- Greedy and the metaheuristics score `547.4333`
- MILP scores `519.0`
- Interpretation: MILP selected a more compressed but lower-scoring preference tradeoff under the current weighted objective

### `G8`: Fewer Campus Days vs Section Availability
- Greedy scores `519.0`
- GA, micro-GA, firefly, hybrid, and simulated annealing score `521.6`
- Interpretation: the search-based methods found a slightly better preference tradeoff than greedy

### `S3`: Near-Infeasible Conflict Set
- Greedy and MILP score `-111.1333`
- GA, micro-GA, firefly, hybrid, and simulated annealing score `-66.2889`
- Interpretation: the search-based methods extract better soft-quality schedules even when the overall case remains infeasible

### `S6`: Graduation Speed vs Compactness
- Greedy scores `955.925`
- GA, micro-GA, firefly, hybrid, and simulated annealing score `965.4167`
- MILP scores `976.95`
- Interpretation: this is the clearest scenario where MILP produces the strongest weighted schedule among all methods

### `F1`-`F7`: Full CSCI Major Horizon Profiles
- The expanded suite covers baseline, transfer, part-time, evening-preference, tight-credit, senior-completion, and alternate-elective CSCI-only profiles
- Each profile covers 17 CSCI courses: 13 catalog CSCI core requirements plus a four-course CSCI elective package
- Interpretation: the system now tests multiple multi-semester CSCI-only major paths rather than only isolated one-term cases

## Best Use Of These Results In The Paper

The strongest defensible comparison is:
- greedy versus the broader search family on quality versus runtime
- greedy versus MILP on transparency versus exact optimization behavior
- MILP versus the metaheuristic family on structured tradeoffs
- full-major CSCI planning across multiple student profiles versus smaller controlled stress and sensitivity cases

The weakest comparison is:
- GA versus micro-GA versus firefly versus simulated annealing, because these still cluster heavily in final objective quality
