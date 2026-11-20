"""
Core pieces of the pilot: genome, controller, evaluation, mutation, diversity.

Genome (one genome encodes body AND control, directly):
  body  : 5x5 int array of voxel types
          0 empty, 1 rigid, 2 soft, 3 horizontal actuator, 4 vertical actuator
  phase : 5x5 float array in [0, 2*pi), one timing offset per cell
          (only cells that are actuators use it)

Controller (open loop, no sensors):
  each actuator follows  target_length(t) = CENTER + AMP * sin(2*pi*t/PERIOD + phase[cell])
  EvoGym actions are target lengths in [0.6, 1.6], where 1.0 is the rest length.
"""
import warnings

warnings.filterwarnings("ignore")  # EvoGym / gymnasium print deprecation noise

import numpy as np
import gymnasium as gym
import evogym.envs  # noqa: F401  (registers the EvoGym environments)

gym.logger.min_level = 40  # hide gymnasium's "out of date version" warnings
from evogym import is_connected, has_actuator

GRID = (5, 5)
N_TYPES = 5
PERIOD = 25        # simulation steps per actuation cycle
AMP = 0.5
CENTER = 1.1       # so actions sweep the full allowed range [0.6, 1.6]
MAX_STEPS = 500    # same episode length on every terrain, so scores are comparable

# Every locomotion task used here rewards forward movement of the robot's centre of
# mass (delta x per step), plus small goal bonuses / failure penalties.
# So an episode's total reward is roughly "how far it got in 500 steps".
TRAIN_FIXED = ["Walker-v0"]
TRAIN_VARIED = ["Walker-v0", "UpStepper-v0"]
HELD_OUT = ["ObstacleTraverser-v1", "ObstacleTraverser-v0", "BridgeWalker-v0", "DownStepper-v0"]


def is_valid(body):
    """A body is usable if its voxels are all connected and it has at least one actuator."""
    return bool(is_connected(body) and has_actuator(body))


def random_genome(rng):
    while True:
        body = rng.integers(0, N_TYPES, size=GRID)
        if is_valid(body):
            phase = rng.uniform(0, 2 * np.pi, size=GRID)
            return body, phase


def mutate(body, phase, rng, p_cell=0.1, sigma=0.3, max_tries=100):
    """
    Body: each cell is redrawn from 0-4 with probability p_cell (as in Mertan & Cheney 2023).
    Phase: every cell gets small Gaussian noise.
    Retries until the new body is valid; falls back to the parent body if it never is.
    """
    new_body = body.copy()
    for _ in range(max_tries):
        candidate = body.copy()
        mask = rng.random(GRID) < p_cell
        candidate[mask] = rng.integers(0, N_TYPES, size=int(mask.sum()))
        if is_valid(candidate):
            new_body = candidate
            break
    new_phase = (phase + rng.normal(0.0, sigma, size=GRID)) % (2 * np.pi)
    return new_body, new_phase


def actions_at(t, act_phases):
    a = CENTER + AMP * np.sin(2 * np.pi * t / PERIOD + act_phases)
    return np.clip(a, 0.6, 1.6)


def evaluate(body, phase, env_id, max_steps=MAX_STEPS, render_mode=None, frame_every=0):
    """
    Run one episode and return the total reward.
    If frame_every > 0 (and render_mode='rgb_array'), also return the captured frames.
    The open-loop controller and EvoGym physics are deterministic, thus one episode is enough.
    """
    body = np.asarray(body, dtype=int)
    if not is_valid(body):
        return (-10.0, []) if frame_every else -10.0
    env = gym.make(env_id, body=body, max_episode_steps=max_steps,
                   render_mode=render_mode, disable_env_checker=True)
    frames = []
    total = 0.0
    try:
        env.reset(seed=0)
        # EvoGym numbers voxels row by row over the 5x5 grid (empty cells included),
        # so voxel index i sits at row i // 5, column i % 5.
        idx = env.unwrapped.get_actuator_indices("robot")
        rows, cols = np.divmod(idx, GRID[1])
        act_phases = np.asarray(phase)[rows, cols]
        for t in range(max_steps):
            _, r, terminated, truncated, _ = env.step(actions_at(t, act_phases))
            total += float(r)
            if frame_every and t % frame_every == 0:
                frames.append(env.render())
            if terminated or truncated:
                break
    except Exception:
        total = -10.0
    finally:
        env.close()
    if not np.isfinite(total):
        total = -10.0
    return (total, frames) if frame_every else total


def evaluate_task(task):
    """Picklable wrapper for multiprocessing: task = (body, phase, env_id)."""
    body, phase, env_id = task
    return evaluate(body, phase, env_id)


def body_diversity(bodies):
    """Mean pairwise Hamming distance: for every pair of bodies, count cells that differ (0-25)."""
    B = np.stack([np.asarray(b).ravel() for b in bodies])
    n = len(B)
    if n < 2:
        return 0.0
    d = (B[:, None, :] != B[None, :, :]).sum(-1)
    return float(d[np.triu_indices(n, 1)].mean())


def body_diversity_ta(bodies):
    """
    Same idea, but with the body distance from Tanaka & Aranha (2022), Eq. 2, which their
    speciation uses: same type = 0, both filled but different type = 0.5,
    one empty and the other filled = 1. Mean over all pairs (0-25).
    """
    B = np.stack([np.asarray(b).ravel() for b in bodies])
    n = len(B)
    if n < 2:
        return 0.0
    a, b = B[:, None, :], B[None, :, :]
    filled_a, filled_b = a != 0, b != 0
    d = np.where(a == b, 0.0, np.where(filled_a & filled_b, 0.5, 1.0)).sum(-1)
    return float(d[np.triu_indices(n, 1)].mean())


def unique_bodies(bodies):
    return len({np.asarray(b).tobytes() for b in bodies})
