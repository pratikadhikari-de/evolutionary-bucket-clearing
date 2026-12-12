# Evidence handoff to the report and independent reviewer

The local development agent owns executable implementation, Webots runs, training and result generation. This document requests information, not a new competing experiment implementation. Existing schemas and paths may be retained; provide a mapping to them.

## 1. Implementation receipt

Record the tested Git SHA, Webots release, Python/dependency versions, OS/CPU/RAM, installation commands and actual smoke results. Provide:
- World and sensor geometry, radius, motor limit, simulation/controller step, friction, reset logic.
- Actual ANN feature order, normalization, shape, genome length/order/range, motor mapping.
- Noise model, distribution, units, seeds and magnitudes; show that headless mode preserves observations.
- Actual fitness formula and exploit tests, parent/survivor selection, mutation, crossover and checkpoint rules.
- Evidence for alternatives, hyperparameter selection, time budget and limitations.

## 2. Experiment evidence

A final run manifest should identify configuration ID, evolution seed, training/validation seed schedule, population, evaluated generations, episodes per genotype, crossover/mutation parameters, initial and selected genome IDs, code SHA, elapsed wall time, worker count and outcome. Log best and mean fitness for every evaluated generation. Save per-episode records with unique IDs, initial bucket count, removed count, elapsed simulated seconds, completion flag, termination reason, collision/boundary information and fitness components. Distinguish a timeout from an actual time to full completion.

Keep raw logs for all final runs, not just successes. Preserve training/validation/test seed separation; show that selected genomes were frozen before held-out evaluation. Include checks for reset and reproducibility.

## 3. Report inputs

| Report section | Required evidence |
|---|---|
| Environment | Actual Webots screenshot, world parameters and deviations |
| ANN | Mapping figure with actual dimensions, one numerical inference example |
| Fitness | Formula/code agreement, distance-field illustration if used, exploit tests |
| EA | Pseudocode, loop diagram, operator settings and justification |
| Tuning | Raw tuning records and plot/table of measured outcomes, compute budget |
| Final learning curves | Best and mean per generation for each configuration, five seeds, spread |
| Held-out performance | Per-episode removal and time box plots; full-completion counts and failures |
| Success scenarios | Three distinct replayable successes, genome and seeds, trajectories, removal/time, representativeness |
| Limitations | Actual failed trials, behaviour, constraints and possible improvements |
| Reproduction | Exact tested commands, config and data paths, clean-checkout receipt |

Use a short machine-readable manifest or Markdown table of artifact paths, sizes and (for important large artifacts) SHA-256 checksums. Link CI receipts and Git commit IDs. No synthetic data may appear in final results.

## 4. AI assistance and team declaration

Maintain a dated record with columns: date | tool | affected files/sections | nature of assistance | student review/changes | reviewer. The remote review agent prepared this report scaffold, traceability, evidence handoff and collaboration instructions. The local agent and team must add their actual contributions and AI-assisted implementation details, without guessing names or activities.

Actual team (2–3 students): PENDING. Each member: name, contribution, modules reviewed, and explanation/rehearsal status. Do not mark the explainability requirement as met on behalf of the team.

## 5. Packaging

Generate the report PDF from the final source; add report, executable source, pinned dependencies, configuration, raw results, saved genomes, figures and reproducibility instructions to a clean submission archive. Include presentation files if required by the course or useful for the later demonstration. Do not include credentials, caches, virtual environments, simulator binaries or the course PDF without redistribution permission. Large recordings may be separately linked only if the course permits and access is verified.
