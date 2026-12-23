# Dàn ý chỉnh theo hướng tiền tệ (Eurasian Economic Review)

Câu hỏi của bài: **dữ liệu công ty có cho ta thấy đúng việc thắt chặt tiền tệ ở Thổ Nhĩ Kỳ
truyền tới doanh nghiệp không?** Trả lời: chưa sửa đơn vị giá thì không.
Số lấy từ `results/units/*.csv`. Phần có dấu (*) cần tự viết.

## 1. Mở đầu
- Lãi suất chính sách: 8,5% (giữa 2023) lên 50% (3/2024).
- Ai nghiên cứu giai đoạn này đều dùng số liệu công ty, và số liệu đó trộn nhiều mức giá.
- Ba con số cần nêu ngay:
  - Chi phí vay 2022-2024: tăng 10,1 điểm; dữ liệu chưa sửa chỉ cho 7,0 (thấp đi 31%).
  - Nợ thực trung vị 2022: tưởng tăng 34,3%, thực ra giảm 11,3%.
  - Hồi quy có firm/year effects: lệch tối đa 0,011, nhưng tới 0,46 khi nhóm xử lý trùng với
    nhóm không điều chỉnh.

## 2. Tài liệu
- Đưa mục 2.3 (truyền dẫn tiền tệ) lên đầu. Mục 2.1 (kế toán lạm phát) rút ngắn.

## 3-4. Phương pháp và dữ liệu
- Giữ nguyên. Điền tên công cụ AI ở mục "Use of generative AI".

## 5. Bằng chứng (*)
| Ý | Số |
|---|---|
| Trước 2022 không có vấn đề | tỷ số = 1 ở 96,2-97,8% công ty (2017-2021) |
| 2022 đổi đơn vị | 69,5% công ty cùng có 2,707; CPI 12/2023 trên 12/2021 = 2,7067 |
| Khớp với một tỷ số CPI | 484/550 = 88%; ngẫu nhiên khoảng 1,5% |
| So với báo cáo công ty | 9 số liệu 2022 của 4 công ty đều khớp |
| So hai nguồn, 2025 | 94,0% công ty đúng tỷ lệ dự đoán; 0% bằng 1 |
| Argentina | 2,178 (2023), 1,315 (2024): khớp CPI |
| Ba Lan (đối chứng) | 92,2-98,9% bằng 1 |

- Phải nói rõ: với nhóm có điều chỉnh, hai nguồn khớp nhau ở 2022-2024 không chứng minh được
  nhiều, vì cả hai thường lấy từ cùng một báo cáo.

## 6. Hậu quả (*)
Đổi thứ tự: chi phí vay trước, rồi tăng trưởng nợ, rồi hồi quy, cuối cùng là đòn bẩy.

**6.1 Chi phí vay (%)**
| Năm | Chưa sửa | Đã sửa | Lãi suất chính sách TB |
|---|---|---|---|
| 2022 | 21,9 | 16,4 | 12,6 |
| 2023 | 24,1 | 20,9 | 20,7 |
| 2024 | 26,8 | 24,1 | 49,0 |
| 2025 | 24,8 | 23,8 | 42,8 |

- 287 công ty có đủ hai năm: 15,4 lên 25,5 (đã sửa); 20,5 lên 27,5 (chưa sửa).
- Mỗi điểm lãi suất chính sách đi cùng 28 cent (đã sửa) và 19 cent (chưa sửa). Chỉ là mô tả,
  không phải quan hệ nhân quả.
- Tùy cách cắt giá trị cao, mức thấp đi là 29-42%.
- Việt Nam làm mốc: tương quan với lãi suất cho vay là 0,98 (mức) và 0,87 (thay đổi).

**6.2 Nợ thực trung vị (%)**
| | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Cách thường làm | +34,3 | -19,9 | -9,7 | -3,6 |
| Đơn vị nhất quán | -11,3 | -10,3 | -5,1 | +11,1 |

- Ý chính: cách thường làm tạo ra một đợt "bùng nổ tín dụng" giả ở 2022 rồi "sụt giảm" giả đúng
  lúc bắt đầu thắt chặt.

**6.3 Hồi quy**
- 5 đặc điểm thông thường: lệch từ 0,001 đến 0,011.
- 34 công ty không điều chỉnh, tổng tài sản: -0,292 (p = 0,012) khi chưa sửa; -0,080 (p = 0,498)
  khi đã sửa.
- Riêng 2022: -0,636 so với -0,176, tức 0,460 là do đơn vị. Nhóm này đã khác từ trước 2022.

**6.4 Đòn bẩy**
- Trung vị 0,21 (2021), 0,15 (2022), 0,12 (2023). So với 34 công ty kia: -2,8 điểm, s.e. 2,9.
  Không kết luận được.

## 7. Hai hạn chế khác (*)
- "Financial expenses" gấp 1,8-3,2 lần lãi vay (trung vị).
- 2016-2021: hệ số nợ ngoại tệ x mất giá là 0,221 (s.e. 0,037).
- Phải nêu: phần chênh lệch lại lớn hơn ở công ty không có nợ ngoại tệ (4,7% so với 1,6% tài sản).
- Độ tin cậy split-half: Việt Nam 0,04, Thổ Nhĩ Kỳ 0,05. Mô phỏng cho 0,08 và 0,06, nên dữ liệu
  năm quá nhiễu để kết luận.

## 8-9. Thảo luận và kết luận (*)
Câu hỏi để tự trả lời:
1. Kết quả này đổi cách hiểu về truyền dẫn tiền tệ ở Thổ Nhĩ Kỳ thế nào?
2. Nghiên cứu nào đã dùng dữ liệu 2022 trở đi và có thể bị ảnh hưởng?
3. Ngân hàng trung ương và nhà cung cấp dữ liệu nên làm gì?
4. Hạn chế: chỉ kiểm tra 5 công ty với báo cáo, hai nguồn dữ liệu, 12-31% chưa giải mã được,
   chỉ có công ty còn niêm yết đến 2026.
