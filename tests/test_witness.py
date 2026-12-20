import unittest
from dataclasses import replace
from rivet.witness import Beat, verify_double_tap


class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.good=[Beat(2,"car_touch",team=0,car="blue-1"),
                   Beat(63,"backboard",surface="orange_end"),
                   Beat(79,"car_touch",team=0,car="blue-1",airborne=True),
                   Beat(118,"goal",team=0)]

    def test_ordered_same_car_rebound_then_airborne_finish(self):
        self.assertTrue(verify_double_tap(self.good,0)[0])
        orange=[Beat(2,"car_touch",team=1,car="orange-1"),
                Beat(63,"backboard",surface="blue_end"),
                Beat(79,"car_touch",team=1,car="orange-1",airborne=True),
                Beat(118,"goal",team=1)]
        self.assertTrue(verify_double_tap(orange,1)[0])

    def test_ambiguous_or_identical_ticks_do_not_certify_order(self):
        blocked=self.good.copy()
        blocked[2]=replace(blocked[2],tick=63)
        self.assertFalse(verify_double_tap(blocked,0)[0])

    def test_intervening_floor_opponent_and_extra_touch_fail(self):
        for event in [Beat(72,"floor"),Beat(72,"car_touch",team=1,car="orange-1"),
                      Beat(72,"car_touch",team=0,car="blue-1")]:
            self.assertFalse(verify_double_tap([*self.good[:2],event,*self.good[2:]],0)[0])

    def test_wrong_owner_surface_grounded_or_window_fails(self):
        for index, edits in [(1,{"surface":"blue_end"}),(2,{"airborne":False}),(2,{"airborne":None}),
                             (2,{"car":"blue-2"}),(3,{"team":1}),(3,{"tick":720})]:
            bad=self.good.copy()
            bad[index]=replace(bad[index],**edits)
            with self.subTest(edits=edits):
                self.assertFalse(verify_double_tap(bad,0)[0])
