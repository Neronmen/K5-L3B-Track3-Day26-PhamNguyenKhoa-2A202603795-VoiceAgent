# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Pham Nguyen Khoa - 2A202603795
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Trợ giảng Lab Day 26: hỏi đáp về deadline, cách nộp bài, tiêu chí chấm và quy
  định của chính bài lab (nguồn: README, RUBRIC, RULES, SUBMISSION, CHECKPOINTS của đề bài).

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1REv8RB2eB7Gvxf1TkpZSa46AFa7L2EPl/view?usp=sharing

## Bài nâng cao đã làm

- **C. Đo latency tự động**: gắn `UserBotLatencyObserver` của Pipecat vào pipeline trong
  `src/voice_agent/bot.py`, ghi latency từng lượt (từ lúc người dùng im lặng thật, tức
  `VADUserStoppedSpeakingFrame` trừ `stop_secs`, đến `BotStartedSpeakingFrame`) kèm phân rã
  VAD/STT/LLM/TTS vào transcript JSONL. Logic
  nằm trong `src/voice_agent/latency.py`, test ở `tests/test_latency.py`. Lệnh
  `voice-agent latency` in trung bình, p50, p90 và max.

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude (Claude Code) | Thêm provider `google` (Gemini STT/LLM/TTS bằng một key) và `piper` (TTS local) vào `config.py`, `services.py`, `cli.py` kèm test; viết `knowledge/faq.md` từ tài liệu đề bài, `eval/questions.json`, code và test bonus C (`latency.py`, observer, lệnh `voice-agent latency`), viết nháp `ARCHITECTURE.md` và `docs/EVALUATION.md` |
| Claude (Claude Code) | Viết `scripts/voice_bench.py` (người dùng giả phát câu hỏi bằng giọng tổng hợp Piper vào agent qua WebRTC) và chạy nó để đo 4 cấu hình tuning và phiên đủ 23 câu. Các số liệu này **đo thật từ agent đang chạy**, nhưng giọng hỏi là giọng tổng hợp; trong `ARCHITECTURE.md` và `docs/EVALUATION.md` đã ghi rõ dòng nào là giọng tổng hợp |
| (tự làm) | Hỏi bằng giọng nói thật qua micro (2 phiên, 10 lượt, xem `docs/EVALUATION.md` mục 2a), quay video demo |
