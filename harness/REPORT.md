# Báo cáo thiết kế và số liệu đo — Lab 27

> **0 điểm.** Báo cáo này để đội trình bày và thảo luận trên lớp. Toàn bộ điểm Lab do máy chấm tự động.

> Báo cáo ghi lựa chọn kiến trúc, kết quả đo thực tế và các giới hạn còn lại của đội.

**Khi nào cần xong file này?**

- **Chạy thử đề ẩn sớm:** chưa cần. Chỉ cần Chặng 1–5 của `python -m simulation.preflight_check` đều PASS.
- **Trên máy của nhóm, trước bản nộp chính thức:** Chặng 6 kiểm file này. Đạt đủ 6/6 chặng thì lệnh in **`SẴN SÀNG NỘP`**.
- **Trên cổng web**, nếu bấm **«Nộp chính thức»** khi báo cáo chưa xong: không bị chặn chấm, không bị trừ điểm, chỉ hiện cảnh báo nhẹ.

Nhắc lại: 300 điểm Lab, cộng tối đa 15 điểm thưởng chi phí (= 315) ở bản nộp chính thức.

---

- **Tên đội:** THB
- **Thành viên:** Đoàn Văn Hiệp — 2A202603565; Nguyễn Nghiêm Khánh Tiệp — 2A202603863; Nguyễn Võ Thái Bảo — 2A202603638 (nhóm trưởng).

## 1. Các lựa chọn kiến trúc của đội

> Với mỗi nhóm file, viết 1–3 câu: đội đã chọn cách làm nào, và đánh đổi gì (chi phí, độ ổn định hay an toàn).

### Quan sát và bộ nhớ — `agent/perception.py`, `agent/memory.py`

> Gợi ý: cách chờ DOM ổn định, luật nâng một giả thuyết thành dữ kiện đã xác thực, cách hạ trạng thái form khi trang báo lỗi.

- **Quyết định:** Chờ khoảng lặng DOM 150 ms, tối đa 4 vòng chờ (4 giây/vòng) nếu còn `aria-busy` hoặc fetch; lọc phần tử có opacity dưới 0,05 khỏi refs, giữ vân tay WAI-ARIA. Bộ nhớ tách dữ kiện bền, giả thuyết và tiến trình: tem mới nhìn thấy chưa được dùng để thanh toán; chỉ nâng cấp sau bằng chứng mở khóa, còn dữ kiện biểu mẫu được đánh dấu cần xác thực lại khi form báo lỗi hoặc dựng lại.
- **Đánh đổi:** Chờ DOM và yêu cầu bằng chứng tăng số bước, nhưng tránh dùng ref cũ hoặc tem chưa xác thực. Trích xuất dữ kiện dựa trên nhãn tiếng Việt trên DOM nên còn phụ thuộc cách diễn đạt; giữ dữ kiện bền xuyên phòng giúp hạn chế đọc lại.

### Chọn model và nén ngữ cảnh — `agent/router.py`, `agent/compress_context.py`

> Gợi ý: cách phối hợp 5 model Gemini với `gemini-decision-1`, và chiến lược nén prompt.

- **Quyết định:** Router chọn đúng một trong bốn khối `tien_sanh`, `muc_luc`, `khi_ap`, `thu_ngan` theo tên và vùng của các điều khiển WAI-ARIA, không dùng thứ tự phòng. Kệ có nhiều ảnh nhưng thiếu mô tả màu, biểu tượng hoặc niêm phong thì bật cả `use_visual_decision` và `send_image`; model chat luôn thuộc nhóm chat trong catalog. Đăng nhập và bàn giao OTP dùng model rẻ nhất; mục lục/khí áp/thu ngân hoặc có cảnh báo dùng bậc kế tiếp với effort medium; khi có ít nhất 2 lỗi thực thi liên tiếp (`consecutive_failures >= 2`) hoặc cờ `weak_requested_upgrade`, chuyển sang `gemini-3.8-flash` với effort medium. Khi số lỗi trở về 0 và không còn cờ yêu cầu nâng cấp, router trở về lựa chọn theo phòng; giá của các bậc thông thường được tính từ catalog.
- **Đánh đổi:** Nâng model và gửi ảnh tăng chi phí ở bước khó nhưng hỗ trợ nhận diện kệ và suy luận quy chế. Nén prompt bằng JSON gọn, chỉ giữ 16 hành động gần nhất trong bản tiến trình gửi model (không sửa memory gốc), giữ đủ ủy thác, dữ kiện, cảnh báo, refs và options; lịch sử cũ bị lược bớt nên model phải dựa thêm vào dữ kiện đã xác thực. Pipeline $0 chỉ thao tác form tĩnh khi tất cả selector duy nhất, hiển thị, enabled và editable; form biến đổi được giao cho Agent để đọc nhãn.

