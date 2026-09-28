import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class SquatTracker(BaseExercise):
    """
    Module phân tích và đếm rep bài tập Ngồi xổm (Squat).
    - Đo góc đầu gối (Hip - Knee - Ankle).
    - Đo góc thẳng lưng (Shoulder - Hip - Knee).
    - Chu kỳ rep: Hạ gối <= 95 độ rồi đứng thẳng >= 160 độ mới cộng 1 rep.
    """
    def __init__(self):
        super().__init__(name="SQUAT")
        self.smoother = AngleSmoother(alpha=0.35)

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        hip = joints["hip"]
        knee = joints["knee"]
        ankle = joints["ankle"]

        # 1. Tính toán góc
        raw_knee_angle = calculate_angle(hip, knee, ankle)
        knee_angle = self.smoother.update(raw_knee_angle)
        back_angle = calculate_angle(shoulder, hip, knee)

        # 2. Tính tiến trình (160 độ = 0% Đứng thẳng, 90 độ = 100% Hạ sâu)
        self.progress_pct = int(np.interp(knee_angle, (90, 160), (100, 0)))
        self.bar_y = int(np.interp(knee_angle, (90, 160), (100, 360)))

        # 3. Logic đếm Rep và phản hồi
        # Giai đoạn 1: Hạ đùi đủ sâu (<= 95 độ)
        if knee_angle <= 95:
            self.stage = "DOWN"
            if back_angle < 65:
                self.feedback = "CONG LUNG QUA!"
                self.feedback_status = "warning"
            else:
                self.feedback = "DO SAU TOT"
                self.feedback_status = "good"

        # Giai đoạn 2: Đang chuyển động
        elif 95 < knee_angle < 155:
            if self.stage == "DOWN":
                self.feedback = "DANG DUNG LEN"
            else:
                self.feedback = "DANG HA NGUOI"
            self.feedback_status = "info"

        # Giai đoạn 3: Đứng thẳng hoàn toàn (>= 160 độ)
        elif knee_angle >= 160:
            if self.stage == "DOWN":
                self.counter += 1
                self.stage = "UP"
                self.feedback = "HOAN THANH 1 REP"
                self.feedback_status = "good"
            else:
                self.stage = "UP"
                self.feedback = "SAN SANG"
                self.feedback_status = "good"

        # 4. Vẽ góc tại đầu gối
        cv2.putText(frame, f"{knee_angle} deg", (knee[0] + 15, knee[1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2, cv2.LINE_AA)
