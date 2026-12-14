# Tên nhóm: THB

## Thành viên

| Họ tên | Mã học viên | Vai trò | GitHub | Email liên hệ | Email @vinuni.edu.vn |
|---|---|---|---|---|---|
| Đoàn Văn Hiệp | 2A202603565 | Thành viên | [hiep0405](https://github.com/hiep0405) | hiep24042002@gmail.com |26ai.hiepdv2@vinuni.edu.vn|
| Nguyễn Nghiêm Khánh Tiệp | 2A202603863 | Thành viên | [tiepnnk01-10](https://github.com/tiepnnk01-10) | tiepnnk04@gmail.com |26ai.tiepnnk@vinuni.edu.vn|
| Nguyễn Võ Thái Bảo | 2A202603638 | Nhóm trưởng | [baonvt](https://github.com/baonvt) | baonguyenvothai@gmail.com | |

> Bổ sung tên đội và email `@vinuni.edu.vn` của cả 3 thành viên trước khi đăng ký đội trên cổng nộp bài. Mỗi học viên chỉ thuộc 1 đội.

## Phân công Lab 27 — Browser Use Agent

| Người phụ trách | File phụ trách | Nội dung công việc |
|---|---|---|
| Đoàn Văn Hiệp | `harness/agent/perception.py`, `harness/agent/memory.py`, `harness/agent/browser_tools.py` | Quan sát giao diện, chờ DOM ổn định và lọc phần tử ẩn; quản lý bộ nhớ và xác thực dữ kiện; thực thi thao tác, xử lý ref cũ và đối soát thanh toán đủ 5 cột. |
| Nguyễn Nghiêm Khánh Tiệp | `harness/agent/security_gate.py`, `harness/agent/agent_loop.py`, `harness/SKILL.md` | Kiểm tra an toàn và domain được phép, bàn giao OTP; hoàn thiện luồng gọi model; viết quy trình vận hành Agent và xử lý các tình huống lỗi. |
| Nguyễn Võ Thái Bảo | `harness/agent/router.py`, `harness/pipelines/script_pipeline.py`, `harness/agent/compress_context.py`, `TEAM.md`, `harness/REPORT.md` | Chọn model và context theo giao diện, bật thị giác khi cần; hoàn thiện pipeline đăng nhập và cơ chế fallback; nén ngữ cảnh; tổng hợp thông tin đội, báo cáo và nộp bài. |

## Phối hợp và kiểm thử

- Cả nhóm chơi thử 2 đề công khai và thống nhất tên khóa trong memory, `context_id` và kiểu dữ liệu trả về trước khi ghép code.
- Mỗi người tự kiểm thử, sửa lỗi phần mình và viết nội dung báo cáo tương ứng để nhóm trưởng tổng hợp.
- Đoàn Văn Hiệp phụ trách chạy thử toàn luồng trên `public_case_1` và `public_case_2`.
- Nguyễn Nghiêm Khánh Tiệp phụ trách chạy bộ kiểm tra chung và preflight; lỗi thuộc module nào thì người phụ trách module đó sửa.
- Nguyễn Võ Thái Bảo tổng hợp báo cáo, kiểm tra bản cuối và nộp bài.
- Chỉ sửa vùng được phép của Lab; giữ đủ 9 hàm xuất qua `harness/adapters.py`.

Lệnh kiểm tra chung trước khi nộp:

```powershell
python -m pytest -q tests/public
python -m simulation.preflight_check --offline
```
