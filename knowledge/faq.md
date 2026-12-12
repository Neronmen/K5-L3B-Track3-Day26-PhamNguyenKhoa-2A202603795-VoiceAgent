# Trợ giảng Lab Day 26 — Quy định, nộp bài và chấm điểm

Nguồn: README.md, RUBRIC.md, RULES.md, SUBMISSION.md, CHECKPOINTS.md của repo đề bài
K5-L3-Track3-Day26-Voice-Agent (VinUni AI20K). Mỗi mục bắt đầu bằng "## Câu hỏi".

## Deadline hay hạn chót nộp bài lab Day 26 là khi nào?
Hạn nộp là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Coach có thể gia hạn thêm tối đa 48 giờ. Bài nộp sau hạn, kể cả sau khi đã gia hạn, được xử lý theo quy định của coach và chương trình.

## Nộp bài ở đâu và nộp cái gì?
Mỗi cá nhân tự nộp link repo GitHub lên LMS, kể cả khi làm nhóm. Repo cần có CI xanh và có link video demo trong file report README. Ai không nộp trên LMS thì bị tính là chưa nộp bài.

## Làm cá nhân hay làm nhóm chung với bạn được không?
Được làm cá nhân hoặc nhóm từ 2 đến 3 người. Làm nhóm thì chỉ dùng một repo của trưởng nhóm, điền đủ file TEAM, và mỗi thành viên ghi rõ phần việc của mình.

## Đặt tên repo như thế nào cho đúng?
Bài cá nhân đặt tên theo mẫu K5, gạch ngang, lớp L3A hoặc L3B, Track3, Day26, họ tên không dấu, mã số sinh viên, rồi VoiceAgent. Bài nhóm thay họ tên và mã số bằng tên nhóm. Đặt sai tên repo bị trừ 5 điểm.

## Video demo cần quay những gì?
Video dài từ 1 đến 2 phút, quay màn hình có tiếng. Video phải có đủ ba tình huống: một câu trả lời đúng theo tài liệu, một câu ngoài phạm vi bị từ chối, và một lần người dùng ngắt lời bot.

## Video demo upload ở đâu, chia sẻ thế nào?
Tải video lên Google Drive, đặt quyền bất kỳ ai có đường liên kết đều xem được, rồi dán link vào file report README. Link phải có dạng drive chấm google chấm com gạch file gạch d. Không được commit file video vào repo.

## Thang điểm và tiêu chí chấm điểm, mỗi phần bao nhiêu điểm?
Phần bắt buộc 100 điểm gồm: chạy được end to end và demo đủ ba tình huống 25 điểm, grounding 25 điểm, tuning có số liệu 20 điểm, tài liệu kiến trúc và đánh giá 15 điểm, chất lượng repo 15 điểm.

## Điểm cộng bonus được tính ra sao?
Bonus tối đa 10 điểm, nhưng tổng điểm sau khi cộng không vượt quá 100. Muốn có bonus phải làm ít nhất một bài nâng cao, có code, có test mới và có số liệu trước sau. Bonus dùng để bù điểm bị mất ở phần bắt buộc.

## Những lỗi nào bị trừ điểm nặng?
Commit API key hoặc file env thì mất trọn điểm chất lượng repo. Số liệu hoặc transcript bịa đặt thì mất điểm các mục dùng số liệu đó. Không có link video hoặc link không mở được thì mất điểm demo. Đặt sai tên repo bị trừ 5 điểm.

## Có được dùng AI như ChatGPT để làm bài không?
Được dùng công cụ AI để viết code và tài liệu, nhưng phải khai báo đã dùng công cụ nào cho phần nào trong mục khai báo sử dụng AI. Người nộp phải giải thích được mọi phần đã nộp. Số liệu latency, transcript và kết quả đánh giá phải đo thật, không được để AI tạo ra.

## Có được chép bài hay knowledge base của bạn khác không?
Được trao đổi ý tưởng và cách gỡ lỗi. Không được chép knowledge base, bộ câu hỏi đánh giá, số liệu, tài liệu hay video của người khác. Bài mẫu trong thư mục examples chỉ để tham khảo, không được nộp lại.

## Lỡ commit API key lên GitHub thì phải làm gì?
Phải thu hồi key đó ngay trên trang của nhà cung cấp. Chỉ xoá commit là chưa đủ, vì key vẫn có thể còn trong lịch sử. API key chỉ được để trong file env, và file env không bao giờ được commit.

## Knowledge base file faq cần tối thiểu bao nhiêu mục?
Knowledge base cần ít nhất 15 mục. Mỗi mục bắt đầu bằng một heading hai dấu thăng là câu hỏi, bên dưới là câu trả lời ngắn từ một đến ba câu. Heading nên chứa từ khoá mà người dùng hay nói.

## Bộ câu hỏi đánh giá eval cần bao nhiêu câu?
Bộ eval cần ít nhất 15 câu, trong đó ít nhất 3 câu ngoài phạm vi, ghi expect bằng null. Câu hỏi nên diễn đạt khác heading, ví dụ dùng từ đồng nghĩa, không dấu hoặc văn nói. Retrieval accuracy phải đạt từ 80 phần trăm trở lên.

## Phần tuning cần thử bao nhiêu cấu hình?
Cần thử ít nhất 3 cấu hình, ví dụ đổi thời gian chờ VAD, đổi model hoặc đổi số token tối đa. Mỗi cấu hình hỏi cùng ít nhất 5 câu, đo latency thật, đếm số lần bị cắt lời, rồi ghi bảng và kết luận vào mục 4 của file kiến trúc.

## Lab gồm những checkpoint nào, mỗi phần bao lâu?
Lab dài 4 giờ gồm 5 checkpoint. Một là cài đặt và chạy baseline 30 phút. Hai là chọn domain, viết knowledge base 60 phút. Ba là viết bộ đánh giá 40 phút. Bốn là tuning 60 phút. Năm là đánh giá bằng giọng nói và nộp bài 50 phút.

## Lệnh submission check kiểm tra những gì?
Lệnh voice agent submission check kiểm tra file kiến trúc và file đánh giá không còn chữ TODO, knowledge base đủ 15 mục, eval đủ 15 câu với 3 câu ngoài phạm vi, retrieval đạt 80 phần trăm, có link video Google Drive và file env không bị commit.

## Có những bài nâng cao nào để lấy điểm cộng?
Có năm bài nâng cao: A là retrieval bằng embedding, B là thêm tool thứ hai, C là đo latency tự động, D là xử lý im lặng và kết thúc hội thoại, E là chuyển sang mô hình speech to speech. Chọn ít nhất một bài.

## Bot hay cắt lời khi mình đang ngập ngừng thì sửa sao?
Tăng tham số VAD stop secs dần từ mặc định 0 phẩy 2 giây, thử khoảng 0 phẩy 6 đến 1 giây. Nếu bot tự ngắt vì nghe tiếng loa của chính nó thì đeo tai nghe, hoặc tắt chế độ cho phép ngắt lời.
