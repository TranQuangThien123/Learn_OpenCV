import cv2
import mediapipe as mp

class PoseDetector:
    """
    Lớp đóng gói MediaPipe Pose, xử lý phát hiện tư thế, trích xuất tọa độ các khớp
    và tự động chọn phía cơ thể có góc nhìn rõ nhất trước camera.
    """
    def __init__(self, min_detection_confidence=0.5, min_tracking_confidence=0.5):
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

    def find_pose(self, frame, draw=True):
        """
        Nhận frame BGR, chuyển sang RGB và chạy MediaPipe Pose.
        Nếu draw=True sẽ vẽ khung xương trực tiếp lên frame.
        """
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image_rgb)
        
        if results.pose_landmarks and draw:
            self.mp_drawing.draw_landmarks(
                frame, 
                results.pose_landmarks, 
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style()
            )
        return results

    def extract_body_joints(self, results, frame_shape):
        """
        Trích xuất tọa độ các khớp quan trọng (Vai, Khuỷu tay, Cổ tay, Hông, Gối, Cổ chân)
        và tự động trả về bên cơ thể (Trái hoặc Phải) có độ nhận diện (visibility) tốt nhất.
        """
        if not results.pose_landmarks:
            return None

        h, w, _ = frame_shape
        landmarks = results.pose_landmarks.landmark
        mp_p = self.mp_pose.PoseLandmark

        # Tọa độ bên trái
        left_joints = {
            "shoulder": [int(landmarks[mp_p.LEFT_SHOULDER.value].x * w), int(landmarks[mp_p.LEFT_SHOULDER.value].y * h)],
            "elbow": [int(landmarks[mp_p.LEFT_ELBOW.value].x * w), int(landmarks[mp_p.LEFT_ELBOW.value].y * h)],
            "wrist": [int(landmarks[mp_p.LEFT_WRIST.value].x * w), int(landmarks[mp_p.LEFT_WRIST.value].y * h)],
            "hip": [int(landmarks[mp_p.LEFT_HIP.value].x * w), int(landmarks[mp_p.LEFT_HIP.value].y * h)],
            "knee": [int(landmarks[mp_p.LEFT_KNEE.value].x * w), int(landmarks[mp_p.LEFT_KNEE.value].y * h)],
            "ankle": [int(landmarks[mp_p.LEFT_ANKLE.value].x * w), int(landmarks[mp_p.LEFT_ANKLE.value].y * h)],
        }
        left_vis = (landmarks[mp_p.LEFT_SHOULDER.value].visibility +
                    landmarks[mp_p.LEFT_HIP.value].visibility +
                    landmarks[mp_p.LEFT_KNEE.value].visibility) / 3.0

        # Tọa độ bên phải
        right_joints = {
            "shoulder": [int(landmarks[mp_p.RIGHT_SHOULDER.value].x * w), int(landmarks[mp_p.RIGHT_SHOULDER.value].y * h)],
            "elbow": [int(landmarks[mp_p.RIGHT_ELBOW.value].x * w), int(landmarks[mp_p.RIGHT_ELBOW.value].y * h)],
            "wrist": [int(landmarks[mp_p.RIGHT_WRIST.value].x * w), int(landmarks[mp_p.RIGHT_WRIST.value].y * h)],
            "hip": [int(landmarks[mp_p.RIGHT_HIP.value].x * w), int(landmarks[mp_p.RIGHT_HIP.value].y * h)],
            "knee": [int(landmarks[mp_p.RIGHT_KNEE.value].x * w), int(landmarks[mp_p.RIGHT_KNEE.value].y * h)],
            "ankle": [int(landmarks[mp_p.RIGHT_ANKLE.value].x * w), int(landmarks[mp_p.RIGHT_ANKLE.value].y * h)],
        }
        right_vis = (landmarks[mp_p.RIGHT_SHOULDER.value].visibility +
                     landmarks[mp_p.RIGHT_HIP.value].visibility +
                     landmarks[mp_p.RIGHT_KNEE.value].visibility) / 3.0

        if right_vis > left_vis:
            return {"side": "RIGHT", "joints": right_joints, "confidence": right_vis}
        else:
            return {"side": "LEFT", "joints": left_joints, "confidence": left_vis}

    def close(self):
        self.pose.close()
