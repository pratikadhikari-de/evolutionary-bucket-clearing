# Final experiment summary

Webots R2025a physics with a 13–8–2 feedforward neural controller. The deadline configuration allocates 8 genomes, 4 generations (fixed, single, full, full) and 2 episodes per genome. Each generation winner is eligible for selection after five independent full-environment validation trials. Both variants use the same initial populations, layouts and noise seeds within each evolutionary seed. Values below are generated from saved receipts.

## Development study

| Run | Saved/evaluated generations | Valid training episodes | Valid validation episodes | Infrastructure errors in checkpoints | Best-genome file |
|---|---:|---:|---:|---:|---|
| mutation-11 | 0/4 | 0 | 0 | 0 | pending |
| crossover-11 | 0/4 | 0 | 0 | 0 | pending |
| mutation-23 | 4/4 | 61 | 20 | 3 | [saved](final/mutation-23/best-genome.json) |
| crossover-23 | 4/4 | 63 | 19 | 2 | [saved](final/crossover-23/best-genome.json) |
| mutation-37 | 4/4 | 63 | 20 | 1 | [saved](final/mutation-37/best-genome.json) |
| crossover-37 | 4/4 | 63 | 20 | 1 | [saved](final/crossover-37/best-genome.json) |
| mutation-51 | 4/4 | 64 | 20 | 0 | [saved](final/mutation-51/best-genome.json) |
| crossover-51 | 4/4 | 64 | 20 | 0 | [saved](final/crossover-51/best-genome.json) |
| mutation-79 | 0/4 | 0 | 0 | 0 | pending |
| crossover-79 | 0/4 | 0 | 0 | 0 | pending |

| Training phase | Valid episodes | Any removal | Mean removed | Sample SD (pp) | Full clearance | Time limit | Boundary exits | Collision events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mutation, fixed | 47 | 8 | 17.02% | 37.99 | 8 | 37 | 2 | 480 |
| mutation, single | 48 | 0 | 0.00% | 0.00 | 0 | 35 | 13 | 4 |
| mutation, full | 93 | 4 | 0.61% | 2.91 | 0 | 81 | 12 | 655 |
| crossover, fixed | 47 | 8 | 17.02% | 37.99 | 8 | 37 | 2 | 480 |
| crossover, single | 48 | 0 | 0.00% | 0.00 | 0 | 29 | 19 | 27 |
| crossover, full | 95 | 4 | 0.60% | 2.88 | 0 | 87 | 8 | 372 |

Saved generation time totals 22.68 wall minutes across the study. Valid training and validation episodes account for 439.33 simulated minutes. Checkpoints contain 7 infrastructure errors. Wall time covers generation work, including retries, and excludes aborted work that had no written checkpoint. Logs preserve that work separately.

## Held-out evaluation

A validation-only freeze selected mutation-37, crossover-37 at 2026-12-12T22:01:24.260060+00:00, for 10 predefined environment/noise pairs. The freeze lists 6 runs incomplete at selection.

| Selected configuration | Valid episodes | Any removal | Mean removed | Sample SD (pp) | Full clearance | Time limit | Boundary exits | Collision events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mutation | 10 | 0 | 0.00% | 0.00 | 0 | 10 | 0 | 0 |
| crossover | 9 | 0 | 0.00% | 0.00 | 0 | 9 | 0 | 0 |

Recorded held-out infrastructure errors: 1. Simulator termination on the time limit is a measured incomplete episode. Infrastructure errors carry no performance score.

[Removal distribution](figures/held-out-removal.pdf) · [Episode duration](figures/held-out-times.pdf) · [Boundary exits and contacts](figures/held-out-safety.pdf).

- mutation: 8/10 episodes met the descriptive turning-in-place criterion, with opposite wheel commands in at least 80% of samples and a position bounding-box diagonal of at most 0.15 m. Mean opposite-command fraction was 100.0%. [Motion measurements](figures/held-out-motion.csv).
- crossover: 6/9 episodes met the descriptive turning-in-place criterion, with opposite wheel commands in at least 80% of samples and a position bounding-box diagonal of at most 0.15 m. Mean opposite-command fraction was 99.5%. [Motion measurements](figures/held-out-motion.csv).

