# Design decisions

## Feedforward network

The policy consumes the thirteen normalized features listed in
[development status](DEVELOPMENT_STATUS.md). A dense 13–8–2 network is small
enough to inspect by hand. Both layers use tanh, which permits forward, reverse
and turning commands. Motor noise and physical clipping follow wheel scaling.
The 130 real genes are row-major W1 (104), b1 (8), W2 (16), b2 (2). The absolute
bound of 5 keeps mutations finite. A centred Gaussian with standard deviation
0.55 starts most weights nearer the sensitive part of tanh. These settings are
initial choices. A larger network increases search dimension. Recurrence would
allow information about recently seen buckets to survive occlusion, at the
cost of extra genes and per-episode state. The feedforward controller can
respond to the current frame and may repeat the same manoeuvre from visually
similar positions.

## Fitness

Each safe episode scores removed fraction plus 0.07 times the net remaining
bucket progress normalized by the initial count. A boundary violation
overrides the episode score to −1. For a fixed bucket count, removing one more
bucket beats the largest possible change in shaping because
`0.07(2N−1) < 1` for `N ≤ 7`. A separate ordering across multiple layouts is
necessary to enforce this priority for averages of different fractions.
Removed buckets contribute exclusively through the removal fraction. An
approach bonus and cumulative motion were omitted because repeatedly approaching
or shifting a bucket can produce activity without improving clearance.

Direct Euclidean and Manhattan distances to legal gap segments are cheap, but
ignore the T-wall. Dijkstra propagates distances from the four gaps on a 25 mm
grid using eight neighbours. Occupancy inflates obstacles by the bucket radius
plus half a cell diagonal. Diagonal moves require free adjacent axial cells.
Bilinear interpolation smooths distance in free cells. Near blocked cells the
closest free grid sample is used with a local offset. This introduces grid error
and estimates geometric reachability for the bucket centre. It does not model
the additional space or force the robot requires to line up a push. Webots
still determines real motion and valid collection. The distance function is
used by the host evaluator and receives no role in observation or actuation.

## Evolution and layout schedules

Tournament selection of three samples keeps selection pressure easy to explain.
One elite preserves a strong genome while every candidate, including the elite,
is scored on the new common layouts. Gaussian mutation changes independently
selected genes. A single uniform interpolation coefficient blends two bounded
parents in the crossover configuration. This preserves the bounds before mutation,
but hidden neurons can be permuted without changing a network's behaviour.
Interpolation may combine different features at the same index. Mutation-only is
the matched control for that trade-off.

Initialization, genetic operators and training layouts use separate NumPy
seed streams. Independent evolution seeds pair the mutation and crossover
budgets and training layouts. Fixed full validation seeds are shared across
conditions. The held-out seed namespace is disjoint from training and validation.
Evolutionary selection orders candidates by fewer violations, higher exact mean
removal fraction, then higher progress. Scalar fitness is saved for reporting.
