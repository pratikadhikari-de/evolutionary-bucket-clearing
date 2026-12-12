# AI assistance and student review

The official task sheet, page 6, permits AI assistance with simulator scaffolding,
discourages relying on AI to solve the assignment, and requires disclosure.
Every team member must be able to explain AI-generated code and its rationale.

| Work | Assistance used | Student review |
|---|---|---|
| Phase A | Codex audited the host and upstream assets, prepared a portable Webots install, wrote the sample-asset helper, adjusted the viewport, added smoke image export, and recorded physical results and reproduction commands. | Pending |
| Phase B | Codex helped design and implement the generated world, layout sampling, sensors, Supervisor resets, worker interface, tests and CI. | Pending |
| Phases C–D | Codex implemented the feedforward network, genome persistence, distance field, episode score and regression tests, then ran a constructed-genome Webots diagnostic. | Pending |
| Phase E | Codex implemented evolutionary operators, seed scheduling, isolated persistent evaluation, checkpoints, experiment and plot commands, tests and CI. Codex ran the initial physical pilot and incorporated measured results and methods into the IEEEtran report. | Pending |
| Deadline experiments and submission evidence | Codex ran the paired experiments and simulator replays, added timeout handling and screenshot exports, generated tables and figures from measurements, and built the standalone source and evidence package. | Pending |
| Independent report foundation | A separate ChatGPT session prepared the report structure, requirements map, evidence handoff and review workflow in `docs/submission/`. | Pending |

Review checkpoints for the core implementation will cover the forward pass and
genome mapping by hand, fitness for a constructed bucket episode, and one
generation's selection, reproduction and validation. Each team member should
explain where ground truth enters and reproduce a saved trial. Record actual
review and authorship here when confirmed. Pratik Adhikari confirmed that he is
the sole student contributor. Specific student implementation or analysis
contributions, instructor approval for an individual submission, and the core
code review remain to be confirmed.

Codex resumed the study, prioritized crossover seed 51 under the revised time
limit, verified matching schedules and regenerated the paired statistics.
No student review or individual-submission approval is inferred.

Codex implemented the training-only shortlist, separate validation and test
panel, screening tests, generated summary and package changes. Review how a
boundary violation or a missing measurement excludes a candidate and why
mobility alone does not demonstrate clearance.