## Technical conclusions

1. **Removal versus shaping.** Among 188 valid full-layout training episodes, 8 collected at least one bucket and 0 did so within the arena. Full validation recorded 0 episodes with any removal out of 119. Use the per-stage table when comparing generations. The task changes between generations 1, 2 and 3. In the fixed-layout sigma 0.10 pilot, removal rose from 1/8 individuals at generation 1 to 3/8 at generation 2 under the recorded seed schedule. A changed genome safely removed the bucket in 6.096 s.

2. **Evolutionary configurations.** Completed runs: 3/5 mutation, 3/5 crossover; 3 matched evolutionary seeds had both runs reach their final checkpoint. Consult the run table for realized budget and the held-out results for the selected individual controllers.

3. **Crossover effect.** The paired validation difference (crossover minus mutation) on 3 complete pairs was +0.00 percentage points (two-sided exact sign-flip p=1.000). Given the realized sample and missing simulator receipts, this is inconclusive.

4. **Mutation setting.** The pilot receipts by sigma are 0.10 (2 saved generations, 37.50% mean training removal and 0.00% validation removal in the last generation) · 0.20 (2 saved generations, 57.14% mean training removal and 0.00% validation removal in the last generation) · 0.40 (2 saved generations, 50.00% mean training removal and 0.00% validation removal in the last generation). The final configuration uses the prechosen sigma 0.20. The pilots provide no empirical optimum for unseen multi-bucket layouts.

5. **Generalization.** There were 0 full held-out clearances across 19 valid trials on 10 unseen layouts. The table above reports the observed removal percentage, sample standard deviation and coverage separately for each frozen controller.

6. **Emergent behaviour.** In the fixed replay the robot drove toward the bucket, then pushed it through the east opening in 6.048 s of graphical replay. Close wheel speeds averaged 2.987/2.968 rad/s and central camera response was 1.0 at all 32 clean sampled observations. An evolved training individual pushed one of seven buckets through the north opening at 7.248 s and left the arena at 8.064 s. [Graphical receipts](scenarios/README.md).

7. **Light.** Both clean light channels were zero at all 32 samples in the fixed successful replay. That episode cannot establish use of the light. The light sensor was independently verified during Phase B. A controlled light intervention would be needed to infer causal use.

8. **T-wall.** The two documented bucket pushes occurred outside the T-wall area. Their trajectories do not establish obstacle avoidance or a successful maneuver around the T-wall. At (0, 0.15) m below its bar, Euclidean and Manhattan distances to a feasible exit are 0.850 m, and the clearance-aware grid gives 1.031 m. Moving (0.18, 0.15) to (0.19, 0.20) m reduces Euclidean distance from 0.822 to 0.805 m while raising the grid estimate from 0.851 to 0.882 m. See the [distance fields](figures/distance-metrics.pdf).

