"""
Watch or record the best robot from a run.

  python make_gif.py results/fixed_seed0 --live                       (opens a window)
  python make_gif.py results/fixed_seed0 --env Walker-v0              (saves a GIF)
  python make_gif.py results/fixed_seed0 --env ObstacleTraverser-v1   (on unseen terrain)

GIFs are saved to figures/<run>_<env>.gif
"""
import argparse
import os

import numpy as np
from PIL import Image

import evo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--env", default="Walker-v0")
    ap.add_argument("--rank", type=int, default=0, help="0 = best robot, 1 = second best, ...")
    ap.add_argument("--live", action="store_true", help="show a window instead of saving a GIF")
    ap.add_argument("--every", type=int, default=3, help="keep every n-th frame")
    args = ap.parse_args()

    data = np.load(os.path.join(args.run, "final_population.npz"))
    i = int(np.argsort(data["fitness"])[::-1][args.rank])
    body, phase = data["bodies"][i], data["phases"][i]
    print(f"robot rank {args.rank} (training fitness {data['fitness'][i]:.3f}):\n{body}")

    if args.live:
        reward = evo.evaluate(body, phase, args.env, render_mode="human")
        print(f"{args.env}: reward {reward:.3f}")
        return

    reward, frames = evo.evaluate(body, phase, args.env, render_mode="rgb_array", frame_every=args.every)
    os.makedirs("figures", exist_ok=True)
    run_name = os.path.basename(os.path.normpath(args.run))
    path = os.path.join("figures", f"{run_name}_{args.env}.gif")
    images = [Image.fromarray(np.asarray(f)) for f in frames if f is not None]
    images = [im.resize((im.width // 2, im.height // 2)) for im in images]  # keep the GIF small
    if not images:
        print("No frames were captured. Try --live and screen-record the window instead.")
        return
    images[0].save(path, save_all=True, append_images=images[1:], duration=40, loop=0)
    print(f"{args.env}: reward {reward:.3f} | saved {path} ({len(images)} frames)")


if __name__ == "__main__":
    main()
