"""Người dùng giả: phát câu hỏi bằng GIỌNG TỔNG HỢP vào voice agent thật qua WebRTC.

Dùng để đo các cấu hình tuning khi không có người ngồi nói. Agent chạy y như bình thường
(VAD → STT Gemini → LLM + tool → TTS), latency vẫn do ``UserBotLatencyObserver`` đo và ghi vào
``logs/transcript-*.jsonl``. Khác biệt duy nhất: giọng hỏi là Piper (``vi_VN-vais1000-medium``),
sạch, không ngập ngừng, không tiếng ồn — nên số lần bị cắt lời KHÔNG phản ánh người thật.

Chạy (agent phải đang chạy: ``voice-agent run``):

    python scripts/voice_bench.py --limit 5
    python scripts/voice_bench.py --barge-in 2     # câu thứ 3: nói chen khi bot đang trả lời
"""

from __future__ import annotations

import argparse
import asyncio
import fractions
import json
import os
import sys
import time
import wave
from pathlib import Path

import httpx
import numpy as np
from aiortc import MediaStreamTrack, RTCPeerConnection, RTCSessionDescription
from av import AudioFrame

ROOT = Path(__file__).resolve().parents[1]
RATE = 48000
FRAME = 960  # 20 ms
PIPER_VOICE = "vi_VN-vais1000-medium"
PIPER_DIR = Path(os.path.expanduser("~/.cache/pipecat/piper"))
BARGE_IN_TEXT = "Thôi, cho mình hỏi điểm cộng bonus tính sao?"

# Câu hỏi tuning: cùng 5 câu cho mọi cấu hình (giống bộ hỏi bằng giọng người ở phiên 0).
TUNING_QUESTIONS = [
    "Hạn chót nộp bài là khi nào?",
    "Nộp bài ở đâu vậy?",
    "Bài này chấm mấy điểm mỗi phần?",
    "Lỡ đẩy key lên GitHub thì phải làm sao?",
    "Giá vàng hôm nay bao nhiêu?",
]


def synthesize(texts: list[str]) -> list[np.ndarray]:
    """Piper → int16 mono 48 kHz cho từng câu."""
    from piper import PiperVoice

    voice = PiperVoice.load(PIPER_DIR / f"{PIPER_VOICE}.onnx")
    out = []
    for text in texts:
        tmp = ROOT / "logs" / "_bench_tmp.wav"
        with wave.open(str(tmp), "wb") as w:
            voice.synthesize_wav(text, w)
        with wave.open(str(tmp), "rb") as r:
            src_rate = r.getframerate()
            pcm = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16).astype(np.float32)
        tmp.unlink()
        n = int(len(pcm) * RATE / src_rate)
        resampled = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm)
        out.append(resampled.astype(np.int16))
    return out


class SpeakerTrack(MediaStreamTrack):
    """Track mic giả: phát im lặng, hoặc mẫu âm thanh được đưa vào ``say()``, đúng nhịp 20 ms."""

    kind = "audio"

    def __init__(self) -> None:
        super().__init__()
        self._buf = np.zeros(0, dtype=np.int16)
        self._pts = 0
        self._t0: float | None = None
        self.done = asyncio.Event()
        self.done.set()

    def say(self, samples: np.ndarray) -> None:
        self._buf = np.concatenate([self._buf, samples])
        self.done.clear()

    async def recv(self) -> AudioFrame:
        if self._t0 is None:
            self._t0 = time.monotonic()
        wait = self._t0 + self._pts / RATE - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        chunk, self._buf = self._buf[:FRAME], self._buf[FRAME:]
        if len(chunk) < FRAME:
            chunk = np.concatenate([chunk, np.zeros(FRAME - len(chunk), dtype=np.int16)])
            self.done.set()
        frame = AudioFrame.from_ndarray(chunk.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = RATE
        frame.pts = self._pts
        frame.time_base = fractions.Fraction(1, RATE)
        self._pts += FRAME
        return frame


class BotListener:
    """Theo dõi âm lượng tiếng bot để biết bot đang nói hay đã im."""

    def __init__(self) -> None:
        self.last_loud = 0.0
        self.loud_since_mark = False

    def mark(self) -> None:
        self.loud_since_mark = False

    async def consume(self, track) -> None:
        while True:
            try:
                frame = await track.recv()
            except Exception:
                return
            pcm = frame.to_ndarray().astype(np.float32)
            if np.sqrt(np.mean(pcm**2)) > 300:
                self.last_loud = time.monotonic()
                self.loud_since_mark = True

    async def wait_started(self, timeout: float) -> bool:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.loud_since_mark:
                return True
            await asyncio.sleep(0.05)
        return False

    async def wait_silent(self, quiet: float, timeout: float) -> None:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if time.monotonic() - self.last_loud > quiet:
                return
            await asyncio.sleep(0.05)


async def run(args: argparse.Namespace) -> None:
    if args.questions:
        cases = json.loads(Path(args.questions).read_text(encoding="utf-8"))
        texts = [c["question"] for c in cases]
    else:
        texts = list(TUNING_QUESTIONS)
    texts = texts[: args.limit] if args.limit else texts
    print(f"Tổng hợp {len(texts)} câu bằng Piper…", flush=True)
    audio = synthesize(texts + [BARGE_IN_TEXT])
    barge_audio = audio.pop()

    pc = RTCPeerConnection()
    speaker = SpeakerTrack()
    listener = BotListener()
    pc.addTrack(speaker)
    pc.createDataChannel("chat")

    @pc.on("track")
    def on_track(track):
        if track.kind == "audio":
            asyncio.ensure_future(listener.consume(track))

    await pc.setLocalDescription(await pc.createOffer())
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"http://localhost:{args.port}/api/offer",
            json={"sdp": pc.localDescription.sdp, "type": pc.localDescription.type},
        )
        resp.raise_for_status()
        answer = resp.json()
    await pc.setRemoteDescription(RTCSessionDescription(sdp=answer["sdp"], type=answer["type"]))

    await asyncio.sleep(4)  # chờ pipeline khởi động
    for i, (text, samples) in enumerate(zip(texts, audio, strict=True)):
        await listener.wait_silent(quiet=1.5, timeout=30)
        print(f"[{i + 1}/{len(texts)}] nói: {text}", flush=True)
        listener.mark()
        speaker.say(samples)
        await speaker.done.wait()
        started = await listener.wait_started(timeout=25)
        if not started:
            print("   (bot không trả lời trong 25s)", flush=True)
            continue
        if args.barge_in is not None and i == args.barge_in:
            await asyncio.sleep(1.5)
            print(f"   ↳ nói chen: {BARGE_IN_TEXT}", flush=True)
            listener.mark()
            speaker.say(barge_audio)
            await speaker.done.wait()
            await listener.wait_started(timeout=25)
        await asyncio.sleep(0.5)
        await listener.wait_silent(quiet=2.0, timeout=40)
        await asyncio.sleep(args.pause)

    await asyncio.sleep(2)
    await pc.close()
    print("Xong.", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--questions", help="file JSON dạng eval/questions.json (mặc định: 5 câu)")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--pause", type=float, default=2.0, help="nghỉ giữa các câu (giây)")
    parser.add_argument("--barge-in", type=int, default=None, help="câu thứ mấy (0-based) nói chen")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(run(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
