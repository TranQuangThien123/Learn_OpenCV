# AI Fitness Multi-Tracker

Ứng dụng theo dõi, đếm nhịp (reps/thời gian) và đánh giá tư thế tập thể dục theo thời gian thực bằng **OpenCV** và **MediaPipe Pose**.

## Tính năng chính
* **Nhận diện khung xương 33 điểm khớp thời gian thực** qua webcam, tự động chọn bên cơ thể (`LEFT` / `RIGHT`) có độ rõ (`visibility`) cao hơn và làm mượt góc khớp bằng bộ lọc EMA (`AngleSmoother`).
* **Hỗ trợ 3 bài tập:**
  * **Push-up:** Đếm rep theo góc khuỷu tay (`<= 100°` xuống, `>= 148°` lên), kiểm tra thẳng lưng (`>= 130°`), chống đếm nhanh/đếm đúp (`min_down_duration = 0.2s`, `rep_cooldown = 0.8s`).
  * **Squat:** Đếm rep theo góc đầu gối (`<= 100°` xuống, `>= 155°` lên), kiểm tra gập hông và cong lưng (`rep_cooldown = 0.9s`).
  * **Plank:** Bấm giờ cộng dồn khi giữ góc thân người chuẩn trong khoảng `155° – 180°`, tự động tạm dừng khi sai form.
* **Huấn luyện viên âm thanh (`AudioCoach`):** Phát tiếng Beep, đọc số rep, nhắc mốc 5 giây Plank và cảnh báo sửa form trên luồng nền (không làm tụt FPS).
* **Lưu lịch sử & Thống kê cục bộ (`WorkoutHistoryDB`):** Tự động lưu buổi tập (`score > 0`) vào cơ sở dữ liệu **SQLite** (`data/workout_history.db`) khi đổi bài, Reset hoặc thoát ứng dụng; thống kê tổng buổi tập, tổng reps, tổng giây Plank, kỷ lục từng bài và số lần cảnh báo form.
* **2 chế độ giao diện:**
  * **Desktop GUI (`gui_app.py`):** Giao diện `CustomTkinter` đa luồng với thanh trượt đặt mục tiêu, nút Tạm dừng/Tiếp tục, Reset, nút **📊 Lịch sử & Thống kê** (`HistoryWindow`) và bảng thông số 3 thẻ (Reps/Time, Tiến độ mục tiêu, Trợ lý Form).
  * **OpenCV HUD (`app.py`):** Giao diện cửa sổ video nhẹ với lớp phủ bán trong suốt, thanh tiến trình dọc và điều khiển bằng phím tắt.

## Cấu trúc thư mục
```text
Learn_OpenCV/
├── app.py                     # Ứng dụng chạy giao diện OpenCV HUD
├── gui_app.py                 # Ứng dụng chạy giao diện Desktop (CustomTkinter)
├── requirements.txt           # Danh sách thư viện phụ thuộc
├── PROJECT_REQUIREMENTS_AND_USER_STORIES.md
├── core/
│   ├── pose_detector.py       # Đóng gói MediaPipe Pose & trích xuất khớp
│   ├── utils.py               # calculate_angle & AngleSmoother (EMA)
│   ├── audio_coach.py         # TTS & Beep trên worker thread
│   ├── history_db.py          # Lưu trữ & thống kê lịch sử bằng SQLite
│   └── workout_controller.py  # Điều phối bài tập, AudioCoach & HistoryDB
├── data/                      # Thư mục chứa workout_history.db (tạo tự động)
├── exercises/
│   ├── base_exercise.py       # Lớp trừu tượng BaseExercise
│   ├── pushup.py              # PushUpTracker
│   ├── squat.py               # SquatTracker
│   └── plank.py               # PlankTracker
├── ui/
│   └── hud.py                 # HUDRenderer cho OpenCV
├── legacy/                    # Các script prototype thử nghiệm ban đầu
└── tests/
    ├── test_core.py
    ├── test_exercises.py
    ├── test_history_db.py
    └── test_workout_controller.py
```

## Cài đặt & Chạy thử

1. **Kích hoạt môi trường ảo (PowerShell tại `D:\Learn_OpenCV`):**
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
   .\.venv\Scripts\Activate.ps1
   ```
   *(Nếu cài mới môi trường: `pip install -r requirements.txt`)*

2. **Chạy Desktop GUI (khuyên dùng):**
   ```powershell
   python gui_app.py
   ```

3. **Hoặc chạy OpenCV HUD:**
   ```powershell
   python app.py
   ```
   Phím tắt trong chế độ OpenCV HUD: `1` (Push-up) | `2` (Squat) | `3` (Plank) | `M` (Bật/tắt âm thanh) | `R` (Reset) | `Q` (Thoát).

4. **Chạy bộ Unit Test tự động (không cần webcam):**
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Quyền riêng tư
Toàn bộ khung hình từ webcam được xử lý **cục bộ trên thiết bị (on-device)**, không lưu trữ video/hình ảnh xuống ổ đĩa và không gửi dữ liệu ra mạng. Dữ liệu lịch sử tập luyện chỉ lưu các số liệu thống kê (bài tập, số rep/thời gian, mục tiêu, số cảnh báo form) vào file SQLite cục bộ `data/workout_history.db`.
