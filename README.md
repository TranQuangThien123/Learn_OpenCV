# AI Fitness Multi-Tracker

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/TranQuangThien123/Learn_OpenCV)

Ứng dụng theo dõi, đếm nhịp (reps/thời gian) và đánh giá tư thế tập thể dục theo thời gian thực bằng **OpenCV** và **MediaPipe Pose**.

## Tính năng chính
* **Nhận diện khung xương 33 điểm khớp thời gian thực** qua webcam, tự động chọn bên cơ thể (`LEFT` / `RIGHT`) có độ rõ (`visibility`) cao hơn và làm mượt góc khớp bằng bộ lọc EMA (`AngleSmoother`).
* **Hỗ trợ 3 bài tập:**
  * **Push-up:** Đếm rep theo góc khuỷu tay (`<= 100°` xuống, `>= 148°` lên), kiểm tra thẳng lưng (`>= 130°`), chống đếm nhanh/đếm đúp (`min_down_duration = 0.2s`, `rep_cooldown = 0.8s`).
  * **Squat:** Đếm rep theo góc đầu gối (`<= 100°` xuống, `>= 155°` lên), kiểm tra gập hông và cong lưng (`rep_cooldown = 0.9s`).
  * **Plank:** Bấm giờ cộng dồn khi giữ góc thân người chuẩn trong khoảng `155° – 180°`, tự động tạm dừng khi sai form.
* **Huấn luyện viên âm thanh (`AudioCoach`):** Phát tiếng Beep, đọc số rep, nhắc mốc 5 giây Plank và cảnh báo sửa form trên luồng nền (không làm tụt FPS).
* **Lưu lịch sử & Thống kê cục bộ (`WorkoutHistoryDB`):** Tự động lưu buổi tập (`score > 0`) vào cơ sở dữ liệu **SQLite** (`data/workout_history.db`) khi đổi bài, Reset hoặc thoát ứng dụng; thống kê tổng buổi tập, tổng reps, tổng giây Plank, kỷ lục từng bài và số lần cảnh báo form.
* **3 chế độ giao diện:**
  * **Web Dashboard (`web_app.py`):** Giao diện Web hiện đại chạy trên trình duyệt (`FastAPI` + `WebSocket` + `MediaPipe Web` + `Web Speech API`), hỗ trợ mở Webcam trực tiếp hoặc tải video mẫu để demo, sẵn sàng deploy lên Cloud.
  * **Desktop GUI (`gui_app.py`):** Giao diện `CustomTkinter` đa luồng với thanh trượt đặt mục tiêu, nút Tạm dừng/Tiếp tục, Reset, nút **📊 Lịch sử & Thống kê** (`HistoryWindow`) và bảng thông số 3 thẻ (Reps/Time, Tiến độ mục tiêu, Trợ lý Form).
  * **OpenCV HUD (`app.py`):** Giao diện cửa sổ video nhẹ với lớp phủ bán trong suốt, thanh tiến trình dọc và điều khiển bằng phím tắt.

## Cấu trúc thư mục
```text
Learn_OpenCV/
├── web_app.py                 # Ứng dụng Web Server (FastAPI + WebSocket)
├── gui_app.py                 # Ứng dụng chạy giao diện Desktop (CustomTkinter)
├── app.py                     # Ứng dụng chạy giao diện OpenCV HUD
├── Dockerfile                 # Cấu hình đóng gói Docker để deploy lên Cloud
├── render.yaml                # Cấu hình deploy tự động lên Render
├── requirements.txt           # Thư viện đầy đủ (Desktop + Web)
├── requirements-web.txt       # Thư viện rút gọn khi deploy Cloud
├── web/                       # Giao diện Frontend Web Dashboard
│   ├── index.html
│   └── static/
│       ├── styles.css
│       └── app.js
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

2. **Chạy phiên bản Web Dashboard (khuyên dùng khi demo / deploy):**
   ```powershell
   python web_app.py
   ```
   Sau đó mở trình duyệt tại địa chỉ: `http://localhost:7860`

3. **Chạy Desktop GUI:**
   ```powershell
   python gui_app.py
   ```

4. **Hoặc chạy OpenCV HUD:**
   ```powershell
   python app.py
   ```
   Phím tắt hỗ trợ trên cả Web & OpenCV HUD: `1` (Push-up) | `2` (Squat) | `3` (Plank) | `M` (Bật/tắt âm thanh) | `R` (Reset) | `Space` (Tạm dừng trên Web) | `Q` (Thoát OpenCV HUD).

5. **Chạy bộ Unit Test tự động (không cần webcam):**
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Hướng dẫn Deploy lên Web miễn phí

### Cách A: Deploy lên Render.com (Dễ gắn tên miền `.id.vn` miễn phí nhất)
1. Đẩy mã nguồn dự án này lên một kho **GitHub**.
2. Đăng nhập [Render.com](https://render.com) bằng tài khoản GitHub $\rightarrow$ Chọn **New +** $\rightarrow$ **Web Service** $\rightarrow$ Chọn repo của bạn.
3. Render sẽ tự động nhận diện `Dockerfile` / `render.yaml` $\rightarrow$ Chọn gói **Free** $\rightarrow$ Bấm **Deploy**.
4. Sau khoảng 2 phút, bạn sẽ có đường link HTTPS dạng `https://ai-fitness-tracker.onrender.com` (mở được Webcam trên cả laptop và điện thoại).
5. **Gắn tên miền `.id.vn` miễn phí từ P.A Việt Nam (tuỳ chọn):**
   * Đăng ký tên miền `.id.vn` miễn phí tại P.A Việt Nam (dành cho công dân VN 18–23 tuổi, xác thực eKYC).
   * Vào mục **Settings $\rightarrow$ Custom Domains** trên Render, nhập tên miền của bạn (ví dụ `fitness.tenban.id.vn`).
   * Sang trang quản trị DNS của P.A Việt Nam, tạo bản ghi **CNAME** trỏ `fitness` về `ai-fitness-tracker.onrender.com` (Render tự cấp chứng chỉ HTTPS miễn phí để trình duyệt mở được Camera).

### Cách B: Deploy lên Hugging Face Spaces (Cấu hình mạnh 16GB RAM, không bị ngủ đông nhanh)
1. Tạo tài khoản tại [Hugging Face](https://huggingface.co) $\rightarrow$ Bấm **New Space**.
2. Đặt tên Space, chọn **Space SDK = Docker** (Blank) và chế độ **Public** $\rightarrow$ **Create Space**.
3. Upload các thư mục `core/`, `exercises/`, `web/` cùng các file `web_app.py`, `Dockerfile`, `requirements-web.txt` lên Space (hoặc `git push`).
4. Hugging Face sẽ tự build `Dockerfile` ở cổng `7860` và cấp link chạy trực tiếp dạng `https://<username>-<spacename>.hf.space`.

## Quyền riêng tư
Toàn bộ khung hình từ webcam được xử lý **cục bộ trên thiết bị (on-device)**, không lưu trữ video/hình ảnh xuống ổ đĩa và không gửi dữ liệu ra mạng. Dữ liệu lịch sử tập luyện chỉ lưu các số liệu thống kê (bài tập, số rep/thời gian, mục tiêu, số cảnh báo form) vào file SQLite cục bộ `data/workout_history.db`.