9. **Failure modes.** Full-layout training recorded 168 time-limit stops and 20 boundary exits across 188 valid episodes. Timeout and wall/jamb contact can co-occur. The contact metric counts contact episodes and does not identify which object was hit. The graphical wall replay had 93 contact events, 0/7 buckets removed and termination 'timeout' after 60.000 s. [Wall-contact trajectory and replay](scenarios/README.md#full-layout-wall-contact-failure).

10. **Limits.** Sparse safe collections and the gap between the fixed and random tasks restrict the conclusions. The controller has 13 instantaneous sensor features and no recurrent state. Whether memory would improve these observed failures remains untested. [Held-out turning replay](scenarios/README.md#held-out-turning-in-place-failure).

11. **Evidence-supported follow-up.** The north-exit replay maintained forward motion through the opening after a collection. Test safe gap recovery and recovery from persistent turning in the training curriculum. More paired evolution seeds and independent noisy validation layouts would narrow uncertainty. These are hypotheses for future experiments.

## Evidence index

- [Final configuration](deadline-config.json), [study plan](final/study-plan.json), [study logs and checkpoints](final/).
- [Episode metrics CSV](figures/episode-summary.csv), [generation metrics](figures/generations.csv), [best fitness](figures/fitness-best.pdf), [mean fitness](figures/fitness-mean.pdf), [distance metrics](figures/distance-metrics.pdf), [compute](figures/compute.pdf).
- [Held-out freeze and raw trajectories](held-out/) when available, [tuning checkpoints](tuning/), [photographic replay index](scenarios/README.md).
- [Mutation pilot table](figures/mutation-tuning.csv) and [paired crossover effect](figures/paired-comparison.json).
- The 1/2/4/6/8 persistent-worker benchmark measured 437/829/1254/1926/2539 episodes per hour. Eight workers reached 4.50 GiB aggregate peak sampled RSS. The 24 benchmark cases reproduced exactly across all five worker counts.
- Task 7 documentation currently includes one replayed, fully successful evolved curriculum scenario. The partial full-layout replay is recorded as a boundary violation. The scenario index identifies the test distribution status for each replay.

## Exploratory screen of saved offspring

The [plan](shortlist/plan.json) lists four full-layout and four fixed-layout offspring ranked within their task by training removal, net bucket progress and robot displacement. Each source generation had complete, boundary-free training measurements for that member. Initial genomes were excluded. The robot displacement criterion only breaks screening ties. The original fitness and held-out selection remain unchanged.

Five shared new validation layouts per candidate. Eligibility requires five measurements without boundary violations. Selection prefers removal, then fewer compact spins, then net progress. A timeout is incomplete.

| Split and candidate | Valid | Missing receipts | Safe removals (buckets) | Boundary | Compact spin | Complete | Timeout | Contacts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| validation 0 | 4 | 1 | 0 | 0 | 2 | 0 | 4 | 46 |
| validation 1 | 5 | 0 | 0 | 1 | 3 | 0 | 4 | 140 |
| validation 2 | 5 | 0 | 0 | 0 | 3 | 0 | 5 | 65 |
| validation 3 | 5 | 0 | 0 | 0 | 3 | 0 | 5 | 58 |
| validation 4 | 5 | 0 | 0 | 0 | 1 | 0 | 5 | 17 |
| validation 5 | 5 | 0 | 0 | 0 | 1 | 0 | 5 | 25 |
| validation 6 | 4 | 1 | 0 | 0 | 1 | 0 | 4 | 12 |
| validation 7 | 4 | 1 | 0 | 0 | 2 | 0 | 4 | 143 |
| test 4 | 8 | 0 | 0 | 2 | 3 | 0 | 6 | 33 |

Validation produced 37 physical measurements and 3 infrastructure errors. Buckets removed in unsafe episodes received no success credit (1 total). The [worker log](shortlist.log) lists retry attempts.

Candidate 4, member 2 of [tuning/sigma-0.10/generations/001.json](tuning/sigma-0.10/generations/001.json), was [frozen](shortlist/frozen.json) before testing. [Saved ANN](shortlist/genome.json) · [Validation](shortlist/validation.json) · [Fresh test](shortlist/test.json).

Across 8 measured unseen episodes, mean raw removal was 0.00%. 0 buckets were collected in boundary-violating trials. Different layouts prevent a paired comparison with the original freeze.

Fresh test trajectories · [boundary, 4100001](shortlist/figures/trajectory-test-4-4100001.png) · [compact turning, 4100002](shortlist/figures/trajectory-test-4-4100002.png) · [timeout, 4100003](shortlist/figures/trajectory-test-4-4100003.png)

## Submission limitations

- Task 6 lacks these runs for the five-pair comparison: mutation-11, crossover-11, mutation-79, crossover-79.
- The short sigma pilots do not establish an optimum. The original freeze predates completion of all available runs. Missing measurements remain unscored.
- Task 7 lacks three distinct demonstrated full-arena successes. The fixed curriculum success is outside the random test distribution.
- Student explanation and code review, individual-submission approval, the final report and the live presentation require separate confirmation.
