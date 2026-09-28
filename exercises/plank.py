import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class PlankTracker(BaseExercise):
    """
    Module phân tích và tính thời gian giữ Plank.
    - Đo góc thẳng thân người (Shoulder - Hip - Ankle).
    - Duy trì góc 155 - 180 độ để tính thời gian.
    """
    def __init__(self):
        super().__init__(name="PLANK")
        self.plank_time = 0.0
        self.smoother = AngleSmoother(alpha=0.35)

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        hip = joints["hip"]
        ankle = joints["ankle"]

        # 1. Tính toán góc
        raw_plank_angle = calculate_angle(shoulder, hip, ankle)
        plank_angle = self.smoother.update(raw_plank_angle)

        # 2. Đánh giá Form và tính thời gian
        # Form chuẩn: Thân người thẳng từ vai đến mắt cá (155 - 180 độ)
        if 155 <= plank_angle <= 180:
            self.plank_time += dt
            self.counter = self.plank_time  # Lưu thời gian vào counter
            self.feedback = "GIU CHUAN!"
            self.feedback_status = "good"
        else:
            self.feedback = "SAI FORM!"
            self.feedback_status = "warning"

        # 3. Tiến trình
        self.progress_pct = int(np.interp(plank_angle, (140, 175), (0, 100)))
        self.bar_y = int(np.interp(plank_angle, (140, 175), (360, 100)))

        # 4. Vẽ góc tại hông
        cv2.putText(frame, f"{plank_angle} deg", (hip[0] + 15, hip[1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2, cv2.LINE_AA)

    def reset(self):
        super().reset()
        self.plank_time = 0.0
