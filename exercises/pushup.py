import cv2
import numpy as np
from core.utils import calculate_angle, AngleSmoother
from .base_exercise import BaseExercise

class PushUpTracker(BaseExercise):
    """
    Module phân tích và đếm rep bài tập Hít đất (Push-up).
    - Bộ lọc góc nghiêng linh hoạt: Thích ứng với camera laptop đặt trên bàn nhìn dốc xuống sàn.
    - Ngưỡng góc đo thực tế: Hạ sâu <= 100 độ, Đẩy thẳng >= 148 độ.
    - Cơ chế Cooldown: Chống đếm đúp (Double-counting) và chống rung landmark.
    """
    def __init__(self):
        super().__init__(name="PUSH-UP")
        self.focus_joint = "elbow"
        self.smoother = AngleSmoother(alpha=0.45)
        self.down_duration = 0.0
        self.min_down_duration = 0.2  # Tối thiểu 0.2s ở pha hạ
        self.rep_cooldown = 0.0       # Thời gian nghỉ chống đếm đúp

    def update(self, body_data, frame, dt):
        if not body_data:
            return

        # Giảm thời gian cooldown sau mỗi frame
        if self.rep_cooldown > 0:
            self.rep_cooldown -= dt

        joints = body_data["joints"]
        shoulder = joints["shoulder"]
        elbow = joints["elbow"]
        wrist = joints["wrist"]
        hip = joints["hip"]
        knee = joints["knee"]

        # 1. BỘ LỌC TƯ THẾ KHÔNG GIAN (SPATIAL ORIENTATION GATE)
        # Nới lỏng góc nghiêng trục thân lên 60 độ để camera laptop đặt trên bàn nhìn dốc xuống vẫn nhận diện tốt
        delta_x = abs(shoulder[0] - hip[0])
        delta_y = abs(shoulder[1] - hip[1])
        body_tilt = np.degrees(np.arctan2(delta_y, delta_x + 1e-6))

        # Chỉ chặn khi người dùng thực sự đang đứng thẳng (trục thân dốc > 60 độ)
        if body_tilt > 60:
            self.feedback = "HAY NAM XUONG!"
            self.feedback_status = "warning"
            self.stage = "UP"
            self.down_duration = 0.0
            self.progress_pct = 0
            self.bar_y = 360
            self.current_angle = None
            if frame is not None:
                cv2.putText(frame, "CANH BAO: VUI LONG NAM XUONG DE HIT DAT", (30, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)
            return

        # 2. Tính toán góc
        raw_elbow_angle = calculate_angle(shoulder, elbow, wrist)
        elbow_angle = self.smoother.update(raw_elbow_angle)
        self.current_angle = elbow_angle
        body_angle = calculate_angle(shoulder, hip, knee)

        # 3. Tính tiến trình thanh phần trăm (100 độ = 100%, 150 độ = 0%)
        self.progress_pct = int(np.interp(elbow_angle, (100, 150), (100, 0)))
        self.bar_y = int(np.interp(elbow_angle, (100, 150), (100, 360)))

        # 4. Đánh giá Form thẳng lưng (ngưỡng an toàn 130 độ)
        if body_angle < 130:
            self.feedback = "CONG LUNG!"
            self.feedback_status = "warning"
        else:
            self.feedback = "FORM CHUAN"
            self.feedback_status = "good"

        # 5. Logic đếm Rep chuẩn xác có kiểm soát Cooldown
        # Giai đoạn hạ người (<= 100 độ để phù hợp với biên độ người tập thực tế)
        if elbow_angle <= 100:
            if self.rep_cooldown <= 0:
                self.stage = "DOWN"
                self.down_duration += dt
                if self.feedback_status != "warning":
                    self.feedback = "HA TOT!"

        # Đang trong pha chuyển động
        elif 100 < elbow_angle < 148:
            if self.stage == "DOWN":
                self.down_duration += dt
                self.feedback = "DANG DAY LEN"
            else:
                self.feedback = "DANG HA NGUOI"
            self.feedback_status = "info"

        # Giai đoạn đẩy thẳng tay lên hoàn thành rep (>= 148 độ)
        elif elbow_angle >= 148:
            if self.stage == "DOWN":
                if self.down_duration < self.min_down_duration:
                    self.feedback = "QUA NHANH!"
                    self.feedback_status = "warning"
                elif body_angle >= 130:
                    self.counter += 1
                    self.feedback = "HOAN THANH 1 REP"
                    self.feedback_status = "good"
                    self.rep_cooldown = 0.8  # Khóa đếm trong 0.8s để chống nhảy đúp
                else:
                    self.feedback = "SAI FORM LUNG"
                    self.feedback_status = "warning"
                
                self.stage = "UP"
                self.down_duration = 0.0
            else:
                self.stage = "UP"
                self.down_duration = 0.0

        # 6. Vẽ chỉ số góc và trạng thái ngay tại khuỷu tay
        if frame is not None:
            stage_color = (0, 255, 0) if self.stage == "DOWN" else (255, 255, 0)
            cv2.putText(frame, f"{elbow_angle} deg [{self.stage}]", (elbow[0] + 15, elbow[1]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, stage_color, 2, cv2.LINE_AA)

    def reset(self):
        super().reset()
        self.down_duration = 0.0
        self.rep_cooldown = 0.0
