"""Verify one physical bucket push using the stock e-puck wheel motors."""

import os
from pathlib import Path

from controller import Supervisor


ARENA_HALF_WIDTH = 1.0
GAP_HALF_WIDTH = 0.15
BUCKET_RADIUS = 0.05
# Conservative footprint for the stock e-puck body and wheels.
ROBOT_RADIUS = 0.04
WHEEL_SPEED = 3.0
TIME_LIMIT = 12.0


def finish(robot, passed, description):
    """Report the measured result and exit in batch mode or pause the GUI."""
    status = "PASS" if passed else "FAIL"
    result = f"BUCKET_SMOKE {status} {description}"
    print(result, flush=True)
    receipt = os.environ.get("BUCKET_SMOKE_RECEIPT")
    if receipt:
        Path(receipt).write_text(result + "\n", encoding="utf-8")
    image_path = os.environ.get("BUCKET_SMOKE_IMAGE")
    if image_path:
        robot.exportImage(image_path, 95)
    if os.environ.get("BUCKET_SMOKE_QUIT") == "1":
        robot.simulationQuit(0 if passed else 1)
    else:
        robot.simulationSetMode(Supervisor.SIMULATION_MODE_PAUSE)


def main():
    """Drive straight and check the bucket and robot positions after each step."""
    robot = Supervisor()
    step_ms = int(robot.getBasicTimeStep())
    body = robot.getSelf()
    bucket = robot.getFromDef("TEST_BUCKET")
    motors = [robot.getDevice(f"{side} wheel motor") for side in ("left", "right")]
    for motor in motors:
        motor.setPosition(float("inf"))
        motor.setVelocity(WHEEL_SPEED)

    passed = False
    reason = "time limit reached"
    while robot.step(step_ms) != -1:
        robot_x, robot_y, _ = body.getPosition()
        bucket_x, bucket_y, _ = bucket.getPosition()
        if max(abs(robot_x), abs(robot_y)) + ROBOT_RADIUS > ARENA_HALF_WIDTH:
            reason = "robot footprint left the arena"
            break
        if bucket_x > ARENA_HALF_WIDTH:
            passed = abs(bucket_y) + BUCKET_RADIUS <= GAP_HALF_WIDTH
            reason = "east gap crossed" if passed else "bucket crossed outside the east gap"
            break
        if robot.getTime() >= TIME_LIMIT:
            break
    else:
        return

    for motor in motors:
        motor.setVelocity(0.0)
    finish(
        robot,
        passed,
        f"{reason}, time_s={robot.getTime():.3f}, "
        f"bucket_xy=({bucket_x:.4f}, {bucket_y:.4f}), robot_xy=({robot_x:.4f}, {robot_y:.4f})",
    )


if __name__ == "__main__":
    main()
