# Assignment 1 — traceability and independent acceptance

Source: Tasksheet_1_EvoRob_WS26.pdf, pp. 1–6, supplied by the student. Status is an initial remote-source inspection at 3e4553840db9f1ed34b6292ab71062acebd3f57c, not a physical test of the latest local work.

The current verified implementation and experimental status is in
[Development Status](../DEVELOPMENT_STATUS.md).

| ID | Assignment requirement | Initial status | Evidence required to mark PASS |
|---|---|---|---|
| ENV-01 | Square arena, outer gaps, NW light, central T | PARTIAL | World and visual/headless receipts; preserve structural elements |
| ENV-02 | Random bucket count, non-overlapping placements and start pose | NOT STARTED remotely | Seed generator, constraints tests, repeated seed receipt |
| ENV-03 | Differential drive, eight IR, two light, bucket discrimination | PARTIAL | Device calibration, input order, headless sensor test |
| ENV-04 | Sensor AND actuator noise | NOT STARTED remotely | Config, noise reproducibility, measured robustness |
| ENV-05 | Pushable buckets, valid exits, robot remains inside | PARTIAL | Fixed smoke plus randomized event/footprint/reset tests |
| T1 | Genotype length/range/order, ANN architecture, memory justification | NOT STARTED remotely | Source, unit tests, mapping diagram and numerical example |
| T2 | Normalized fitness, aggregation, at least two exploit analyses | NOT STARTED remotely | Formula matches code, test cases, episode seed schedule |
| T3 | Parent/survivor selection, crossover and competing conventions | NOT STARTED remotely | Operators, justification, paired crossover/no-crossover comparison |
| T4 | Mutation and exploration/exploitation | NOT STARTED remotely | Operator, parameter values, deterministic tests |
| T5 | Full EA, loop figure, pseudocode, hyperparameters and tuning evidence | NOT STARTED remotely | Central config, tuning records, total compute, decisions |
| T6a | Five independent evolution seeds per final configuration | NOT STARTED remotely | Ten independent final run manifests, matched budgets, raw generation data |
| T6b | Best and mean fitness per generation with spread across seeds | NOT STARTED remotely | Reproducible plots and underlying logs |
| T6c | Best evolved controller on at least five unseen environments | NOT STARTED remotely | Validation-selected genomes, disjoint test seeds, held-out results |
| T6d | Success and completion time box plots; behaviour/failures | NOT STARTED remotely | Actual data; timeouts identified; trajectories and evidence |
| T7 | Three representative successful scenarios | NOT STARTED remotely | Replay seeds/genome, removals/time, recordings or trajectories, test distribution position |
| D1 | Modular commented code, function docstrings, central config, README | PARTIAL | Clean checkout and review of final code |
| D2 | 20–30 min presentation including Q&A; live new random episodes | PENDING CLASSROOM | Slides or notes, tested demo command and team rehearsal |
| D3 | Written report suggested 10–15 pages plus appendix or notebook | PARTIAL | Final compiled report, measured results, references and explanations |
| D4 | One-command end-to-end evaluation, logging, plots, headless and visual | NOT STARTED remotely | README commands verified in a clean checkout |
| D5 | Pinned dependencies, seeds, genotypes/logs, figure and full evolution scripts | PARTIAL | Reproducibility receipts, saved evidence and dependency manifest |
| RULE-01 | EA-trained ANN; no gradient training; hand code only baseline | PENDING | Inspect policy call path, training and genome provenance |
| RULE-02 | Team 2–3, real contributions, all AI assistance disclosed, explainability | PENDING STUDENT REVIEW | Actual team entries and review/rehearsal |

## Release gate

- [ ] Every required item has a file path and measured evidence or an explicit unresolved limitation.
- [ ] Report numbers and figures reproduce from raw logs.
- [ ] All ten final runs are independently seeded and compare equal declared budgets; failed runs are retained.
- [ ] Test layouts are held out; selection/tuning does not use them.
- [ ] A bucket can be counted only once; robot boundary violations cannot improve fitness.
- [ ] Verify physics, noisy observations and ANN-only action path in the visual and batch modes.
- [ ] Check the archive from a clean checkout; include code, configuration, dependencies, logs, saved genotypes, figures, report and instructions.
- [ ] Confirm upload format, deadline and presentation arrangements with course staff or LMS.
- [ ] Team verifies academic integrity and can explain every AI-assisted function.

PASS requires observed evidence, not just implementation. PARTIAL means some evidence exists but the full requirement is not established. The task sheet does not demand 100% removal in every layout; it states that a well-analysed 60–80% controller with honest failure cases can earn full marks.
