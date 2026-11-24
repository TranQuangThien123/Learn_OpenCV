import cv2
import mediapipe as mp
import numpy as np

def calculate_angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    angle = np.abs(radians * 180.0 / np.pi)
    
    if angle > 180.0:
        angle = 360.0 - angle
        
    return int(angle)

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
cv2.namedWindow("AI Fitness Counter", cv2.WINDOW_NORMAL)

# Biến đếm số lần tập và lưu trạng thái
counter = 0 
stage = None

with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(image_rgb)

        h, w, _ = frame.shape

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark

            # Lấy tọa độ 3 khớp tay trái
            shoulder_norm = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            elbow_norm = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            wrist_norm = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]

            shoulder = [int(shoulder_norm.x * w), int(shoulder_norm.y * h)]
            elbow = [int(elbow_norm.x * w), int(elbow_norm.y * h)]
            wrist = [int(wrist_norm.x * w), int(wrist_norm.y * h)]

            # Tính góc tại khuỷu tay
            angle = calculate_angle(shoulder, elbow, wrist)

            # --- LOGIC ĐẾM REP ---
            # --- LOGIC ĐẾM REP ỔN ĐỊNH HƠN ---
            # 1. Tay duỗi xuống (xuống dưới 130 độ là xác nhận xong pha duỗi)
            if angle > 130:
                stage = "DOWN"
            
            # 2. Tay co lên (chỉ tăng rep khi ĐANG ở trạng thái DOWN và gập sâu < 60 độ)
            elif angle < 60 and stage == "DOWN":
                stage = "UP"
                counter += 1
                print(f"Reps: {counter}")

            # Vẽ bộ xương và khớp
            mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)
            cv2.circle(frame, tuple(elbow), 10, (0, 255, 255), -1)
            cv2.putText(frame, f"{angle} deg", (elbow[0] + 15, elbow[1]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)

        # --- GIAO DIỆN BẢNG DASHBOARD (Áp dụng cv2.rectangle & cv2.putText) ---
        # 1. Vẽ hộp nền màu xám đen ở góc trên bên trái
        cv2.rectangle(frame, (0, 0), (250, 85), (40, 40, 40), -1)
        
        # 2. Hiển thị chữ REPS
        cv2.putText(frame, 'REPS', (15, 22), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, str(counter), (15, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3, cv2.LINE_AA)
        
        # 3. Hiển thị TRẠNG THÁI (UP / DOWN)
        cv2.putText(frame, 'STAGE', (130, 22), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, str(stage), (130, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2, cv2.LINE_AA)

        cv2.imshow("AI Fitness Counter", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()