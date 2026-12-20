"""Small transparent policies for experiments; no trained model included."""
from dataclasses import dataclass
from math import atan2, pi

from .model import Action, HALF_X, HALF_Y, GOAL_HALF_WIDTH, BALL_RADIUS, State, V, bounded, clamp, nose, wrap


@dataclass(frozen=True, slots=True)
class Tuning:
    aim: float = 2.8
    lead: float = .12
    setback: float = 445
    flank: float = 650
    boost_angle: float = .27


def angle(v: V):
    return atan2(v.y, v.x)


def drive(car, target: V, cfg: Tuning, allow_boost=True, allow_reverse=False):
    delta = target - car.p
    error = wrap(angle(delta) - car.yaw) if delta.flat().norm() > 1e-6 else 0
    travel = car.v.dot(nose(car.yaw))
    if allow_reverse and (abs(error) > 1.76 or (travel < -100 and abs(error) > 1.36)):
        reverse_error = wrap(error + pi)
        return Action(throttle=-.77, steer=bounded(-reverse_error * cfg.aim, 1.0))
    throttle = 1.0 if abs(error) < 1.08 else .45
    # At the back of the car choose one direction, not opposite commands
    # on successive samples straddling the +/-pi wrap boundary.
    steering_error = pi if abs(error) >= 2.90 else error
    boost = allow_boost and car.boost > .02 and abs(error) < cfg.boost_angle and delta.flat().norm() > 460 and car.v.norm() < 2140
    return Action(throttle=throttle, steer=bounded(steering_error * cfg.aim, 1.0),
                  boost=boost, handbrake=abs(error) > .95 and car.v.norm() > 640)


def chase(state: State, team: int, boost: bool = False):
    car = state.cars[team]
    return drive(car, state.ball.p, Tuning(), allow_boost=boost) if car.grounded else Action()


def projects_inside_goal(car: V, contact: V, margin: float = 135) -> bool:
    """Ground-only aiming diagnostic; a ray is not a predicted collision."""
    dy = contact.y - car.y
    if dy <= 1e-6:
        return False
    x = contact.x + (HALF_Y - contact.y) * (contact.x - car.x) / dy
    return abs(x) <= GOAL_HALF_WIDTH - BALL_RADIUS - margin


def decision(state: State, team: int, cfg: Tuning = Tuning()) -> Action:
    # Practice in blue orientation; one 180-degree world rotation preserves
    # both handedness and the signs of local controls.
    car = state.cars[team]
    ball = state.ball
    if team == 1:
        car, ball = car.flip_side(), ball.flip_side()
    if not car.grounded:
        # Settle toward level rather than trying to invent an immediate cool-down reset.
        return Action(pitch=bounded(car.pitch * 2, 1), roll=bounded(-car.roll * 2, 1))
    future = ball.p + ball.v * cfg.lead
    future = V(clamp(future.x, -HALF_X + 150, HALF_X - 150), clamp(future.y, -HALF_Y + 100, HALF_Y + 30))
    goal = V(0, HALF_Y + 170)
    aim = (goal - future).flat().unit()
    if aim.norm() < 1e-8:
        aim = V(0, 1)
    line = (car.p - future).flat()
    along = line.dot(aim)
    side = V(aim.y, -aim.x)
    lateral = line.dot(side)
    distance = line.norm()
    behind = future - aim * cfg.setback
    wrong_side = along > -180
    if wrong_side and distance < 1600:
        # Circle rather than striking the ball back into our own end.
        sign = 1 if lateral > .001 else -1 if lateral < -.001 else (1 if future.x <= 0 else -1)
        if abs(future.x + side.x * cfg.flank * sign) > HALF_X - 280:
            sign *= -1
        radial = line.unit() if distance > 1e-8 else aim
        tangent = V(radial.y, -radial.x) * sign
        shape = tangent * 600 + radial * clamp((cfg.flank - distance) * 2, -320, 680)
        return drive(car, car.p + shape, cfg, allow_boost=False, allow_reverse=True)
    # The straight ray does not model inherited ball velocity. Restrict
    # this stronger gate to slow starts rather than declining moving shots.
    approach = (abs(lateral) <= max(105.0, -along * .34)
                and (ball.v.flat().norm()>190 or projects_inside_goal(car.p, future)))
    target = future if approach else behind
    if not approach and (target - car.p).flat().norm() < 45:
        target = behind - aim * 155
    # Do not leap at every elevated ball. Projected ground approach remains
    # visible and energy-preserving until genuine aerial planning is validated.
    return drive(car, target, cfg, allow_boost=approach and ball.p.z < 228)


def dodge_demo(state: State, team: int):
    """One-tick press/release/press timing demonstration, not a speedflip."""
    n = state.tick
    if n == 24:
        return Action(throttle=1, jump=True)
    if 25 <= n < 35:
        return Action(throttle=1)
    if n == 35:
        return Action(throttle=1, pitch=-1, jump=True)
    car = state.cars[team]
    if not car.grounded:
        return Action(pitch=bounded(car.pitch * 2, 1), roll=bounded(-car.roll * 2, 1))
    return Action(throttle=1)
