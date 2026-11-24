import cv2

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Không thể mở Webcam!")
    exit()

print("Webcam đang chạy... Bấm phím 'q' trên cửa sổ camera để tắt.")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    cv2.imshow("Kiem Tra Camera", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()