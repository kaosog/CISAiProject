# Limitations And Threats To Validity

## Dataset Limitations

- The workbook contains a narrow CS-focused offering set rather than a rich university catalog with many naturally competing sections.
- Several discriminating scenarios rely on documented synthetic augmentation of workbook-derived offerings.
- Prerequisites are not encoded in the workbook and must be supplied by configuration.
- The full-major scenarios currently cover the CSCI major core plus selected CSCI elective packages; non-CSCI math, science, and breadth requirements are excluded from this pass.

## Modeling Limitations

- The prototype is a student-planning model, not a full institutional timetabling model.
- The MILP formulation is a restricted student-planning MILP rather than a complete university-scale exact timetable model.
- Preference weights are hand-tuned for experimental discrimination and research interpretability rather than learned from real student data.
- The full-major scenario suite is a controlled CSCI-only horizon benchmark rather than a complete whole-degree audit.

## Algorithmic Limitations

- Several stochastic methods still share a similar candidate representation and decoder, which compresses outcome diversity.
- Objective variance across repeated trials is low because many stochastic runs converge to the same decoded schedule.
- The strongest current comparison is across method families, not among every stochastic algorithm individually.

## How To Phrase This Honestly In The Paper

Recommended phrasing:
- state that the benchmark is strongest for comparing transparent heuristics, exact optimization, and the broader metaheuristic family
- state that intra-family stochastic separation remains limited
- state that the full-major tests cover CSCI requirements only
- state that future work should expand natural section diversity, prerequisite richness, and decoder diversity
