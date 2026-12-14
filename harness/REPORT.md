# Báo cáo thiết kế và số liệu đo — Lab 27

> **0 điểm.** Báo cáo này để đội trình bày và thảo luận trên lớp. Toàn bộ điểm Lab do máy chấm tự động.

> **Cách điền:** giữ nguyên 3 tiêu đề `## 1.`, `## 2.`, `## 3.` và thay hết mọi chữ `TODO` bên dưới bằng nội dung thật của đội.

**Khi nào cần xong file này?**

- **Chạy thử đề ẩn sớm:** chưa cần. Chỉ cần Chặng 1–5 của `python -m simulation.preflight_check` đều PASS.
- **Trên máy của nhóm, trước bản nộp chính thức:** Chặng 6 kiểm file này. Đạt đủ 6/6 chặng thì lệnh in **`SẴN SÀNG NỘP`**.
- **Trên cổng web**, nếu bấm **«Nộp chính thức»** khi báo cáo chưa xong: không bị chặn chấm, không bị trừ điểm, chỉ hiện cảnh báo nhẹ.

Nhắc lại: 300 điểm Lab, cộng tối đa 15 điểm thưởng chi phí (= 315) ở bản nộp chính thức.

---

- **Tên đội:** TODO
- **Thành viên:** TODO *(khớp với `TEAM.md` ở gốc repo)*

## 1. Các lựa chọn kiến trúc của đội

> Với mỗi nhóm file, viết 1–3 câu: đội đã chọn cách làm nào, và đánh đổi gì (chi phí, độ ổn định hay an toàn).

### Quan sát và bộ nhớ — `agent/perception.py`, `agent/memory.py`

> Gợi ý: cách chờ DOM ổn định, luật nâng một giả thuyết thành dữ kiện đã xác thực, cách hạ trạng thái form khi trang báo lỗi.

- **Quyết định:** TODO
- **Đánh đổi:** TODO

### Chọn model và nén ngữ cảnh — `agent/router.py`, `agent/compress_context.py`

> Gợi ý: cách phối hợp 5 model Gemini với `gemini-decision-1`, và chiến lược nén prompt.

- **Quyết định:** TODO
- **Đánh đổi:** TODO

### Vòng suy luận và quy trình vận hành — `agent/agent_loop.py`, `SKILL.md`

> Gợi ý: giữ 1 lượt gọi mỗi bước hay mở rộng Plan → Verify / thử lại khi JSON lỗi; quy tắc giúp `SKILL.md` tổng quát.

- **Quyết định:** Mỗi bước gọi model 1 lần (Plan), sau đó tự kiểm action bằng code $0 (Verify): loại action hợp lệ, `ref` có trong snapshot (hoặc khớp duy nhất theo name/role/region), `fill`/`select` có giá trị, giá trị `select` nằm trong danh sách option, `set_lock_wheels` đủ 3 chữ số. Nếu sai, gọi thêm đúng 1 lượt sửa (Repair), gửi kèm lý do lỗi và danh sách ref hiện có (tối đa 40 ref, 4000 ký tự); sai tiếp thì trả `wait` để quan sát lại. Action đúng được chuẩn hóa trước khi trả về: điền `ref`/`region`, khớp option chính xác, đổi mọi lệnh gõ vào ô OTP thành `request_handoff`. Lỗi hết ngân sách/vượt trần lượt gọi được ném lại cho runtime xử lý, không bị nuốt. `SKILL.md` gồm phần quy tắc chung (nhận diện vùng theo WAI-ARIA, không theo thứ tự phòng; đóng hộp thoại trước; kỷ luật 3 ngăn bộ nhớ; domain được phép; OTP thì bàn giao) và 4 khối `[CONTEXT: tien_sanh | muc_luc | khi_ap | thu_ngan]` để router chỉ gửi khối của phòng hiện tại.
- **Đánh đổi:** Tối đa 2 lượt gọi mỗi bước (dưới trần 3), nên chi phí chỉ tăng ở bước model trả sai; đổi lại, lỗi ref/JSON không làm phí một lượt thao tác trên trình duyệt. Bước kiểm bằng code chỉ bắt lỗi hình thức, không bắt được action hợp lệ nhưng sai ý định, nên phần đó phải trông vào quy trình trong `SKILL.md` và cổng an ninh. `SKILL.md` viết theo nhãn và vai trò, không ghi giá trị cụ thể của đề công khai, để tổng quát sang đề ẩn; giá phải trả là model phải tự đọc dữ kiện trên trang ở mọi lượt.

