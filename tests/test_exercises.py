import unittest
import numpy as np

from exercises import PlankTracker, PushUpTracker, SquatTracker


def make_body_data(**joints):
    return {"side": "RIGHT", "confidence": 0.95, "joints": joints}


class TestPushUpTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = PushUpTracker()
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def _horizontal_pushup_joints(self, elbow_angle_deg, back_straight=True):
        # Horizontal body: shoulder=(100,200), hip=(250,200), knee=(400,200) -> body_angle=180
        # If curved back: hip=(250,320) -> body_angle < 130
        shoulder = [100, 200]
        hip = [250, 200] if back_straight else [250, 320]
        knee = [400, 200]
        ankle = [520, 200]
        elbow = [100, 300]
        # Vector elbow->shoulder is (0, -100). Place wrist at angle elbow_angle_deg from (0, -100)
        rad = np.radians(elbow_angle_deg)
        wrist = [int(100 + 100 * np.sin(rad)), int(300 - 100 * np.cos(rad))]
        return make_body_data(
            shoulder=shoulder, elbow=elbow, wrist=wrist, hip=hip, knee=knee, ankle=ankle
        )

    def test_none_body_data_preserves_counter(self):
        self.tracker.counter = 3
        self.tracker.update(None, self.frame, 0.03)
        self.assertEqual(self.tracker.counter, 3)

    def test_standing_upright_triggers_warning(self):
        upright = make_body_data(
            shoulder=[200, 100], elbow=[220, 180], wrist=[220, 240],
            hip=[200, 300], knee=[200, 400], ankle=[200, 470]
        )
        self.tracker.update(upright, self.frame, 0.03)
        self.assertEqual(self.tracker.feedback, "HAY NAM XUONG!")
        self.assertEqual(self.tracker.feedback_status, "warning")

    def test_valid_rep_increments_counter(self):
        # Start UP
        up_data = self._horizontal_pushup_joints(165, back_straight=True)
        for _ in range(5):
            self.tracker.update(up_data, self.frame, 0.05)

        # Go DOWN and hold >= 0.2s
        down_data = self._horizontal_pushup_joints(85, back_straight=True)
        for _ in range(10):
            self.tracker.update(down_data, self.frame, 0.05)
        self.assertEqual(self.tracker.stage, "DOWN")

        # Push back UP
        for _ in range(8):
            self.tracker.update(up_data, self.frame, 0.05)

        self.assertEqual(self.tracker.counter, 1)
        self.assertEqual(self.tracker.stage, "UP")

    def test_bad_back_rejects_rep(self):
        up_data = self._horizontal_pushup_joints(165, back_straight=True)
        for _ in range(5):
            self.tracker.update(up_data, self.frame, 0.05)

        down_bad = self._horizontal_pushup_joints(85, back_straight=False)
        for _ in range(10):
            self.tracker.update(down_bad, self.frame, 0.05)

        up_bad = self._horizontal_pushup_joints(165, back_straight=False)
        for _ in range(8):
            self.tracker.update(up_bad, self.frame, 0.05)

        self.assertEqual(self.tracker.counter, 0)

    def test_too_fast_rep_warns_and_does_not_count(self):
        down_data = self._horizontal_pushup_joints(85, back_straight=True)
        # Prime smoother directly to <= 100 with very small dt (< 0.2s total)
        for _ in range(5):
            self.tracker.update(down_data, self.frame, 0.01)
        self.assertEqual(self.tracker.stage, "DOWN")

        up_data = self._horizontal_pushup_joints(175, back_straight=True)
        for _ in range(6):
            self.tracker.update(up_data, self.frame, 0.01)

        self.assertEqual(self.tracker.counter, 0)

    def test_reset_clears_state(self):
        self.tracker.counter = 5
        self.tracker.stage = "DOWN"
        self.tracker.down_duration = 0.5
        self.tracker.rep_cooldown = 0.4
        self.tracker.reset()
        self.assertEqual(self.tracker.counter, 0)
        self.assertEqual(self.tracker.stage, "UP")
        self.assertEqual(self.tracker.down_duration, 0.0)
        self.assertEqual(self.tracker.rep_cooldown, 0.0)


class TestSquatTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = SquatTracker()
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def _squat_joints(self, standing=True):
        if standing:
            return make_body_data(
                shoulder=[300, 100], elbow=[300, 180], wrist=[300, 240],
                hip=[300, 250], knee=[300, 350], ankle=[300, 450]
            )
        # Deep squat: knee angle ~90, hip angle ~90, vertical_dist=270 > 100
        return make_body_data(
            shoulder=[280, 180], elbow=[280, 240], wrist=[280, 280],
            hip=[230, 350], knee=[320, 350], ankle=[320, 450]
        )

    def test_none_body_data_preserves_counter(self):
        self.tracker.counter = 2
        self.tracker.update(None, self.frame, 0.03)
        self.assertEqual(self.tracker.counter, 2)

    def test_lying_down_triggers_stand_up_warning(self):
        lying = make_body_data(
            shoulder=[100, 300], elbow=[150, 300], wrist=[200, 300],
            hip=[250, 300], knee=[350, 300], ankle=[450, 300]
        )
        self.tracker.update(lying, self.frame, 0.03)
        self.assertEqual(self.tracker.feedback, "HAY DUNG THANG!")
        self.assertEqual(self.tracker.feedback_status, "warning")

    def test_valid_squat_rep(self):
        up_data = self._squat_joints(standing=True)
        down_data = self._squat_joints(standing=False)

        for _ in range(5):
            self.tracker.update(up_data, self.frame, 0.05)
        for _ in range(10):
            self.tracker.update(down_data, self.frame, 0.05)
        self.assertEqual(self.tracker.stage, "DOWN")

        for _ in range(8):
            self.tracker.update(up_data, self.frame, 0.05)
        self.assertEqual(self.tracker.counter, 1)


class TestPlankTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = PlankTracker()
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def test_good_form_accumulates_time(self):
        good = make_body_data(
            shoulder=[100, 200], elbow=[100, 280], wrist=[160, 280],
            hip=[250, 200], knee=[350, 200], ankle=[450, 200]
        )
        self.tracker.update(good, self.frame, 0.5)
        self.assertAlmostEqual(self.tracker.plank_time, 0.5)
        self.assertAlmostEqual(self.tracker.counter, 0.5)
        self.assertEqual(self.tracker.feedback, "GIU CHUAN!")
        self.assertEqual(self.tracker.feedback_status, "good")

    def test_bad_form_stops_timer(self):
        # Prime with bad hip sag (angle < 155)
        bad = make_body_data(
            shoulder=[100, 200], elbow=[100, 280], wrist=[160, 280],
            hip=[250, 310], knee=[350, 250], ankle=[450, 200]
        )
        self.tracker.update(bad, self.frame, 0.5)
        self.assertEqual(self.tracker.plank_time, 0.0)
        self.assertEqual(self.tracker.feedback, "SAI FORM!")
        self.assertEqual(self.tracker.feedback_status, "warning")

    def test_standing_triggers_lie_down_warning(self):
        standing = make_body_data(
            shoulder=[300, 100], elbow=[300, 180], wrist=[300, 240],
            hip=[300, 250], knee=[300, 350], ankle=[300, 450]
        )
        self.tracker.update(standing, self.frame, 0.5)
        self.assertEqual(self.tracker.plank_time, 0.0)
        self.assertEqual(self.tracker.feedback, "HAY NAM XUONG!")


if __name__ == "__main__":
    unittest.main()
