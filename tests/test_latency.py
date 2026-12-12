from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.latency import (
    BREAKDOWN_ROLE,
    LATENCY_ROLE,
    load_latencies,
    make_latency_handlers,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def _breakdown(measured_from: str):
    lines = ["0.200s  endpointing wait", "0.500s  LLM inference", "0.700s  TOTAL"]
    return SimpleNamespace(measured_from=measured_from, turn_contribution_lines=lambda: lines)


async def test_handlers_write_latency_and_breakdown(tmp_path):
    log = TranscriptLogger("s1", log_dir=tmp_path)
    on_measured, on_breakdown = make_latency_handlers(log)

    await on_measured(None, 1.23456)
    await on_breakdown(None, _breakdown("user_silence"))

    records = read_transcript(log.path)
    assert records[0]["role"] == LATENCY_ROLE
    assert records[0]["latency_s"] == 1.235
    assert records[1]["role"] == BREAKDOWN_ROLE
    assert records[1]["lines"][-1] == "0.700s  TOTAL"


async def test_greeting_breakdown_is_not_logged(tmp_path):
    log = TranscriptLogger("s2", log_dir=tmp_path)
    _, on_breakdown = make_latency_handlers(log)
    await on_breakdown(None, _breakdown("client_connected"))
    assert not log.path.exists()


def test_builtin_observer_exposes_events_we_use():
    from pipecat.observers.user_bot_latency_observer import MeasuredFrom, UserBotLatencyObserver

    observer = UserBotLatencyObserver()
    assert {"on_latency_measured", "on_latency_breakdown"} <= set(observer._event_handlers)
    assert MeasuredFrom.USER_SILENCE == "user_silence"


def test_percentile_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 90) == 9.0
    assert percentile([2.0], 90) == 2.0


def test_summarize_and_empty():
    stats = summarize([1.0, 2.0, 3.0])
    assert stats.count == 3
    assert stats.mean == pytest.approx(2.0)
    assert stats.max == 3.0
    with pytest.raises(ValueError):
        summarize([])


def test_latency_roundtrip_through_transcript_and_cli(tmp_path, capsys):
    log = TranscriptLogger("abc", log_dir=tmp_path)
    log.write("user", "deadline là khi nào")
    log.write(LATENCY_ROLE, "1.200s", latency_s=1.2)
    log.write("assistant", "Hạn nộp là 23 giờ 59.")
    log.write(LATENCY_ROLE, "1.800s", latency_s=1.8)

    assert load_latencies([log.path]) == [1.2, 1.8]
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "Lượt đo: 2" in out
    assert "1.50s" in out


def test_latency_cli_without_logs_fails(tmp_path):
    assert main(["latency", str(tmp_path / "none-*.jsonl")]) == 1
