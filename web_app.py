import os
import time
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.history_db import DEFAULT_DB_PATH, WorkoutHistoryDB
from core.workout_controller import WorkoutController

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")
STATIC_DIR = os.path.join(WEB_DIR, "static")

# Bản đồ hiển thị tiếng Việt có dấu cho giao diện Web (giữ nguyên chuỗi gốc trong core/exercises)
FEEDBACK_DISPLAY_MAP = {
    "SAN SANG": "SẴN SÀNG",
    "HAY NAM XUONG!": "HÃY NẰM XUỐNG!",
    "HAY DUNG THANG!": "HÃY ĐỨNG THẲNG!",
    "CONG LUNG!": "CONG LƯNG!",
    "FORM CHUAN": "FORM CHUẨN",
    "HA TOT!": "HẠ TỐT!",
    "DANG DAY LEN": "ĐANG ĐẨY LÊN",
    "DANG HA NGUOI": "ĐANG HẠ NGƯỜI",
    "QUA NHANH!": "QUÁ NHANH!",
    "HOAN THANH 1 REP": "HOÀN THÀNH 1 REP!",
    "SAI FORM LUNG": "SAI FORM LƯNG!",
    "CO CHAN, CHUA SQUAT!": "CO CHÂN, CHƯA SQUAT!",
    "LUNG HOI CONG": "LƯNG HƠI CONG!",
    "DO SAU TOT!": "ĐỘ SÂU TỐT!",
    "DANG DUNG LEN": "ĐANG ĐỨNG LÊN",
    "GIU CHUAN!": "GIỮ CHUẨN!",
    "SAI FORM!": "SAI FORM!",
}

# Chỉ số khớp MediaPipe Pose chuẩn (33 landmarks)
MP_POSE_INDEX = {
    "LEFT_SHOULDER": 11,
    "RIGHT_SHOULDER": 12,
    "LEFT_ELBOW": 13,
    "RIGHT_ELBOW": 14,
    "LEFT_WRIST": 15,
    "RIGHT_WRIST": 16,
    "LEFT_HIP": 23,
    "RIGHT_HIP": 24,
    "LEFT_KNEE": 25,
    "RIGHT_KNEE": 26,
    "LEFT_ANKLE": 27,
    "RIGHT_ANKLE": 28,
}


class WebAudioCoach:
    """
    Bộ điều phối âm thanh dành cho phiên bản Web:
    - Tương thích 100% giao diện với AudioCoach trên Desktop.
    - Thay vì phát qua loa máy chủ (pyttsx3/winsound), gom các sự kiện âm thanh
      để gửi qua WebSocket cho trình duyệt phát bằng Web Speech API & Web Audio API.
    """

    def __init__(self, speech_cooldown: float = 2.5):
        self.is_muted = False
        self.last_speech_time: Dict[str, float] = {}
        self.speech_cooldown = speech_cooldown
        self._events: List[Dict[str, Any]] = []

    def play_rep(self, rep_count: int) -> None:
        if not self.is_muted:
            self._events.append({"type": "rep", "count": int(rep_count)})

    def play_beep(self, freq: int = 1000, duration: int = 100) -> None:
        if not self.is_muted:
            self._events.append({"type": "beep", "freq": int(freq), "duration": int(duration)})

    def speak(self, text: str, force: bool = False) -> None:
        if self.is_muted:
            return
        now = time.time()
        last_time = self.last_speech_time.get(text, 0.0)
        if force or (now - last_time >= self.speech_cooldown):
            self.last_speech_time[text] = now
            self._events.append({"type": "speak", "text": str(text)})

    def toggle_mute(self) -> bool:
        self.is_muted = not self.is_muted
        return self.is_muted

    def drain_events(self) -> List[Dict[str, Any]]:
        events = list(self._events)
        self._events.clear()
        return events


