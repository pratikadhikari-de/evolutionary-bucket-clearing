# Final experiment summary

Webots R2025a physics with a 13–8–2 feedforward neural controller. The deadline configuration allocates 8 genomes, 4 generations (fixed, single, full, full) and 2 episodes per genome. Each generation winner is eligible for selection after five independent full-environment validation trials. Both variants use the same initial populations, layouts and noise seeds within each evolutionary seed. Values below are generated from saved receipts.

## Development study

| Run | Saved/evaluated generations | Valid training episodes | Valid validation episodes | Infrastructure errors in checkpoints | Best-genome file |
|---|---:|---:|---:|---:|---|
| mutation-11 | 0/4 | 0 | 0 | 0 | pending |
| crossover-11 | 0/4 | 0 | 0 | 0 | pending |
| mutation-23 | 4/4 | 61 | 20 | 3 | [saved](final/mutation-23/best-genome.json) |
| crossover-23 | 4/4 | 63 | 19 | 2 | [saved](final/crossover-23/best-genome.json) |
| mutation-37 | 0/4 | 0 | 0 | 0 | pending |
| crossover-37 | 0/4 | 0 | 0 | 0 | pending |
| mutation-51 | 0/4 | 0 | 0 | 0 | pending |
| crossover-51 | 0/4 | 0 | 0 | 0 | pending |
| mutation-79 | 0/4 | 0 | 0 | 0 | pending |
| crossover-79 | 0/4 | 0 | 0 | 0 | pending |

| Training phase | Valid episodes | Any removal | Mean removed | Sample SD (pp) | Full clearance | Time limit | Boundary exits | Collision events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mutation, fixed | 16 | 4 | 25.00% | 44.72 | 4 | 12 | 0 | 41 |
| mutation, single | 16 | 0 | 0.00% | 0.00 | 0 | 15 | 1 | 2 |
| mutation, full | 29 | 4 | 1.97% | 5.01 | 0 | 18 | 11 | 501 |
| crossover, fixed | 16 | 4 | 25.00% | 44.72 | 4 | 12 | 0 | 41 |
| crossover, single | 16 | 0 | 0.00% | 0.00 | 0 | 14 | 2 | 25 |
| crossover, full | 31 | 4 | 1.84% | 4.87 | 0 | 25 | 6 | 372 |

Saved generation time totals 10.17 wall minutes across the study. Valid training and validation episodes account for 141.07 simulated minutes. Checkpoints contain 5 infrastructure errors. Wall time covers generation work, including retries, and excludes aborted work that had no written checkpoint. Logs preserve that work separately.

## Held-out evaluation

No held-out physical measurements were available when this summary was built.

## Technical conclusions

1. **Removal versus shaping.** Among 60 valid full-layout training episodes, 8 collected at least one bucket and 0 did so within the arena. Full validation recorded 0 episodes with any removal out of 39. Use the per-stage table when comparing generations. The task changes between generations 1, 2 and 3. In the fixed-layout sigma 0.10 pilot, removal rose from 1/8 individuals at generation 1 to 3/8 at generation 2 under the recorded seed schedule. A changed genome safely removed the bucket in 6.096 s.

2. **Evolutionary configurations.** Completed runs: 1/5 mutation, 1/5 crossover; 1 matched evolutionary seeds had both runs reach their final checkpoint. Consult the run table for realized budget and the held-out results for the selected individual controllers.

3. **Crossover effect.** The paired validation difference (crossover minus mutation) on 1 complete pairs was +0.00 percentage points (two-sided exact sign-flip p=1.000). Given the realized sample and missing simulator receipts, this is inconclusive.

4. **Mutation setting.** See the tuning checkpoints and plot. The final configuration uses the prechosen sigma 0.20. Generalization evidence is needed to choose an empirical optimum.

5. **Generalization.** There were 0 full held-out clearances across 0 valid trials. The table above reports the observed removal percentage, sample standard deviation and coverage separately for each frozen controller.

6. **Emergent behaviour.** In the fixed replay the robot drove toward the bucket, then pushed it through the east opening in 6.048 s of graphical replay. Close wheel speeds averaged 2.987/2.968 rad/s and central camera response was 1.0 at all 32 clean sampled observations. An evolved training individual pushed one of seven buckets through the north opening at 7.248 s and left the arena at 8.064 s. The two graphical receipts document these outcomes.

7. **Light.** Both clean light channels were zero at all 32 samples in the fixed successful replay. That episode cannot establish use of the light. The light sensor was independently verified during Phase B. A controlled light intervention would be needed to infer causal use.

8. **T-wall.** The two documented bucket pushes occurred outside the T-wall area. Their trajectories do not establish obstacle avoidance or a successful maneuver around the T-wall. The distance plots show the geometry-aware scoring field used to measure blocked progress.

9. **Failure modes.** Full-layout training recorded 43 time-limit stops and 17 boundary exits across 60 valid episodes. Timeout and wall/jamb contact can co-occur. The contact metric counts contact episodes and does not identify which object was hit.

10. **Limits.** Sparse safe collections and the gap between the fixed and random tasks restrict the conclusions. The controller has 13 instantaneous sensor features and no recurrent state. Whether memory would improve these observed failures remains untested.

11. **Evidence-supported follow-up.** The north-exit replay maintained forward motion through the opening after a collection. Test safe recovery from a gap as a targeted curriculum step before adding architecture complexity. More paired evolution seeds and independent noisy validation layouts would narrow uncertainty. These are hypotheses for future experiments.

## Evidence index

- [Final configuration](deadline-config.json), [study plan](final/study-plan.json), [study logs and checkpoints](final/).
- [Episode metrics CSV](figures/episode-summary.csv), [generation metrics](figures/generations.csv), [best fitness](figures/fitness-best.pdf), [mean fitness](figures/fitness-mean.pdf), [distance metrics](figures/distance-metrics.pdf), [compute](figures/compute.pdf).
- [Held-out freeze and raw trajectories](held-out/) when available, [tuning checkpoints](tuning/), [photographic replay index](scenarios/README.md).
- The 1/2/4/6/8 persistent-worker benchmark measured 437/829/1254/1926/2539 episodes per hour. Eight workers reached 4.50 GiB aggregate peak sampled RSS. The 24 benchmark cases reproduced exactly across all five worker counts.
- Task 7 documentation currently includes one replayed, fully successful evolved curriculum scenario. The partial full-layout replay is recorded as a boundary violation. The scenario index identifies the test distribution status for each replay.
