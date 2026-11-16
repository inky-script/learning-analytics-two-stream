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

## Chạy trên máy

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Đưa lên Hugging Face Spaces

Tạo một Space mới với SDK là Streamlit, rồi tải lên ba tệp `app.py`, `requirements.txt`, `README.md` (giữ nguyên phần đầu `---` của tệp này).

Dữ liệu huấn luyện: Open University Learning Analytics Dataset (Kuzilek, Hlosta & Zdrahal, 2017), giấy phép CC-BY 4.0. Ứng dụng không chứa dữ liệu cá nhân, chỉ chứa tham số mô hình đã tổng hợp.
