"""Optimize five transparent controller gains using a bounded local dev bank.

Evaluation never changes the installed baseline. The generated config is
experimental and tied to the toy simulator and the declared development seeds.
"""
import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from .evaluate import TASKS, evaluate
from .policy import Tuning

BUILDS = (
    ("base", {}),
    ("steer-soft", {"aim": 2.1}),
    ("steer-sharp", {"aim": 3.6}),
    ("short-lead", {"lead": .05}),
    ("long-lead", {"lead": .21}),
    ("wide-flank", {"flank": 800}),
    ("tight-boost", {"boost_angle": .17}),
    ("setback-wide", {"setback": 580}),
)


def compare(summary):
    scores = summary["per_scenario"]
    return (sum(scores[k]["goals"] for k in TASKS),
            -sum(scores[k]["conceded"] for k in TASKS),
            scores["ground-shot"]["goals"], scores["wrong-side"]["goals"])


def tune(count=7, seconds=9):
    # Never route evaluator's held-out seed numbers into this development sweep.
    outcomes = []
    for name, delta in BUILDS:
        settings = replace(Tuning(), **delta)
        measured = evaluate("rivet",start=30,seeds=count,cfg=settings,seconds=seconds)
        outcomes.append({"label":name,"tuning":asdict(settings),"rank":compare(measured),
                         "metrics":measured["per_scenario"]})
    winner = max(outcomes, key=lambda x: x["rank"])
    return {"engine":"rivet-box-v1","dev_seeds":[30,30+count-1],"seconds":seconds,
            "search":"fixed development grid; ties keep the first candidate",
            "winner":winner,"candidates":outcomes}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds",type=int,choices=range(1,17),default=7,metavar="1..16")
    ap.add_argument("--seconds",type=int,choices=range(1,21),default=9,metavar="1..20")
    ap.add_argument("--json",type=Path)
    a=ap.parse_args()
    result=tune(a.seeds,a.seconds)
    if a.json:
        a.json.parent.mkdir(parents=True,exist_ok=True)
        a.json.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["winner"],indent=2))


if __name__=="__main__":
    main()
