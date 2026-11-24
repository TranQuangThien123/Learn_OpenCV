import unittest
from types import SimpleNamespace

from core.pose_detector import PoseDetector
from core.utils import AngleSmoother, calculate_angle


class TestUtils(unittest.TestCase):
    def test_calculate_angle_right_angle(self):
        self.assertEqual(calculate_angle([0, 1], [0, 0], [1, 0]), 90)

    def test_calculate_angle_straight_angle(self):
        self.assertEqual(calculate_angle([-1, 0], [0, 0], [1, 0]), 180)

    def test_calculate_angle_zero_angle(self):
        self.assertEqual(calculate_angle([1, 0], [0, 0], [2, 0]), 0)

    def test_angle_smoother_initial_ema_and_reset(self):
        smoother = AngleSmoother(alpha=0.5)
        self.assertEqual(smoother.update(100), 100)
        # 0.5 * 140 + 0.5 * 100 = 120
        self.assertEqual(smoother.update(140), 120)
        smoother.reset()
        self.assertIsNone(smoother.smoothed_value)
        self.assertEqual(smoother.update(80), 80)


class TestPoseDetectorJointExtraction(unittest.TestCase):
    def setUp(self):
        self.detector = PoseDetector()

    def tearDown(self):
        self.detector.close()

    def _make_landmarks(self, left_vis=0.9, right_vis=0.2):
        landmarks = [SimpleNamespace(x=0.5, y=0.5, visibility=0.5) for _ in range(33)]
        mp_p = self.detector.mp_pose.PoseLandmark
        for lm in (mp_p.LEFT_SHOULDER, mp_p.LEFT_ELBOW, mp_p.LEFT_WRIST, mp_p.LEFT_HIP, mp_p.LEFT_KNEE, mp_p.LEFT_ANKLE):
            landmarks[lm.value] = SimpleNamespace(x=0.25, y=0.5, visibility=left_vis)
        for lm in (mp_p.RIGHT_SHOULDER, mp_p.RIGHT_ELBOW, mp_p.RIGHT_WRIST, mp_p.RIGHT_HIP, mp_p.RIGHT_KNEE, mp_p.RIGHT_ANKLE):
            landmarks[lm.value] = SimpleNamespace(x=0.75, y=0.5, visibility=right_vis)
        return SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=landmarks))

    def test_extract_none_when_no_landmarks(self):
        results = SimpleNamespace(pose_landmarks=None)
        self.assertIsNone(self.detector.extract_body_joints(results, (480, 640, 3)))

    def test_extract_selects_left_side_when_more_visible(self):
        results = self._make_landmarks(left_vis=0.95, right_vis=0.3)
        data = self.detector.extract_body_joints(results, (480, 640, 3))
        self.assertEqual(data["side"], "LEFT")
        self.assertEqual(data["joints"]["shoulder"], [160, 240])

    def test_extract_selects_right_side_when_more_visible(self):
        results = self._make_landmarks(left_vis=0.2, right_vis=0.85)
        data = self.detector.extract_body_joints(results, (480, 640, 3))
        self.assertEqual(data["side"], "RIGHT")
        self.assertEqual(data["joints"]["shoulder"], [480, 240])


if __name__ == "__main__":
    unittest.main()
