import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from adapters import inspect_domain_and_site


class JobStatus(str, Enum):
    QUEUED = "queued"
    QUEUED_SAFE_MODE = "queued_safe_mode"
    RUNNING = "running"
    COMPLETED = "completed"
    PUSHED = "pushed"
    FAILED_REFUNDED = "failed_refunded"


@dataclass
class JobRecord:
    id: int
    agent_id: int
    agent_name: str
    credit_cost: int
    safe_mode: bool
    mock_mode: bool
    payload: dict[str, Any]
    status: JobStatus
    result: dict[str, Any]
    error: str | None
    created_at: str


class VriddhiStateEngine:
    """SQLite-backed state machine with atomic credit reservation, refunds, and audit logs."""

    def __init__(
        self,
        initial_credits: int = 1000,
        safe_mode: bool = True,
        mock_mode: bool = True,
        db_path: str | Path = ":memory:",
    ):
        self.safe_mode = safe_mode
        self.mock_mode = mock_mode
        self._db_path = str(db_path)
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema(initial_credits)

    def _init_schema(self, initial_credits: int) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ledger_meta (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    credits_remaining INTEGER NOT NULL
                )
                """
            )
            self._conn.execute(
                "INSERT OR IGNORE INTO ledger_meta (id, credits_remaining) VALUES (1, ?)",
                (initial_credits,),
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER NOT NULL,
                    agent_name TEXT NOT NULL,
                    credit_cost INTEGER NOT NULL,
                    safe_mode INTEGER NOT NULL,
                    mock_mode INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER,
                    event_type TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
                """
            )

    @property
    def credits_remaining(self) -> int:
        row = self._conn.execute("SELECT credits_remaining FROM ledger_meta WHERE id = 1").fetchone()
        return int(row["credits_remaining"]) if row else 0

    @credits_remaining.setter
    def credits_remaining(self, value: int) -> None:
        with self._conn:
            self._conn.execute("UPDATE ledger_meta SET credits_remaining = ? WHERE id = 1", (value,))

    def reset_for_tests(self, initial_credits: int = 1000, safe_mode: bool = True, mock_mode: bool = True) -> None:
        self.safe_mode = safe_mode
        self.mock_mode = mock_mode
        with self._conn:
            self._conn.execute("DELETE FROM jobs")
            self._conn.execute("DELETE FROM audit_events")
            self._conn.execute("UPDATE ledger_meta SET credits_remaining = ? WHERE id = 1", (initial_credits,))

    def _log(self, event_type: str, details: dict[str, Any], job_id: int | None = None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._conn:
            self._conn.execute(
                "INSERT INTO audit_events (job_id, event_type, details_json, timestamp) VALUES (?, ?, ?, ?)",
                (job_id, event_type, json.dumps(details), now),
            )

    def _row_to_job(self, row: sqlite3.Row) -> JobRecord:
        return JobRecord(
            id=row["id"],
            agent_id=row["agent_id"],
            agent_name=row["agent_name"],
            credit_cost=row["credit_cost"],
            safe_mode=bool(row["safe_mode"]),
            mock_mode=bool(row["mock_mode"]),
            payload=json.loads(row["payload_json"]),
            status=JobStatus(row["status"]),
            result=json.loads(row["result_json"]),
            error=row["error"],
            created_at=row["created_at"],
        )

    @property
    def jobs(self) -> list[JobRecord]:
        rows = self._conn.execute("SELECT * FROM jobs ORDER BY id ASC").fetchall()
        return [self._row_to_job(r) for r in rows]

    @property
    def audit_events(self) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM audit_events ORDER BY id ASC").fetchall()
        return [
            {
                "job_id": r["job_id"],
                "event_type": r["event_type"],
                "details": json.loads(r["details_json"]),
                "timestamp": r["timestamp"],
            }
            for r in rows
        ]

    def enqueue_job(
        self,
        agent: dict[str, Any],
        payload: dict[str, Any],
        credit_cost: int = 5,
        initial_result: dict[str, Any] | None = None,
        initial_status: JobStatus | None = None,
    ) -> JobRecord:
        if credit_cost < 0:
            raise ValueError("credit_cost must be non-negative")
        current_credits = self.credits_remaining
        if current_credits < credit_cost:
            raise ValueError("insufficient_credits")

        status_val = initial_status or (JobStatus.QUEUED_SAFE_MODE if self.safe_mode else JobStatus.QUEUED)
        created_at = datetime.now(timezone.utc).isoformat()
        new_credits = current_credits - credit_cost

        with self._conn:
            self._conn.execute("UPDATE ledger_meta SET credits_remaining = ? WHERE id = 1", (new_credits,))
            cur = self._conn.execute(
                """
                INSERT INTO jobs (agent_id, agent_name, credit_cost, safe_mode, mock_mode, payload_json, status, result_json, error, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    agent["id"],
                    agent["name"],
                    credit_cost,
                    int(self.safe_mode),
                    int(self.mock_mode),
                    json.dumps(payload),
                    status_val.value,
                    json.dumps(initial_result or {}),
                    None,
                    created_at,
                ),
            )
            job_id = int(cur.lastrowid)

        self._log("job_queued", {"agent_id": agent["id"], "credit_cost": credit_cost, "status": status_val.value}, job_id)
        return self.get_job(job_id)

    def get_job(self, job_id: int) -> JobRecord:
        row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise KeyError(f"job_{job_id}_not_found")
        return self._row_to_job(row)

    def mark_pushed(self, job_id: int, push_result: dict[str, Any]) -> JobRecord:
        job = self.get_job(job_id)
        merged_result = {**job.result, "push_result": push_result}
        next_status = JobStatus.PUSHED if push_result.get("delivered") else job.status
        with self._conn:
            self._conn.execute(
                "UPDATE jobs SET status = ?, result_json = ? WHERE id = ?",
                (next_status.value, json.dumps(merged_result), job_id),
            )
        self._log("job_push_attempted", push_result, job_id)
        return self.get_job(job_id)

    def execute_step(self, job_id: int, force_fail: bool = False) -> JobRecord:
        job = self.get_job(job_id)
        with self._conn:
            self._conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (JobStatus.RUNNING.value, job_id))
        self._log("job_running", {"agent_id": job.agent_id}, job_id)

        if force_fail:
            refunded_credits = self.credits_remaining + job.credit_cost
            with self._conn:
                self._conn.execute(
                    "UPDATE jobs SET status = ?, error = ? WHERE id = ?",
                    (JobStatus.FAILED_REFUNDED.value, "simulated_step_failure", job_id),
                )
                self._conn.execute("UPDATE ledger_meta SET credits_remaining = ? WHERE id = 1", (refunded_credits,))
            self._log("job_failed_refunded", {"refunded": job.credit_cost}, job_id)
            return self.get_job(job_id)

        target = str(job.payload.get("target", "default_target"))
        if job.agent_id in (1, 4, 5):
            inspection = inspect_domain_and_site(target=target, mock_mode=job.mock_mode)
            result: dict[str, Any] = {
                "mode": inspection["mode"],
                "safe_mode_enforced": job.safe_mode,
                "handled_by": job.agent_name,
                "summary": f"{job.agent_name} checked {target} (SEO {inspection.get('seo_score')}, AEO {inspection.get('aeo_score')})",
                "inspection": inspection,
            }
        else:
            result = {
                **job.result,
                "mode": "mock" if job.mock_mode else "live",
                "safe_mode_enforced": job.safe_mode,
                "handled_by": job.agent_name,
                "summary": job.result.get("summary") or f"Completed {job.agent_name} step for {target}",
            }

        with self._conn:
            self._conn.execute(
                "UPDATE jobs SET status = ?, result_json = ? WHERE id = ?",
                (JobStatus.COMPLETED.value, json.dumps(result), job_id),
            )
        self._log("job_completed", {"result": result}, job_id)
        return self.get_job(job_id)