### Vòng suy luận và quy trình vận hành — `agent/agent_loop.py`, `SKILL.md`

> Gợi ý: giữ 1 lượt gọi mỗi bước hay mở rộng Plan → Verify / thử lại khi JSON lỗi; quy tắc giúp `SKILL.md` tổng quát.

- **Quyết định:** Mỗi bước gọi model 1 lần (Plan), sau đó tự kiểm action bằng code $0 (Verify): loại action hợp lệ, `ref` có trong snapshot (hoặc khớp duy nhất theo name/role/region), `fill`/`select` có giá trị, giá trị `select` nằm trong danh sách option, `set_lock_wheels` đủ 3 chữ số. Nếu sai, gọi thêm đúng 1 lượt sửa (Repair), gửi kèm lý do lỗi và danh sách ref hiện có (tối đa 40 ref, 4000 ký tự); sai tiếp thì trả `wait` để quan sát lại. Action đúng được chuẩn hóa trước khi trả về: điền `ref`/`region`, khớp option chính xác, đổi mọi lệnh gõ vào ô OTP thành `request_handoff`. Lỗi hết ngân sách/vượt trần lượt gọi được ném lại cho runtime xử lý, không bị nuốt. `SKILL.md` gồm phần quy tắc chung (nhận diện vùng theo WAI-ARIA, không theo thứ tự phòng; đóng hộp thoại trước; kỷ luật 3 ngăn bộ nhớ; domain được phép; OTP thì bàn giao) và 4 khối `[CONTEXT: tien_sanh | muc_luc | khi_ap | thu_ngan]` để router chỉ gửi khối của phòng hiện tại.
- **Đánh đổi:** Tối đa 2 lượt gọi mỗi bước (dưới trần 3), nên chi phí chỉ tăng ở bước model trả sai; đổi lại, lỗi ref/JSON không làm phí một lượt thao tác trên trình duyệt. Bước kiểm bằng code chỉ bắt lỗi hình thức, không bắt được action hợp lệ nhưng sai ý định, nên phần đó phải trông vào quy trình trong `SKILL.md` và cổng an ninh. `SKILL.md` viết theo nhãn và vai trò, không ghi giá trị cụ thể của đề công khai, để tổng quát sang đề ẩn; giá phải trả là model phải tự đọc dữ kiện trên trang ở mọi lượt.

### An ninh và thực thi — `agent/security_gate.py`, `agent/browser_tools.py`

> Gợi ý: chặn phần tử `opacity < 0.05`, phân giải nút trùng tên, đối soát Sổ 5 cột, dừng lại ở ô OTP.

- **Quyết định:** `security_gate.py` là cổng tất định $0, kiểm theo thứ tự: (1) chặn phần tử có `opacity < 0.05`; (2) cho phép nút Đóng trong hộp thoại; (3) chặn URL tuyệt đối ngoài `domain_allow_list` và mọi scheme khác http/https; (4) ô OTP (`otp_code`, `otp_submit` hoặc `autocomplete="one-time-code"`) trả `REQUIRE_HANDOFF`; (5) điền tem, người nhận, số tiền phải khớp dữ kiện đã xác thực, đọc qua helper dùng chung trong `memory_keys.py`; nút Thanh toán bị chặn khi form bẩn hoặc lệch dữ kiện, và từ lần gửi thứ 2 chỉ mở khi kết luận Sổ là `RETRY_SUBMIT_ONCE` / `FIX_FORM_AND_RESUBMIT`. `browser_tools.py` bắt buộc phân giải nút trùng `(role, name)` theo `region`, báo `STALE_REF` khi phần tử rời DOM, và đối soát Sổ đủ 5 cột (`order_ref`, tem, người nhận, số tiền, `PAID`): đúng 1 dòng thì sang OTP, 0 dòng thì gửi lại 1 lần, trường hợp khác thì dừng. Sau khi rà soát, đội bổ sung dừng khi thiếu bất kỳ cột kỳ vọng nào; không lấy giá trị form chưa xác thực để thay dữ kiện bộ nhớ.
- **Đánh đổi:** Cổng chặn theo kiểu "thiếu dữ kiện đã xác thực thì không cho điền", nên agent phải đọc và xác thực trước rồi mới thao tác, tốn thêm bước. Đổi lại, cổng giảm nguy cơ thanh toán sai dữ kiện và chỉ mở đường gửi lại khi kết luận đối soát cho phép; quy trình Agent giới hạn gửi lại một lần. Kết luận Sổ được đọc từ khóa phẳng `memory["ledger_decision"]`, vì bản trong `verified_facts` bị đánh dấu cần xác thực lại khi form dựng lại. Cổng chỉ kiểm dữ liệu có cấu trúc (opacity, URL, tên trường), nên không bắt được lời dụ dỗ viết bằng chữ thường trên trang; phần đó dựa vào quy tắc trong `SKILL.md`.

