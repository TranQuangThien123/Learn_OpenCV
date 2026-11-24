import cv2
import time
import threading
import customtkinter as ctk
from PIL import Image, ImageTk

from core.pose_detector import PoseDetector
from core.history_db import WorkoutHistoryDB
from core.workout_controller import WorkoutController

# Cấu hình giao diện tối (Dark Mode)
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ModernFitnessGUI(ctk.CTk):
    """
    Giao diện Desktop hiện đại chuẩn Gym Dashboard tối ưu hiệu năng cao:
    - Đa luồng (Multi-threading) độc lập giữa xử lý Camera/AI và hiển thị UI.
    - Tiết kiệm CPU, không gây lag máy tính.
    - Điều khiển dễ dàng bằng chuột và theo dõi mục tiêu tập luyện.
    """
    def __init__(self):
        super().__init__()

        self.title("AI Fitness Multi-Tracker - Pro Workout Coach")
        self.geometry("1100x720")
        self.minsize(980, 640)

        # 1. Khởi tạo các module lõi
        self.detector = PoseDetector(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.history_db = WorkoutHistoryDB()
        self.controller = WorkoutController(history_db=self.history_db)
        self.coach = self.controller.coach
        self.history_window = None

        # Biến trạng thái & đồng bộ đa luồng
        self.is_running = True
        self.is_paused = False
        self.target_reps = 15
        self.shared_frame = None
        self._frame_lock = threading.Lock()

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

        # Bật/tắt Voice Coach
        self.voice_switch = ctk.CTkSwitch(self.sidebar, text="Trợ lý giọng nói (Voice Coach)", command=self._on_toggle_voice)
        self.voice_switch.select()
        self.voice_switch.pack(anchor="w", padx=20, pady=(5, 20))

        # Các nút điều khiển
        self.btn_pause = ctk.CTkButton(self.sidebar, text="⏸ TẠM DỪNG", command=self._toggle_pause, height=38, fg_color="#E67E22", hover_color="#D35400")
        self.btn_pause.pack(fill="x", padx=20, pady=(0, 10))

        self.btn_reset = ctk.CTkButton(self.sidebar, text="🔄 RESET BỘ ĐẾM", command=self._reset_current_counter, height=38, fg_color="#34495E", hover_color="#2C3E50")
        self.btn_reset.pack(fill="x", padx=20, pady=(0, 10))

        self.btn_history = ctk.CTkButton(self.sidebar, text="📊 LỊCH SỬ & THỐNG KÊ", command=self._open_history_window, height=38, fg_color="#1F6AA5", hover_color="#144870")
        self.btn_history.pack(fill="x", padx=20, pady=(0, 10))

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
        self.dashboard_frame.grid_columnconfigure((0, 1, 2), weight=1)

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

        # Card 3: Nhắc nhở Form (Feedback)
        self.card4 = ctk.CTkFrame(self.dashboard_frame, fg_color="#2B2B2B", corner_radius=8)
        self.card4.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
        self.c4_title = ctk.CTkLabel(self.card4, text="TRỢ LÝ FORM", font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0")
        self.c4_title.pack(pady=(5, 0))
        self.c4_value = ctk.CTkLabel(self.card4, text="SẴN SÀNG", font=ctk.CTkFont(size=15, weight="bold"), text_color="#00FF7F")
        self.c4_value.pack(pady=(5, 5))

    @property
    def current_exercise(self):
        return self.controller.current_exercise

    @property
    def current_exercise_name(self):
        return self.controller.current_name

    # ================= LOGIC ĐA LUỒNG XỬ LÝ VIDEO & AI =================
    def _camera_worker(self):
        """Luồng chạy ngầm: Đọc camera, phát hiện tư thế và đếm rep."""
        last_time = time.time()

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
                # Chạy Pose Detector
                results = self.detector.find_pose(frame, draw=True)
                body_data = self.detector.extract_body_joints(results, frame.shape)

                # Cập nhật logic bài tập & Audio Coach qua WorkoutController
                self.controller.process_step(body_data, frame, dt)

            # Đẩy frame vào biến chia sẻ có khóa (Thread-safe) cho Main Thread vẽ
            with self._frame_lock:
                self.shared_frame = frame.copy()
            time.sleep(0.015)  # Giới hạn ~60 FPS tối đa để CPU nghỉ ngơi

    def _update_gui(self):
        """Vòng lặp cập nhật giao diện trên Main Thread"""
        if not self.is_running:
            return

        # 1. Cập nhật khung hình camera (Thread-safe)
        frame_to_render = None
        with self._frame_lock:
            if self.shared_frame is not None:
                frame_to_render = self.shared_frame.copy()

        if frame_to_render is not None:
            # Lấy kích thước hiển thị hiện tại của container
            vw = max(400, self.video_container.winfo_width())
            vh = max(300, self.video_container.winfo_height())

            frame_rgb = cv2.cvtColor(frame_to_render, cv2.COLOR_BGR2RGB)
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
        self.controller.save_current_session(target=self.target_reps)
        self.controller.switch_exercise(choice, announce=True)
        unit = "giây" if choice == "Plank" else "reps"
        self.target_val_label.configure(text=f"Mục tiêu: {self.target_reps} {unit}")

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
        self.controller.save_current_session(target=self.target_reps)
        self.controller.reset_current(announce=True)

    def _open_history_window(self):
        if self.history_window is not None and self.history_window.winfo_exists():
            self.history_window.refresh()
            self.history_window.focus()
            return
        self.history_window = HistoryWindow(self, self.history_db)

    def _on_closing(self):
        self.is_running = False
        self.controller.save_current_session(target=self.target_reps)
        self.coach.speak("Workout finished", force=True)
        if self.camera_thread.is_alive():
            self.camera_thread.join(timeout=1.5)
        time.sleep(0.2)
        if self.cap.isOpened():
            self.cap.release()
        self.detector.close()
        self.destroy()


class HistoryWindow(ctk.CTkToplevel):
    """Cửa sổ hiển thị thống kê tổng hợp và lịch sử các buổi tập từ SQLite."""

    def __init__(self, parent, history_db):
        super().__init__(parent)
        self.history_db = history_db
        self.title("Lịch sử & Thống kê tập luyện")
        self.geometry("760x520")
        self.minsize(640, 420)

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header + nút hành động
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="📊 THỐNG KÊ & LỊCH SỬ TẬP LUYỆN",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        btn_group = ctk.CTkFrame(header, fg_color="transparent")
        btn_group.grid(row=0, column=1, sticky="e")
        ctk.CTkButton(btn_group, text="Làm mới", width=90, command=self.refresh).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_group,
            text="Xóa lịch sử",
            width=100,
            fg_color="#C0392B",
            hover_color="#962D22",
            command=self._clear_history,
        ).pack(side="left")

        # Thẻ thống kê tổng hợp
        self.summary_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#202020")
        self.summary_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.summary_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.stat_labels = {}
        cards = [
            ("sessions", "TỔNG BUỔI TẬP", "#00E5FF"),
            ("reps", "TỔNG REPS", "#00FF7F"),
            ("plank", "TỔNG PLANK", "#F39C12"),
            ("best", "KỶ LỤC CAO NHẤT", "#BB86FC"),
        ]
        for idx, (key, title, color) in enumerate(cards):
            card = ctk.CTkFrame(self.summary_frame, fg_color="transparent")
            card.grid(row=0, column=idx, padx=10, pady=10)
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=11, weight="bold"), text_color="#A0A0A0").pack()
            val_lbl = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=18, weight="bold"), text_color=color)
            val_lbl.pack()
            self.stat_labels[key] = val_lbl

        # Danh sách các buổi tập gần đây
        self.list_frame = ctk.CTkScrollableFrame(self, corner_radius=10, label_text="Các buổi tập gần nhất")
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.list_frame.grid_columnconfigure(0, weight=1)

    def refresh(self):
        stats = self.history_db.get_summary_stats()
        self.stat_labels["sessions"].configure(text=str(stats["total_sessions"]))
        self.stat_labels["reps"].configure(text=str(stats["total_reps"]))
        self.stat_labels["plank"].configure(text=f"{stats['total_plank_sec']:.1f}s")

        by_ex = stats["by_exercise"]
        best_parts = []
        for name in ("Push-up", "Squat", "Plank"):
            if name in by_ex:
                info = by_ex[name]
                val = f"{info['best_score']:.1f}s" if info["unit"] == "s" else str(int(info["best_score"]))
                best_parts.append(f"{name[0]}:{val}")
        self.stat_labels["best"].configure(text=" | ".join(best_parts) if best_parts else "-")

        for child in self.list_frame.winfo_children():
            child.destroy()

        sessions = self.history_db.get_recent_sessions(limit=30)
        if not sessions:
            ctk.CTkLabel(
                self.list_frame,
                text="Chưa có dữ liệu buổi tập nào. Hãy hoàn thành bài tập rồi Reset hoặc Đổi bài để lưu!",
                text_color="#A0A0A0",
            ).pack(pady=24)
            return

        for s in sessions:
            row = ctk.CTkFrame(self.list_frame, corner_radius=8, fg_color="#252525")
            row.pack(fill="x", padx=4, pady=4)

            score_str = f"{s['score']:.1f}s" if s["unit"] == "s" else f"{int(s['score'])} reps"
            target_str = f" / Mục tiêu: {int(s['target'])}" if s["target"] is not None else ""
            time_str = s["created_at"].replace("T", " ")

            text = (
                f"[{time_str}]  {s['exercise_name']}  —  {score_str}{target_str}  "
                f"(Thời lượng: {s['duration_sec']:.0f}s | Cảnh báo form: {s['warning_count']})"
            )
            ctk.CTkLabel(row, text=text, anchor="w", font=ctk.CTkFont(size=13)).pack(fill="x", padx=12, pady=8)

    def _clear_history(self):
        self.history_db.clear_history()
        self.refresh()

if __name__ == "__main__":
    app = ModernFitnessGUI()
    app.mainloop()
