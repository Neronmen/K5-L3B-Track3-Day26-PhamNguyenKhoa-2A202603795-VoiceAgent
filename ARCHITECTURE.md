# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

## 1. System overview

```text
Mic ─► WebRTC ─► VAD (Silero + smart-turn) ─► STT ─► LLM ◄──► search_knowledge(knowledge/faq.md)
                                                      │
Loa ◄── WebRTC ◄────────────────────── TTS (Piper, local) ◄──┘
        │
        └─ UserBotLatencyObserver: VADUserStoppedSpeaking − stop_secs → BotStartedSpeaking ─► logs/transcript-*.jsonl
           user / assistant aggregator: từng lượt hội thoại        ─► logs/transcript-*.jsonl
```

**Domain: "Trợ giảng Lab Day 26".** Agent trả lời học viên AI20K về quy định của chính bài lab
này: deadline, nơi nộp, đặt tên repo, video demo, thang điểm, bonus, lỗi bị trừ điểm, quy định
dùng AI, checkpoint, tuning và lệnh `submission-check`.

- **Người dùng mục tiêu:** học viên đang làm lab, cần hỏi nhanh bằng giọng nói mà không phải
  mở lại nhiều file Markdown.
- **Nguồn tài liệu (thật):** `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`,
  `CHECKPOINTS.md` của repo đề bài, được viết lại thành 19 mục hỏi đáp ngắn, dễ đọc thành tiếng,
  trong `knowledge/faq.md`.
- **Ngoài phạm vi:** mọi câu không có trong tài liệu (thời tiết, giá vàng, kiến thức chung…)
  phải bị từ chối.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Google `gemini-3.5-transcribe-live` (Gemini Live API, streaming) | `STT_PROVIDER=google`, gợi ý ngôn ngữ `vi` | Chỉ có một key Gemini free; gợi ý `vi` thay vì tự đoán ngôn ngữ để câu ngắn không bị nhận nhầm |
