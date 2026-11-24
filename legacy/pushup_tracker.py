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
cv2.namedWindow("AI Push-up Tracker", cv2.WINDOW_NORMAL)

# Biến đếm và trạng thái
counter = 0
stage = "UP"
feedback = "SAN SANG"

with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(image_rgb)

        h, w, _ = frame.shape

        # Khởi tạo mặc định cho thanh progress bar
        per = 0
        bar_y = 380

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark

            # 1. Tọa độ tay trái (để tính rep hít đất)
            shoulder = [int(landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x * w),
                        int(landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y * h)]
            elbow = [int(landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x * w),
                     int(landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y * h)]
            wrist = [int(landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x * w),
                     int(landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y * h)]

            # 2. Tọa độ thân người (để kiểm tra thẳng lưng)
            hip = [int(landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x * w),
                   int(landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h)]
            knee = [int(landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x * w),
                    int(landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h)]

            # 3. Tính toán các góc
            elbow_angle = calculate_angle(shoulder, elbow, wrist)
            body_angle = calculate_angle(shoulder, hip, knee)

            # 4. Tính toán phần trăm thanh tiến trình (90 độ = 100%, 160 độ = 0%)
            per = np.interp(elbow_angle, (90, 160), (100, 0))
            bar_y = np.interp(elbow_angle, (90, 160), (100, 380))

            # 5. Kiểm tra Form thẳng lưng
            if body_angle < 145:
                feedback = "CONG LUNG!"
                form_color = (0, 0, 255)  # Màu đỏ cảnh báo
            else:
                feedback = "FORM CHUAN"
                form_color = (0, 255, 0)  # Màu xanh lá

            # 6. Logic đếm Rep Hít đất
            # Khi hạ sát sàn (<= 90 độ)
            if elbow_angle <= 90:
                stage = "DOWN"
            # Khi đẩy thẳng tay (>= 160 độ) và vừa hoàn thành pha DOWN
            if elbow_angle >= 160 and stage == "DOWN":
                if feedback == "FORM CHUAN":
                    counter += 1
                    stage = "UP"
                else:
                    # Nếu cong lưng thì nhắc nhở, vẫn reset stage để làm lại
                    stage = "UP"

            # Vẽ khung xương
            mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)

            # Hiển thị số đo góc ngay tại khuỷu tay
            cv2.putText(frame, f"{elbow_angle} deg", (elbow[0] + 15, elbow[1]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2, cv2.LINE_AA)

        # --- GIAO DIỆN THANH TIẾN TRÌNH (PROGRESS BAR) ---
        # Khung viền ngoài của thanh bar
        cv2.rectangle(frame, (w - 70, 100), (w - 35, 380), (100, 100, 100), 3)
        # Ruột thanh bar nhảy theo tiến trình
        cv2.rectangle(frame, (w - 70, int(bar_y)), (w - 35, 380), (0, 255, 0), -1)
        # Số % tiến trình
        cv2.putText(frame, f'{int(per)}%', (w - 85, 80), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)

        # --- GIAO DIỆN DASHBOARD TRẠNG THÁI ---
        # Hộp nền xám
        cv2.rectangle(frame, (0, 0), (320, 100), (35, 35, 35), -1)

        # Cột REPS
        cv2.putText(frame, 'REPS', (15, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, str(counter), (15, 80), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 0), 3, cv2.LINE_AA)

        # Cột STAGE
        cv2.putText(frame, 'STAGE', (110, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, str(stage), (110, 75), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)

        # Cột FEEDBACK (Cảnh báo Form)
        cv2.putText(frame, 'FEEDBACK', (200, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
        cv2.putText(frame, feedback, (190, 75), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255) if feedback == "CONG LUNG!" else (0, 255, 0), 2, cv2.LINE_AA)

        cv2.imshow("AI Push-up Tracker", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()