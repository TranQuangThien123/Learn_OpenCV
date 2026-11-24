import os
import tempfile
import unittest
import numpy as np

from core.history_db import WorkoutHistoryDB
from core.workout_controller import WorkoutController


class DummyCoach:
    def __init__(self):
        self.is_muted = False
        self.reps_played = []
        self.spoken = []

    def play_rep(self, count):
        self.reps_played.append(count)

    def speak(self, text, force=False):
        self.spoken.append((text, force))

    def toggle_mute(self):
        self.is_muted = not self.is_muted
        return self.is_muted


class TestWorkoutController(unittest.TestCase):
    def setUp(self):
        self.coach = DummyCoach()
        self.controller = WorkoutController(coach=self.coach)
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def test_switch_exercise_by_key_and_name(self):
        self.controller.switch_exercise("2")
        self.assertEqual(self.controller.current_name, "Squat")
        self.assertEqual(self.controller.current_exercise.name, "SQUAT")

        self.controller.switch_exercise("Plank")
        self.assertEqual(self.controller.current_name, "Plank")
        self.assertEqual(self.controller.current_exercise.name, "PLANK")

        with self.assertRaises(ValueError):
            self.controller.switch_exercise("99")

    def test_plank_5s_announcement(self):
        self.controller.switch_exercise("Plank", announce=False)
        good_plank = {
            "side": "RIGHT",
            "confidence": 0.95,
            "joints": {
                "shoulder": [100, 200], "elbow": [100, 280], "wrist": [160, 280],
                "hip": [250, 200], "knee": [350, 200], "ankle": [450, 200],
            },
        }
        for _ in range(5):
            self.controller.process_step(good_plank, self.frame, dt=1.0)

        self.assertIn(("5 seconds", False), self.coach.spoken)

    def test_reset_current_resets_exercise_and_announces(self):
        self.controller.current_exercise.counter = 7
        self.controller.last_rep_counter = 7
        self.controller.reset_current()
        self.assertEqual(self.controller.current_exercise.counter, 0)
        self.assertEqual(self.controller.last_rep_counter, 0)
        self.assertIn(("Reset", True), self.coach.spoken)

    def test_save_current_session_skips_zero_and_persists_positive(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = WorkoutHistoryDB(db_path=os.path.join(tmp_dir, "ctrl.db"))
            ctrl = WorkoutController(coach=self.coach, history_db=db)

            self.assertIsNone(ctrl.save_current_session(target=15))

            ctrl.current_exercise.counter = 12
            ctrl.warning_count = 2
            row_id = ctrl.save_current_session(target=15)
            self.assertIsNotNone(row_id)

            sessions = db.get_recent_sessions()
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0]["exercise_name"], "Push-up")
            self.assertEqual(sessions[0]["score"], 12)
            self.assertEqual(sessions[0]["target"], 15)
            self.assertEqual(sessions[0]["warning_count"], 2)


if __name__ == "__main__":
    unittest.main()
