from contextlib import closing
import os
import sqlite3
import threading
from datetime import datetime


DEFAULT_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "workout_history.db",
)


class WorkoutHistoryDB:
    """
    Quản lý lưu trữ lịch sử tập luyện bằng PostgreSQL (khi có DATABASE_URL)
    hoặc SQLite cục bộ (mặc định khi chạy local / test).
    Thread-safe để dùng chung an toàn giữa luồng xử lý và giao diện người dùng.
    """

    def __init__(self, db_path=DEFAULT_DB_PATH, database_url=None):
        self.db_path = db_path
        self._lock = threading.Lock()

        env_url = os.environ.get("DATABASE_URL", "").strip()
        if database_url is not None:
            raw_url = str(database_url).strip()
        elif db_path == DEFAULT_DB_PATH and env_url:
            raw_url = env_url
        else:
            raw_url = ""

        if raw_url.startswith("postgres://"):
            raw_url = "postgresql://" + raw_url[len("postgres://"):]

        self.database_url = raw_url
        self.backend = (
            "postgres"
            if self.database_url.startswith("postgresql://")
            else "sqlite"
        )

        if self.backend == "sqlite":
            db_dir = os.path.dirname(os.path.abspath(self.db_path))
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
        self.init_db()

    def _connect(self):
        if self.backend == "postgres":
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError(
                    "DATABASE_URL đang trỏ tới PostgreSQL nhưng chưa cài đặt 'psycopg'. "
                    "Hãy chạy: pip install 'psycopg[binary]'"
                ) from exc
            return psycopg.connect(self.database_url, row_factory=dict_row)

        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _execute(self, conn, sql, params=()):
        if self.backend == "postgres":
            sql = sql.replace("?", "%s")
        return conn.execute(sql, params)

    def init_db(self):
        """Khởi tạo bảng workout_sessions nếu chưa tồn tại."""
        id_col = (
            "id SERIAL PRIMARY KEY"
            if self.backend == "postgres"
            else "id INTEGER PRIMARY KEY AUTOINCREMENT"
        )
        with self._lock, closing(self._connect()) as conn:
            self._execute(
                conn,
                f"""
                CREATE TABLE IF NOT EXISTS workout_sessions (
                    {id_col},
                    exercise_name TEXT NOT NULL,
                    score DOUBLE PRECISION NOT NULL,
                    unit TEXT NOT NULL,
                    target DOUBLE PRECISION,
                    duration_sec DOUBLE PRECISION NOT NULL DEFAULT 0,
                    warning_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """,
            )
            self._execute(
                conn,
                """
                CREATE INDEX IF NOT EXISTS idx_workout_sessions_created_at
                ON workout_sessions(created_at DESC)
                """,
            )
            self._execute(
                conn,
                """
                CREATE INDEX IF NOT EXISTS idx_workout_sessions_exercise
                ON workout_sessions(exercise_name)
                """,
            )
            conn.commit()

    def save_session(
        self,
        exercise_name,
        score,
        unit,
        target=None,
        duration_sec=0.0,
        warning_count=0,
        created_at=None,
    ):
        """Lưu một buổi tập vào CSDL và trả về ID bản ghi."""
        timestamp = created_at or datetime.now().isoformat(timespec="seconds")
        params = (
            str(exercise_name),
            float(score),
            str(unit),
            float(target) if target is not None else None,
            max(0.0, float(duration_sec)),
            max(0, int(warning_count)),
            timestamp,
        )
        returning_clause = " RETURNING id" if self.backend == "postgres" else ""
        with self._lock, closing(self._connect()) as conn:
            cursor = self._execute(
                conn,
                f"""
                INSERT INTO workout_sessions (
                    exercise_name, score, unit, target, duration_sec, warning_count, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?){returning_clause}
                """,
                params,
            )
            if self.backend == "postgres":
                row = cursor.fetchone()
                conn.commit()
                return row["id"] if row else None
            conn.commit()
            return cursor.lastrowid

    def get_recent_sessions(self, limit=30, exercise_name=None, keyword=None):
        """
        Lấy hoặc tìm kiếm danh sách các buổi tập theo thứ tự mới nhất trước.
        Hỗ trợ lọc theo tên bài tập (`exercise_name`) và từ khóa (`keyword`: ngày giờ, tên bài, điểm số).
        """
        clauses = []
        params = []

        if exercise_name and str(exercise_name).upper() != "ALL":
            clauses.append("exercise_name = ?")
            params.append(str(exercise_name))

        if keyword and str(keyword).strip():
            kw = f"%{str(keyword).strip().lower()}%"
            clauses.append(
                "(LOWER(exercise_name) LIKE ? OR LOWER(created_at) LIKE ? OR CAST(score AS TEXT) LIKE ?)"
            )
            params.extend([kw, kw, kw])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(int(limit))

        with self._lock, closing(self._connect()) as conn:
            rows = self._execute(
                conn,
                f"""
                SELECT id, exercise_name, score, unit, target, duration_sec, warning_count, created_at
                FROM workout_sessions
                {where_sql}
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                tuple(params),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_summary_stats(self):
        """Thống kê tổng hợp toàn bộ lịch sử tập luyện và kỷ lục theo từng bài tập."""
        with self._lock, closing(self._connect()) as conn:
            totals_row = self._execute(
                conn,
                """
                SELECT
                    COUNT(*) AS total_sessions,
                    COALESCE(SUM(CASE WHEN unit = 'reps' THEN score ELSE 0 END), 0) AS total_reps,
                    COALESCE(SUM(CASE WHEN unit = 's' THEN score ELSE 0 END), 0) AS total_plank_sec,
                    COALESCE(SUM(duration_sec), 0) AS total_duration_sec
                FROM workout_sessions
                """,
            ).fetchone()

            by_ex_rows = self._execute(
                conn,
                """
                SELECT
                    exercise_name,
                    unit,
                    COUNT(*) AS sessions,
                    COALESCE(SUM(score), 0) AS total_score,
                    COALESCE(MAX(score), 0) AS best_score
                FROM workout_sessions
                GROUP BY exercise_name, unit
                """,
            ).fetchall()

        by_exercise = {}
        for row in by_ex_rows:
            by_exercise[row["exercise_name"]] = {
                "unit": row["unit"],
                "sessions": row["sessions"],
                "total_score": row["total_score"],
                "best_score": row["best_score"],
            }

        return {
            "total_sessions": totals_row["total_sessions"],
            "total_reps": int(round(totals_row["total_reps"])),
            "total_plank_sec": round(float(totals_row["total_plank_sec"]), 1),
            "total_duration_sec": round(float(totals_row["total_duration_sec"]), 1),
            "by_exercise": by_exercise,
        }

    def clear_history(self):
        """Xóa toàn bộ lịch sử tập luyện và trả về số bản ghi đã xóa."""
        with self._lock, closing(self._connect()) as conn:
            cursor = self._execute(conn, "DELETE FROM workout_sessions")
            conn.commit()
            return cursor.rowcount
