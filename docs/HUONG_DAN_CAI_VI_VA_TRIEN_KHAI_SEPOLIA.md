# Hướng dẫn cài ví và triển khai FinMind Lab lên Sepolia

## 1. Chuẩn bị môi trường dự án

Máy cần có Chrome hoặc trình duyệt hỗ trợ MetaMask, Python 3.11, Node.js và npm.
Phiên bản Node.js 22 được nêu trong hướng dẫn môi trường của dự án.

Mở thư mục **chứa `app.py`, `requirements_win.txt`, `hardhat` và
`START_SEPOLIA.ps1`** trong IDE. Trong bản sao dự án hiện tại, đường dẫn là
`D:\FinMind_Lab_Hardhat_Local\FinMind_Lab_Hardhat_Local`.
Nếu dự án nằm trong một thư mục lồng cùng tên, chọn thư mục bên trong.

Trên máy mới, mở terminal PowerShell của IDE và chạy từng lệnh sau.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements_win.txt
Push-Location hardhat
npm.cmd ci
Pop-Location
```

Nếu máy đã có môi trường hoạt động của dự án, chuyển sang bước cài ví.
Mỗi người cài thư viện trên máy của mình, vì `.venv` và `node_modules` phụ thuộc
môi trường máy. Có thể kiểm tra các công cụ bằng các lệnh sau.

```powershell
node --version
npm.cmd --version
.\.venv\Scripts\python.exe --version
```

## 2. Cài MetaMask và tạo tài khoản thử nghiệm

1. Truy cập trang chính thức của MetaMask, chọn **Get MetaMask** và trình duyệt
   đang dùng. Cài extension từ cửa hàng được trang chính thức chuyển đến.
2. Mở extension, chọn tạo ví mới và hoàn thành quy trình tạo ví trên máy.
3. Tạo hoặc chọn một tài khoản riêng cho thử nghiệm FinMind, chẳng hạn đặt tên
   `FinMind Test` để dễ nhận diện.
4. Với ví sử dụng Secret Recovery Phrase, sao lưu cụm từ khôi phục ngoại tuyến.

Khóa riêng của tài khoản có quyền điều khiển tài khoản đó trên các mạng EVM.
Chọn một tài khoản dành riêng cho thử nghiệm và giữ khóa riêng, mật khẩu, cụm
từ khôi phục trên máy của người sở hữu. [Hướng dẫn cài MetaMask](https://support.metamask.com/getting-started/getting-started-with-metamask/), [bảo vệ thông tin ví](https://support.metamask.com/start/user-guide-secret-recovery-phrase-password-and-private-keys)

## 3. Chọn mạng Ethereum Sepolia trong MetaMask

Mở bộ chọn mạng trong MetaMask, bật **Show test networks** và chọn **Sepolia**.
Nếu đang ở màn hình chỉnh cấu hình Sepolia, đối chiếu với bảng sau rồi lưu.

| Trường | Giá trị |
| --- | --- |
| Network name | Sepolia |
| Default RPC URL | Giữ RPC Sepolia mặc định của MetaMask |
| Chain ID | `11155111` |
| Currency symbol | `SepoliaETH` |
| Block explorer URL | `https://sepolia.etherscan.io` |

