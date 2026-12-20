import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from rivet.arena import goal_mouth, move_ball, move_car, step, turn_curvature
from rivet.model import Action, Ball, Car, State, V, BALL_RADIUS, CAR_MAX, CAR_REST, HALF_Y, GOAL_HALF_WIDTH, GOAL_HEIGHT
from rivet.policy import decision, projects_inside_goal
from rivet.runner import initial, run

N = Action()


class TestRivet(unittest.TestCase):
    def test_action_rejects_bad_axis_and_boolean_before_simulation(self):
        for val in (float("inf"), float("nan"), -1.01, 1.01, True, "0", 10**1000):
            with self.subTest(value=type(val)):
                with self.assertRaises(ValueError):
                    Action(steer=val)
        for val in (0, .9, "on", None):
            with self.assertRaises(ValueError):
                Action(jump=val)
        with self.assertRaises(ValueError):
            step(initial("kickoff", 0), (Action(),))
        self.assertEqual(Action(throttle=-1, steer=1, boost=True).pitch, 0)

    def test_turn_curve_includes_endpoints_and_is_direction_independent(self):
        self.assertAlmostEqual(turn_curvature(500),.00398)
        self.assertAlmostEqual(turn_curvature(2300),.00088)
        self.assertAlmostEqual(turn_curvature(-2300),.00088)
        self.assertAlmostEqual(turn_curvature(2400),.00088)
        self.assertGreater(turn_curvature(750),turn_curvature(1000))

    def test_projected_shot_ray_rejects_outer_angle_and_ownward(self):
        self.assertTrue(projects_inside_goal(V(90,-1000),V(0,0)))
        self.assertFalse(projects_inside_goal(V(300,-1000),V(0,0)))
        self.assertFalse(projects_inside_goal(V(-300,-1000),V(0,0)))
        self.assertFalse(projects_inside_goal(V(0,1000),V(0,0)))

    def test_ground_does_not_spin_in_place_or_reverse_steering_while_braking(self):
        parked = Car(V(0, 0, CAR_REST))
        for _ in range(120):
            parked, _ = move_car(parked, Action(steer=1), 0)
        self.assertAlmostEqual(parked.yaw, 0)
        self.assertEqual(parked.v, V())
        forward = replace(parked, v=V(900,0))
        backwards = replace(parked, v=V(-900,0))
        f, _ = move_car(forward, Action(throttle=-1, steer=1), 0)
        b, _ = move_car(backwards, Action(throttle=1, steer=1), 0)
        self.assertGreater(f.yaw, 0)
        self.assertLess(b.yaw, 0)
        self.assertGreater(f.v.x, 0)
        self.assertLess(b.v.x, 0)

    def test_boost_cap_and_empty_tank(self):
        c=Car(V(0,0,CAR_REST), boost=0)
        self.assertEqual(move_car(c, Action(boost=True), 0), move_car(c, N, 0))
        c=replace(c, boost=30, v=V(CAR_MAX,0))
        for _ in range(130):
            c,_=move_car(c,Action(boost=True),0)
            self.assertLessEqual(c.v.norm(),CAR_MAX+1e-9)
            self.assertGreaterEqual(c.boost,0)
        self.assertEqual(c.boost,0)

    def test_holding_jump_is_not_a_second_press(self):
        c=Car(V(0,0,CAR_REST))
        seen=[]
        for _ in range(70):
            c,e=move_car(c,Action(jump=True,pitch=-1),0);seen+=e
        self.assertEqual([k for k,_ in seen if k in ("jump","directional_dodge","second_jump")],["jump"])

    def test_second_press_demonstration_and_color_mirror(self):
        a,frames=run("dodge-demo",4,"dodge-demo","idle",2,trace=True)
        b,_=run("dodge-demo",4,"dodge-demo","idle",2,mirror=True)
        self.assertGreater(max(abs(f["cars"][0]["pitch"]) for f in frames), 2.5)
        self.assertEqual([k for _,k,_ in a["events"]],["jump","directional_dodge","land"])
        self.assertEqual(b["events"],[(t,k,1-i) for t,k,i in a["events"]])

    def test_roof_first_contact_does_not_award_a_landing(self):
        c=Car(V(0,0,CAR_REST+.1),V(0,0,-100),roll=math.pi,grounded=False,dodge_used=True)
        first,events=move_car(c,N,0)
        self.assertFalse(first.grounded)
        self.assertTrue(first.dodge_used)
        self.assertIn(("floor_not_upright",0),events)
        self.assertNotIn(("land",0),events)
        second,events=move_car(first,N,0)
        self.assertNotIn(("floor_not_upright",0),events)
        corrected=replace(second, roll=.15)
        landed,events=move_car(corrected,N,0)
        self.assertTrue(landed.grounded)
        self.assertIn(("land",0),events)

    def test_antipode_does_not_flip_steering_for_tiny_target_jitter(self):
        from rivet.policy import Tuning, drive
        c=Car(V(0,0,CAR_REST),V(430,0),yaw=0)
        a=drive(c,V(-1000,+.1),Tuning())
        b=drive(c,V(-1000,-.1),Tuning())
        self.assertEqual(a.steer,b.steer)
        self.assertGreater(abs(a.steer),.6)

    def test_expired_dodge_and_separate_neutral_jump(self):
        c=replace(Car(V(0,0,500),grounded=False,air_ticks=240),jump_finished=8)
        _,e=move_car(c,Action(jump=True,pitch=-1),0)
        self.assertNotIn(("directional_dodge",0),e)
        c=replace(c,air_ticks=62)
        _,e=move_car(c,Action(jump=True),0)
        self.assertIn(("second_jump",0),e)

    def test_crossing_in_mouth_only_and_terminal_once(self):
        state = initial("ground-shot", 4)
        y = HALF_Y + BALL_RADIUS - 2
        for x,z in [(0,BALL_RADIUS+30),(GOAL_HALF_WIDTH+10,125),(0,GOAL_HEIGHT+7)]:
            s=replace(state,ball=Ball(V(x,y,z),V(0,500,0)))
            out, ev=step(s,(N,N))
            self.assertEqual(("goal",0) in ev, x==0 and z<GOAL_HEIGHT)
            if out.done:
                for _ in range(10):
                    self.assertEqual(step(out,(N,N)),(out,()))
        low = Ball(V(0,HALF_Y - BALL_RADIUS - 2,BALL_RADIUS+40),V(0,4000,0))
        out, goal = move_ball(low)
        self.assertGreater(out.v.y,0)
        self.assertIsNone(goal)

    def test_diagonal_wide_entry_bounces_even_when_endpoint_is_inside(self):
        outside = GOAL_HALF_WIDTH-BALL_RADIUS+7
        end=HALF_Y-BALL_RADIUS
        for sign in [-1,1]:
            start=Ball(V(sign*outside,end-2,BALL_RADIUS+40),V(-sign*4000,4000,0))
            out,goal=move_ball(start)
            self.assertTrue(goal_mouth(out.p))
            self.assertIsNone(goal)
            self.assertLess(out.v.y,0)

    def test_separating_overlap_is_not_a_productive_impact(self):
        blue=Car(V(0,0,CAR_REST))
        orange=Car(V(2000,2000,CAR_REST))
        s=State(0,(blue,orange),Ball(V(0,150,100),V(0,200,0)))
        out,events=step(s,(N,N))
        self.assertIn(("ball_contact",0), events)
        self.assertNotIn(("ball_impact",0), events)
        self.assertIsNone(out.last_contact)

    def test_kickoff_tied_opposite_contacts_do_not_give_blue_impulse(self):
        s=initial("kickoff",0)
        c0=replace(s.cars[0],p=V(0,-148,CAR_REST),v=V(0,900))
        c1=c0.flip_side()
        a=replace(s,cars=(c0,c1))
        out,e=step(a,(Action(throttle=1),Action(throttle=1)))
        self.assertIn(("ball_impact",0),e)
        self.assertIn(("ball_impact",1),e)
        self.assertAlmostEqual(out.ball.v.y,0,places=8)
        self.assertAlmostEqual(out.ball.p.y,0,places=8)
        self.assertIsNone(out.last_contact)

    def test_policy_mirror_control_for_seeded_states(self):
        scenarios=("ground-shot","rolling-ball","wrong-side")
        for seed in range(35):
            s=initial(scenarios[seed%3],seed)
            mirror=State(s.tick,tuple(c.flip_side() for c in reversed(s.cars)),s.ball.flip_side())
            a,b=decision(s,0),decision(mirror,1)
            self.assertEqual(a.boost,b.boost)
            self.assertEqual(a.handbrake,b.handbrake)
            self.assertAlmostEqual(a.steer,b.steer,places=8)

    def test_exact_trajectory_is_reproducible(self):
        x=run("ground-shot",4,seconds=9,trace=True)
        self.assertEqual(x,run("ground-shot",4,seconds=9,trace=True))
        summary, frames=x
        self.assertEqual(summary["score"],(1,0))
        self.assertEqual(summary["end"],"goal")
        self.assertEqual(frames[0]["tick"],0)
        self.assertEqual(frames[-1]["tick"],summary["ticks"])
        self.assertTrue(all(a["tick"]<b["tick"] for a,b in zip(frames,frames[1:])))
        self.assertIn(("goal",0), frames[-1]["events"])

    def test_trace_command_from_real_entrypoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"nested"/"trace.json"
            out=subprocess.run([sys.executable,"-m","rivet","--seed","4","--seconds","9","--trace",str(p)],
                               text=True,capture_output=True,check=True)
            data=json.loads(p.read_text())
            self.assertEqual(data["summary"],json.loads(out.stdout))
            self.assertEqual(data["frames"][-1]["score"],[1,0])
            for f in data["frames"]:
                for c in f["controls"]:
                    Action(**c)


if __name__=="__main__":
    unittest.main()
