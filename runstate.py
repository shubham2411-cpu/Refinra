"""Structured, serializable state for a single Refinra pipeline run."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class StageRecord:
    name: str
    status: str = "pending"  # pending, running, completed, failed, skipped
    output: str | None = None
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    attempt: int | None = None


@dataclass
class AttemptRecord:
    number: int
    solver_output: str | None = None
    verifier_output: str | None = None
    verdict: str | None = None
    confidence: float | None = None
    critic_feedback: str | None = None
    status: str = "running"


@dataclass
class RunState:
    question: str
    run_id: str = field(default_factory=lambda: __import__("uuid").uuid4().hex)
    created_at: str = field(default_factory=_now)
    stages: dict[str, StageRecord] = field(default_factory=dict)
    attempts: list[AttemptRecord] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)
    final_verified: bool | None = None
    error_detail: str | None = None

    def _record(self, name: str, status: str, *, output: str | None = None,
                error: str | None = None, attempt: int | None = None) -> None:
        record = self.stages.setdefault(name, StageRecord(name=name))
        record.status = status
        record.attempt = attempt
        if status == "running":
            record.started_at = _now()
            record.finished_at = None
            record.error = None
        else:
            record.finished_at = _now()
        if output is not None:
            record.output = output
        if error is not None:
            record.error = error
        self.trace.append({"time": _now(), "stage": name, "status": status,
                           "attempt": attempt})

    def start_stage(self, name: str, attempt: int | None = None) -> None:
        self._record(name, "running", attempt=attempt)

    def complete_stage(self, name: str, output: str, attempt: int | None = None) -> None:
        self._record(name, "completed", output=output, attempt=attempt)

    def fail_stage(self, name: str, error: str, attempt: int | None = None) -> None:
        self._record(name, "failed", error=error, attempt=attempt)

    def skip_stage(self, name: str, reason: str, attempt: int | None = None) -> None:
        self._record(name, "skipped", output=reason, attempt=attempt)

    def add_attempt(self, attempt: AttemptRecord) -> None:
        self.attempts.append(attempt)

    def to_dict(self, include_internal: bool = False) -> dict[str, Any]:
        """Return a JSON-safe representation; diagnostics are opt-in."""
        result = {
            "run_id": self.run_id,
            "created_at": self.created_at,
            "final_verified": self.final_verified,
            "stages": {key: asdict(value) for key, value in self.stages.items()},
            "attempts": [asdict(value) for value in self.attempts],
            "trace": list(self.trace),
        }
        if include_internal:
            result["question"] = self.question
            result["error_detail"] = self.error_detail
        return result

    def to_api_response(self, solver: str, verifier: str,
                        critic: str, final: str) -> dict[str, str]:
        """Keep the public contract deliberately limited to four strings."""
        return {
            "solver": str(solver),
            "verifier": str(verifier),
            "critic": str(critic),
            "final": str(final),
        }
