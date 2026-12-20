"""Independent event checklist for an observed *offline* double-tap trace.

The toy arena emits no qualified backboard/aerial events. These predicates
validate supplied measurements and are not detectors or skill certificates.
"""
from dataclasses import dataclass
from typing import Literal

Kind = Literal["car_touch","backboard","floor","goal"]
Surface = Literal["blue_end","orange_end"]


@dataclass(frozen=True, slots=True)
class Beat:
    tick: int
    kind: Kind
    team: int | None = None
    # Stable offline car identifier, not an account identifier.
    car: str | None = None
    surface: Surface | None = None
    airborne: bool | None = None


def verify_double_tap(items: list[Beat], side: int, *, max_ticks=420) -> tuple[bool,str]:
    """Only judge a bounded clip beginning at the proposed first ball touch."""
    if type(side) is not int or side not in (0,1) or type(max_ticks) is not int or max_ticks<=0:
        raise ValueError("invalid side or tick bound")
    if len(items)!=4:
        return False,"requires exactly four decisive events, no intervening floor/other touches"
    if any(type(e.tick) is not int or e.tick<0 for e in items):
        return False,"missing valid physics tick"
    if any(a.tick>=b.tick for a,b in zip(items,items[1:])):
        return False,"event order is not independently resolved"
    first,wall,second,goal=items
    if goal.tick-first.tick>max_ticks:
        return False,"outside predeclared fixture window"
    if tuple(x.kind for x in items)!=("car_touch","backboard","car_touch","goal"):
        return False,"not touch, backboard, touch, goal"
    if (first.team,second.team,goal.team)!=(side,side,side):
        return False,"wrong owner or goal direction"
    if not first.car or first.car!=second.car:
        return False,"touches not attributed to the same car"
    if wall.surface!=("orange_end" if side==0 else "blue_end"):
        return False,"not opposing backboard"
    if second.airborne is not True:
        return False,"airborne contact not verified"
    return True,"bounded sequence supported by supplied offline observations"
