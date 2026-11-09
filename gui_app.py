import cv2
import time
import threading
import customtkinter as ctk
from PIL import Image, ImageTk

from core.pose_detector import PoseDetector
from core.audio_coach import AudioCoach
from exercises import PushUpTracker, SquatTracker, PlankTracker

# Cấu hình giao diện tối (Dark Mode)
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ModernFitnessGUI(ctk.CTk):
    """
    Giao diện Desktop hiện đại chuẩn Gym Dashboard tối ưu hiệu năng cao:
    - Đa luồng (Multi-threading) độc lập giữa xử lý Camera/AI và hiển thị UI.
    - Tiết kiệm CPU, không gây lag máy tính.
    - Điều khiển dễ dàng bằng chuột, theo dõi mục tiêu và tính toán Calo.
    """
    def __init__(self):
        super().__init__()

        self.title("AI Fitness Multi-Tracker - Pro Workout Coach")
        self.geometry("1100x720")
        self.minsize(980, 640)

        # 1. Khởi tạo các module lõi
        self.detector = PoseDetector(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.coach = AudioCoach()

        self.exercises = {
            "Push-up": PushUpTracker(),
            "Squat": SquatTracker(),
            "Plank": PlankTracker()
        }
        self.current_exercise_name = "Push-up"
        self.current_exercise = self.exercises[self.current_exercise_name]

        # Biến trạng thái
        self.is_running = True
        self.is_paused = False
        self.target_reps = 15
        self.user_weight_kg = 65.0
        self.total_calories = 0.0
        self.active_workout_time = 0.0
        self.last_rep_counter = 0
        self.last_plank_second_announced = 0
        self.shared_frame = None

        # 2. Xây dựng Layout Giao diện
        self._build_ui()

        # 3. Khởi tạo Camera trên luồng nền (Background Worker Thread)
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.camera_thread = threading.Thread(target=self._camera_worker, daemon=True)
        self.camera_thread.start()

        # 4. Vòng lặp cập nhật UI (Chạy trên Main Thread, ~33 FPS nhẹ tênh)
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.coach.speak("Fitness Tracker ready", force=True)
        self._update_gui()

    def _build_ui(self):
        # Chia 2 cột: Sidebar (trái) và Main Content (phải)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ================= SIDEBAR (BÊN TRÁI) =================
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar.grid_propagate(False)

        # Tiêu đề App
        self.logo_label = ctk.CTkLabel(self.sidebar, text="⚡ AI FITNESS PRO", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(padx=20, pady=(20, 15))

        # Chọn bài tập
        self.ex_label = ctk.CTkLabel(self.sidebar, text="CHỌN BÀI TẬP", font=ctk.CTkFont(size=12, weight="bold"), text_color="#A0A0A0")
        self.ex_label.pack(anchor="w", padx=20, pady=(5, 5))

        self.ex_segmented = ctk.CTkSegmentedButton(
            self.sidebar, 
            values=["Push-up", "Squat", "Plank"],
            command=self._on_exercise_change,
            height=36
        )
        self.ex_segmented.set("Push-up")
        self.ex_segmented.pack(fill="x", padx=15, pady=(0, 15))

        # Cài đặt Mục tiêu (Target)
        self.target_label = ctk.CTkLabel(self.sidebar, text="MỤC TIÊU (REPS / GIÂY)", font=ctk.CTkFont(size=12, weight="bold"), text_color="#A0A0A0")
        self.target_label.pack(anchor="w", padx=20, pady=(5, 5))

        self.target_slider = ctk.CTkSlider(self.sidebar, from_=5, to=50, number_of_steps=9, command=self._on_target_slider_change)
        self.target_slider.set(self.target_reps)
        self.target_slider.pack(fill="x", padx=20, pady=(0, 5))

        self.target_val_label = ctk.CTkLabel(self.sidebar, text=f"Mục tiêu: {self.target_reps} reps", font=ctk.CTkFont(size=13))
        self.target_val_label.pack(padx=20, pady=(0, 15))

        # Cài đặt Cân nặng để tính Calo
        self.weight_label = ctk.CTkLabel(self.sidebar, text="CÂN NẶNG (KG)", font=ctk.CTkFont(size=12, weight="bold"), text_color="#A0A0A0")
        self.weight_label.pack(anchor="w", padx=20, pady=(5, 5))

        self.weight_entry = ctk.CTkEntry(self.sidebar, placeholder_text="65", height=32)
        self.weight_entry.insert(0, "65")
        self.weight_entry.pack(fill="x", padx=20, pady=(0, 15))

        # Bật/tắt Voice Coach
        self.voice_switch = ctk.CTkSwitch(self.sidebar, text="Trợ lý giọng nói (Voice Coach)", command=self._on_toggle_voice)
        self.voice_switch.select()
        self.voice_switch.pack(anchor="w", padx=20, pady=(5, 20))

        # Các nút điều khiển
        self.btn_pause = ctk.CTkButton(self.sidebar, text="⏸ TẠM DỪNG", command=self._toggle_pause, height=38, fg_color="#E67E22", hover_color="#D35400")
        self.btn_pause.pack(fill="x", padx=20, pady=(0, 10))

        self.btn_reset = ctk.CTkButton(self.sidebar, text="🔄 RESET BỘ ĐẾM", command=self._reset_current_counter, height=38, fg_color="#34495E", hover_color="#2C3E50")
        self.btn_reset.pack(fill="x", padx=20, pady=(0, 10))

        # ================= MAIN WORKSPACE (BÊN PHẢI) =================
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # 1. Khung hiển thị Video Camera
        self.video_container = ctk.CTkFrame(self.main_frame, corner_radius=12, fg_color="#181818")
        self.video_container.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 12))
        self.video_container.grid_rowconfigure(0, weight=1)
        self.video_container.grid_columnconfigure(0, weight=1)

        self.video_label = ctk.CTkLabel(self.video_container, text="Đang mở camera...", corner_radius=12)
        self.video_label.grid(row=0, column=0, sticky="nsew")

        # 2. Thanh tiến trình (Progress Bar)
        self.progress_bar = ctk.CTkProgressBar(self.main_frame, height=14, corner_radius=7)
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=0, pady=(0, 12))

        # 3. Dashboard Thống kê thời gian thực (Real-time Stats Card)
        self.dashboard_frame = ctk.CTkFrame(self.main_frame, height=120, corner_radius=12, fg_color="#202020")
        self.dashboard_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        self.dashboard_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Card 1: Số Reps / Time
        self.card1 = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        self.card1.grid(row=0, column=0, padx=10, pady=10)
        self.c1_title = ctk.CTkLabel(self.card1, text="REPS HOÀN THÀNH", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0")
        self.c1_title.pack()
        self.c1_value = ctk.CTkLabel(self.card1, text="0", font=ctk.CTkFont(size=36, weight="bold"), text_color="#00FF7F")
        self.c1_value.pack()

        # Card 2: Tiến trình mục tiêu
        self.card2 = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        self.card2.grid(row=0, column=1, padx=10, pady=10)
        self.c2_title = ctk.CTkLabel(self.card2, text="TIẾN ĐỘ MỤC TIÊU", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0")
        self.c2_title.pack()
        self.c2_value = ctk.CTkLabel(self.card2, text="0%", font=ctk.CTkFont(size=36, weight="bold"), text_color="#00E5FF")
        self.c2_value.pack()

        # Card 3: Calo tiêu thụ
        self.card3 = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        self.card3.grid(row=0, column=2, padx=10, pady=10)
        self.c3_title = ctk.CTkLabel(self.card3, text="CALO TIÊU THỤ", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0")
        self.c3_title.pack()
        self.c3_value = ctk.CTkLabel(self.card3, text="0.0 kcal", font=ctk.CTkFont(size=30, weight="bold"), text_color="#FFB300")
        self.c3_value.pack()

        # Card 4: Nhắc nhở Form (Feedback)
        self.card4 = ctk.CTkFrame(self.dashboard_frame, fg_color="#2B2B2B", corner_radius=8)
        self.card4.grid(row=0, column=3, padx=10, pady=10, sticky="nsew")
        self.c4_title = ctk.CTkLabel(self.card4, text="TRỢ LÝ FORM", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0")
        self.c4_title.pack(pady=(5, 0))
        self.c4_value = ctk.CTkLabel(self.card4, text="SẴN SÀNG", font=ctk.CTkFont(size=15, weight="bold"), text_color="#00FF7F")
        self.c4_value.pack(pady=(5, 5))

    # ================= LOGIC ĐA LUỒNG XỬ LÝ VIDEO & AI =================
    def _camera_worker(self):
        """Luồng chạy ngầm: Đọc camera, phát hiện tư thế, đếm rep và tính calo."""
        last_time = time.time()
        warning_voice_map = {
            "HAY NAM XUONG!": "Please lie down",
            "HAY DUNG THANG!": "Please stand up",
            "CONG LUNG!": "Straighten your back",
            "SAI FORM LUNG": "Straighten your back",
            "LUNG HOI CONG": "Keep your back straight",
            "CO CHAN, CHUA SQUAT!": "Squat down",
            "QUA NHANH!": "Slow down",
            "SAI FORM!": "Fix your form"
        }

        # Hệ số MET ước tính
        met_map = {"Push-up": 8.0, "Squat": 5.0, "Plank": 3.5}

        while self.is_running:
            if not self.cap.isOpened():
                time.sleep(0.1)
                continue

            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.03)
                continue

            current_time = time.time()
            dt = current_time - last_time
            last_time = current_time

            if not self.is_paused:
                self.active_workout_time += dt

                # Tính calo dựa trên METs: Calo/giây = (MET * 3.5 * weight) / (200 * 60)
                try:
                    weight = float(self.weight_entry.get())
                except:
                    weight = 65.0
                met = met_map.get(self.current_exercise_name, 5.0)
                self.total_calories += (met * 3.5 * weight / (200.0 * 60.0)) * dt

                # Chạy Pose Detector
                results = self.detector.find_pose(frame, draw=True)
                body_data = self.detector.extract_body_joints(results, frame.shape)

                # Cập nhật logic bài tập
                self.current_exercise.update(body_data, frame, dt)

                # Xử lý âm thanh Audio Coach
                if self.current_exercise_name != "Plank":
                    if self.current_exercise.counter > self.last_rep_counter:
                        self.coach.play_rep(self.current_exercise.counter)
                        self.last_rep_counter = self.current_exercise.counter
                else:
                    sec = int(self.current_exercise.counter)
                    if sec > 0 and sec % 5 == 0 and sec != self.last_plank_second_announced:
                        self.coach.speak(f"{sec} seconds")
                        self.last_plank_second_announced = sec

                # Cảnh báo form
                if self.current_exercise.feedback_status == "warning":
                    msg = warning_voice_map.get(self.current_exercise.feedback)
                    if msg:
                        self.coach.speak(msg)

            # Đẩy frame vào biến chia sẻ cho Main Thread vẽ
            self.shared_frame = frame
            time.sleep(0.015)  # Giới hạn ~60 FPS tối đa để CPU nghỉ ngơi

    def _update_gui(self):
        """Vòng lặp cập nhật giao diện trên Main Thread"""
        if not self.is_running:
            return

        # 1. Cập nhật khung hình camera
        if self.shared_frame is not None:
            # Lấy kích thước hiển thị hiện tại của container
            vw = max(400, self.video_container.winfo_width())
            vh = max(300, self.video_container.winfo_height())

            frame_rgb = cv2.cvtColor(self.shared_frame, cv2.COLOR_BGR2RGB)
            # Resize mượt mà phù hợp với khung
            h, w, _ = frame_rgb.shape
            scale = min(vw / w, vh / h)
            new_w, new_h = int(w * scale), int(h * scale)

            resized = cv2.resize(frame_rgb, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            img = ImageTk.PhotoImage(image=Image.fromarray(resized))
            self.video_label.configure(image=img, text="")
            self.video_label.image = img

        # 2. Cập nhật số liệu trên Dashboard
        if self.current_exercise_name == "Plank":
            self.c1_title.configure(text="THỜI GIAN GIỮ")
            self.c1_value.configure(text=f"{self.current_exercise.counter:.1f}s")
            pct = min(100.0, (self.current_exercise.counter / max(1, self.target_reps)) * 100)
        else:
            self.c1_title.configure(text="REPS HOÀN THÀNH")
            self.c1_value.configure(text=str(self.current_exercise.counter))
            pct = min(100.0, (self.current_exercise.counter / max(1, self.target_reps)) * 100)

        # Cập nhật tiến độ
        self.c2_value.configure(text=f"{int(pct)}%")
        self.progress_bar.set(pct / 100.0)

        # Cập nhật calo
        self.c3_value.configure(text=f"{self.total_calories:.1f} kcal")

        # Cập nhật Feedback
        fb_text = self.current_exercise.feedback
        self.c4_value.configure(text=fb_text)
        if self.current_exercise.feedback_status == "warning":
            self.c4_value.configure(text_color="#FF4C4C")
            self.card4.configure(fg_color="#3D1A1A")
        elif self.current_exercise.feedback_status == "info":
            self.c4_value.configure(text_color="#00E5FF")
            self.card4.configure(fg_color="#1A2D3D")
        else:
            self.c4_value.configure(text_color="#00FF7F")
            self.card4.configure(fg_color="#1A3D24")

        # Lặp lại sau 30ms (~33 FPS, siêu nhẹ cho CPU)
        self.after(30, self._update_gui)

    # ================= CÁC SỰ KIỆN NÚT BẤM =================
    def _on_exercise_change(self, choice):
        self.current_exercise_name = choice
        self.current_exercise = self.exercises[choice]
        self.current_exercise.reset()
        self.last_rep_counter = 0
        self.last_plank_second_announced = 0
        self.coach.speak(f"{choice} mode", force=True)

    def _on_target_slider_change(self, val):
        self.target_reps = int(val)
        unit = "giây" if self.current_exercise_name == "Plank" else "reps"
        self.target_val_label.configure(text=f"Mục tiêu: {self.target_reps} {unit}")

    def _on_toggle_voice(self):
        muted = not self.voice_switch.get()
        self.coach.is_muted = muted
        if not muted:
            self.coach.speak("Voice on", force=True)

    def _toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.btn_pause.configure(text="▶ TIẾP TỤC", fg_color="#27AE60", hover_color="#219150")
            self.coach.speak("Paused", force=True)
        else:
            self.btn_pause.configure(text="⏸ TẠM DỪNG", fg_color="#E67E22", hover_color="#D35400")
            self.coach.speak("Resume", force=True)

    def _reset_current_counter(self):
        self.current_exercise.reset()
        self.last_rep_counter = 0
        self.last_plank_second_announced = 0
        self.total_calories = 0.0
        self.coach.speak("Reset", force=True)

    def _on_closing(self):
        self.is_running = False
        self.coach.speak("Workout finished", force=True)
        time.sleep(0.3)
        if self.cap.isOpened():
            self.cap.release()
        self.detector.close()
        self.destroy()

if __name__ == "__main__":
    app = ModernFitnessGUI()
    app.mainloop()
