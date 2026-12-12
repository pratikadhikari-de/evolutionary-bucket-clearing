# Presentation and Q&A preparation

## Trace one observation by hand

Suppose one hidden neuron sees centre-camera value 0.75 with weight 2.0 and zero
other inputs or bias. Its activation is tanh(1.5) ≈ 0.9051. If its weight to the
left output is 0.7 with bias 0.1, the left output is tanh(0.7336). The requested
left velocity is about 3.93 rad/s after multiplying by 6.28. A right output
weight of −0.4 and zero bias gives 6.28 tanh(−0.3621) ≈ −2.18 rad/s. Independent
motor noise is added before clipping. Find these weights in the saved genome
by counting from each block's row-major starting index.

## Explain the goal and its proxies

With four initial buckets, two removed and one remaining bucket's path distance
halved, the removal term is 0.5 and the progress term is 0.5/4 if the last
bucket has no net movement. The total is 0.50875. If the robot exits, the
episode scores −1 even when it removed two buckets. Explain why direct distance
can shrink while the shortest route around the T grows, and why a bucket
returning to its start earns zero progress.

## Diagnose repeated turning

Forward speed is proportional to the sum of the signed wheel velocities.
Yaw rate is proportional to their difference. Near-equal commands with
opposite signs therefore turn the body while translating very little. Use the
wheel traces and robot positions together. Opposite commands alone also occur
on useful turns. A policy that turns for most of a layout and never changes a
bucket's position earns zero removal and zero displacement credit. It can
still rank above a policy that exits and receives −1.

## Student review checkpoints

- Explain each of the 13 inputs and identify where robot and bucket coordinates
  first enter the host results.
- Decode a real genome, reproduce the numerical forward pass and explain the
  different effects of the weight bound and tanh.
- Score a safe partial episode and a boundary episode manually, then reproduce
  one saved Webots trial.
- Explain the limitations of a current-frame policy and approximate distance
  field. Record who completed each review in [AI assistance](AI_ASSISTANCE.md).
