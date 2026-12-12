# Independent review: Phase B

Reviewed implementation snapshot: bd54a0b4140e190a64421ae26a1ff7d0ec84c586 (Phase B implementation 48ed55f6d3dc0997579a0aa71a12372ed37aafab).
CI: https://github.com/pratikadhikari-de/evolutionary-bucket-clearing/actions/runs/49026098223 — job and all steps succeeded when checked.
Scope: remote source, committed receipts and CI; no independent execution on the student's workstation. No modification of implementation files.

## Accepted for progression to Tasks 1–5

- The generated world, layout geometry and boundary checks share central configuration. A 100-seed test covers random bucket count and non-overlap; the Webots regression covers repeated physical pushes, light contrast and a boundary termination.
- Raw physical-reset.jsonl records three noisy fixed diagnostic pushes of one bucket in 5.904 s each, identical stored trajectories, and no boundary violation. GUI fixed receipt matches initial camera features [0.719246, 1, 0.527034] and removal time.
- Full-mode stationary diagnostics with environment seeds 42,17,42 and noise seed 2 contained 3,7,3 buckets, respectively, and timed out at 60 s without collection. Repeated seed 42 reproduced layout and final robot/bucket positions exactly in those logs. These runs did not record trajectories.
- Device feature order ps0–ps7, ls7, ls0, camera left/centre/right; 48×36 camera; seeded normalized sensor noise SD 0.01 and wheel noise SD 0.06 rad/s. Physics step 16 ms, control interval 48 ms, wheel limit at most 6.28 rad/s. The stock robot clearance radius is 0.04 m versus assignment default radius 0.08 m. These are configuration facts, not proof of optimality or empirical realism.
- Ground truth is kept in episode telemetry; existing policy call receives only observation. At this snapshot, policies are fixed diagnostics, not an ANN. No evolutionary success is established.
- The H-BRS report source is integrated; branded PDF and logo are local artifacts, not independently inspected here.

## Checks before expensive final training

1. Verify the ANN-only observation-to-wheel path with a saved genome, reproducible inference tests and actual Webots evaluation.
2. Test fitness shaping against no-motion, approach-only, reverse progress, unsafe clearance and multiple-episode ranking. Keep obstacle-aware distances outside policy inputs. State how negative boundary outcomes aggregate and ensure genuine removal is dominant under the selected rule; bounded shaping alone does not guarantee lexicographic priority across episodes.
3. Benchmark persistent workers concurrently (1, 2, 4, then 6/8 only if throughput improves). Record episodes/hour, RAM and failures. Compare identical requests across different workers and after intervening episodes. Check generated world/cache/temporary-path isolation. Full stationary episodes took 5.736–11.587 real seconds while other checks ran; this is not a clean throughput benchmark.
4. Test physical IR near/far response and camera false positives with no buckets, corner illumination and representative viewpoints; existing evidence verifies camera ordering and one fixed scene, not all orientations. Document actual noise rationale; a noisy diagnostic is not proof of evolved robustness.
5. Keep collision metrics explicit: current episode counts rising edges of above-floor robot contact, including purposeful bucket pushing; do not describe them as wall-only collisions or penalize all pushing as failure.
6. Assess achievable removal under the stock e-puck speed, 60 s duration, random starts and full arena. Run curriculum pilots early. Any default change requires justification, identical conditions for both final variants and transparent comparison; never quietly change the problem after seeing test results.
7. Freeze matched final configurations and disjoint training/validation/test seed schedules before held-out testing. Save all ten independent runs and actual compute. Select genomes on validation only. Three qualifying evolved-controller scenarios remain pending.
8. Keep student review and AI assistance records accurate; the report must not imply unconfirmed authorship or understanding.

## Report handoff

The accepted environment facts and baseline receipts can replace pending simulation-description fields in the current IEEEtran report. Retain placeholders for all unmeasured learning outcomes. Use the actual Webots screenshot from results/phase-b, with a caption identifying the fixed or randomized diagnostic shown. Do not treat 100% removal of a single diagnostic bucket as a learned success. The local integration owner can merge this review note without touching the ongoing simulator and algorithm implementation.
