import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from core.history_db import WorkoutHistoryDB


class TestWorkoutHistoryDB(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_history.db")
        self.db = WorkoutHistoryDB(db_path=self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_get_recent_sessions(self):
        id1 = self.db.save_session(
            exercise_name="Push-up",
            score=15,
            unit="reps",
            target=20,
            duration_sec=42.5,
            warning_count=1,
            created_at="2026-11-24T08:00:00",
        )
        id2 = self.db.save_session(
            exercise_name="Plank",
            score=35.5,
            unit="s",
            target=30,
            duration_sec=40.0,
            warning_count=0,
            created_at="2026-11-24T08:05:00",
        )

        self.assertIsNotNone(id1)
        self.assertIsNotNone(id2)

        sessions = self.db.get_recent_sessions(limit=10)
        self.assertEqual(len(sessions), 2)
        self.assertEqual(sessions[0]["exercise_name"], "Plank")
        self.assertEqual(sessions[0]["score"], 35.5)
        self.assertEqual(sessions[1]["exercise_name"], "Push-up")
        self.assertEqual(sessions[1]["warning_count"], 1)

    def test_summary_stats_and_clear(self):
        self.db.save_session("Push-up", 10, "reps", duration_sec=20.0)
        self.db.save_session("Push-up", 25, "reps", duration_sec=45.0)
        self.db.save_session("Squat", 12, "reps", duration_sec=30.0)
        self.db.save_session("Plank", 40.5, "s", duration_sec=45.0)

        stats = self.db.get_summary_stats()
        self.assertEqual(stats["total_sessions"], 4)
        self.assertEqual(stats["total_reps"], 47)
        self.assertEqual(stats["total_plank_sec"], 40.5)
        self.assertEqual(stats["by_exercise"]["Push-up"]["best_score"], 25)
        self.assertEqual(stats["by_exercise"]["Push-up"]["sessions"], 2)
        self.assertEqual(stats["by_exercise"]["Plank"]["best_score"], 40.5)

        deleted = self.db.clear_history()
        self.assertEqual(deleted, 4)
        self.assertEqual(self.db.get_summary_stats()["total_sessions"], 0)

    def test_search_by_exercise_and_keyword(self):
        self.db.save_session("Push-up", 15, "reps", created_at="2026-12-01T09:00:00")
        self.db.save_session("Squat", 20, "reps", created_at="2026-12-01T10:30:00")
        self.db.save_session("Plank", 45.0, "s", created_at="2026-12-02T08:15:00")

        by_ex = self.db.get_recent_sessions(exercise_name="Squat")
        self.assertEqual(len(by_ex), 1)
        self.assertEqual(by_ex[0]["exercise_name"], "Squat")

        by_date = self.db.get_recent_sessions(keyword="2026-12-01")
        self.assertEqual(len(by_date), 2)

        combined = self.db.get_recent_sessions(exercise_name="Push-up", keyword="2026-12-01")
        self.assertEqual(len(combined), 1)
        self.assertEqual(combined[0]["score"], 15)

    def test_postgres_backend_url_normalization_and_queries(self):
        executed = []

        class FakeCursor:
            def __init__(self, sql):
                self.sql = sql
                self.rowcount = 2

            def fetchone(self):
                if "RETURNING id" in self.sql:
                    return {"id": 99}
                return {
                    "total_sessions": 1,
                    "total_reps": 12,
                    "total_plank_sec": 0,
                    "total_duration_sec": 25.0,
                }

            def fetchall(self):
                return []

        class FakeConn:
            def execute(self, sql, params=()):
                executed.append((sql, params))
                return FakeCursor(sql)

            def commit(self):
                pass

            def close(self):
                pass

        fake_psycopg = types.ModuleType("psycopg")
        fake_psycopg.connect = lambda url, row_factory=None: FakeConn()
        fake_rows = types.ModuleType("psycopg.rows")
        fake_rows.dict_row = object()

        with patch.dict(
            sys.modules,
            {"psycopg": fake_psycopg, "psycopg.rows": fake_rows},
        ):
            pg_db = WorkoutHistoryDB(database_url="postgres://user:pass@localhost:5432/fitness")
            self.assertEqual(pg_db.backend, "postgres")
            self.assertEqual(
                pg_db.database_url,
                "postgresql://user:pass@localhost:5432/fitness",
            )
            new_id = pg_db.save_session("Push-up", 12, "reps", target=15, duration_sec=25.0)
            self.assertEqual(new_id, 99)
            pg_db.get_recent_sessions(limit=5, exercise_name="Push-up", keyword="12")
            stats = pg_db.get_summary_stats()
            self.assertEqual(stats["total_reps"], 12)
            self.assertEqual(pg_db.clear_history(), 2)

        self.assertTrue(any("SERIAL PRIMARY KEY" in sql for sql, _ in executed))
        self.assertTrue(any("%s" in sql and "RETURNING id" in sql for sql, _ in executed))


if __name__ == "__main__":
    unittest.main()
