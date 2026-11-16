# Learning Analytics hai luồng: Behavior Personas × Risk Profiles

Mã nguồn, kết quả và sản phẩm của đề tài nghiên cứu khoa học sinh viên
*Phân tích hành vi học tập trên hệ thống LMS bằng kỹ thuật phân cụm kết hợp Learning Analytics nhằm đề xuất lộ trình học tập cá nhân hóa*.

- **Luồng 1 – Behavior Personas (RQ1):** phân cụm hành vi tương tác LMS 5 tuần đầu, loại trừ biến nhân khẩu học.
- **Luồng 2 – Risk Profiles (RQ2):** phân cụm đặc trưng học thuật – kinh tế xã hội, kiểm định Chi-square với kết cục học tập.
- **Tầng hợp nhất (RQ3):** ma trận Persona × Risk và luật IF-THEN cho Dashboard cảnh báo sớm.

Dữ liệu chính là **OULAD** (24.815 lượt đăng ký, mốc cảnh báo ngày 35). Giai đoạn thăm dò dùng xAPI-Edu-Data và UCI 697.

## Kết quả chính (OULAD)

| | Kết quả |
|---|---|
| RQ1 | 3 persona theo cường độ gắn kết (rủi ro 79% → 26%), 3 phong cách học; kiểm tra mô hình null cho thấy cường độ là phổ liên tục, phong cách là cấu trúc thật |
| RQ2 | 5 Risk Profiles; χ²(4) = 3375, p < .001, Cramér's V = 0,37; bỏ lỡ bài đánh giá đầu tiên → 88% rút khóa/trượt |
| RQ3 | Ma trận 15 ô, rủi ro 18%–96%; kết hợp hai luồng nâng AUC từ 0,68 lên 0,74; 7 luật IF-THEN |

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `oulad/` | Pipeline chính RQ1 → RQ3 trên OULAD, phân tích phong cách học, xuất tham số mô hình |
| `streamlit_app/` | Ứng dụng Streamlit + Plotly dùng tham số mô hình thật (`streamlit run app.py`) |
| `demo/` | Dashboard HTML tĩnh, chạy trực tiếp trên trình duyệt |
| `rq1/`, `rq2/`, `rq3/` | Nghiên cứu thăm dò trên xAPI-Edu-Data và UCI 697 |
| `data_validation/` | Báo cáo thẩm định và phản biện dữ liệu |
| `final/` | Sinh báo cáo tổng kết NCKH và bản tóm tắt (Word) |
| `de_tai_du_thi/` | Bộ hồ sơ dự thi: báo cáo tổng kết, tóm tắt, demo |

## Tái lập

Dữ liệu gốc **không** nằm trong repo. Tải về rồi chạy:

```bash
# OULAD: figshare.com/articles/OULAD_Open_University_Learning_Analytics_Dataset/5081998
python oulad/oulad_pipeline.py <thư_mục_OULAD>
python oulad/style_check.py <thư_mục_OULAD>
python oulad/export_model.py <thư_mục_OULAD>

# Giai đoạn thăm dò (xAPI-Edu-Data.csv, UCI 697 data.csv)
bash run_pipeline.sh <xAPI-Edu-Data.csv> <data.csv>
```

Yêu cầu: Python 3.10+, pandas, numpy, scipy, scikit-learn, matplotlib, python-docx, streamlit, plotly. Mọi phân tích dùng seed 42.

## Dữ liệu và giấy phép dữ liệu

- OULAD: Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. *Scientific Data, 4*, 170171. CC-BY 4.0.
- UCI 697: Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting student dropout and academic success. *Data, 7*(11), 146. CC-BY 4.0.
- xAPI-Edu-Data: Amrieh, E. A., Hamtini, T., & Aljarah, I. (2016). *International Journal of Database Theory and Application, 9*(8), 119–136.
