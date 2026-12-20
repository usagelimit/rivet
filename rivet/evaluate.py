"""Paired, withheld-seed evaluation against a frozen control-only opponent."""
import argparse
import json
from pathlib import Path

from .policy import Tuning
from .runner import run

TASKS = ("ground-shot", "rolling-ball", "wrong-side")


def evaluate(policy="rivet", start=26000, seeds=10, cfg=Tuning(), seconds=8, opponent="idle"):
    """Score from the evaluated policy's perspective in either arena orientation."""
    cases = []
    for scenario in TASKS:
        for seed in range(start, start+seeds):
            for mirror in (False, True):
                side = int(mirror)
                report, _ = run(scenario, seed, policy, opponent, seconds, cfg=cfg, mirror=mirror)
                touches = [t for t, kind, team in report["events"] if kind == "ball_contact" and team == side]
                impacts = [t for t, kind, team in report["events"] if kind == "ball_impact" and team == side]
                cases.append({
                    "scenario":scenario,"seed":seed,"mirror":mirror,"ticks":report["ticks"],
                    "scored":report["score"][side]>0,"conceded":report["score"][1-side]>0,
                    "first_contact":touches[0] if touches else None,
                    "first_impact":impacts[0] if impacts else None,
                    "own_goal":any(kind=="own_goal_last_touch" and team==side for _,kind,team in report["events"])
                })
    sums = {
        key: {
            "runs":len(rows), "goals":sum(x["scored"] for x in rows),
            "conceded":sum(x["conceded"] for x in rows), "own_goals":sum(x["own_goal"] for x in rows),
            "touch_runs":sum(x["first_contact"] is not None for x in rows),
            "impact_runs":sum(x["first_impact"] is not None for x in rows),
            "mirrored_disagreements":sum((a["scored"],a["conceded"],a["first_contact"],a["ticks"])
                                          !=(b["scored"],b["conceded"],b["first_contact"],b["ticks"])
                                          for a,b in zip(rows[::2],rows[1::2])),
        } for key in TASKS for rows in [[x for x in cases if x["scenario"]==key]]
    }
    return {"policy":policy,"opponent":opponent,"seed_range":[start,start+seeds-1],
            "one_pair_is_one_seed_block":True,"per_scenario":sums,"cases":cases}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=int,default=26000)
    p.add_argument("--seeds",type=int,choices=range(1,101),default=10,metavar="1..100")
    p.add_argument("--seconds",type=int,choices=range(1,61),default=8,metavar="1..60")
    p.add_argument("--json",type=Path,help="Save per-seed evidence as JSON.")
    p.add_argument("--opponent",choices=("idle","chase","chase-boost"),default="idle")
    a=p.parse_args()
    output=[evaluate(name,a.start,a.seeds,seconds=a.seconds,opponent=a.opponent)
            for name in ("rivet","chase","chase-boost")]
    if a.json:
        a.json.parent.mkdir(parents=True,exist_ok=True)
        a.json.write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    for ev in output: print(ev["policy"], json.dumps(ev["per_scenario"],sort_keys=True))


if __name__=="__main__":
    main()
