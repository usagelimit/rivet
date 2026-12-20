"""Generate local test games and deterministic traces. No sockets or client bridge."""
import argparse
import json
import random
from dataclasses import asdict, replace
from math import pi
from pathlib import Path

from . import __version__
from .arena import step
from .model import Action, Ball, Car, State, V, BALL_RADIUS, CAR_REST, TICK_HZ
from .policy import Tuning, chase, decision, dodge_demo

SCENARIOS = ("ground-shot", "rolling-ball", "wrong-side", "kickoff", "dodge-demo")
POLICIES = ("rivet", "chase", "chase-boost", "idle", "dodge-demo")


def initial(scenario, seed):
    rng = random.Random(seed)
    x = rng.uniform(-800, 800)
    b = Ball(V(x * .6, rng.uniform(-480, 820), BALL_RADIUS))
    blue = Car(V(b.p.x + rng.uniform(-350, 350), b.p.y - rng.uniform(900, 1450), CAR_REST), yaw=pi / 2, boost=52)
    orange = Car(V(-x, 3250, CAR_REST), yaw=-pi / 2, boost=36)
    if scenario == "rolling-ball":
        b = replace(b, v=V(rng.choice((-1, 1)) * rng.uniform(280, 480), rng.uniform(80, 360)))
    elif scenario == "wrong-side":
        blue = replace(blue, p=V(b.p.x + rng.choice((-1, 1))*rng.uniform(90, 270), b.p.y + 350, CAR_REST), yaw=-pi / 2)
    elif scenario == "kickoff":
        b = Ball(V(0, 0, BALL_RADIUS))
        blue = Car(V(0, -2300, CAR_REST), yaw=pi / 2)
        orange = Car(V(0, 2300, CAR_REST), yaw=-pi / 2)
    elif scenario == "dodge-demo":
        b = Ball(V(1600, 3800, BALL_RADIUS))
        blue = Car(V(0, -1800, CAR_REST), yaw=pi / 2, boost=0)
    elif scenario != "ground-shot":
        raise ValueError("unknown scenario")
    return State(0, (blue, orange), b)


def control(name, state, team, cfg):
    if name == "rivet":
        return decision(state, team, cfg)
    if name in ("chase", "chase-boost"):
        return chase(state, team, boost=name=="chase-boost")
    if name == "dodge-demo":
        return dodge_demo(state, team)
    if name == "idle":
        return Action()
    raise ValueError("unknown policy")


def snapshot(state, actions, events):
    return {
        "tick": state.tick,
        "cars": [{"p": c.p.tuple(), "v": c.v.tuple(), "yaw": c.yaw, "pitch": c.pitch,
                  "roll": c.roll, "boost": c.boost, "grounded": c.grounded} for c in state.cars],
        "ball": {"p": state.ball.p.tuple(), "v": state.ball.v.tuple()},
        "score": state.score, "controls": [asdict(a) for a in actions], "events": events,
    }


def run(scenario="ground-shot", seed=4, blue="rivet", orange="idle", seconds=12, trace=False, cfg=Tuning(), mirror=False):
    if not isinstance(seconds, int) or not 1 <= seconds <= 60:
        raise ValueError("episode length must be an integer 1–60 seconds")
    state = initial(scenario, seed)
    names = (blue, orange)
    if mirror:
        state = replace(state, cars=tuple(c.flip_side() for c in reversed(state.cars)), ball=state.ball.flip_side())
        names = names[::-1]
    actions = (Action(), Action())
    frames = [snapshot(state, actions, ())] if trace else []
    events = []
    for _ in range(seconds*TICK_HZ):
        actions = tuple(control(name, state, i, cfg) for i, name in enumerate(names))
        state, seen = step(state, actions)
        events.extend((state.tick, label, team) for label, team in seen)
        # Include exact event frames even though routine viewer frames are 30 Hz.
        if trace and (state.tick % 4 == 0 or seen):
            frames.append(snapshot(state, actions, seen))
        if state.done:
            break
    if trace and frames[-1]["tick"] != state.tick:
        frames.append(snapshot(state, actions, ()))
    summary = {
        "engine": "rivet-box-v1", "version": __version__, "scenario": scenario,
        "seed": seed, "mirrored": mirror, "policies": names, "tick_hz": TICK_HZ,
        "ticks": state.tick, "end": "goal" if state.done else "timeout",
        "score": state.score, "events": events,
    }
    return summary, frames


def match_cli(args):
    summary, frames = run(args.scenario, args.seed, args.blue, args.orange, args.seconds, bool(args.trace))
    if args.trace:
        path = Path(args.trace)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"summary":summary,"frames":frames}, separators=(",",":"), allow_nan=False) + "\n",
                        encoding="utf-8")
    print(json.dumps(summary, indent=2, allow_nan=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", choices=SCENARIOS, default="ground-shot")
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--blue", choices=POLICIES, default="rivet")
    ap.add_argument("--orange", choices=POLICIES, default="idle")
    ap.add_argument("--seconds", type=int, choices=range(1,61), default=12, metavar="1..60")
    ap.add_argument("--trace", help="Write Rivet trace JSON (not a Rocket League replay).")
    match_cli(ap.parse_args())


if __name__ == "__main__":
    main()
