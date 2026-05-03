from __future__ import annotations

from pathlib import Path

import pandas as pd


def main() -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit(
            "matplotlib is required to build class project figures. "
            "Install it with: pip install matplotlib"
        ) from exc

    base_dir = Path(__file__).resolve().parent
    project_dir = base_dir.parent
    figures_dir = base_dir / "figures"
    figures_dir.mkdir(exist_ok=True)

    algorithm = pd.read_csv(project_dir / "per_algorithm_summary.csv")
    scenario = pd.read_csv(project_dir / "per_scenario_summary.csv")
    scenario_algorithm = pd.read_csv(project_dir / "scenario_algorithm_summary.csv")
    stability = pd.read_csv(project_dir / "stochastic_stability_summary.csv")
    family = pd.read_csv(project_dir / "family_summary.csv")

    _objective_runtime_bubble(algorithm, figures_dir / "figure_1_objective_runtime_feasibility.png", plt)
    _scenario_winner_counts(scenario, figures_dir / "figure_2_scenario_winner_counts.png", plt)
    _completion_vs_unmet(algorithm, figures_dir / "figure_3_completion_vs_unmet_requirements.png", plt)
    _family_confidence_intervals(family, figures_dir / "figure_4_family_confidence_intervals.png", plt)
    _scenario_objective_heatmap(scenario_algorithm, figures_dir / "figure_5_scenario_objective_heatmap.png", plt)
    _stochastic_variance(stability, figures_dir / "figure_6_stochastic_variance_profile.png", plt)


def _objective_runtime_bubble(data: pd.DataFrame, path: Path, plt) -> None:
    data = data.sort_values("avg_runtime")
    sizes = 260 + data["feasibility_rate"].astype(float) * 900
    fig, ax = plt.subplots(figsize=(11, 6.5))
    scatter = ax.scatter(
        data["avg_runtime"],
        data["avg_objective_score"],
        s=sizes,
        c=data["feasibility_rate"],
        cmap="viridis",
        alpha=0.82,
        edgecolor="#333333",
        linewidth=0.7,
    )
    _annotate_algorithm_points(ax, data, "avg_runtime", "avg_objective_score")
    ax.set_xscale("log")
    ax.set_xlabel("Average runtime (seconds, log scale)")
    ax.set_ylabel("Average objective score")
    ax.set_title("Objective Quality, Runtime, and Feasibility by Algorithm")
    ax.margins(x=0.28, y=0.18)
    colorbar = fig.colorbar(scatter, ax=ax)
    colorbar.set_label("Feasibility rate")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close()


def _scenario_winner_counts(data: pd.DataFrame, path: Path, plt) -> None:
    winners = data["best_algorithm"].astype(str)
    expanded: list[str] = []
    for winner in winners:
        if winner.startswith("tie:"):
            expanded.extend(winner.removeprefix("tie:").split(","))
        elif winner:
            expanded.append(winner)
    counts = pd.Series(expanded).value_counts().sort_values()
    plt.figure(figsize=(10, 5))
    plt.barh(counts.index, counts.values, color="#2F6B5F")
    plt.xlabel("Scenario best or tied-best count")
    plt.ylabel("Algorithm")
    plt.title("How Often Each Algorithm Wins or Ties a Scenario")
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def _completion_vs_unmet(data: pd.DataFrame, path: Path, plt) -> None:
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.scatter(
        data["avg_semesters_to_completion"],
        data["avg_unmet_requirements"],
        s=180,
        color="#7C4D79",
        alpha=0.82,
        edgecolor="#333333",
    )
    _annotate_algorithm_points(ax, data, "avg_semesters_to_completion", "avg_unmet_requirements")
    ax.set_xlabel("Average semesters to completion")
    ax.set_ylabel("Average unmet requirements")
    ax.set_title("Completion Speed Versus Remaining Requirement Risk")
    ax.margins(x=0.22, y=0.28)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close()


def _family_confidence_intervals(data: pd.DataFrame, path: Path, plt) -> None:
    data = data.sort_values("mean_objective")
    x = range(len(data))
    lower = data["mean_objective"] - data["objective_ci95_low"]
    upper = data["objective_ci95_high"] - data["mean_objective"]
    plt.figure(figsize=(9, 5))
    plt.errorbar(x, data["mean_objective"], yerr=[lower, upper], fmt="o", color="#1F4E79", ecolor="#8AA6C1", capsize=5)
    plt.xticks(x, data["family"], rotation=20, ha="right")
    plt.ylabel("Mean objective with 95% CI")
    plt.xlabel("Algorithm family")
    plt.title("Family-Level Objective Confidence Intervals")
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def _scenario_objective_heatmap(data: pd.DataFrame, path: Path, plt) -> None:
    pivot = data.pivot(index="case_id", columns="algorithm", values="mean_objective_score")
    pivot = pivot.loc[sorted(pivot.index)]
    plt.figure(figsize=(12, 8))
    image = plt.imshow(pivot.values, aspect="auto", cmap="magma")
    plt.xticks(range(len(pivot.columns)), pivot.columns, rotation=35, ha="right", fontsize=8)
    plt.yticks(range(len(pivot.index)), pivot.index, fontsize=8)
    plt.xlabel("Algorithm")
    plt.ylabel("Scenario")
    plt.title("Objective Score Heatmap by Scenario and Algorithm")
    colorbar = plt.colorbar(image)
    colorbar.set_label("Mean objective score")
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def _stochastic_variance(data: pd.DataFrame, path: Path, plt) -> None:
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.scatter(
        data["mean_runtime_variance"],
        data["mean_objective_variance"],
        s=170,
        color="#C05A28",
        alpha=0.82,
        edgecolor="#333333",
    )
    _annotate_algorithm_points(ax, data, "mean_runtime_variance", "mean_objective_variance")
    ax.set_xlabel("Mean runtime variance")
    ax.set_ylabel("Mean objective variance")
    ax.set_title("Stochastic Algorithm Stability Profile")
    ax.margins(x=0.25, y=0.30)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close()


def _annotate_algorithm_points(ax, data: pd.DataFrame, x_column: str, y_column: str) -> None:
    offsets = {
        "greedy": (-54, -26),
        "hybrid": (16, -36),
        "milp": (22, 18),
        "simulated_annealing": (18, 40),
        "micro_ga": (-82, 12),
        "genetic_algorithm": (18, -4),
        "firefly": (22, 58),
    }
    for _, row in data.iterrows():
        label = str(row["algorithm"])
        x_offset, y_offset = offsets.get(label, (10, 10))
        ax.annotate(
            label,
            (row[x_column], row[y_column]),
            xytext=(x_offset, y_offset),
            textcoords="offset points",
            fontsize=8,
            ha="left" if x_offset >= 0 else "right",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.22",
                "facecolor": "white",
                "edgecolor": "#B8B8B8",
                "alpha": 0.92,
            },
            arrowprops={
                "arrowstyle": "-",
                "color": "#666666",
                "linewidth": 0.6,
                "shrinkA": 0,
                "shrinkB": 5,
            },
        )


if __name__ == "__main__":
    main()
