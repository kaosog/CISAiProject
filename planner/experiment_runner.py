from __future__ import annotations

from dataclasses import replace

from planner.config import PlanningConfig
from planner.evaluation import (
    EvaluationReport,
    PlannerSpec,
    TrialResult,
    aggregate_algorithm_summaries,
    pairwise_wins,
    summarize_case_algorithm,
    summarize_scenarios,
)
from planner.scenarios import ScenarioCase


def run_experiments(
    cases: tuple[ScenarioCase, ...],
    planners: tuple[PlannerSpec, ...],
    base_config: PlanningConfig | None = None,
) -> EvaluationReport:
    base_config = base_config or PlanningConfig()
    per_trial: list[TrialResult] = []
    per_case_algorithm = []
    for case in cases:
        for planner in planners:
            trial_count = case.stochastic_trials if planner.stochastic else 1
            trial_rows: list[TrialResult] = []
            for trial_index in range(trial_count):
                trial_config = _case_config(base_config, case, seed_offset=trial_index * 101 + len(planner.name))
                result = planner.planner_fn(case.context, case.student, trial_config)
                trial = TrialResult(case.case_id, planner.name, trial_index, result)
                per_trial.append(trial)
                trial_rows.append(trial)
            per_case_algorithm.append(summarize_case_algorithm(case, planner.name, trial_rows))
    return EvaluationReport(
        per_trial=tuple(per_trial),
        per_case_algorithm=tuple(per_case_algorithm),
        per_algorithm_summary=aggregate_algorithm_summaries(per_case_algorithm),
        per_scenario_summary=summarize_scenarios(cases, per_case_algorithm),
        pairwise_summary=pairwise_wins(per_case_algorithm),
    )


def _case_config(base_config: PlanningConfig, case: ScenarioCase, seed_offset: int) -> PlanningConfig:
    experiments = replace(
        base_config.experiments,
        random_seed=base_config.experiments.random_seed + seed_offset,
    )
    return replace(base_config, objective=case.objective, experiments=experiments)
