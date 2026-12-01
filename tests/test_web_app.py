import os
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from fastapi.testclient import TestClient

from web_app import create_app, extract_body_joints_from_landmarks


def make_pushup_body_data(elbow_angle_deg: float):
    shoulder = [100, 200]
    hip = [250, 200]
    knee = [400, 200]
    ankle = [520, 200]
    elbow = [100, 300]
    rad = np.radians(elbow_angle_deg)
    wrist = [int(100 + 100 * np.sin(rad)), int(300 - 100 * np.cos(rad))]
    return {
        "side": "RIGHT",
        "confidence": 0.96,
        "joints": {
            "shoulder": shoulder,
            "elbow": elbow,
            "wrist": wrist,
            "hip": hip,
            "knee": knee,
            "ankle": ankle,
        },
    }


class TestWebApp(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_web.db")
        self.app = create_app(db_path=self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_health_and_index_routes(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        index = self.client.get("/")
        self.assertEqual(index.status_code, 200)
        self.assertIn("AI FITNESS PRO", index.text)

    def test_imports_cleanly_without_desktop_packages(self):
        code = (
            "import sys; "
            "sys.modules['mediapipe'] = None; "
            "sys.modules['pyttsx3'] = None; "
            "sys.modules['customtkinter'] = None; "
            "import web_app; "
            "assert web_app.app is not None"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_extract_body_joints_selects_higher_visibility_side(self):
        landmarks = [{"x": 0.5, "y": 0.5, "visibility": 0.1} for _ in range(33)]
        # Set RIGHT side (12, 24, 26) higher visibility than LEFT (11, 23, 25)
        for idx in (12, 14, 16, 24, 26, 28):
            landmarks[idx] = {"x": 0.25, "y": 0.5, "visibility": 0.95}

        body = extract_body_joints_from_landmarks(landmarks, width=640, height=480)
        self.assertIsNotNone(body)
        self.assertEqual(body["side"], "RIGHT")
        self.assertEqual(body["joints"]["shoulder"], [160, 240])

    def test_websocket_pushup_rep_and_history_persistence(self):
        up_pose = make_pushup_body_data(165)
        down_pose = make_pushup_body_data(85)

        with self.client.websocket_connect("/ws/workout") as ws:
            init_state = ws.receive_json()
            self.assertEqual(init_state["exercise"], "Push-up")
            self.assertEqual(init_state["counter"], 0)

            # Prime UP state
            for _ in range(5):
                ws.send_json({"action": "pose", "body_data": up_pose, "dt": 0.05})
                ws.receive_json()

            # Hold DOWN >= 0.2s
            for _ in range(10):
                ws.send_json({"action": "pose", "body_data": down_pose, "dt": 0.05})
                state_down = ws.receive_json()
            self.assertEqual(state_down["stage"], "DOWN")

            # Push back UP -> completes 1 rep
            rep_events = []
            for _ in range(8):
                ws.send_json({"action": "pose", "body_data": up_pose, "dt": 0.05})
                state_up = ws.receive_json()
                rep_events.extend(state_up.get("audio_events", []))

            self.assertEqual(state_up["counter"], 1)
            self.assertTrue(any(ev["type"] == "rep" and ev["count"] == 1 for ev in rep_events))

            # Switch exercise to Squat -> auto-saves Push-up session into SQLite
            ws.send_json({"action": "switch_exercise", "exercise": "Squat"})
            switched = ws.receive_json()
            self.assertEqual(switched["exercise"], "Squat")
            self.assertIsNotNone(switched["saved_session_id"])

        # Verify via REST API /api/history
        hist_res = self.client.get("/api/history")
        self.assertEqual(hist_res.status_code, 200)
        hist_json = hist_res.json()
        self.assertEqual(hist_json["summary"]["total_sessions"], 1)
        self.assertEqual(hist_json["summary"]["total_reps"], 1)
        self.assertEqual(hist_json["sessions"][0]["exercise_name"], "Push-up")

        # Clear history
        del_res = self.client.delete("/api/history")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(del_res.json()["deleted"], 1)


if __name__ == "__main__":
    unittest.main()