def extract_body_joints_from_landmarks(
    landmarks: Optional[List[Dict[str, float]]],
    width: int = 640,
    height: int = 480,
) -> Optional[Dict[str, Any]]:
    """
    Chuyển danh sách 33 landmarks chuẩn hóa [0..1] từ MediaPipe Web thành `body_data`
    giống hệt `PoseDetector.extract_body_joints` trên Desktop.
    Chuẩn hóa chiều cao tham chiếu về 480px theo đúng tỷ lệ khung hình để giữ nguyên hình học góc.
    """
    if not landmarks or len(landmarks) < 29:
        return None

    safe_h = max(1, int(height))
    safe_w = max(1, int(width))
    scale = 480.0 / safe_h
    eff_w = max(1, int(round(safe_w * scale)))
    eff_h = 480

    def pt(idx: int) -> List[int]:
        lm = landmarks[idx]
        return [int(lm.get("x", 0.0) * eff_w), int(lm.get("y", 0.0) * eff_h)]

    def vis(idx: int) -> float:
        return float(landmarks[idx].get("visibility", 0.0))

    idx = MP_POSE_INDEX
    left_joints = {
        "shoulder": pt(idx["LEFT_SHOULDER"]),
        "elbow": pt(idx["LEFT_ELBOW"]),
        "wrist": pt(idx["LEFT_WRIST"]),
        "hip": pt(idx["LEFT_HIP"]),
        "knee": pt(idx["LEFT_KNEE"]),
        "ankle": pt(idx["LEFT_ANKLE"]),
    }
    left_vis = (
        vis(idx["LEFT_SHOULDER"]) + vis(idx["LEFT_HIP"]) + vis(idx["LEFT_KNEE"])
    ) / 3.0

    right_joints = {
        "shoulder": pt(idx["RIGHT_SHOULDER"]),
        "elbow": pt(idx["RIGHT_ELBOW"]),
        "wrist": pt(idx["RIGHT_WRIST"]),
        "hip": pt(idx["RIGHT_HIP"]),
        "knee": pt(idx["RIGHT_KNEE"]),
        "ankle": pt(idx["RIGHT_ANKLE"]),
    }
    right_vis = (
        vis(idx["RIGHT_SHOULDER"]) + vis(idx["RIGHT_HIP"]) + vis(idx["RIGHT_KNEE"])
    ) / 3.0

    if right_vis > left_vis:
        return {"side": "RIGHT", "joints": right_joints, "confidence": round(right_vis, 4)}
    return {"side": "LEFT", "joints": left_joints, "confidence": round(left_vis, 4)}