| LLM | Google `gemini-3.5-flash-lite` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Có function calling, nhanh, có free tier; nhiệt độ thấp để bám tài liệu |
| TTS | Piper (chạy local trên CPU), giọng `vi_VN-vais1000-medium` | `TTS_PROVIDER=piper` | Gemini TTS free bị `429 Too Many Requests` sau khoảng 12 câu trong ngày (đã gặp thật ở phiên tuning 1). Piper miễn phí, không giới hạn, TTFB khoảng 0.3s, nhưng giọng kém tự nhiên hơn |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Giá trị `VAD_STOP_SECS` chốt theo mục 4; bật barge-in để demo ngắt lời |
| Knowledge base | 19 mục từ tài liệu đề bài | `KB_TOP_K=3`, `KB_MIN_SCORE=0.3` | Ngưỡng 0.2 để lọt 1 câu ngoài phạm vi (điểm 0.255); 0.3 nằm giữa câu ngoài phạm vi cao nhất (0.255) và câu trong phạm vi thấp nhất (0.346). Eval 100% (23/23), xem `docs/EVALUATION.md` |

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`) bắt buộc: trả lời tiếng Việt, tối đa 3 câu
  ngắn, không markdown hay emoji (vì sẽ đọc thành tiếng); mọi câu hỏi kiến thức **phải** gọi
  `search_knowledge` trước và chỉ dùng thông tin tool trả về; câu chào hỏi thì không cần gọi tool;
  nghe không rõ thì hỏi lại một câu ngắn.
- **Khi nào "tìm thấy":** `search_knowledge` (`tools.py`) trả `found=true` khi có mục đạt điểm
  ≥ `KB_MIN_SCORE`. Điểm là tổng trọng số IDF của n-gram khớp (khớp heading nặng hơn khớp câu trả
  lời), đã bỏ dấu tiếng Việt, nên câu nói không dấu hoặc văn nói vẫn khớp.
- **`found=false`:** prompt buộc bot nói đúng câu *"Xin lỗi, mình chưa có thông tin này trong tài
  liệu."* rồi gợi ý hỏi chủ đề khác. Câu ngoài phạm vi chứa từ không có trong KB nên có điểm thấp
  và bị lọc.
- **Chống bịa:** `LLM_TEMPERATURE=0.3`; heading viết theo từ khoá người dùng hay nói để giảm lấy
  nhầm mục. Bộ eval có 4 câu ngoài phạm vi để kiểm tra việc từ chối.
- **Log:** `logs/transcript-*.jsonl` chỉ ghi text từng lượt và số latency. Không ghi audio, không
  ghi API key (`cfg.summary()` không in key, có test). `logs/`, `.env`, `*.wav`, `*.mp3` nằm
  trong `.gitignore`.

## 4. Thí nghiệm tuning

Latency = từ lúc người dùng im lặng thật đến lúc bot phát tiếng đầu tiên. Số đo **tự động** bằng
`UserBotLatencyObserver` (bonus C), mỗi lượt kèm phân rã VAD / STT / turn detection / LLM / TTS.
Thống kê bằng `voice-agent latency logs/transcript-<session>.jsonl`. Mỗi cấu hình là một phiên riêng,
hỏi cùng 5 câu: deadline, nộp ở đâu, thang điểm, lỡ commit key, giá vàng (ngoài phạm vi).

**Hai nguồn giọng hỏi** (ghi rõ để không lẫn):

- **Người thật:** học viên nói qua micro trên Chrome (2 phiên).
- **Giọng tổng hợp:** `scripts/voice_bench.py` đóng vai người dùng. Script tổng hợp câu hỏi bằng Piper
  rồi phát qua WebRTC vào **chính agent đang chạy**, chờ bot nói xong mới hỏi câu tiếp. Pipeline,
  STT, LLM, tool, TTS và cách đo giống hệt người thật; chỉ khác giọng hỏi sạch, không ngập ngừng,
  nên **số lần bị cắt lời luôn bằng 0 và không phản ánh người thật**. Dùng cách này để đo đủ các cấu
  hình với cùng điều kiện.

| # | Thay đổi so với baseline | Giọng hỏi | Latency TB (s) | p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline: `VAD_STOP_SECS=0.2`, TTS Piper, `LLM_MAX_TOKENS=300`, `KB_TOP_K=3` | tổng hợp | 2.15 | 2.90 | 0 | 5/5 | Nhanh nhất. STT nghe "GitHub" thành "thun" nhưng LLM tự sửa query thành "api key github" nên vẫn đúng |
| 1 | `VAD_STOP_SECS=0.6` | tổng hợp | 3.37 | 5.18 | 0 | 4/5 | Endpointing chờ 0.6s thay vì 0.2s; 1 lượt smart-turn chờ thêm 2.7s. Câu GitHub bị STT nghe thành "thum", LLM không sửa được nên từ chối |
| 2 | `LLM_MAX_TOKENS=150` | tổng hợp | 4.42 | 5.20 | 0 | 5/5 | Chậm do **LLM inference dao động 0.7–3.4s** (free tier), không phải do max tokens. Câu trả lời tiếng Việt 2–3 câu vốn dưới 150 token nên không ngắn hơn |
| 3 | `KB_TOP_K=1` | tổng hợp | 3.15 | 5.67 | 0 | 5/5 | Không mất độ chính xác (mục đúng luôn đứng đầu), nhưng không nhanh hơn: tool chỉ tốn ~0.03–0.08s |
| 4 | `VAD_STOP_SECS=0.6` | người thật | 2.21 | 2.73 | không ghi | 4/5 | STT nghe "lỡ đẩy key lên GitHub" thành "rồi đẩy key lên dính stop", bot từ chối (đúng hành vi, không bịa) |
| 5 | TTS Gemini `gemini-3.8-flash-lite-tts` (thay Piper) | người thật | 2.74 | 4.91 | 0 | 4/5 | TTS Gemini mất 0.63–0.79s mỗi lượt so với Piper 0.09–0.24s. Phiên này chạy trước khi sửa heading "thang điểm" nên câu đó bị từ chối nhầm. Phiên tiếp theo bị **429**, phải bỏ Gemini TTS |

Kết luận cấu hình chốt và trade-off: chọn **baseline** (`VAD_STOP_SECS=0.2`, TTS Piper,
`LLM_MAX_TOKENS=300`, `KB_TOP_K=3`).

- **VAD 0.2 thay vì 0.6:** mỗi lượt nhanh hơn ổn định 0.4s ở khâu endpointing. Ở phiên người thật
  với VAD 0.2 không bị cắt lời lần nào, nên chưa cần chờ lâu hơn. Đổi lại, người hay ngập ngừng có
  thể bị cắt lời; khi đó tăng lên 0.6.
- **Piper thay vì Gemini TTS:** nhanh hơn khoảng 0.5s mỗi lượt và không bị giới hạn request. Đổi
  lại, giọng kém tự nhiên hơn.
- **Giữ `LLM_MAX_TOKENS=300` và `KB_TOP_K=3`:** giảm hai tham số này không làm nhanh hơn. Phần chậm
  nhất và dao động nhất là LLM inference của free tier (0.4–3.4s) và đôi khi smart-turn chờ thêm
  khoảng 2.6s. `KB_TOP_K=3` cho LLM thêm ngữ cảnh khi câu hỏi nằm giữa hai mục.
- **Giới hạn của số liệu:** mỗi cấu hình chỉ có 5 lượt và LLM free tier dao động mạnh, nên chênh
  lệch dưới khoảng 1s giữa các cấu hình 1–3 nằm trong nhiễu. Kết luận chắc chắn nhất là về
  endpointing (cấu hình 0 so với 1) và TTS (cấu hình 5).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có: offline 4/4 câu ngoài phạm vi trả `found=false`; bằng giọng nói, câu "giá vàng" bị từ chối ở cả 6 phiên, xem `docs/EVALUATION.md` |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 6 trong prompt); nếu tool không tìm thấy thì từ chối, không đoán | Có: "GitHub" bị nghe thành "dính stop" / "thum" → `found=false` → bot từ chối, không bịa. Có lúc LLM tự sửa query ("đẩy ti lên thun" → "api key github") và trả lời đúng. Bot chưa hỏi lại lần nào |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng phát ngay, nghe câu mới | Có: phiên `2755b198`, nói chen "Thôi, cho mình hỏi điểm cộng bonus" khi bot đang đọc câu thang điểm, bot dừng và gọi tool cho câu mới (score 1.0). Hạn chế: câu trả lời bị ngắt không được ghi vào transcript |
| Provider lỗi 401/429/timeout | `voice-agent check --online` phát hiện key sai hoặc model key không dùng được trước khi chạy. Lỗi giữa phiên: Pipecat báo `error` cho client, bot im lặng, người dùng phải kết nối lại | Có: Gemini TTS trả 429 giữa phiên, bot nhận câu hỏi và gọi tool nhưng không phát ra tiếng. Đã xử lý bằng cách chuyển TTS sang Piper chạy local |
| Người dùng im lặng lâu | Bot không tự nói, giữ kết nối và chờ (chưa làm bonus D) | Có, theo thiết kế: pipeline không có xử lý idle |

## 6. Reproducibility

- Python 3.13.15 (venv), `pipecat-ai` 1.18.0, Windows 11.
- Model: STT `gemini-3.5-transcribe-live` và LLM `gemini-3.5-flash-lite` (một key Google AI Studio,
  free tier); TTS Piper `vi_VN-vais1000-medium` chạy local (tự tải về `~/.cache/pipecat/piper` lần
  đầu). Provider `google` và `piper` được thêm vào `config.py` / `services.py`, có test trong
  `tests/test_pipeline.py`.
- Free tier có giới hạn số request mỗi phút / ngày: hỏi chậm, nghỉ giữa các phiên đo.
- Lệnh:

  ```powershell
  python -m pip install -e ".[dev]"
  voice-agent check --online
  voice-agent eval
  voice-agent run          # mở http://localhost:7860/client
  voice-agent latency      # thống kê latency mọi phiên trong logs/
  python scripts/voice_bench.py --limit 5              # người dùng giả: 5 câu tuning
  python scripts/voice_bench.py --questions eval/questions.json --barge-in 6
  ```

- Đo latency trên laptop cá nhân, Wi-Fi gia đình, kết nối tới Gemini API; đeo tai nghe để tránh
  bot tự nghe tiếng loa.
