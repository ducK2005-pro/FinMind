# Triển khai FinMind lên Sepolia

Người mới có thể làm theo [hướng dẫn cài ví và triển khai Sepolia từng bước](HUONG_DAN_CAI_VI_VA_TRIEN_KHAI_SEPOLIA.md).

Chuẩn bị một ví riêng cho thử nghiệm, Sepolia ETH để trả gas và HTTPS RPC của
Ethereum Sepolia (chain ID 11155111). Script sử dụng khóa riêng để ký giao dịch
trong tiến trình local. Nhập thông tin trực tiếp vào terminal qua ô nhập ẩn.

Từ thư mục chứa `app.py`, chạy trong PowerShell của Antigravity:

```powershell
.\START_SEPOLIA.ps1
```

Script kiểm tra mạng và số dư ví, triển khai `FinMindRegistry` và
`BeautyContestCommitReveal`, rồi mở dịch vụ Streamlit tại
<http://localhost:8502>. Giữ terminal chạy ứng dụng mở.
Nếu cổng đã dùng, chạy `.\START_SEPOLIA.ps1 -Port 8503`.

Sau triển khai, địa chỉ, ABI và mã giao dịch được lưu trong
`blockchain/sepolia_deployment.json`. File này chứa thông tin triển khai công khai.
RPC và khóa riêng được giữ trong môi trường tiến trình, không ghi vào file.
Nếu triển khai gián đoạn, chạy lại script để tiếp tục từ giao dịch đã lưu.

Trong giao diện, chọn **Sepolia** ở mục **Mạng blockchain**. Trang Thí nghiệm đối
chứng có chức năng ghi hash, tải JSON, kiểm chứng và xem liên kết explorer.
Trang Trò chơi 2/3 có chế độ **Blockchain · Commit–Reveal**. Mặc định mỗi giai
đoạn Commit và Reveal kéo dài 60 block; có thể chỉnh trước khi tạo vòng.
Mạng tạo block tự động, dùng **Cập nhật trạng thái** để đọc giai đoạn hiện tại.

Mỗi tiến trình ứng dụng sử dụng một ví ký giao dịch. Để nhiều người chơi thử,
mỗi người chạy ứng dụng với ví riêng, cùng RPC/mạng và cùng file triển khai.
Các tiến trình trên cùng máy cần chọn cổng khác nhau. Giữ biên nhận chứa salt
để Reveal. Khi giao dịch còn chờ xác nhận, kiểm tra explorer trước khi gửi lại.

Có thể chạy ở chế độ chỉ đọc khi tiến trình có `SEPOLIA_RPC_URL` và file triển
khai, nhưng chưa có `DEMO_TESTNET_PRIVATE_KEY`. Giao diện vẫn cho truy vấn và
kiểm chứng, các nút gửi giao dịch sẽ bị khóa.

Hardhat Local vẫn có trong bộ chọn mạng để chạy các bài kiểm thử cục bộ. File
triển khai local và Sepolia được quản lý riêng.
