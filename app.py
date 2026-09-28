import cv2
import time
from core.pose_detector import PoseDetector
from exercises import PushUpTracker, SquatTracker, PlankTracker
from ui.hud import HUDRenderer

class FitnessApp:
    """
    Ứng dụng chính (Orchestrator) điều phối camera, phát hiện tư thế,
    chuyển đổi bài tập, tính toán FPS và hiển thị giao diện.
    """
    def __init__(self, camera_index=0, window_name="AI Fitness Multi-Tracker"):
        self.camera_index = camera_index
        self.window_name = window_name

        # Khởi tạo các module thành phần
        self.detector = PoseDetector(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.hud = HUDRenderer(alpha=0.65)

        # Danh sách các bài tập được hỗ trợ
        self.exercises = {
            "1": PushUpTracker(),
            "2": SquatTracker(),
            "3": PlankTracker()
        }
        self.current_key = "1"
        self.current_exercise = self.exercises[self.current_key]

    def run(self):
        cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)

        last_time = time.time()
        fps = 0.0

        print("=== AI Fitness Multi-Tracker Đã Khởi Chạy ===")
        print("Phím [1]: Push-up | Phím [2]: Squat | Phím [3]: Plank | Phím [R]: Reset | Phím [Q]: Thoát")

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

                # 3. Cập nhật logic bài tập hiện tại
                self.current_exercise.update(body_data, frame, dt)

                # 4. Vẽ giao diện HUD chuyên nghiệp
                self.hud.draw(frame, self.current_exercise, fps=fps)

                cv2.imshow(self.window_name, frame)

                # 5. Bắt phím điều khiển
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key in [ord('1'), ord('2'), ord('3')]:
                    key_str = chr(key)
                    self.current_key = key_str
                    self.current_exercise = self.exercises[key_str]
                    self.current_exercise.reset()
                elif key == ord('r'):
                    self.current_exercise.reset()

        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.detector.close()
            print("Đã đóng ứng dụng.")

if __name__ == "__main__":
    app = FitnessApp()
    app.run()
