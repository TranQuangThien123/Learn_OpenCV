import cv2
import time
from core.pose_detector import PoseDetector
from core.history_db import WorkoutHistoryDB
from core.workout_controller import WorkoutController
from ui.hud import HUDRenderer


class FitnessApp:
    """
    Ứng dụng chính (Orchestrator) điều phối camera, phát hiện tư thế,
    WorkoutController, tính toán FPS và hiển thị giao diện OpenCV HUD.
    """
    def __init__(self, camera_index=0, window_name="AI Fitness Multi-Tracker"):
        self.camera_index = camera_index
        self.window_name = window_name

        # Khởi tạo các module thành phần
        self.detector = PoseDetector(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.hud = HUDRenderer(alpha=0.65)
        self.history_db = WorkoutHistoryDB()
        self.controller = WorkoutController(history_db=self.history_db)
        self.coach = self.controller.coach

    @property
    def current_exercise(self):
        return self.controller.current_exercise

    def run(self):
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)

        last_time = time.time()
        fps = 0.0

        print("=== AI Fitness Multi-Tracker Đã Khởi Chạy ===")
        print("Phím [1]: Push-up | Phím [2]: Squat | Phím [3]: Plank | Phím [M]: Mute/Unmute | Phím [R]: Reset | Phím [Q]: Thoát")
        self.coach.speak("Fitness Tracker ready", force=True)

        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    print("Không thể đọc luồng video từ webcam.")
                    break

                current_time = time.time()
                dt = current_time - last_time
                last_time = current_time
                if dt > 0:
                    fps = 0.9 * fps + 0.1 * (1.0 / dt)

                # 1. Phát hiện tư thế và vẽ khung xương
                results = self.detector.find_pose(frame, draw=True)

                # 2. Trích xuất các khớp cơ thể bên rõ nhất
                body_data = self.detector.extract_body_joints(results, frame.shape)

                # 3. Cập nhật logic bài tập & Audio Coach qua WorkoutController
                self.controller.process_step(body_data, frame, dt)

                # 4. Vẽ giao diện HUD chuyên nghiệp
                self.hud.draw(frame, self.current_exercise, fps=fps, is_muted=self.coach.is_muted)

                cv2.imshow(self.window_name, frame)

                # 5. Bắt phím điều khiển
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    self.controller.save_current_session()
                    self.coach.speak("Workout finished", force=True)
                    time.sleep(0.5)
                    break
                elif key in [ord('1'), ord('2'), ord('3')]:
                    self.controller.save_current_session()
                    self.controller.switch_exercise(chr(key))
                elif key == ord('m'):
                    muted = self.coach.toggle_mute()
                    if not muted:
                        self.coach.speak("Sound on", force=True)
                elif key == ord('r'):
                    self.controller.save_current_session()
                    self.controller.reset_current()

        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.detector.close()
            print("Đã đóng ứng dụng.")


if __name__ == "__main__":
    app = FitnessApp()
    app.run()
