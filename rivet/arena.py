"""Deterministic local box arena; not RocketSim and not native Rocket League."""
from dataclasses import replace
from math import copysign, cos, hypot, pi

from .model import (
    Action, Ball, Car, State, V, DT, HALF_X, HALF_Y, CEILING, GOAL_HEIGHT,
    GOAL_HALF_WIDTH, BALL_RADIUS, CAR_RADIUS, CAR_REST, CAR_MAX, BALL_MAX,
    INITIAL_JUMP, JUMP_HOLD_TICKS, SECOND_PRESS_TICKS, bounded, clamp, nose, wrap,
)

GRAVITY = 650
BOOST_DRAIN = 33.3
DODGE_SPIN_TICKS = 31  # model-only torque duration, not a game rule
GOAL_MARGIN = BALL_RADIUS
# Calibration anchors from Sam Mish's published no-powerslide ground-curvature fit.
TURN_POINTS = ((0,.00690),(500,.00398),(1000,.00235),(1500,.001375),
               (1750,.00110),(2300,.00088))


def turn_curvature(speed: float) -> float:
    speed=abs(speed)
    for (a, low),(b,high) in zip(TURN_POINTS,TURN_POINTS[1:]):
        if speed<=b:
            return low+(high-low)*(speed-a)/(b-a)
    return TURN_POINTS[-1][1]

Event = tuple[str, int]


