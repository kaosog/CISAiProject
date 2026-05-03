# Class Project Extract

This folder holds concise writing and graph material for the CIS 605 final project report and presentation.

It contains:

- study overview notes
- methodology and experiment notes
- results interpretation
- limitations and future-work notes
- graph-ready figures
- a Matplotlib script for generating the current PNG figures

Useful root-level outputs:

- `class_project_summary.csv`
- `class_project_findings_summary.txt`
- `final_report_outline.md`
- `presentation_outline.md`
- `source_code_instructions.md`
- `per_algorithm_summary.csv`
- `per_scenario_summary.csv`
- `scenario_algorithm_summary.csv`
- `stochastic_stability_summary.csv`
- `statistical_summary.csv`
- `family_summary.csv`

Figure generation:

```bash
python paper_extract/plot_paper_figures.py
```

The figure script reads the current root-level CSV outputs and writes revised figures into `paper_extract/figures/`.
