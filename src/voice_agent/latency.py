"""Bonus C: đo latency từng lượt tự động và thống kê.

Latency = từ lúc người dùng thật sự ngừng nói đến lúc bot bắt đầu phát tiếng.

- Đo: ``bot.py`` gắn ``UserBotLatencyObserver`` của Pipecat vào pipeline. Observer theo dõi
  ``VADUserStoppedSpeakingFrame`` (trừ đi ``stop_secs`` để ra lúc người dùng im lặng thật) và
  ``BotStartedSpeakingFrame``. Handler ở file này ghi kết quả vào transcript JSONL với
  ``role="latency"``, và bảng phân rã VAD / STT / LLM / TTS với ``role="latency_breakdown"``.
- Thống kê: ``voice-agent latency logs/transcript-*.jsonl`` in số lượt, mean, p50, p90, max.

File này không import Pipecat nên test được offline.
"""

from __future__ import annotations

import glob
import math
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript

LATENCY_ROLE = "latency"
BREAKDOWN_ROLE = "latency_breakdown"


def make_latency_handlers(
    transcript: TranscriptLogger,
) -> tuple[Callable[..., Awaitable[None]], Callable[..., Awaitable[None]]]:
    """Tạo 2 handler cho sự kiện ``on_latency_measured`` / ``on_latency_breakdown``.

    Pipecat chạy mỗi handler trong một task riêng, nên hai bản ghi độc lập nhau:
    ``role="latency"`` (con số dùng để thống kê) và ``role="latency_breakdown"`` (phân rã
    VAD / STT / LLM / TTS để biết chậm ở đâu). Phân rã của câu chào đầu phiên bị bỏ qua.
    """

    async def on_latency_measured(_observer, latency_seconds: float) -> None:
        latency = round(float(latency_seconds), 3)
        transcript.write(LATENCY_ROLE, f"{latency:.3f}s", latency_s=latency)

    async def on_latency_breakdown(_observer, breakdown) -> None:
        # MeasuredFrom là StrEnum: "user_silence" = một lượt hỏi đáp; "client_connected" = câu chào.
        if getattr(breakdown, "measured_from", None) != "user_silence":
            return
        lines = [ln.strip() for ln in breakdown.turn_contribution_lines()]
        transcript.write(BREAKDOWN_ROLE, " | ".join(lines), lines=lines)

    return on_latency_measured, on_latency_breakdown


@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean: float
    p50: float
    p90: float
    max: float


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (không nội suy), ``pct`` trong (0, 100]."""
    if not values:
        raise ValueError("Không có số liệu latency")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(values: list[float]) -> LatencyStats:
    if not values:
        raise ValueError("Không có số liệu latency")
    return LatencyStats(
        count=len(values),
        mean=sum(values) / len(values),
        p50=percentile(values, 50),
        p90=percentile(values, 90),
        max=max(values),
    )


def expand_paths(patterns: list[str]) -> list[Path]:
    """Mở rộng glob (PowerShell không tự mở rộng ``*``), bỏ trùng, giữ thứ tự."""
    seen: dict[Path, None] = {}
    for pattern in patterns:
        matches = glob.glob(pattern) or [pattern]
        for m in sorted(matches):
            seen.setdefault(Path(m), None)
    return list(seen)


def load_latencies(paths: list[Path]) -> list[float]:
    values: list[float] = []
    for path in paths:
        for record in read_transcript(path):
            if record.get("role") == LATENCY_ROLE and "latency_s" in record:
                values.append(float(record["latency_s"]))
    return values
