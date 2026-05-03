# Results Interpretation

## Concise Class-Project Interpretation

The refined experiment suite produces clearer separation across algorithm families than the initial prototype, especially after expanding the full-major cases from one profile to seven profiles. Greedy remains the most transparent and computationally cheapest approach, making it a strong baseline for student-centered planning. The latest aggregate run shows the shared-decoder metaheuristic family with the strongest mean objective and feasibility, while greedy remains the fastest runtime baseline.

MILP behaves as a meaningfully distinct exact baseline. It often returns structured solutions quickly and, in the strongest structured tradeoff case (`S6`), it achieves the best objective among all methods. In the expanded full-major suite, however, MILP is more restrictive on some variants than the shared-decoder search methods, so it no longer has the best aggregate objective after adding `F2`-`F7`.

Among the stochastic metaheuristics, runtime differences are clear, but quality separation remains limited. Standard GA and firefly incur the largest runtime costs, while micro-GA and simulated annealing recover similar objective quality at much lower computational cost. Hybrid search is especially notable because it remains much closer to greedy in runtime, although it does not separate strongly from the shared-decoder cluster on final objective quality.

Overall, the current evidence is strong enough to support a CIS 605 final report comparing transparent heuristics, exact optimization, and the broader metaheuristic family. It is weaker for claiming substantial performance differences among all stochastic metaheuristics individually, and the full-major claim should be phrased as CSCI-only because non-CSCI math, science, and breadth requirements are not included in `F1`-`F7`.