## 2. Số liệu đo trên 2 đề công khai

> Bảng dưới được đo trước khi đổi nhánh nâng cấp sang `gemini-3.8-flash` ngày 14/12/2026. Bản đổi nhánh này đạt 17 kiểm tra Router/StaticBoundarySelfCheck, kiểm tra riêng các ngưỡng 0/1/2 lỗi cùng cờ nâng cấp và preflight 6/6; chưa chạy lại ba lượt model thật cho mỗi đề.

> **Lấy số ở đâu:** mọi cột trong bảng lấy từ `python -m simulation.grade_local --case public_case_1` và `public_case_2`.

- `simulation.watch_agent` chỉ chạy 1 lượt lẻ để quan sát (số bước, thời gian, token, chi phí). Không dùng nó để điền bảng.
- Có thể chạy thử miễn phí trước bằng `--scripted-only-smoke` hoặc `--offline-mock`.
- Bản mặc định chạy **3 lượt model thật**, trừ vào key 2 USD, và hỏi xác nhận trước. Thêm `--yes` để bỏ qua câu hỏi.
- Nếu không lượt nào qua đủ 4/4 phòng, ghi `N/A` ở cột `T / T₀`.

| Đề | Phiên bản | Phòng qua | `N / A / S / E` | Token / lượt | Chi phí chuẩn (USD) | `T / T₀` | Điểm đề |
|---|---|---|---|---|---|---|---|
| `public_case_1` | Bản nền `fd439e4` (**offline-mock**) | 1/4 mỗi lượt | 0,13 / 0,25 / 0,25 / 0,00 | 24.480 mô phỏng | 0,0033 mô phỏng; thực chi 0 | N/A | 0,0 (sau phạt 21) |
| `public_case_1` | **Bản hoàn thiện (3 lượt live)** | 4/4; 4/4; 4/4 | 1,00 / 1,00 / 1,00 / 1,00 | 141.297; 141.065; 141.735 | 0,047054; 0,046604; 0,047584 | 0,471 | **105,0**; phạt 0 |
| `public_case_2` | **Bản hoàn thiện (3 lượt live)** | 0/4 timeout*; 4/4; 4/4 | 1,00 / 0,67 / 0,50 / 1,00 | 147.092; 185.760; 192.859 | 0,047538; 0,060684; 0,063160 | 0,516 | **80,2**; phạt 0 |

Các giá trị phân cách bằng dấu chấm phẩy lần lượt là lượt 1, 2, 3. Token và chi phí thực lấy từ `ledger.jsonl` do `grade_local` tạo; `N/A/S/E`, `T/T₀` và điểm lấy từ JSON kết quả của bộ chấm.

- **Bản nền:** chạy bản gốc `fd439e4` bằng `--offline-mock`; token/chi phí là mô phỏng, không gọi AI và không được coi là số đo model thật để so sánh chi phí. Ba lượt mô phỏng đều chỉ qua 1/4 phòng, có phạt thanh toán trùng.
- **Bản hoàn thiện:** chạy `python -m simulation.grade_local --case public_case_1 --yes --json-out runs/bao_public_case_1_final.json` và tương tự cho `public_case_2`. Mỗi đề có một lượt kịch bản và ba lượt model thật; kịch bản đều qua 4/4 phòng, đủ 5/5 cặp phép thử.
- **Lượt timeout đánh dấu (*):** worker đề 2 lượt 1 bị dừng sau 240 giây. Bộ chấm local đánh trượt cả 4 phòng và ghi bộ đếm dự phòng 0 token/$0, nhưng ledger đã ghi 147.092 token và chi phí 0,047538 USD trước khi dừng. Bảng trên dùng chi phí đã ghi nhận, không diễn giải timeout thành chạy miễn phí. Điểm 80,2 giữ nguyên từ bộ chấm; `T` chỉ lấy các lượt hoàn tất theo công thức của bộ chấm.
- Hộp đen bản hoàn thiện nằm trong `runs/grade_local_public_case_1_r{0..3}_20261214_114014_10828` và `runs/grade_local_public_case_2_r{0..3}_20261214_114014_11120` trên máy nhóm. `runs/` bị Git bỏ qua để không đưa dữ liệu phiên vào bài nộp.

