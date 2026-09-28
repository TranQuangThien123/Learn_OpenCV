import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class PushUpTracker(BaseExercise):
    """
    Module phân tích và đếm rep bài tập Hít đất (Push-up).
    - Đo góc khuỷu tay (Shoulder - Elbow - Wrist).
    - Đo góc thẳng lưng (Shoulder - Hip - Knee).
    """
    def __init__(self):
        super().__init__(name="PUSH-UP")
        self.smoother = AngleSmoother(alpha=0.35)

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        elbow = joints["elbow"]
        wrist = joints["wrist"]
        hip = joints["hip"]
        knee = joints["knee"]

        # 1. Tính toán góc
        raw_elbow_angle = calculate_angle(shoulder, elbow, wrist)
        elbow_angle = self.smoother.update(raw_elbow_angle)
        body_angle = calculate_angle(shoulder, hip, knee)

        # 2. Tính tiến trình thanh phần trăm (90 độ = 100%, 160 độ = 0%)
        self.progress_pct = int(np.interp(elbow_angle, (90, 160), (100, 0)))
        self.bar_y = int(np.interp(elbow_angle, (90, 160), (100, 360)))

        # 3. Đánh giá Form thẳng lưng
        if body_angle < 145:
            self.feedback = "CONG LUNG!"
            self.feedback_status = "warning"
        else:
            self.feedback = "FORM CHUAN"
            self.feedback_status = "good"

        # 4. Logic đếm Rep
        # Giai đoạn hạ người sát sàn
        if elbow_angle <= 90:
            self.stage = "DOWN"
            if self.feedback_status != "warning":
                self.feedback = "HA TOT"

        # Giai đoạn đẩy thẳng tay lên hoàn thành rep
        elif elbow_angle >= 160:
            if self.stage == "DOWN":
                if body_angle >= 145:
                    self.counter += 1
                    self.feedback = "FORM CHUAN"
                    self.feedback_status = "good"
                else:
                    self.feedback = "SAI FORM LUNG"
                    self.feedback_status = "warning"
                self.stage = "UP"
            else:
                self.stage = "UP"

        # 5. Vẽ chỉ số góc tại khuỷu tay
        cv2.putText(frame, f"{elbow_angle} deg", (elbow[0] + 15, elbow[1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2, cv2.LINE_AA)
