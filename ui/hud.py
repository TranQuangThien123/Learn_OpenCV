import cv2

class HUDRenderer:
    """
    Lớp chuyên trách vẽ giao diện hiển thị (HUD - Heads-Up Display) trên khung hình:
    - Bảng thông số bán trong suốt (Dashboard) ở góc trên bên trái không che mặt.
    - Thanh đo tiến trình (Progress Bar) bên phải.
    - Thanh hướng dẫn phím tắt ở đáy màn hình.
    """
    def __init__(self, alpha=0.65):
        self.alpha = alpha

    def draw(self, frame, exercise, fps=0, is_muted=False):
        h, w, _ = frame.shape
        
        # 1. Vẽ thanh tiến trình (Bên phải)
        self._draw_progress_bar(frame, w, exercise.progress_pct, exercise.bar_y)

        # 2. Tạo lớp phủ mờ (Overlay)
        overlay = frame.copy()
        box_w, box_h = 390, 52
        x1, y1 = 12, 10
        x2, y2 = x1 + box_w, y1 + box_h

        # Vẽ nền Dashboard
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (25, 25, 25), -1)
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (70, 70, 70), 1)

        # Vẽ dải nền hướng dẫn đáy màn hình
        cv2.rectangle(overlay, (0, h - 30), (w, h), (20, 20, 20), -1)

        # Hòa trộn mờ (Alpha Blending)
        cv2.addWeighted(overlay, self.alpha, frame, 1 - self.alpha, 0, frame)

        # 3. Vẽ nội dung chi tiết lên Dashboard
        cv2.line(frame, (x1 + 115, y1 + 6), (x1 + 115, y2 - 6), (70, 70, 70), 1)
        cv2.line(frame, (x1 + 215, y1 + 6), (x1 + 215, y2 - 6), (70, 70, 70), 1)

        # Cột 1: Tên bài tập & FPS + Sound state
        sound_text = "OFF" if is_muted else "ON"
        sound_color = (100, 100, 255) if is_muted else (0, 255, 120)
        cv2.putText(frame, f'EXERCISE (FPS:{int(fps)})', (x1 + 10, y1 + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, exercise.name, (x1 + 10, y1 + 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2, cv2.LINE_AA)

        # Cột 2: Đếm Rep hoặc Thời gian Plank
        if exercise.name == "PLANK":
            cv2.putText(frame, 'TIME', (x1 + 125, y1 + 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)
            cv2.putText(frame, f"{exercise.counter:.1f}s", (x1 + 125, y1 + 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
        else:
            cv2.putText(frame, 'REPS', (x1 + 135, y1 + 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)
            cv2.putText(frame, str(exercise.counter), (x1 + 140, y1 + 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 0), 2, cv2.LINE_AA)

        # Cột 3: Phản hồi Form + Icon Sound
        cv2.putText(frame, f'FEEDBACK [VOICE:{sound_text}]', (x1 + 225, y1 + 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, sound_color, 1, cv2.LINE_AA)
        
        status_color = (0, 0, 255) if exercise.feedback_status == "warning" else (
                       (0, 255, 255) if exercise.feedback_status == "info" else (0, 255, 0))
        cv2.putText(frame, exercise.feedback, (x1 + 225, y1 + 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, status_color, 1, cv2.LINE_AA)

        # 4. Hướng dẫn phím bấm ở đáy màn hình
        cv2.putText(frame, "[1]: Push-up | [2]: Squat | [3]: Plank | [M]: Voice ON/OFF | [R]: Reset | [Q]: Thoat",
                    (15, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 200, 200), 1, cv2.LINE_AA)

    def _draw_progress_bar(self, frame, w, progress_pct, bar_y):
        # Khung viền ngoài
        cv2.rectangle(frame, (w - 55, 100), (w - 30, 360), (100, 100, 100), 2)
        # Tiến trình màu xanh lá
        cv2.rectangle(frame, (w - 55, int(bar_y)), (w - 30, 360), (0, 255, 0), -1)
        # Số % hiển thị
        cv2.putText(frame, f'{int(progress_pct)}%', (w - 65, 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2, cv2.LINE_AA)