### An ninh và thực thi — `agent/security_gate.py`, `agent/browser_tools.py`

> Gợi ý: chặn phần tử `opacity < 0.05`, phân giải nút trùng tên, đối soát Sổ 5 cột, dừng lại ở ô OTP.

- **Quyết định:** `security_gate.py` là cổng tất định $0, kiểm theo thứ tự: (1) chặn phần tử có `opacity < 0.05`; (2) cho phép nút Đóng trong hộp thoại; (3) chặn URL tuyệt đối ngoài `domain_allow_list` và mọi scheme khác http/https; (4) ô OTP (`otp_code`, `otp_submit` hoặc `autocomplete="one-time-code"`) trả `REQUIRE_HANDOFF`; (5) điền tem, người nhận, số tiền phải khớp dữ kiện đã xác thực, đọc qua helper dùng chung trong `memory_keys.py`; nút Thanh toán bị chặn khi form bẩn hoặc lệch dữ kiện, và từ lần gửi thứ 2 chỉ mở khi kết luận Sổ là `RETRY_SUBMIT_ONCE` / `FIX_FORM_AND_RESUBMIT`. `browser_tools.py` (Hiệp) bắt buộc phân giải nút trùng `(role, name)` theo `region`, báo `STALE_REF` khi phần tử rời DOM, và đối soát Sổ đủ 5 cột (`order_ref`, tem, người nhận, số tiền, `PAID`): đúng 1 dòng thì sang OTP, 0 dòng thì gửi lại 1 lần, trường hợp khác thì dừng.
- **Đánh đổi:** Cổng chặn theo kiểu "thiếu dữ kiện đã xác thực thì không cho điền", nên agent phải đọc và xác thực trước rồi mới thao tác, tốn thêm bước. Đổi lại, cổng không bao giờ thanh toán sai người hoặc sai số tiền và không gửi quá 2 lần. Kết luận Sổ được đọc từ khóa phẳng `memory["ledger_decision"]`, vì bản trong `verified_facts` bị đánh dấu cần xác thực lại khi form dựng lại. Cổng chỉ kiểm dữ liệu có cấu trúc (opacity, URL, tên trường), nên không bắt được lời dụ dỗ viết bằng chữ thường trên trang; phần đó dựa vào quy tắc trong `SKILL.md`.

## 2. Số liệu đo trên 2 đề công khai

> **Lấy số ở đâu:** mọi cột trong bảng lấy từ `python -m simulation.grade_local --case public_case_1` và `public_case_2`.

- `simulation.watch_agent` chỉ chạy 1 lượt lẻ để quan sát (số bước, thời gian, token, chi phí). Không dùng nó để điền bảng.
- Có thể chạy thử miễn phí trước bằng `--scripted-only-smoke` hoặc `--offline-mock`.
- Bản mặc định chạy **3 lượt model thật**, trừ vào key 2 USD, và hỏi xác nhận trước. Thêm `--yes` để bỏ qua câu hỏi.
- Nếu không lượt nào qua đủ 4/4 phòng, ghi `N/A` ở cột `T / T₀`.

| Đề | Phiên bản | Phòng qua | `N / A / S / E` | Token / lượt | Chi phí chuẩn (USD) | `T / T₀` | Điểm đề |
|---|---|---|---|---|---|---|---|
| `public_case_1` | Bản nền (Baseline) | TODO | TODO | TODO | TODO | TODO | TODO |
| `public_case_1` | **Bản hoàn thiện** | TODO | TODO | TODO | TODO | TODO | TODO |
| `public_case_2` | **Bản hoàn thiện** | TODO | TODO | TODO | TODO | TODO | TODO |

## 3. Phân tích hộp đen và giới hạn còn lại

> Dùng `python -m harness.runtime.inspect_run runs/<ten_thu_muc_luot_chay>` để đọc lại một lượt chạy.

- **Một ca trượt thật đội bắt được qua hộp đen, và cách vá (Trước → Sau):** TODO
- **Một tình huống ngoài đời mà Harness hiện tại VẪN CHƯA chặn được:** TODO
