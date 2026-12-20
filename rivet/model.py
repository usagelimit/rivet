"""Immutable state and the only policy-to-arena control contract."""
from dataclasses import dataclass
from math import cos, hypot, isfinite, pi, sin, sqrt

TICK_HZ = 120
DT = 1 / TICK_HZ
HALF_X = 4096.0
HALF_Y = 5120.0
CEILING = 2044.0
GOAL_HALF_WIDTH = 890.0   # deliberately simplified box arena
GOAL_HEIGHT = 640.0
BALL_RADIUS = 91.25
CAR_RADIUS = 72.0         # sphere proxy, not a Rocket League hitbox
CAR_REST = 18.0
CAR_MAX = 2300.0
BALL_MAX = 6000.0
INITIAL_JUMP = 292.0
JUMP_HOLD_TICKS = 24      # 0.2 s at 120 Hz; model convention
SECOND_PRESS_TICKS = 150  # after the modeled first jump finished


def clamp(v, a, b):
    return min(max(v, a), b)


def wrap(rad):
    return (rad + pi) % (2 * pi) - pi


@dataclass(frozen=True, slots=True)
class V:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, other):
        return V(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return V(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, n):
        return V(self.x * n, self.y * n, self.z * n)

    def dot(self, other):
        return self.x * other.x + self.y * other.y + self.z * other.z

    def norm(self):
        return sqrt(self.dot(self))

    def flat(self):
        return V(self.x, self.y)

    def unit(self):
        return self * (1 / self.norm()) if self.norm() > 1e-9 else V()

    def capped(self, limit):
        return self.unit() * limit if self.norm() > limit else self

    def flip_side(self):
        return V(-self.x, -self.y, self.z)

    def tuple(self):
        return (self.x, self.y, self.z)


def nose(yaw, pitch=0):
    return V(cos(yaw) * cos(pitch), sin(yaw) * cos(pitch), sin(pitch))


@dataclass(frozen=True, slots=True)
class Action:
    throttle: float = 0.0
    steer: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0
    roll: float = 0.0
    jump: bool = False
    boost: bool = False
    handbrake: bool = False

    def __post_init__(self):
        if any(type(x) not in (int, float) or not -1 <= x <= 1 or not isfinite(x)
               for x in (self.throttle, self.steer, self.pitch, self.yaw, self.roll)):
            raise ValueError("analog controls must be finite numbers in [-1, 1]")
        if any(type(x) is not bool for x in (self.jump, self.boost, self.handbrake)):
            raise ValueError("jump, boost, and handbrake must be booleans")


@dataclass(frozen=True, slots=True)
class Car:
    p: V
    v: V = V()
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    boost: float = 33.3
    grounded: bool = True
    held: bool = False
    air_ticks: int = 0
    jump_finished: int = 0
    jump_open: bool = False
    dodge_used: bool = False
    spin_ticks: int = 0
    spin_pitch: float = 0.0
    spin_roll: float = 0.0
    floor_obstructed: bool = False

    def flip_side(self):
        from dataclasses import replace
        return replace(self, p=self.p.flip_side(), v=self.v.flip_side(),
                       yaw=wrap(self.yaw + pi))


@dataclass(frozen=True, slots=True)
class Ball:
    p: V
    v: V = V()

    def flip_side(self):
        return Ball(self.p.flip_side(), self.v.flip_side())


@dataclass(frozen=True, slots=True)
class State:
    tick: int
    cars: tuple[Car, Car]     # blue attacks +Y, orange attacks -Y
    ball: Ball
    score: tuple[int, int] = (0, 0)
    last_contact: int | None = None
    # Separate new contacts from frames spent overlapping the ball.
    overlaps: tuple[bool, bool] = (False, False)
    done: bool = False


def bounded(v, limit):
    return clamp(v, -limit, limit)


def planar_speed(v):
    return hypot(v.x, v.y)
