# Methods And Experimental Setup

## Data Modeling

The planner normalizes workbook rows into offerings with:
- course identifier
- section
- credits
- days
- start and end time
- term availability

The internal planning model tracks:
- required courses
- completed courses
- remaining requirements
- prerequisite relationships
- semester plans
- degree plans
- hard-constraint outcomes
- algorithm-level evaluation results

## Hard Constraints

The current formulation enforces:
- prerequisite ordering
- valid term availability
- no time overlap within a semester
- credit bounds
- no duplicate course scheduling
- scheduling only remaining required courses unless a scenario explicitly augments the search space

## Soft Constraints

The weighted objective includes:
- preferred time of day
- fewer days on campus
- compact schedules
- fewer gaps between classes
- fewer classes per day
- balanced workload
- faster graduation
- avoiding Friday classes
- preferred days
- avoiding specific days

Hard constraints dominate feasibility. Soft constraints differentiate valid schedules.

## Scenario Suite

The experiment suite includes:
- golden cases for manual verification
- tradeoff-heavy cases with multiple valid schedules
- stress cases with tight limits or long prerequisite chains
- infeasible cases
- sensitivity cases that change weights, credit limits, or availability
- discriminating cases that increase preference-sensitive section choice
- seven full CSCI major horizon cases covering 17 CSCI courses each across varied student profiles, credit caps, starting terms, and elective packages

The most informative high-choice cases in the current run are:
- `G7`: fastest graduation versus time preference
- `G8`: fewer campus days versus section availability
- `S3`: near-infeasible conflict set
- `S6`: graduation speed versus compactness
- `F1`-`F7`: full CSCI major horizon profiles covering the catalog CSCI core plus four-course CSCI elective packages

## Repeated Trials

Repeated trials were used for stochastic methods:
- genetic algorithm
- micro genetic algorithm
- firefly
- simulated annealing
- hybrid

The result files already aggregate mean and variance information for runtime and objective score. In the current run, runtime variance is visible, while objective variance remains near zero because several methods converge to the same decoded solutions.

## Why This Setup Is Paper-Useful

This design supports several paper claims cleanly:
- correctness is addressed through explicit hard-constraint handling and golden cases
- full-major planning is represented through a CSCI-only scenario suite with baseline, transfer, part-time, evening-preference, tight-credit, senior-completion, and alternate-elective profiles
- preference handling is observable through weighted soft scores
- computational tradeoffs are visible through runtime differences
- method families can be compared without changing the student-planning formulation
