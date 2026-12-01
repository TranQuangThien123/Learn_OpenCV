import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class PlankTracker(BaseExercise):
    """
    Module phân tích và tính thời gian giữ Plank.
    - Kiểm tra tư thế nằm sấp (Horizontal Orientation Gate).
    - Đo góc thẳng thân người (Shoulder - Hip - Ankle).
    - Duy trì góc 155 - 180 độ để tính thời gian.
    """
    def __init__(self):
        super().__init__(name="PLANK")
        self.focus_joint = "hip"
        self.plank_time = 0.0
        self.smoother = AngleSmoother(alpha=0.35)

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        hip = joints["hip"]
        ankle = joints["ankle"]

        # 1. BỘ LỌC TƯ THẾ NẰM (HORIZONTAL ORIENTATION GATE)
        # Thân người khi Plank phải nằm ngang (trục Vai - Mắt cá chân nghiêng < 40 độ so với mặt đất)
        delta_x = abs(shoulder[0] - ankle[0])
        delta_y = abs(shoulder[1] - ankle[1])
        body_tilt = np.degrees(np.arctan2(delta_y, delta_x + 1e-6))

        # Nếu người tập đang đứng thẳng hoặc ngồi
        if body_tilt > 40:
            self.feedback = "HAY NAM XUONG!"
            self.feedback_status = "warning"
            self.progress_pct = 0
            self.bar_y = 360
            self.current_angle = None
            if frame is not None:
                cv2.putText(frame, "CANH BAO: VUI LONG NAM XUONG DE PLANK", (30, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)
            return

        # 2. Tính toán góc
        raw_plank_angle = calculate_angle(shoulder, hip, ankle)
        plank_angle = self.smoother.update(raw_plank_angle)
        self.current_angle = plank_angle

        # 3. Đánh giá Form và tính thời gian
        # Form chuẩn: Thân người thẳng từ vai đến mắt cá (155 - 180 độ)
        if 155 <= plank_angle <= 180:
            self.plank_time += dt
            self.counter = self.plank_time  # Lưu thời gian vào counter
            self.feedback = "GIU CHUAN!"
            self.feedback_status = "good"
        else:
            self.feedback = "SAI FORM!"
            self.feedback_status = "warning"

        # 4. Tiến trình
        self.progress_pct = int(np.interp(plank_angle, (140, 175), (0, 100)))
        self.bar_y = int(np.interp(plank_angle, (140, 175), (360, 100)))

        # 5. Vẽ góc tại hông
        if frame is not None:
            cv2.putText(frame, f"{plank_angle} deg", (hip[0] + 15, hip[1]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2, cv2.LINE_AA)

    def reset(self):
        super().reset()
        self.plank_time = 0.0