def move_car(c: Car, a: Action, team: int) -> tuple[Car, list[Event]]:
    events = []
    rising = a.jump and not c.held
    yaw, pitch, roll = c.yaw, c.pitch, c.roll
    grounded = c.grounded
    air, finished, opening, used = c.air_ticks, c.jump_finished, c.jump_open, c.dodge_used
    boost, v = c.boost, c.v
    spin, spin_pitch, spin_roll = c.spin_ticks, c.spin_pitch, c.spin_roll
    floor_obstructed = c.floor_obstructed
    if grounded:
        # Ground turning depends on travel, not the throttle command.
        speed = v.dot(nose(yaw))
        curvature = turn_curvature(speed)
        yaw = wrap(yaw + a.steer * DT * speed * curvature * (1.23 if a.handbrake else 1.0))
        pitch = roll = 0
        fwd = nose(yaw)
        forward = v.dot(fwd)
        grip = 0.968 if a.handbrake else 0.79
        v = fwd * forward + (v - fwd * forward) * grip
        if abs(a.throttle) < 0.015:
            v = v * 0.993
        else:
            acc = 1460 - min(abs(forward), 1400) * 0.75
            if forward * a.throttle < -10:
                acc = 2050
            if (forward < 1400 and a.throttle > 0) or (forward > -1200 and a.throttle < 0):
                v += fwd * (acc * a.throttle * DT)
        if rising:
            v += V(0, 0, INITIAL_JUMP)
            grounded, opening, used = False, True, False
            air = finished = 0
            events.append(("jump", team))
    if not grounded:
        if c.grounded:
            # First press is consumed by takeoff, never also by a second jump.
            pass
        elif opening and (not a.jump or air >= JUMP_HOLD_TICKS):
            opening, finished = False, air
        if not c.grounded and rising and not opening and not used and air - finished <= SECOND_PRESS_TICKS:
            used = True
            if abs(a.pitch) + abs(a.roll) + abs(a.yaw) >= 0.5:
                facing = nose(yaw)
                lateral = nose(yaw + pi / 2)
                direction = (facing * -a.pitch + lateral * (a.yaw or a.roll)).unit()
                v += direction * 420 + V(0, 0, 40)
                raw_roll = a.roll if abs(a.roll) > .01 else a.yaw
                strength = hypot(a.pitch, raw_roll)
                spin = DODGE_SPIN_TICKS
                spin_pitch = a.pitch / strength if strength > .01 else 0
                spin_roll = raw_roll / strength if strength > .01 else 0
                events.append(("directional_dodge", team))
            else:
                v += V(0, 0, INITIAL_JUMP)
                events.append(("second_jump", team))
        if opening and a.jump and air < JUMP_HOLD_TICKS:
            v += V(0, 0, 510 * DT)
        yaw = wrap(yaw + a.yaw * 2.2 * DT)
        if spin:
            # The toy box integrates visible Euler rotations; it does not
            # model native dodge torque, camera, or yaw/pitch coupling.
            pitch = wrap(pitch + spin_pitch * 2*pi / DODGE_SPIN_TICKS)
            roll = wrap(roll + spin_roll * 2*pi / DODGE_SPIN_TICKS)
            spin -= 1
        else:
            pitch = wrap(pitch - a.pitch * 2.6 * DT)
            roll = wrap(roll + a.roll * 3.0 * DT)
        v += V(0, 0, -GRAVITY * DT)
        air += 1
    if a.boost and boost > 0:
        spent = min(BOOST_DRAIN * DT, boost)
        v += nose(yaw, pitch) * (990 * (spent / BOOST_DRAIN))
        boost -= spent
    v = v.capped(CAR_MAX)
    p = c.p + v * DT
    if abs(p.x) >= HALF_X - CAR_RADIUS:
        p, v = replace(p, x=bounded(p.x, HALF_X - CAR_RADIUS)), replace(v, x=0)
    if abs(p.y) >= HALF_Y - CAR_RADIUS:
        p, v = replace(p, y=bounded(p.y, HALF_Y - CAR_RADIUS)), replace(v, y=0)
    if p.z >= CEILING - CAR_RADIUS:
        p, v = replace(p, z=CEILING - CAR_RADIUS), replace(v, z=min(v.z, 0))
    if p.z <= CAR_REST:
        # Sphere-floor proxy: do not call an upside-down floor hit a
        # confirmed landing. The policy must rotate into the upright band.
        p = replace(p, z=CAR_REST)
        if cos(pitch) * cos(roll) >= .94:
            v = replace(v, z=max(v.z, 0))
            if not grounded:
                events.append(("land", team))
            grounded, opening, used = True, False, False
            pitch = roll = 0
            air = finished = spin = 0
            floor_obstructed = False
        else:
            if not floor_obstructed:
                events.append(("floor_not_upright", team))
            floor_obstructed = True
            opening, used, spin = False, True, 0
            v = replace(v * .97, z=max(v.z, 0))
    else:
        floor_obstructed = False
    return replace(c, p=p, v=v, yaw=yaw, pitch=pitch, roll=roll, boost=boost,
                   grounded=grounded, held=a.jump, air_ticks=air, jump_finished=finished,
                   jump_open=opening, dodge_used=used, spin_ticks=spin,
                   spin_pitch=spin_pitch, spin_roll=spin_roll, floor_obstructed=floor_obstructed), events


def goal_mouth(p: V) -> bool:
    return abs(p.x) <= GOAL_HALF_WIDTH - BALL_RADIUS and p.z <= GOAL_HEIGHT - BALL_RADIUS