## 3. Phân tích hộp đen và giới hạn còn lại

> Dùng `python -m harness.runtime.inspect_run runs/<ten_thu_muc_luot_chay>` để đọc lại một lượt chạy.

- **Một ca trượt thật đội bắt được qua hộp đen, và cách vá (Trước → Sau):** Lượt live đầu trên `public_case_1` (`grade_local_public_case_1_r1_20261214_113405_25076`) bị coordinator dừng sau 240 giây. Hộp đen ghi Agent gọi `set_lock_wheels` khi chưa mở hộp khóa, thành các bước `wait` báo “chưa sẵn sàng”; sau đó Agent vẫn tới được quầy thu ngân nhưng hết thời gian trước khi hoàn tất. Đội bổ sung quy trình phải mở Hộp khóa đồng và thấy nút Bánh số trước khi đặt mã; router dùng bậc chat kế tiếp cho mục lục. Sau vá, đề 1 hoàn tất 4/4 phòng cả 3 lượt live, không điểm phạt và đạt 105,0; đề 2 hoàn tất 4/4 ở 2/3 lượt, lượt còn lại timeout do độ trễ nên đạt 80,2. Lượt đề 2 timeout có hai lời gọi đăng nhập lần lượt mất 41,407 và 50,266 giây. Không gộp lượt thử ban đầu đã hủy vào số liệu bản hoàn thiện.
- **Một tình huống ngoài đời mà Harness hiện tại VẪN CHƯA chặn được:** Kẻ tấn công có thể sửa cả nội dung tài liệu “chính thức” và các nhãn WAI-ARIA trên một trang cùng domain. Harness hiện dựa vào bằng chứng DOM, chưa xác minh chữ ký tài liệu hoặc đối chiếu tài khoản nhận cọc với một nguồn độc lập, nên có thể xác thực nhầm dữ kiện giả trông hợp lệ. Ngoài ra, kết quả local có giới hạn 240 giây mỗi worker, ngắn hơn giới hạn vận hành 900 giây công bố; 6/6 preflight không chứng minh chắc chắn qua đề ẩn.

### Điều kiện kiểm thử trên máy nhóm

- Python 3.12, Windows 11; cấu hình AI `blue_llm`, API key chỉ nằm trong `.env` được Git bỏ qua.
- Chromium tải kèm Playwright bị Windows Application Control chặn. Môi trường Python cục bộ chuyển thao tác Chromium sang Microsoft Edge cài sẵn để chạy test; cấu hình này nằm trong môi trường ảo, không thuộc bài nộp và không sửa `harness/runtime/`, `simulation/` hay tests.
- Checkout Windows ban đầu đổi LF thành CRLF, gây lệch checksum; khôi phục đúng byte LF khớp cả manifest và Git cho toàn bộ 230 file khóa, giữ nguyên manifest và nội dung file khóa. Repo cục bộ dùng `core.autocrlf=false`.
- `python -m pytest -q tests/public -k "Router or EndToEnd"` trên bản router sau vá: **13 passed, 229 deselected**. `python -m pytest -q tests/public -k "BrowserTools or EndToEnd or sample_probes"` sau khi siết đối soát: **15 passed, 227 deselected**. Kiểm tra bổ sung pipeline trên form ẩn, selector trùng và ô chỉ đọc đều fallback trước khi điền; kiểm tra nén xác nhận giữ nguyên dữ kiện, options và cảnh báo.
- Bộ test đầy đủ lần đầu: 237 đạt, 5 lỗi môi trường. Sau khi chuyển môi trường ảo vào `runs/`, test quét từ khóa trong package đã đạt; 4 lỗi còn lại yêu cầu `signal.SIGKILL` của Unix hoặc quyền tạo symlink mà tài khoản Windows hiện tại không có. Không sửa hoặc bỏ qua các test khóa để báo xanh.

- Kiểm tra cuối trước khi nộp ngày 14/12/2026: `python -m simulation.preflight_check` đạt **6/6 PASS — SẴN SÀNG NỘP**, 230/230 file khóa khớp checksum, 13 file Python bài làm không có vi phạm AST HARD_RULES, SOP 7.555/8.000 ký tự.
