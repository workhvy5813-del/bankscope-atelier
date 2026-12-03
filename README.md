# BankScope Atelier | Nhóm 2

Ứng dụng Streamlit với hệ màu xanh ngọc trầm, kem và vàng đồng; tám không gian nghiệp vụ kế thừa BankScope Studio. Bảng tương tác có lựa chọn 5/10/20/50/100 dòng mỗi trang, chuyển trang, cuộn ngang và sắp xếp cột.

## Mở bằng Google Colab (khuyến nghị)
Mở `BankScope_Atelier_Colab.ipynb`, chọn Runtime → Run all. Notebook tự giải nén mã nguồn, dữ liệu, cài thư viện, khởi động Streamlit và tạo liên kết mở web. Giữ phiên Colab chạy. Nếu liên kết proxy không mở, thử chạy lại ô cuối hoặc chạy trên máy theo hướng dẫn dưới đây.

## Mở trên máy tính
Giải nén ZIP. Mở terminal trong thư mục có app.py, rồi chạy:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Truy cập địa chỉ localhost Streamlit in trong terminal (thường http://localhost:8501). Có thể tải CSV/Excel khác tại thanh bên. Tải bản làm việc sau khi sửa nếu muốn lưu thay đổi lâu dài.

## Dữ liệu
`data/banks.csv`: 400 dòng, 80 mã FDIC, 5 năm (2021–2025), 17 cột; trích từ bảng HTML kết quả đã lưu trong ô xuất dữ liệu của `BankScope_Nhom2_Colab_6_phan (1).ipynb` (Phần 4). Tên ba cột được đổi về tên biến gốc. Không tạo số liệu thay thế và chưa xác minh lại trực tuyến FDIC. Đơn vị gốc: nghìn USD, tỷ lệ %. Không đại diện toàn bộ hệ thống ngân hàng Mỹ.

## Tính năng
- Tổng quan theo năm, KPI và thay đổi so với năm trước, biểu đồ và bảng dẫn đầu.
- Hồ sơ & so sánh, tìm tên/mã, lọc năm, A–Z/Z–A, Top-k, tải CSV/Excel.
- Thêm/sửa/xóa, hàng đợi, hoàn tác; mô phỏng tác động gửi/rút tiền.
- Kiểm tra chất lượng, báo lỗi theo dòng/cột, hướng dẫn khắc phục, tính lại NPL/nợ xấu từ cấu phần hợp lệ, sửa thủ công và khôi phục nguồn.

## Kiểm tra
Đã biên dịch cú pháp 3 module Python, xác nhận đủ 400 khóa ngân hàng–năm, chạy audit trên dữ liệu gốc (0 lỗi theo bộ quy tắc hiện tại), thử phát hiện và tính lại NPL sai. Chưa thể chạy giao diện Streamlit trực tiếp trong môi trường tạo tệp vì thiếu thư viện và không cài được từ kho gói. Không có hosting công khai được tạo sẵn.
