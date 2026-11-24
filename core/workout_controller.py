import time
from core.audio_coach import AudioCoach
from exercises import PushUpTracker, SquatTracker, PlankTracker


class WorkoutController:
    """
    Bộ điều phối nghiệp vụ tập luyện (Facade / Controller):
    - Quản lý danh sách bài tập, chuyển đổi chế độ và đặt lại bộ đếm.
    - Điều phối AudioCoach (đếm rep, nhắc mốc 5s Plank, cảnh báo sai form).
    Dùng chung cho cả giao diện OpenCV HUD (app.py) và Desktop GUI (gui_app.py).
    """

    WARNING_VOICE_MAP = {
        "HAY NAM XUONG!": "Please lie down",
        "HAY DUNG THANG!": "Please stand up",
        "CONG LUNG!": "Straighten your back",
        "SAI FORM LUNG": "Straighten your back",
        "LUNG HOI CONG": "Keep your back straight",
        "CO CHAN, CHUA SQUAT!": "Squat down",
        "QUA NHANH!": "Slow down",
        "SAI FORM!": "Fix your form",
    }

    KEY_TO_NAME = {
        "1": "Push-up",
        "2": "Squat",
        "3": "Plank",
    }

    def __init__(self, coach=None, history_db=None):
        self.coach = coach if coach is not None else AudioCoach()
        self.history_db = history_db
        self.exercises = {
            "Push-up": PushUpTracker(),
            "Squat": SquatTracker(),
            "Plank": PlankTracker(),
        }
        self.current_name = "Push-up"
        self.current_exercise = self.exercises[self.current_name]
        self._reset_session_tracking()

    def _reset_session_tracking(self):
        self.last_rep_counter = 0
        self.last_plank_second_announced = 0
        self.session_start_time = time.time()
        self.warning_count = 0
        self._last_feedback_status = None

    def save_current_session(self, target=None):
        """Lưu buổi tập hiện tại vào SQLite nếu đã có thành tích (> 0)."""
        if self.history_db is None:
            return None

        score = self.current_exercise.counter
        if score <= 0:
            return None

        unit = "s" if self.current_name == "Plank" else "reps"
        final_score = round(float(score), 1) if unit == "s" else int(score)
        duration_sec = max(0.0, time.time() - self.session_start_time)

        return self.history_db.save_session(
            exercise_name=self.current_name,
            score=final_score,
            unit=unit,
            target=target,
            duration_sec=duration_sec,
            warning_count=self.warning_count,
        )

    def switch_exercise(self, key_or_name, announce=True):
        """Chuyển đổi bài tập theo phím ('1'/'2'/'3') hoặc tên ('Push-up'/'Squat'/'Plank')."""
        name = self.KEY_TO_NAME.get(key_or_name, key_or_name)
        if name not in self.exercises:
            raise ValueError(f"Bài tập không hợp lệ: {key_or_name}")

        self.current_name = name
        self.current_exercise = self.exercises[name]
        self.current_exercise.reset()
        self._reset_session_tracking()

        if announce:
            voice_name = "Push up" if name == "Push-up" else name
            self.coach.speak(f"{voice_name} mode", force=True)

    def reset_current(self, announce=True):
        """Đặt lại trạng thái và bộ đếm của bài tập hiện tại."""
        self.current_exercise.reset()
        self._reset_session_tracking()
        if announce:
            self.coach.speak("Reset", force=True)

    def process_step(self, body_data, frame, dt):
        """
        Cập nhật 1 bước xử lý cho bài tập hiện tại và kích hoạt phản hồi âm thanh.
        """
        self.current_exercise.update(body_data, frame, dt)

        # Phản hồi âm thanh đếm Rep hoặc mốc thời gian Plank
        if self.current_exercise.name != "PLANK":
            if self.current_exercise.counter > self.last_rep_counter:
                self.coach.play_rep(self.current_exercise.counter)
                self.last_rep_counter = self.current_exercise.counter
        else:
            current_plank_sec = int(self.current_exercise.counter)
            if (
                current_plank_sec > 0
                and current_plank_sec % 5 == 0
                and current_plank_sec != self.last_plank_second_announced
            ):
                self.coach.speak(f"{current_plank_sec} seconds")
                self.last_plank_second_announced = current_plank_sec

        # Cảnh báo giọng nói khi sai Form & đếm số lần chuyển sang trạng thái cảnh báo
        current_status = self.current_exercise.feedback_status
        if current_status == "warning":
            if self._last_feedback_status != "warning":
                self.warning_count += 1
            msg = self.WARNING_VOICE_MAP.get(self.current_exercise.feedback)
            if msg:
                self.coach.speak(msg)
        self._last_feedback_status = current_status
