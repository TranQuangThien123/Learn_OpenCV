import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class SquatTracker(BaseExercise):
    """
    Module phân tích và đếm rep bài tập Ngồi xổm (Squat).
    - Bộ lọc tư thế đứng: Kiểm tra trục thẳng đứng từ Vai đến Cổ chân.
    - Đo góc đầu gối (Hip - Knee - Ankle) và góc hông (Shoulder - Hip - Knee).
    - Chống gian lận: Cả gối và hông đều phải gập.
    - Cơ chế Cooldown 0.9s: Triệt tiêu hoàn toàn lỗi đếm đúp 2 rep (Double-counting).
    """
    def __init__(self):
        super().__init__(name="SQUAT")
        self.focus_joint = "knee"
        self.smoother = AngleSmoother(alpha=0.45)
        self.down_duration = 0.0
        self.min_down_duration = 0.2
        self.rep_cooldown = 0.0  # Thời gian hồi giữa các reps

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        # Giảm thời gian cooldown sau mỗi frame
        if self.rep_cooldown > 0:
            self.rep_cooldown -= dt

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        hip = joints["hip"]
        knee = joints["knee"]
        ankle = joints["ankle"]

        # 1. BỘ LỌC TƯ THẾ ĐỨNG (VERTICAL ORIENTATION GATE)
        vertical_dist = ankle[1] - shoulder[1]
        horizontal_dist = abs(ankle[0] - shoulder[0])

        if vertical_dist <= 100 or vertical_dist < horizontal_dist:
            self.feedback = "HAY DUNG THANG!"
            self.feedback_status = "warning"
            self.stage = "UP"
            self.down_duration = 0.0
            self.progress_pct = 0
            self.bar_y = 360
            self.current_angle = None
            if frame is not None:
                cv2.putText(frame, "CANH BAO: VUI LONG DUNG THANG DE SQUAT", (30, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)
            return

        # 2. Tính toán góc
        raw_knee_angle = calculate_angle(hip, knee, ankle)
        knee_angle = self.smoother.update(raw_knee_angle)
        self.current_angle = knee_angle
        hip_angle = calculate_angle(shoulder, hip, knee)
        back_angle = hip_angle

        # 3. Tính tiến trình (155 độ = 0% Đứng thẳng, 100 độ = 100% Hạ sâu)
        self.progress_pct = int(np.interp(knee_angle, (100, 155), (100, 0)))
        self.bar_y = int(np.interp(knee_angle, (100, 155), (100, 360)))

        # 4. Logic đếm Rep và phản hồi
        # Giai đoạn 1: Hạ đùi đủ sâu (<= 100 độ)
        # Chỉ nhận DOWN khi cooldown đã hết (chống nhảy đúp khi vừa đứng lên)
        if knee_angle <= 100:
            if self.rep_cooldown <= 0:
                if hip_angle > 145:
                    self.feedback = "CO CHAN, CHUA SQUAT!"
                    self.feedback_status = "warning"
                else:
                    self.stage = "DOWN"
                    self.down_duration += dt
                    if back_angle < 60:
                        self.feedback = "LUNG HOI CONG"
                        self.feedback_status = "warning"
                    else:
                        self.feedback = "DO SAU TOT!"
                        self.feedback_status = "good"

        # Giai đoạn 2: Đang chuyển động giữa chừng (100 đến 155 độ)
        elif 100 < knee_angle < 155:
            if self.stage == "DOWN":
                self.down_duration += dt
                self.feedback = "DANG DUNG LEN"
            else:
                self.feedback = "DANG HA NGUOI"
            self.feedback_status = "info"

        # Giai đoạn 3: Đứng thẳng hoàn toàn (>= 155 độ)
        elif knee_angle >= 155:
            if self.stage == "DOWN":
                if self.down_duration < self.min_down_duration:
                    self.feedback = "QUA NHANH!"
                    self.feedback_status = "warning"
                else:
                    self.counter += 1
                    self.feedback = "HOAN THANH 1 REP"
                    self.feedback_status = "good"
                    self.rep_cooldown = 0.9  # Khóa đếm trong 0.9s chống đếm đúp lần 2
                
                self.stage = "UP"
                self.down_duration = 0.0
            else:
                self.stage = "UP"
                self.feedback = "SAN SANG"
                self.feedback_status = "good"
                self.down_duration = 0.0

        # 5. Vẽ góc và trạng thái trực tiếp ngay tại đầu gối
        if frame is not None:
            stage_color = (0, 255, 0) if self.stage == "DOWN" else (255, 255, 0)
            cv2.putText(frame, f"{knee_angle} deg [{self.stage}]", (knee[0] + 15, knee[1]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, stage_color, 2, cv2.LINE_AA)

    def reset(self):
        super().reset()
        self.down_duration = 0.0
        self.rep_cooldown = 0.0
