# Graphical Webots evidence

The images below are actual Webots viewport exports. The replays use
saved ANN genomes and physical actuation. The image times and poses are
recorded alongside the raw observations, wheel commands and collection events.

| Replay | Environment / noise | Buckets | Simulated stop | Boundary | Contacts |
|---|---|---:|---:|---:|---:|
| [Evolved fixed-layout success](tuning-fixed/sequence/replay.json) | 376851 / 1535838 | 1 of 1, 100% | 6.048 s, clearance | 0 | 11 |
| [Evolved full-layout partial collection](full-training-partial/replay.json) | 701336 / 1371451 | 1 of 7, 14.29% | 8.064 s, boundary | 1 | 6 |
| [Full-layout wall-contact failure](wall-timeout/replay.json) | 996653 / 1681161 | 0 of 7, 0% | 60.000 s, time limit | 0 | 93 |
| [Held-out turning-in-place failure](../held-out/episodes/mutation-37-3000002.json.gz) | 3000002 / 3001002 | 0 of 3, 0% | 60.000 s, time limit | 0 | 0 |

## Fixed-layout success

Genome [fcfd2b63…](tuning-fixed/genome.json) was a changed offspring from
evolution seed 131, generation 2, member 2, in the sigma 0.10 pilot. The
episode cleared the east opening at 6.096 s in training and 6.048 s in the
graphical replay, a difference of one control interval. This is a fixed
curriculum episode outside the held-out distribution.

| Time | Photograph | Observed state |
|---:|---|---|
| 0 s | [Initial arena](tuning-fixed/sequence/frame-0000.jpg) | Robot centre at x=0.560 m, bucket centre at x=0.780 m |
| 1.440 s | [Approach](tuning-fixed/sequence/frame-0030.jpg) | Robot centre advances to x=0.610 m, bucket still at x=0.780 m |
| 4.320 s | [Physical push](tuning-fixed/sequence/frame-0090.jpg) | Robot x=0.776 m, bucket x=0.857 m |
| 6.048 s | [Collection and final state](tuning-fixed/sequence/final.jpg) | Bucket centre crosses x=1.000 m through the east gap, robot centre x=0.922 m |

[Robot and bucket trajectories](tuning-fixed/figures/trajectory-replay.pdf)
and [sensor and wheel traces](tuning-fixed/figures/sensors-replay.pdf).

```sh
python scripts/evaluate.py --mode fixed --seeds 376851 --noise-seed 1535838 \
  --gui --pause --trace --genome results/scenarios/tuning-fixed/genome.json \
  --output /tmp/fixed-replay.json
```

## Full-layout partial collection

This genome came from mutation-only evolution seed 23, generation 3,
member 3. Orange bucket 2 began at approximately (0.090, 0.900) m. It crossed
the north boundary at 7.248 s. The robot continued through the gap and
triggered the boundary check by 8.064 s. This is a training failure and has
no rank in the held-out distribution.

| Time | Photograph | Observed state |
|---:|---|---|
| 0 s | [Full arena and seven seeded buckets](full-training-partial/frame-0000.jpg) | Four gaps, light and T-wall visible alongside the starting arrangement |
| 2.400 s | [Early movement](full-training-partial/frame-0050.jpg) | All buckets at their initial positions |
| 4.800 s | [Approach to bucket 2](full-training-partial/frame-0100.jpg) | Robot centre roughly 0.123 m from bucket centre |
| 7.200 s | [Physical push at north gap](full-training-partial/frame-0150.jpg) | Bucket centre y=0.999 m, 0.048 s before the measured crossing |
| 8.064 s | [Post-exit boundary failure](full-training-partial/final.jpg) | One collected, six remain |

[Saved genome](full-training-partial/genome.json),
[robot and bucket trajectories](full-training-partial/figures/trajectory-replay.pdf)
and [sensor and wheel traces](full-training-partial/figures/sensors-replay.pdf).

```sh
python scripts/evaluate.py --mode full --seeds 701336 --noise-seed 1371451 \
  --gui --pause --trace --genome results/scenarios/full-training-partial/genome.json \
  --output /tmp/full-replay.json
```

## Full-layout wall-contact failure

The mutation-only seed 23 genome is from generation 4, member 7. The
robot centre moved from (0.144, 0.138) m to (0.907, −0.878) m before
the time limit. Wheels were commanded in opposite directions in 198 of
314 recorded samples (63.1%). This episode includes both travel and
turning. It had 93 separate contact events and no collection. The contact
counter does not identify the struck object. This training case has no
rank in the held-out distribution.

| Time | Photograph | Observed robot centre |
|---:|---|---|
| 0 s | [Initial arena](wall-timeout/frame-0000.jpg) | (0.144, 0.138) m |
| 9.984 s | [Near the central obstacle](wall-timeout/frame-0208.jpg) | (0.232, 0.065) m |
| 30.000 s | [Near the south wall](wall-timeout/frame-0625.jpg) | (0.340, −0.708) m |
| 50.016 s | [Near the southeast corner](wall-timeout/frame-1042.jpg) | (0.883, −0.880) m |
| 60.000 s | [Timeout with all buckets inside](wall-timeout/final.jpg) | (0.907, −0.878) m |

[Saved genome](wall-timeout/genome.json),
[robot and bucket trajectories](wall-timeout/figures/trajectory-replay.pdf)
and [sensor and wheel traces](wall-timeout/figures/sensors-replay.pdf).

```sh
python scripts/evaluate.py --mode full --seeds 996653 --noise-seed 1681161 \
  --gui --pause --trace --genome results/scenarios/wall-timeout/genome.json \
  --output /tmp/wall-timeout-replay.json
```

## Held-out turning-in-place failure

The [mutation-only champion](held-out-spin/genome.json) was selected before
held-out testing. At all 313 sampled wheel commands the signs were opposite.
The mean left and right commands were −4.124 and +4.389 rad/s. The robot's
position stayed within a bounding box with a 4.94 mm diagonal. It finished
2.86 mm from its start. All three buckets remained inside. This 0% result
tied the other 18 valid held-out results.

The graphical reproduction exported four actual Webots frames before its
socket timed out. The complete result, wheel traces and positions come
from the headless episode with the same genome and seeds.

| Time | Photograph |
|---:|---|
| 0 s | [Initial arena](held-out-spin/frame-0000.jpg) |
| 9.984 s | [First turning snapshot](held-out-spin/frame-0208.jpg) |
| 30.000 s | [Second turning snapshot](held-out-spin/frame-0625.jpg) |
| 50.016 s | [Third turning snapshot](held-out-spin/frame-1042.jpg) |

[Robot and bucket trajectories](held-out-spin/figures/trajectory-mutation-37-3000002.pdf)
and [sensor and wheel traces](held-out-spin/figures/sensors-mutation-37-3000002.pdf).

```sh
BUCKET_WEBOTS_EPISODE_TIMEOUT=300 python scripts/evaluate.py \
  --config results/held-out/config.json --mode full --seeds 3000002 \
  --noise-seed 3001002 --gui --pause --trace \
  --genome results/scenarios/held-out-spin/genome.json --output /tmp/turning-replay.json
```