def move_ball(ball: Ball) -> tuple[Ball, int | None]:
    p0 = ball.p
    v = ball.v * (0.99865 if p0.z <= BALL_RADIUS + 0.1 else 0.9995) + V(0, 0, -GRAVITY * DT)
    p = p0 + v * DT
    end_wall = HALF_Y - BALL_RADIUS
    # A swept entry-plane check stops a wide/high shot sliding diagonally
    # into the opening partway through the same tick.
    if abs(p0.y) <= end_wall < abs(p.y):
        line = copysign(end_wall, p.y)
        fraction = (line - p0.y) / (p.y - p0.y)
        if not goal_mouth(p0 + (p - p0) * fraction):
            p = replace(p, y=line)
            v = replace(v, y=-copysign(abs(v.y) * .73, line))
    if abs(p.y) >= HALF_Y + GOAL_MARGIN and abs(p.y) > abs(p0.y):
        line = copysign(HALF_Y + GOAL_MARGIN, p.y)
        fraction = (line - p0.y) / (p.y - p0.y)
        if 0 <= fraction <= 1 and goal_mouth(p0 + (p - p0) * fraction):
            return Ball(p, v), 0 if p.y > 0 else 1
    if abs(p.x) > HALF_X - BALL_RADIUS:
        p, v = replace(p, x=bounded(p.x, HALF_X - BALL_RADIUS)), replace(v, x=-copysign(abs(v.x) * .73,p.x))
    if abs(p.y) > HALF_Y - BALL_RADIUS and not goal_mouth(p):
        p, v = replace(p, y=bounded(p.y, HALF_Y - BALL_RADIUS)), replace(v, y=-copysign(abs(v.y) * .73,p.y))
    if p.z < BALL_RADIUS:
        rebound = -v.z * 0.60 if v.z < -52 else 0
        p, v = replace(p, z=BALL_RADIUS), replace(v, z=rebound)
    if p.z > CEILING - BALL_RADIUS:
        p, v = replace(p, z=CEILING - BALL_RADIUS), replace(v, z=-abs(v.z) * .60)
    return Ball(p, v.capped(BALL_MAX)), None


def contact(ball: Ball, car: Car) -> tuple[Ball, bool]:
    # Use a center offset so that an ordinary ground car can reach a resting ball.
    car_center = car.p + V(0, 0, 26)
    offset = ball.p - car_center
    limit = BALL_RADIUS + CAR_RADIUS
    if offset.norm() > limit:
        return ball, False
    n = offset.unit() if offset.norm() > 1e-9 else nose(car.yaw)
    closing = (car.v - ball.v).dot(n)
    v = ball.v + n * max(0.0, closing * 1.18)
    return Ball(car_center + n * limit, v.capped(BALL_MAX)), True


def step(state: State, controls: tuple[Action, Action]) -> tuple[State, tuple[Event, ...]]:
    """Advance exactly one fixed step. Never accepts external state mutations."""
    if len(controls) != 2 or not all(type(a) is Action for a in controls):
        raise ValueError("provide exactly two validated Action values")
    if state.done:
        return state, ()
    events: list[Event] = []
    updated = []
    for team, c in enumerate(state.cars):
        moved, ev = move_car(c, controls[team], team)
        updated.append(moved)
        events.extend(ev)
    ball, scorer = move_ball(state.ball)
    new_score = state.score
    touching = [False, False]
    last_contact = state.last_contact
    if scorer is None:
        distances = [(ball.p - car.p).norm() for car in updated]
        tied = abs(distances[0] - distances[1]) <= 1e-7
        impulses = [0.0, 0.0]
        if tied:
            outcomes = [contact(ball, car) for car in updated]
            impulses = [(after.v - ball.v).norm() if hit else 0 for after, hit in outcomes]
            touching = [hit for _, hit in outcomes]
            hits = [after for after, hit in outcomes if hit]
            if len(hits) == 2:
                ball = Ball((hits[0].p + hits[1].p) * .5, (hits[0].v + hits[1].v) * .5)
            elif hits:
                ball = hits[0]
        else:
            for team in sorted((0, 1), key=lambda t: distances[t]):
                prior_v = ball.v
                ball, touching[team] = contact(ball, updated[team])
                impulses[team] = (ball.v - prior_v).norm()
        new_touches = [team for team in (0, 1) if touching[team] and not state.overlaps[team]]
        events.extend(("ball_contact", team) for team in new_touches)
        impacts = [team for team in (0, 1) if impulses[team] >= 25]
        events.extend(("ball_impact", team) for team in impacts)
        if impacts:
            last_contact = impacts[0] if len(impacts) == 1 else (None if tied else max(impacts, key=distances.__getitem__))
    else:
        new_score = tuple(old + (i == scorer) for i, old in enumerate(state.score))
        events.append(("goal", scorer))
        if last_contact is not None and last_contact != scorer:
            events.append(("own_goal_last_touch", last_contact))
    return State(state.tick + 1, tuple(updated), ball, new_score, last_contact,
                 tuple(touching), scorer is not None), tuple(events)
