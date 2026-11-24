import threading
import queue
import time

try:
    import winsound
except ImportError:
    winsound = None

class AudioCoach:
    """
    Module Huấn luyện viên âm thanh (AI Voice & Sound Coach):
    - Hoạt động trên Background Daemon Thread, KHÔNG LÀM TỤT FPS của camera.
    - Phát âm thanh Beep giòn giã khi hoàn thành mỗi rep.
    - Phát giọng nói đếm số (One, Two, Three...) và cảnh báo sửa Form (Keep your back straight, Lie down...).
    - Cơ chế Debounce / Cooldown chống nói lặp liên tục.
    - Hỗ trợ phím Mute / Unmute (Phím M).
    """
    def __init__(self, voice_speed=180, volume=0.9):
        self.queue = queue.Queue()
        self.is_muted = False
        self.last_speech_time = {}
        self.speech_cooldown = 2.5  # Tối thiểu 2.5s mới nhắc lại cùng một cảnh báo
        self.voice_speed = voice_speed
        self.volume = volume

        # Khởi chạy Worker Thread chạy ngầm
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def _worker(self):
        """Worker thread xử lý hàng đợi âm thanh và Text-to-Speech độc lập"""
        import pyttsx3
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', self.voice_speed)
            engine.setProperty('volume', self.volume)
        except Exception as e:
            print(f"[AudioCoach] Không thể khởi tạo engine TTS: {e}")
            engine = None

        while True:
            task = self.queue.get()
            if task is None:
                break

            task_type, payload = task

            if self.is_muted:
                self.queue.task_done()
                continue

            try:
                if task_type == "BEEP" and winsound:
                    freq, duration = payload
                    winsound.Beep(freq, duration)

                elif task_type == "SPEAK" and engine:
                    text = payload
                    engine.say(text)
                    engine.runAndWait()

                elif task_type == "REP" and engine:
                    rep_number = payload
                    # Beep âm cao trước rồi đọc số rep
                    if winsound:
                        winsound.Beep(1200, 100)
                    engine.say(str(rep_number))
                    engine.runAndWait()

            except Exception as e:
                print(f"[AudioCoach] Lỗi phát âm thanh: {e}")

            self.queue.task_done()

    def play_rep(self, rep_count):
        """Phát âm thanh hoàn thành 1 rep (Beep + đọc số rep)"""
        if not self.is_muted:
            self.queue.put(("REP", rep_count))

    def play_beep(self, freq=1000, duration=100):
        """Phát tiếng Beep ngắn dứt khoát"""
        if not self.is_muted:
            self.queue.put(("BEEP", (freq, duration)))

    def speak(self, text, force=False):
        """Đọc câu nhắc nhở hoặc cảnh báo (có bộ lọc cooldown)"""
        if self.is_muted:
            return

        current_time = time.time()
        last_time = self.last_speech_time.get(text, 0.0)

        # Kiểm tra cooldown để không bị nói lặp đi lặp lại liên tục
        if force or (current_time - last_time >= self.speech_cooldown):
            self.last_speech_time[text] = current_time
            self.queue.put(("SPEAK", text))

    def toggle_mute(self):
        """Bật / Tắt âm thanh"""
        self.is_muted = not self.is_muted
        status = "TAT" if self.is_muted else "BAT"
        print(f"[AudioCoach] Âm thanh đã {status}")
        return self.is_muted
