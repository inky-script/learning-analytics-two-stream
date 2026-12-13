---
title: Radar Canh bao Hoc tap
sdk: streamlit
app_file: app.py
pinned: false
license: cc-by-4.0
---

# Radar Cảnh báo Học tập

Demo Streamlit cho đề tài *Phân tích hành vi học tập trên hệ thống LMS bằng kỹ thuật phân cụm kết hợp Learning Analytics nhằm đề xuất lộ trình học tập cá nhân hóa*.

Ứng dụng phân loại một sinh viên theo hai luồng, dùng đúng tham số mô hình huấn luyện trên 24.815 lượt đăng ký OULAD (mốc cảnh báo: ngày 35):

- **Behavior Persona (RQ1):** log(1 + số click) theo 4 nhóm hoạt động, số ngày hoạt động, click trước khai giảng → z-score theo lớp học phần → centroid K-Means gần nhất.
- **Risk Profile (RQ2):** IMD, trình độ, số lần học lại, tín chỉ, ngày đăng ký, điểm và tỷ lệ nộp bài đánh giá sớm → z-score toàn mẫu → centroid gần nhất.
- **Luật can thiệp (RQ3):** ô Persona × Risk → tỷ lệ rút khóa/trượt thực tế → mức ưu tiên → luật IF-THEN và hành động cho sinh viên, giảng viên, cố vấn học tập.

## Các trang của Dashboard

1. **Tổng quan** – ma trận Persona × Hồ sơ rủi ro, kết cục học tập, thẻ cảnh báo; lọc theo học phần hoặc lớp học phần; so sánh 19 lớp.
2. **Phân tích cá nhân** – nhập dữ liệu 5 tuần đầu của một sinh viên (hoặc chọn hồ sơ mẫu) → persona, hồ sơ rủi ro, mức ưu tiên, luật IF-THEN, **lộ trình học tập 4 tuần** (tuần 6–9: mục tiêu nhịp học tăng dần tới trung vị lớp, nhiệm vụ theo persona – hồ sơ rủi ro – phong cách học, điểm kiểm tra và quy tắc leo thang), hành động cho sinh viên / giảng viên / cố vấn, **kịch bản cải thiện** và **phiếu tư vấn** tải về được.
3. **Danh sách cảnh báo cả lớp** – phân loại hàng loạt từ tệp CSV (có tệp mẫu) hoặc lớp mẫu thật BBB 2014J (150 sinh viên OULAD, mã đã ẩn); lọc theo mức ưu tiên, tải danh sách; đối chiếu với kết cục thực tế.
4. **Thư viện luật** – toàn bộ 15 luật can thiệp kèm tỷ lệ rủi ro quan sát và các luật điều chỉnh.
5. **Phương pháp và độ tin cậy** – chọn k, kiểm tra mô hình null, AUC, kiểm định, kiểm toán công bằng, hạn chế.

## Cập nhật ứng dụng

`app.py` được sinh tự động: sửa `app_template.py`, rồi chạy `python export_demo_data.py <thư_mục_OULAD>` (nếu cần cập nhật số liệu) và `python build_app.py`.

## Chạy trên máy

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Đưa lên Hugging Face Spaces

Tạo một Space mới với SDK là Streamlit, rồi tải lên ba tệp `app.py`, `requirements.txt`, `README.md` (giữ nguyên phần đầu `---` của tệp này).

Dữ liệu huấn luyện: Open University Learning Analytics Dataset (Kuzilek, Hlosta & Zdrahal, 2017), giấy phép CC-BY 4.0. Ứng dụng chứa tham số mô hình, số liệu tổng hợp và 150 dòng dữ liệu của lớp mẫu BBB 2014J lấy từ OULAD (đã ẩn danh sẵn; mã sinh viên được thay bằng SV001…; không có biến nhân khẩu học).