class WebWorkoutSession:
    """Quản lý trạng thái phiên tập riêng biệt cho từng kết nối WebSocket."""

    def __init__(self, history_db: WorkoutHistoryDB):
        self.coach = WebAudioCoach()
        self.controller = WorkoutController(coach=self.coach, history_db=history_db)
        self.target: int = 15
        self.is_paused: bool = False
        self.last_step_time: Optional[float] = None
        self.active_side: Optional[str] = None
        self.confidence: float = 0.0

    def build_state_payload(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ex = self.controller.current_exercise
        ex_name = self.controller.current_name
        is_plank = ex_name == "Plank"
        score = round(float(ex.counter), 1) if is_plank else int(ex.counter)
        goal_pct = min(100, int(round((float(ex.counter) / max(1, self.target)) * 100)))
        raw_fb = ex.feedback

        payload: Dict[str, Any] = {
            "type": "state",
            "exercise": ex_name,
            "unit": "s" if is_plank else "reps",
            "counter": score,
            "target": self.target,
            "goal_pct": goal_pct,
            "rep_progress_pct": int(ex.progress_pct),
            "stage": ex.stage,
            "feedback_raw": raw_fb,
            "feedback": FEEDBACK_DISPLAY_MAP.get(raw_fb, raw_fb),
            "feedback_status": ex.feedback_status,
            "current_angle": ex.current_angle,
            "focus_joint": ex.focus_joint,
            "active_side": self.active_side,
            "confidence": self.confidence,
            "warning_count": self.controller.warning_count,
            "is_paused": self.is_paused,
            "is_muted": self.coach.is_muted,
            "audio_events": self.coach.drain_events(),
        }
        if extra:
            payload.update(extra)
        return payload


def create_app(db_path: Optional[str] = None) -> FastAPI:
    resolved_db_path = db_path or os.environ.get("FITNESS_DB_PATH", DEFAULT_DB_PATH)
    history_db = WorkoutHistoryDB(db_path=resolved_db_path)

    app = FastAPI(
        title="AI Fitness Multi-Tracker Web",
        description="Ứng dụng theo dõi thể dục thời gian thực bằng AI (MediaPipe + FastAPI + PostgreSQL/SQLite)",
        version="2.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.history_db = history_db

    if os.path.isdir(STATIC_DIR):
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        return FileResponse(os.path.join(WEB_DIR, "index.html"))

    @app.get("/api/health")
    async def health_check():
        return {
            "status": "ok",
            "service": "AI Fitness Multi-Tracker Web",
            "db_backend": history_db.backend,
        }

    @app.get("/api/history")
    async def get_history(
        limit: int = Query(default=30, ge=1, le=200),
        exercise: Optional[str] = Query(default=None, description="Lọc theo Push-up, Squat hoặc Plank"),
        q: Optional[str] = Query(default=None, description="Từ khóa tìm kiếm (ngày, bài tập, điểm số)"),
    ):
        t0 = time.perf_counter()
        summary = history_db.get_summary_stats()
        sessions = history_db.get_recent_sessions(
            limit=limit,
            exercise_name=exercise,
            keyword=q,
        )
        elapsed_sec = round(time.perf_counter() - t0, 5)
        return {
            "summary": summary,
            "sessions": sessions,
            "count": len(sessions),
            "elapsed_sec": elapsed_sec,
        }

    @app.delete("/api/history")
    async def clear_history():
        deleted = history_db.clear_history()
        return {"status": "cleared", "deleted": deleted}

    @app.websocket("/ws/workout")
    async def workout_ws(websocket: WebSocket):
        await websocket.accept()
        session = WebWorkoutSession(history_db=history_db)
        session.coach.speak("Fitness Tracker ready", force=True)
        await websocket.send_json(session.build_state_payload())

        try:
            while True:
                msg = await websocket.receive_json()
                action = msg.get("action", "pose")

                if action == "pose":
                    now = time.time()
                    raw_dt = msg.get("dt")
                    if raw_dt is not None:
                        dt = max(0.001, min(1.0, float(raw_dt)))
                    elif session.last_step_time is None:
                        dt = 0.033
                    else:
                        dt = max(0.001, min(0.25, now - session.last_step_time))
                    session.last_step_time = now

                    if not session.is_paused:
                        body_data = msg.get("body_data")
                        if body_data is None:
                            landmarks = msg.get("landmarks")
                            width = int(msg.get("width", 640))
                            height = int(msg.get("height", 480))
                            body_data = extract_body_joints_from_landmarks(
                                landmarks, width=width, height=height
                            )

                        if body_data:
                            session.active_side = body_data.get("side")
                            session.confidence = float(body_data.get("confidence", 0.0))
                        else:
                            session.active_side = None
                            session.confidence = 0.0

                        session.controller.process_step(body_data, None, dt)

                    await websocket.send_json(session.build_state_payload())

                elif action == "switch_exercise":
                    target_ex = msg.get("exercise", "Push-up")
                    saved_id = session.controller.save_current_session(target=session.target)
                    try:
                        session.controller.switch_exercise(target_ex, announce=True)
                    except ValueError as exc:
                        await websocket.send_json({"type": "error", "message": str(exc)})
                        continue
                    session.last_step_time = None
                    await websocket.send_json(
                        session.build_state_payload({"saved_session_id": saved_id})
                    )

                elif action == "reset":
                    saved_id = session.controller.save_current_session(target=session.target)
                    session.controller.reset_current(announce=True)
                    session.last_step_time = None
                    await websocket.send_json(
                        session.build_state_payload({"saved_session_id": saved_id})
                    )

                elif action == "set_target":
                    val = int(msg.get("target", 15))
                    session.target = max(5, min(300, val))
                    await websocket.send_json(session.build_state_payload())

                elif action == "toggle_pause":
                    session.is_paused = not session.is_paused
                    session.last_step_time = None
                    session.coach.speak("Paused" if session.is_paused else "Resume", force=True)
                    await websocket.send_json(session.build_state_payload())

                elif action == "toggle_mute":
                    muted = session.coach.toggle_mute()
                    if not muted:
                        session.coach.speak("Voice on", force=True)
                    await websocket.send_json(session.build_state_payload())

                elif action == "save_session":
                    saved_id = session.controller.save_current_session(target=session.target)
                    if saved_id is not None:
                        session.controller.reset_current(announce=False)
                    await websocket.send_json(
                        session.build_state_payload({"saved_session_id": saved_id})
                    )

        except WebSocketDisconnect:
            pass
        finally:
            session.controller.save_current_session(target=session.target)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    host = os.environ.get("HOST", "0.0.0.0")
    print(f"=== AI Fitness Multi-Tracker Web đang chạy tại: http://localhost:{port} ===")
    uvicorn.run("web_app:app", host=host, port=port, reload=False)
