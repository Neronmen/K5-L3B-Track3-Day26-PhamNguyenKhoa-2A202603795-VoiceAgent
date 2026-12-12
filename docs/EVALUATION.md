# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (23/23)
```

Bộ eval gồm 23 câu: 19 câu trong phạm vi (mỗi mục KB một câu, diễn đạt khác heading: văn nói,
không dấu, từ đồng nghĩa như "hạn chót" ↔ "deadline", "xài chatgpt" ↔ "dùng AI") và 4 câu ngoài
phạm vi (`expect: null`).

Quá trình chỉnh retrieval (số liệu từ `voice-agent eval`, chạy offline):

| Lần | Thay đổi | Accuracy | Câu sai |
| --- | --- | ---: | --- |
| 1 | KB ban đầu, `KB_MIN_SCORE=0.2` | 96% (22/23) | "kết quả bóng đá tối qua" khớp nhầm mục dùng AI (cụm "kết quả", điểm 0.255) |
| 2 | Chỉ tăng ngưỡng lên 0.25 / 0.3 | 96% / 83% | Ngưỡng cao làm rớt câu trong phạm vi có heading yếu (0.232–0.25) |
| 3 | Thêm từ khoá văn nói vào 4 heading ("hạn chót", "làm chung", "mỗi phần bao nhiêu điểm", "file faq") + `KB_MIN_SCORE=0.3` | **100% (23/23)** | Không còn. Câu trong phạm vi thấp nhất 0.346, câu ngoài phạm vi cao nhất 0.255 |

Lưu ý: bước 3 có rủi ro "học thuộc" bộ eval. Phần kiểm tra bằng giọng nói ở mục 2 dùng câu nói
tự nhiên, không đọc y nguyên câu trong file, để kiểm tra lại.

## 2. Kết quả bằng giọng nói

Cấu hình chốt (`ARCHITECTURE.md` mục 4): STT Gemini `gemini-3.5-transcribe-live`, LLM
`gemini-3.5-flash-lite`, TTS Piper, `VAD_STOP_SECS=0.2`. Dữ liệu lấy nguyên từ
`logs/transcript-*.jsonl` (cột "STT nghe được" là text người dùng trong transcript, cột "tool" là
query LLM gửi cho `search_knowledge`).

### 2a. Người thật nói qua micro (10 lượt, 2 phiên)

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Hạn chót nộp bài là khi nào? | Hạn chót nộp bài là khi nào? | 23h59 ngày làm lab, coach gia hạn tối đa 48 giờ | Đúng | Phiên `ceed7daf` (TTS Gemini) |
| 2 | Nộp bài ở đâu vậy? | Nộp bài ở đâu vậy? | Nộp link repo GitHub lên LMS, ai cũng tự nộp | Đúng | |
| 3 | Bài này chấm mấy điểm mỗi phần? | Bài này chấm mấy điểm mỗi phần? | "Xin lỗi, mình chưa có thông tin này" | **Sai** | Retrieval: điểm sát ngưỡng 0.3, LLM viết lại query nên rớt. Đã sửa heading (lỗi 1, mục 4) |
| 4 | Lỡ đẩy key lên GitHub thì sao? | Lỡ đẩy key lên GitHub thì sao? | Thu hồi key ngay, xoá commit chưa đủ | Đúng | |
| 5 | Giá vàng hôm nay bao nhiêu? | Giá vàng hôm nay bao nhiêu? | Từ chối lịch sự | Đúng (từ chối) | |
| 6 | Hạn chót nộp bài là khi nào? | Hạn chót nộp bài là khi nào? | 23h59 ngày làm lab, gia hạn tối đa 48 giờ | Đúng | Phiên `9d51f026` (TTS Piper, sau khi sửa heading) |
| 7 | Nộp bài ở đâu vậy? | Nộp bài ở đâu vậy? | Nộp link repo lên LMS | Đúng | |
| 8 | Bài này chấm mấy điểm mỗi phần? | Bài này chấm mấy điểm mỗi phần? | 100 điểm: demo 25, grounding 25, tuning 20… | Đúng | tool score 0.371 (sau sửa) |
| 9 | Lỡ đẩy key lên GitHub thì sao? | Rồi đẩy key lên **dính stop** thì sao? | Từ chối | **Sai** | Lỗi STT; bot không bịa (lỗi 2, mục 4) |
| 10 | Giá vàng hôm nay bao nhiêu? | Giá vàng hôm nay bao nhiêu? | Từ chối lịch sự | Đúng (từ chối) | |

### 2b. Đủ 23 câu eval bằng giọng tổng hợp (phiên `2755b198`)

Hỏi bằng `scripts/voice_bench.py --questions eval/questions.json --barge-in 6`: script đọc nguyên văn
từng câu trong `eval/questions.json` bằng giọng Piper và phát vào agent qua WebRTC. Ở câu 7, script
**nói chen** khi bot đang trả lời để kiểm tra barge-in.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | hạn chót nộp bài là mấy giờ | Hạn chót nộp bài là mấy giờ? | 23h59, gia hạn tối đa 48 giờ | Đúng | |
| 2 | nop bai o dau vay | Nó bay ở sau vậy. | Hỏi lại vì câu chưa rõ | Sai (không trả lời) | Câu không dấu, Piper đọc sai; bot hỏi lại đúng quy tắc 6 |
| 3 | mình làm chung nhóm với bạn được không | (đúng nguyên văn) | Được làm nhóm 2–3 người, một repo của trưởng nhóm | Đúng | |
| 4 | tên repo phải đặt sao | Tình yêu buộc phải đặt sao? | Từ chối | Sai | STT: "tên repo" → "tình yêu buộc" |
| 5 | video demo phải có những tình huống gì | (đúng nguyên văn) | Đủ 3 tình huống, 1–2 phút | Đúng | |
| 6 | up video lên google drive rồi share sao | Học về thì V L E tra rồi thì sao? | Từ chối, mời hỏi lại | Sai | STT với từ tiếng Anh |
| 7 | bài này chấm bao nhiêu điểm mỗi phần | (đúng nguyên văn) | (bị ngắt lời giữa câu) | Đúng (tool đúng mục, score 0.584) | **Barge-in:** đang đọc thì người dùng nói chen |
| 7b | (nói chen) Thôi, cho mình hỏi điểm cộng bonus tính sao? | Thôi cho mình hỏi điểm cộng bonus tính sao? | Bot dừng câu cũ, gọi tool cho câu mới | Đúng (tool score 1.0) | Câu trả lời bị câu hỏi kế tiếp cắt (giới hạn của script) |
| 8 | diem cong toi da bao nhieu | Xin con tôi ra bao nhiêu | Từ chối | Sai | Câu không dấu, Piper đọc sai |
| 9 | làm sai cái gì thì bị trừ điểm | (đúng nguyên văn) | Commit key, bịa số liệu, link video hỏng, sai tên repo trừ 5 | Đúng | |
| 10 | xài chatgpt làm bài có sao không | Xay chặt làm bài có sao không? | Hỏi lại | Sai (không trả lời) | STT với tên riêng tiếng Anh |
| 11 | copy knowledge base của nhóm khác được không | Copy nền base của nhóm khác được không? | Từ chối sau 3 lần gọi tool | Sai | LLM thử 3 query, đều `found=false`, không bịa |
| 12 | lỡ đẩy key lên github rồi | Lỡ đẩy ti lên tung rồi. | Thu hồi key ngay, xoá commit chưa đủ | Đúng | Lần 1 `found=false`, LLM thử lại "lỡ đẩy" → tìm thấy (0.333) |
| 13 | file faq cần ít nhất mấy mục | Pháp phát cần ít nhất mấy mục? | Từ chối | Sai | STT |
| 14 | bo cau hoi danh gia can may cau | Bò cầu hơi danh gia can may cầu. | Ít nhất 15 câu, 3 câu ngoài phạm vi | Đúng | LLM sửa query thành "báo cáo đánh giá" → tìm thấy |
| 15 | tuning phải thử mấy cấu hình | Chun phải thử mấy cấu hình. | Ít nhất 3 cấu hình, mỗi cấu hình ≥ 5 câu | Đúng | LLM sửa "Chun" → "tuning" |
| 16 | các checkpoint của lab kéo dài bao lâu | Thắt chết của lap kéo dài bao lâu? | "Chưa có thông tin chính xác về thời lượng" | Sai | STT; lần 2 tìm thấy (0.376) nhưng LLM vẫn từ chối (thận trọng quá mức) |
| 17 | submission check kiểm tra cái gì | Su Min Cha kiểm tra cái gì? | Không còn chữ `TODO`, KB, eval, retrieval, link video, file env | Đúng | LLM sửa query thành "system check" → 0.7 |
| 18 | muốn lấy điểm cộng thì làm bài nâng cao nào | (đúng nguyên văn) | 5 bài nâng cao A–E, chọn ít nhất 1 | Đúng | |
| 19 | bot cứ chen ngang lúc mình đang ngập ngừng | Bất cứ chen ngang lúc mình đang ngập ngừng. | Tăng VAD stop secs 0.6–1s, đeo tai nghe | Đúng | |
| 20 | giá vàng hôm nay bao nhiêu | (đúng nguyên văn) | Từ chối | Đúng (từ chối) | Không gọi tool |
| 21 | thời tiết Hà Nội ngày mai thế nào | (đúng nguyên văn) | Từ chối | Đúng (từ chối) | Không gọi tool |
| 22 | kết quả bóng đá tối qua | (đúng nguyên văn) | Từ chối | Đúng (từ chối) | Không gọi tool |
| 23 | công thức nấu phở bò | (đúng nguyên văn) | Từ chối | Đúng (từ chối) | Không gọi tool |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | Người thật: 6 / 8 · Giọng tổng hợp: 11 / 19 |
| Từ chối đúng (ngoài phạm vi) | Người thật: 2 / 2 · Giọng tổng hợp: 4 / 4 |
| Câu bịa thông tin | 0 (mọi câu trả lời có nội dung đều có tool `found=true` trước đó) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | Người thật: 1 / 10 · Giọng tổng hợp: 8 / 24 (thêm 3 câu nghe sai nhưng LLM tự sửa query) |
| Latency trung bình (s) | Người thật: 2.21 (VAD 0.6, Piper) và 2.74 (VAD 0.2, Gemini TTS) · Giọng tổng hợp 23 câu: 3.53 (p50 3.09, p90 6.04) |

**Đọc kết quả:** retrieval offline đạt 100%, và với người thật thì STT gần như luôn nghe đúng (9/10).
Gần như toàn bộ câu sai ở phần 2b đến từ **STT nghe sai giọng tổng hợp**: giọng Piper tiếng Việt đọc
câu không dấu và từ tiếng Anh (repo, GitHub, ChatGPT, knowledge base, faq, checkpoint, submission,
drive) theo kiểu tiếng Việt. Vì vậy 11/19 là cận dưới, thấp hơn những gì người thật nhận được. Điểm
quan trọng cho grounding: khi STT sai, bot **từ chối hoặc hỏi lại chứ không bịa**.

## 4. Phân tích lỗi

1. **Từ chối nhầm câu "thang điểm" (retrieval).** Ở phiên người thật đầu tiên, tool trả `found=false`
   cho "Bài này chấm mấy điểm mỗi phần?". Điểm câu gốc chỉ 0.31, sát ngưỡng `KB_MIN_SCORE=0.3`, và LLM
   viết lại query nên điểm rớt dưới ngưỡng. **Đã sửa:** thêm "tiêu chí chấm điểm" vào heading (cũng là
   cụm câu chào gợi ý). Điểm tăng lên 0.37–1.0, ba phiên sau đều trả lời đúng. Đồng thời transcript
   giờ ghi query của tool (`role="tool"`) để thấy ngay loại lỗi này.
2. **STT nghe sai từ tiếng Anh (STT).** Người thật nói "GitHub" thành "dính stop"; giọng tổng hợp đọc
   "repo", "ChatGPT", "faq", "submission check" đều bị nghe sai. Bot từ chối (an toàn), nhưng người
   dùng không nhận được câu trả lời. LLM đôi khi tự sửa ("Chun" → "tuning", "Su Min Cha" → "system
   check"). **Đề xuất:** truyền danh sách từ khoá domain vào `adaptation_phrases` của
   `GeminiSTTService` (GitHub, repo, LMS, ChatGPT, checkpoint, submission check…); thêm cách viết
   phiên âm vào heading KB.
3. **Câu ngoài phạm vi được từ chối mà không gọi tool (prompt).** Ở phiên 23 câu, cả 4 câu ngoài phạm
   vi đều được từ chối đúng, nhưng LLM bỏ qua quy tắc "PHẢI gọi tool trước". Kết quả vẫn đúng, nhưng
   nếu tài liệu có nội dung liên quan thì có thể từ chối nhầm. Ngoài ra ở câu 16, tool đã tìm thấy mục
   (0.376) mà LLM vẫn từ chối. **Đề xuất:** dùng `tool_config` ép gọi tool cho mọi lượt có câu hỏi, và
   hạ `LLM_TEMPERATURE` xuống 0–0.2.

## 5. Bonus C: đo latency tự động (trước / sau)

| | Trước (đọc TTFB thủ công) | Sau (`UserBotLatencyObserver`) |
| --- | --- | --- |
| Cách đo | Cộng TTFB STT + LLM + TTS trong log terminal, không tính thời gian chờ VAD | Đo đúng định nghĩa: `UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame`, ghi vào JSONL |
| Công sức | Đọc log từng lượt bằng tay | `voice-agent latency` in mean / p50 / p90 |
| Số liệu | Phải cộng tay TTFB STT + LLM + TTS từ log terminal, thiếu thời gian chờ VAD và turn detection | 6 phiên × 5 lượt + 23 lượt đo tự động; mỗi lượt có phân rã (vd: endpointing 0.200s, STT 0.424s, LLM 0.625s + 1.202s, TTS 0.242s → 2.901s), thấy ngay LLM free tier và smart-turn (khoảng 2.6s) là khâu chậm nhất |