Quay về màn hình chính và kiểm tra tên mạng là **Sepolia**. RPC mặc định của
ví dùng cho hoạt động của MetaMask; bước 5 sẽ tạo HTTPS RPC cho chương trình
FinMind. [Hướng dẫn hiển thị testnet](https://support.metamask.com/configure/networks/how-to-view-testnets-in-metamask/)

## 4. Nhận Sepolia ETH để trả phí giao dịch

1. Trong MetaMask, sao chép địa chỉ công khai của tài khoản thử nghiệm. Địa chỉ
   Ethereum có dạng `0x` và tổng cộng 42 ký tự.
2. Mở Google Sepolia Faucet, đăng nhập nếu được yêu cầu và dán địa chỉ nhận.
3. Thực hiện yêu cầu nhận token và đợi ví cập nhật số dư SepoliaETH.
4. Nếu faucet báo giới hạn hoặc chưa đủ điều kiện, chọn faucet khác trong danh
   sách của Ethereum và thực hiện theo điều kiện của dịch vụ đó.

Faucet sử dụng địa chỉ công khai để gửi token đến ví. Lượng ETH thử nghiệm cần
cho triển khai và chơi phụ thuộc phí mạng tại thời điểm gửi giao dịch.
[Google Sepolia Faucet](https://cloud.google.com/application/web3/faucet/ethereum/sepolia), [danh sách faucet Ethereum](https://ethereum.org/developers/docs/networks/)

## 5. Tạo HTTPS RPC trên Alchemy

1. Đăng ký hoặc đăng nhập Alchemy Dashboard.
2. Vào **Apps → Create new app**, đặt tên như `FinMind Lab`.
3. Ở **Choose chains**, chọn **Ethereum**, chọn mạng **Sepolia** rồi tiếp tục.
4. Kích hoạt dịch vụ **Node / RPC** nếu bước tạo app yêu cầu chọn dịch vụ.
5. Mở app, vào **Endpoints** và tìm dòng **Ethereum Sepolia**.
6. Kiểm tra dòng đó có trạng thái **Enabled**, chọn loại **HTTPS** rồi sao chép
   toàn bộ URL bằng biểu tượng sao chép.

URL có cấu trúc như ví dụ sau. Phần cuối là thông tin xác thực API của app.

```text
https://eth-sepolia.g.alchemy.com/v2/<API_KEY_CUA_BAN>
```

Chọn dòng **Ethereum Sepolia** để lấy endpoint cho các hợp đồng của FinMind.
Giữ URL đầy đủ trên máy để nhập vào script ở bước 7.
[Hướng dẫn tạo app và lấy endpoint Alchemy](https://www.alchemy.com/docs/create-an-api-key)

## 6. Lấy private key của tài khoản thử nghiệm

1. Mở MetaMask, nhấn bộ chọn tài khoản ở phía trên.
2. Nhấn dấu **⋮** cạnh tài khoản thử nghiệm → **Account details**.
3. Chọn **Private key**, nhập mật khẩu MetaMask để xác nhận.
4. Nhấn giữ **Hold to reveal Private Key** và sao chép khóa.
5. Nhập khóa trực tiếp vào ô nhập ẩn của script ở bước tiếp theo.

Phân biệt các thông tin để nhập đúng chỗ.

| Thông tin | Hình thức | Công dụng |
| --- | --- | --- |
| Địa chỉ ví | `0x` và 40 ký tự hexadecimal | Nhận token, tra cứu tài khoản |
| Private key | 64 ký tự hexadecimal, có thể thêm `0x` | Ký giao dịch trong chương trình local |
| Secret Recovery Phrase | Một cụm từ khôi phục | Khôi phục ví trong MetaMask |
| HTTPS RPC URL | URL Alchemy đầy đủ | Kết nối chương trình tới Sepolia |

Script FinMind chỉ nhận khóa riêng của một tài khoản ở bước nhập private key.
Khóa riêng được nhập nguyên chuỗi, tránh khoảng trắng hoặc dấu ngoặc kép.
[Hướng dẫn xuất private key của MetaMask](https://support.metamask.com/configure/accounts/how-to-export-an-accounts-private-key/)

## 7. Triển khai hợp đồng và khởi chạy FinMind

Trong terminal PowerShell, tại thư mục chứa `app.py`, chạy lệnh sau.

```powershell
.\START_SEPOLIA.ps1
```

Script sẽ hỏi hai thông tin theo thứ tự.

| Câu hỏi trong terminal | Thông tin cần nhập |
| --- | --- |
| `Sepolia HTTPS RPC URL (hidden)` | Toàn bộ HTTPS URL Ethereum Sepolia từ Alchemy |
| `Dedicated Sepolia wallet private key (hidden)` | Private key của tài khoản thử nghiệm đã có Sepolia ETH |

Dán nội dung rồi nhấn Enter sau mỗi lần nhập. Nội dung được che trên terminal.
Nếu tiến trình terminal đã có các biến môi trường tương ứng, script sử dụng
chúng và có thể bỏ qua câu hỏi.

Script lần lượt kiểm tra chain ID, địa chỉ ví và số dư, rồi triển khai
`FinMindRegistry` và `BeautyContestCommitReveal`. Chờ cả hai giao dịch được xác
nhận. Thông tin triển khai được lưu trong `blockchain/sepolia_deployment.json`.
Sau đó dashboard chạy tại **http://localhost:8502**.

Script giữ RPC và khóa ví trong môi trường của tiến trình local và khôi phục
các biến môi trường ban đầu khi kết thúc. File triển khai chứa địa chỉ, ABI và
mã giao dịch công khai. Ứng dụng ký bằng khóa đã nhập vào script nên các nút
gửi giao dịch trong FinMind sẽ gửi trực tiếp từ tiến trình Python.

Nếu file triển khai Sepolia đã tồn tại và các hợp đồng tương ứng còn trên
mạng, script tái sử dụng các hợp đồng đó. Các thành viên muốn dùng chung hợp
đồng cần dùng cùng file `sepolia_deployment.json`.

Nếu triển khai bị gián đoạn, chạy lại script để tiếp tục theo mã giao dịch đã
lưu. Khi terminal báo dashboard đã chạy, giữ terminal mở trong lúc sử dụng.
Để chọn cổng khác, dùng lệnh sau.

```powershell
.\START_SEPOLIA.ps1 -Port 8503
```

Truy cập `http://localhost:8503` khi dùng cổng 8503. Khi dừng và khởi chạy lại
ứng dụng, thực hiện lại script để cung cấp cấu hình cho tiến trình mới.

## 8. Kiểm thử ghi và kiểm chứng kết quả Mesa

1. Mở dashboard ở cổng script thông báo.
2. Chỉnh số nhà đầu tư, số phiên, ảnh hưởng đám đông và tin tức; bấm
   **Chạy mô phỏng**.
3. Vào **Thí nghiệm đối chứng**, chọn FOMO cho A và B.
4. Ở phần lưu blockchain, chọn kịch bản cần ghi và chọn mạng **Sepolia**.
5. Kiểm tra tài khoản gửi là tài khoản thử nghiệm đã chuẩn bị, đặt tên thí
   nghiệm và nhấn **Ghi hash lên blockchain** một lần.
6. Chờ xác nhận, mở liên kết giao dịch trên Sepolia Etherscan và kiểm tra
   trạng thái **Success**.
7. Nhấn **Kiểm chứng dữ liệu đang hiển thị**. Kết quả cần báo trùng khớp bản ghi.
8. Tải `mesa_experiment.json` bằng nút **Tải dữ liệu JSON để kiểm chứng lại**.
9. Sang **Nhật ký thí nghiệm**, tải JSON vừa lưu lên và nhấn **Kiểm chứng file
   với smart contract**. Kết quả cần trùng ID đã đăng ký.

Giữ nguyên cấu hình và kịch bản từ lúc ghi đến lúc tải JSON. Có thể tạo bản
sao JSON, sửa một giá trị `price` trong `history` rồi tải bản sao lên kiểm
chứng để quan sát thông báo không tìm thấy mã băm tương ứng.

Trên explorer, **Amount = 0 ETH** là lượng ETH chuyển vào hợp đồng bằng 0.
Giao dịch ghi dữ liệu vẫn sử dụng gas; xem **Transaction Fee** ở trang chi tiết
giao dịch để biết phí. Hash khớp xác nhận tính toàn vẹn của dữ liệu đã đăng ký.
Việc đánh giá mô hình cần đối chiếu dữ liệu và phân tích thực nghiệm.

## 9. Kiểm thử trò chơi 2/3 trên Sepolia

1. Vào **Trò chơi 2/3 → Blockchain · Commit–Reveal**, chọn mạng **Sepolia**.
2. Chọn thời hạn cho vòng mới. Để thao tác thủ công lần đầu, có thể đặt Commit
   10 block và Reveal 20 block để có thời gian gửi, chờ và kiểm tra giao dịch.
3. Nhấn **Tạo vòng mới** và ghi nhận mã vòng được tạo.
4. Chọn số 0–100, nhấn **Gửi cam kết bí mật**, đợi xác nhận và tải biên nhận JSON.
5. Bấm **Cập nhật trạng thái** để theo dõi giai đoạn. Khi hiện **ĐANG REVEAL**,
   sử dụng đúng tài khoản, vòng và biên nhận rồi nhấn **Reveal từ biên nhận**.
6. Kiểm tra thông báo Reveal thành công và số lựa chọn đã tiết lộ tăng lên.
7. Sau thời hạn Reveal, nhấn **Chốt vòng và công bố người thắng**.

Thời hạn tính từ block tạo vòng. Thay các ô thời hạn chỉ ảnh hưởng lần tạo
vòng tiếp theo. Sepolia tự tạo block; giao dịch Reveal phải được xác nhận trong
giai đoạn hợp lệ. Thực hiện Reveal ngay khi giai đoạn mở để có thời gian chờ
xác nhận. File biên nhận giữ lựa chọn và salt cần cho bước Reveal.

Để thử nhiều người, mỗi người chạy ứng dụng với tài khoản thử nghiệm riêng
và dùng cùng file triển khai. Mỗi tiến trình ứng dụng hiện dùng một ví ký.
Nếu chạy nhiều tiến trình trên một máy, chọn các cổng khác nhau. Một vòng chỉ
có một người Reveal hợp lệ sẽ tính kết quả cho người đó.

## 10. Xử lý các lỗi thường gặp

| Hiện tượng | Cách kiểm tra và xử lý |
| --- | --- |
| `Invalid private key format` | Lấy private key của tài khoản; kiểm tra đủ 64 ký tự hexadecimal, có thể thêm `0x`. |
| `Preflight failed` | Kiểm tra RPC Ethereum Sepolia, kết nối Internet và số dư Sepolia ETH của địa chỉ ví in trong terminal. |
| `Insufficient funds` | Bổ sung Sepolia ETH cho đúng ví rồi chạy lại script. |
| `Deployment incomplete` | Xem mã giao dịch đã gửi trên explorer, sau đó chạy lại script để tiếp tục. |
| Cổng 8502 đã được dùng | Chạy script với `-Port 8503` và mở đúng cổng mới. |
| Thấy Amount hoặc số dư hợp đồng bằng 0 | Xem trạng thái giao dịch và Transaction Fee; nhật ký lưu hash và siêu dữ liệu. |
| `Already recorded` | Mã băm đã đăng ký; dùng nút kiểm chứng để tìm bản ghi. |
| Reveal hết hạn | Tạo vòng mới với thời hạn đủ thao tác; gửi Reveal ngay khi giai đoạn mở. |
| `Already revealed` | Tài khoản đã Reveal; cập nhật trạng thái và xem giao dịch thành công trước đó. |
| Không chốt được và có 0 lượt Reveal | Vòng chưa có lựa chọn hợp lệ để tính người thắng. Tạo vòng mới và hoàn thành Reveal đúng hạn. |
| Giao dịch đang chờ | Dùng liên kết explorer theo dõi trạng thái trước khi gửi lại. |
| Python báo Application Control chặn DLL | Ghi nhận tên DLL, nhờ quản trị máy kiểm tra chính sách và dùng bản thư viện được môi trường cho phép. |
| PowerShell chặn chạy script | Nhờ quản trị máy kiểm tra quyền thực thi script theo chính sách của máy. |

## 11. Các dấu hiệu đã hoàn tất

- Terminal đã lưu địa chỉ của cả hai hợp đồng với chain ID `11155111`.
- Dashboard kết nối **Sepolia**, hiển thị tài khoản đúng và có liên kết hợp đồng.
- Một giao dịch ghi hash đã thành công trên explorer.
- File JSON gốc kiểm chứng trùng bản ghi.
- Một vòng chơi có Reveal hợp lệ và đã công bố người thắng.

Hướng dẫn được đối chiếu với script và giao diện dự án ngày 29/11/2026.
