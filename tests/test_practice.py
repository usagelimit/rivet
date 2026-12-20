import unittest

from rivet.practice import Keys, screen_position


class PracticeControls(unittest.TestCase):
    def test_local_keys_clear_and_opposing_keys_cancel(self):
        keys=Keys()
        for k in ("W","s","a","RIGHT","Space","Shift_L"):
            keys.set(k,True)
        a=keys.action(True)
        self.assertEqual((a.throttle,a.steer,a.pitch,a.yaw),(0,0,0,0))
        self.assertTrue(a.jump)
        self.assertTrue(a.boost)
        keys.set("s",False)
        keys.set("RIGHT",False)
        a=keys.action(False)
        self.assertEqual((a.throttle,a.steer,a.pitch,a.yaw),(1,1,-1,1))
        keys.clear()
        self.assertFalse(keys.action(False).jump)
        self.assertFalse(keys.action(False).boost)

    def test_projection_left_right_and_goals_remain_in_bounds(self):
        a=screen_position(-4096,-5120,800,550)
        b=screen_position(4096,5120,800,550)
        self.assertTrue(0<a[0]<b[0]<800)
        self.assertTrue(0<b[1]<a[1]<550)


if __name__=="__main__":
    unittest.main()
