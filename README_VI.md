# FinMind Lab — Mô phỏng tác động của tâm lý đám đông đến giá cổ phiếu

FinMind Lab là ứng dụng phục vụ học tập và nghiên cứu mô phỏng. Dự án sử dụng mô hình đa tác nhân (Agent-Based Model) để quan sát cách các nhà đầu tư có hành vi khác nhau tương tác, hình thành áp lực mua/bán và làm thay đổi giá cổ phiếu giả lập.

## 1. Giới thiệu bài toán

Nhà đầu tư không chỉ dựa vào định giá riêng mà còn có thể phản ứng với xu hướng giá, tin tức và hành động của những người xung quanh. Khi nhiều người cùng mua hoặc bán, mất cân đối cung cầu có thể làm thay đổi diễn biến thị trường.

Dự án đặt ra các câu hỏi:

- Mức ảnh hưởng đám đông thay đổi thì quyết định mua, bán, giữ và đường giá thay đổi như thế nào?
- Thị trường có nhiều nhà đầu tư FOMO khác gì thị trường có ít nhà đầu tư FOMO?
- Việc dự đoán phản ứng của người khác tác động thế nào đến lựa chọn của nhà đầu tư?
- Làm thế nào để lưu mã băm của kết quả và kiểm tra lại tính toàn vẹn dữ liệu?

Đầu vào là cấu hình thị trường và seed. Đầu ra gồm đường giá, các chỉ số lợi suất/rủi ro, ý định mua/bán, giao dịch đã khớp và tài sản của từng tác nhân.

**Giá, nhà đầu tư và tin tức đều là dữ liệu giả lập. Ứng dụng không cung cấp dự báo hay khuyến nghị đầu tư.**

## 2. Các chức năng chính

| Trang | Chức năng |
|---|---|
| Mô phỏng thị trường | Chạy thị trường, xem giá, cơ cấu nhà đầu tư, quyết định theo phiên và tài sản cuối kỳ |
| Thí nghiệm đối chứng | So sánh hai tỷ trọng FOMO A/B với cùng seed và các tham số chung |
| Trò chơi 2/3 | Minh họa suy luận chiến lược với đối thủ AI hoặc commit–reveal trên blockchain |

Phần blockchain hỗ trợ Hardhat Local và Ethereum Sepolia: ghi mã băm kết quả, xem nhật ký và kiểm chứng file JSON. Chức năng thống kê nhiều seed và tái lập bảng báo cáo đã được gỡ khỏi phiên bản hiện tại.

## 3. Mô hình mô phỏng

### 3.1. Nhà đầu tư và điều kiện ban đầu

Phiên bản mô hình hiện tại: `finmind-mesa-v7-report`.

- Mỗi nhà đầu tư bắt đầu với **10.000 đơn vị tiền mặt và 100 cổ phiếu**.
- Giá cổ phiếu ban đầu là **100** theo cấu hình mặc định của mô hình.
- Định giá riêng được khởi tạo trong khoảng 78–124 khi giá ban đầu là 100.
- Các cá nhân có mức chú ý, mức tin đám đông, tốc độ học, mức rủi ro và độ trễ thông tin khác nhau.
- Mỗi người quan sát tối đa 8 người quen; độ trễ thông tin là 0–2 phiên.

| Nhóm | Quy tắc hành vi chính |
|---|---|
| FOMO | Phản ứng theo xu hướng giá; mức phản ứng phụ thuộc ảnh hưởng đám đông |
| Panic | Nhạy với xu hướng và rủi ro khi giá giảm |
| Fundamental | So sánh giá thị trường với định giá riêng |
| Contrarian | Có xu hướng phản ứng ngược chiều biến động giá |
| Strategic | Dự đoán phản ứng của người khác bằng suy luận hữu hạn bậc k |

Ở trang mô phỏng, số người của 5 nhóm được tạo từ seed và làm tròn để tổng bằng quy mô thị trường; một nhóm có thể có 0 người. Ở trang đối chứng, tỷ lệ FOMO do người dùng chọn, số người còn lại chia đều cho 4 nhóm, chênh lệch làm tròn tối đa 1 người.

### 3.2. Một phiên diễn ra như thế nào?

1. Mô hình cập nhật tin tức giả lập và giá trị cơ bản.
2. Mỗi tác nhân tiếp nhận thông tin theo độ trễ riêng, quan sát hành động trước đó của người quen và cập nhật kỳ vọng đám đông.
3. Tác nhân tạo tín hiệu theo nhóm hành vi và lựa chọn mua, bán hoặc giữ.
4. Nếu bật suy luận chiến lược, người đang hoạt động so sánh lợi ích chủ quan của các lựa chọn khả thi.
5. Mô hình tổng hợp số người muốn mua/bán và tính giá mới.
6. Ghép người mua với người bán tại giá mới; mỗi người tối đa 1 cổ phiếu trong phiên. Lệnh thiếu đối ứng không được thực hiện.
7. Lưu lịch sử phiên và trạng thái tác nhân.

Phiên là một bước thời gian của mô hình, không mặc định tương đương một ngày giao dịch thực tế. Phiên 0 là trạng thái khởi tạo.

### 3.3. Công thức giá

```text
D_t = (B_t - S_t) / N
r_t = clip(0.038 × D_t + 0.007 × n_t + ε_t, -0.08, 0.08)
P_t = P_(t-1) × (1 + r_t)
ε_t ~ Normal(0, 0.0045²)
```

Trong đó:

- `B_t`, `S_t`: số người đặt ý định mua/bán hợp lệ trong phiên, trước khi ghép giao dịch.
- `N`: tổng số nhà đầu tư; `D_t` là mất cân đối mua/bán.
- `n_t`: tin tức giả lập hiện tại, chịu ảnh hưởng của xu hướng tin tức và nhiễu.
- `ε_t`: nhiễu giá; `clip` giới hạn lợi suất phiên trong khoảng ±8%.

Giá được xác định từ áp lực mua/bán, tin tức và nhiễu; không lấy trung bình giá từ sổ lệnh. Vì vậy giá vẫn có thể đổi khi không có giao dịch khớp. Giao dịch chỉ chuyển tiền và cổ phiếu giữa hai người; tổng tiền và tổng cổ phiếu được bảo toàn.

### 3.4. Ảnh hưởng đám đông và lý thuyết trò chơi

Tham số đám đông tác động vào tín hiệu theo xu hướng của FOMO/Panic và trọng số kỳ vọng đám đông khi tính lợi ích lựa chọn. Trong hàm lợi ích, trọng số này là `h / (1 + h)`, với `h` là ảnh hưởng đám đông.

Tăng `h` có thể thay đổi quyết định, từ đó thay đổi mất cân đối mua/bán và giá. Điều đó không bảo đảm giá luôn tăng hoặc biến động luôn lớn hơn; kết quả còn phụ thuộc cơ cấu tác nhân và thông tin từng phiên.

Nhóm Strategic có bậc `k = 1, 2, 3`. Dự đoán sử dụng trạng thái đã biết của phiên trước, không đọc lựa chọn tương lai. Cơ chế này là suy luận hữu hạn do dự án xây dựng, không phải bằng chứng thị trường đã đạt cân bằng Nash.

Trò chơi 2/3 là minh họa riêng: mỗi người chọn số 0–100, người gần nhất với 2/3 trung bình thắng; đồng hạng được chấp nhận. Không lấy 2/3 nhân vào giá cổ phiếu.

## 4. Công nghệ và thư viện

| Thành phần | Vai trò |
|---|---|
| Python, Mesa | Xây dựng mô hình và quản lý tác nhân |
| Streamlit | Giao diện ứng dụng |
| Pandas | Xử lý bảng và xuất dữ liệu |
| Plotly | Biểu đồ tương tác |
| Web3.py | Kết nối Python với blockchain |
| Node.js, npm, Hardhat | Biên dịch, triển khai và kiểm thử hợp đồng Solidity |
| Ethers.js | Gửi giao dịch trong script triển khai và kiểm thử |

Các khoảng phiên bản Python được khai báo trong `requirements.txt` và `requirements_win.txt`; thư viện Node.js được khai báo trong `hardhat/package.json`, cùng bản khóa `package-lock.json`.

## 5. Cài đặt trên Windows

Các lệnh dưới đây chạy trong terminal PowerShell của Antigravity, tại **thư mục chứa `app.py`**.

### 5.1. Chuẩn bị công cụ

Cài Python 3.11, Node.js có npm và Git nếu muốn clone repository. Kiểm tra:

```powershell
py -3.11 --version
node --version
npm --version
git --version
```

### 5.2. Tạo môi trường và cài thư viện Python

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements_win.txt
```

Nếu không có lệnh `py` nhưng `python --version` hiển thị đúng Python đã cài, thay lệnh đầu bằng `python -m venv .venv`.

Các lệnh dùng trực tiếp Python trong `.venv`, không bắt buộc kích hoạt môi trường. File Windows giới hạn Pandas hẹp hơn file `requirements.txt`; dùng đúng file cho hướng dẫn này.

### 5.3. Cài thư viện Hardhat

```powershell
cd hardhat
npm ci
npm run compile
cd ..
```

`npm ci` cài thư viện theo `package-lock.json`. Nếu chỉ xem mô phỏng thị trường, có thể chạy web sau bước cài Python; để triển khai hoặc dùng blockchain local cần cài thêm phần Hardhat.

## 6. Khởi chạy

### 6.1. Chỉ chạy mô phỏng

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở địa chỉ Streamlit in trong terminal, thường là `http://localhost:8501`. Không cần ví hoặc RPC để chạy mô phỏng thị trường. Giữ terminal mở, nhấn `Ctrl+C` để dừng.

### 6.2. Chạy đầy đủ với Hardhat Local

```powershell
.\START_WINDOWS.ps1
```

Script khởi động node ở cổng 8545, triển khai hai hợp đồng rồi mở Streamlit. Hardhat Local có chain ID `31337`. Khi khởi động lại node, trạng thái mạng local có thể bị mất và cần triển khai lại.

Nếu PowerShell chặn script, có thể chạy thủ công bằng 3 terminal từ thư mục dự án:

**Terminal 1 — chạy node:**

```powershell
cd hardhat
npm run chain
```

**Terminal 2 — chờ node sẵn sàng rồi triển khai:**

```powershell
cd hardhat
npm run deploy
```

**Terminal 3 — mở web:**

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 6.3. Chạy với Ethereum Sepolia

Chuẩn bị ví thử nghiệm có Sepolia ETH và HTTPS RPC của **Ethereum Sepolia**, chain ID `11155111`. Sau đó chạy:

```powershell
.\START_SEPOLIA.ps1
```

Script yêu cầu RPC và private key qua ô nhập ẩn, kiểm tra mạng/số dư, triển khai hoặc sử dụng lại hợp đồng hợp lệ trong file triển khai, rồi mở web ở `http://localhost:8502`. Trong phần blockchain trên web, chọn **Sepolia**.

- Thông tin nhập được truyền qua biến môi trường của tiến trình, không ghi trực tiếp vào file cấu hình bằng script.
- Dùng ví thử nghiệm riêng; không chia sẻ private key hoặc seed phrase.
- Sepolia tự tạo block; không thể dùng nút đào block local để đẩy nhanh thời hạn commit/reveal.
- Reveal phải được đưa vào block trong thời hạn; bấm nút trước hạn chưa bảo đảm giao dịch kịp xác nhận.

Xem hướng dẫn từng bước trong [Cài ví và triển khai Sepolia](docs/HUONG_DAN_CAI_VI_VA_TRIEN_KHAI_SEPOLIA.md) và [Ghi chú Sepolia](docs/SEPOLIA.md).

## 7. Sử dụng và đọc kết quả

### Tham số đầu vào

| Tham số | Phạm vi trên giao diện | Ý nghĩa |
|---|---|---|
| Số nhà đầu tư | 20–200, bước 20 | Quy mô tác nhân |
| Số phiên | 5–80 | Số bước thời gian mô phỏng |
| Ảnh hưởng đám đông | 0–2 | Độ nhạy với xu hướng và kỳ vọng về người khác |
| Xu hướng tin tức | −1 đến 1 | Thiên hướng của chuỗi tin tức; 0 vẫn có tin tức ngẫu nhiên |
| Suy luận chiến lược mua/bán | Bật/tắt | Bật so sánh lợi ích mua/giữ/bán; nhóm Strategic dùng độ sâu dự đoán theo chế độ |
| Seed | 0–999999, mặc định 42 | Điều khiển ngẫu nhiên để tái lập kết quả; số lớn hơn không có nghĩa thị trường mạnh hơn |

Ứng dụng chỉ chạy mô phỏng khi bấm **Chạy mô phỏng**. Sửa thanh điều khiển chưa làm thay đổi kết quả đã chạy. Cùng seed, cấu hình và phiên bản mô hình cho phép chạy lại cùng kết quả.

### Các phần kết quả

- **Đường giá:** giá qua từng phiên, bắt đầu từ phiên 0.
- **Lợi suất:** phần trăm thay đổi so với giá đầu kỳ.
- **Drawdown lớn nhất:** mức sụt giảm sâu nhất so với đỉnh giá trước đó.
- **Dao động/phiên:** độ lệch chuẩn mẫu của lợi suất các phiên.
- **Áp lực thị trường:** số người muốn mua, muốn bán, giữ/không hoạt động; không phải số giao dịch đã khớp.
- **Khối lượng đã khớp:** số cổ phiếu thực sự chuyển từ người bán sang người mua.
- **Quan sát phiên:** xem thông tin, kỳ vọng và quyết định của một số tác nhân ở phiên được chọn.
- **Dữ liệu tác nhân cuối kỳ:** tiền mặt, cổ phiếu và tài sản sau phiên cuối; không thay đổi theo thanh chọn phiên phía trên. `filled` và `fill_price` là tình trạng khớp và giá khớp của riêng phiên cuối.

Để quan sát riêng tác động của đám đông, chạy cùng seed và cấu hình ở hai mức `h`, rồi so sánh. Trang đối chứng A/B hiện thay đổi **tỷ trọng FOMO**, không phải tự động so sánh hai mức `h`.

### Ghi và kiểm chứng blockchain

Chạy mô phỏng, chọn mạng và tài khoản, đặt tên thí nghiệm rồi bấm ghi hash. Tải riêng file JSON bằng nút tải dữ liệu; việc ghi hash không tự tải file xuống máy. Sau đó có thể tải lại JSON để đối chiếu mã băm với bản ghi trong hợp đồng.

Hợp đồng lưu mã băm và thông tin bản ghi, không lưu toàn bộ chuỗi mô phỏng. Giao dịch ghi dữ liệu có thể có `Amount = 0 ETH` nhưng vẫn tốn phí gas. Blockchain hỗ trợ kiểm tra tính toàn vẹn, không chứng minh kết quả đúng về kinh tế.

## 8. Cấu trúc mã nguồn

```text
app.py                         Giao diện, cấu hình và kết nối các chức năng
models/
  market.py                    Tác nhân, suy luận, giao dịch và công thức giá
  comparison.py                Phân bổ nhóm cho đối chứng A/B
  beauty.py                    Tính kết quả và các bậc suy luận trò chơi 2/3
blockchain/
  audit.py                     Mã băm dữ liệu và tiện ích kiểm chứng offline
  hardhat_local.py             Kết nối Hardhat Local/Sepolia, giao dịch hợp đồng
  dashboard.py                 Giao diện ghi/kiểm chứng và trò chơi on-chain
hardhat/
  contracts/                   FinMindRegistry và BeautyContestCommitReveal
  scripts/deploy.js            Triển khai hợp đồng, lưu địa chỉ và ABI
  test/                        Kiểm thử smart contract
assets/fonts/                  Font được nạp vào giao diện
.streamlit/config.toml         Cấu hình giao diện Streamlit
docs/                          Hướng dẫn ví, Sepolia và kịch bản demo
tests/                         Kiểm thử Python
requirements_win.txt           Thư viện Python cho Windows
requirements.txt               Khai báo thư viện Python chung
START_WINDOWS.ps1              Khởi chạy Hardhat Local và web
START_SEPOLIA.ps1              Kiểm tra/triển khai Sepolia và mở web
```

File `blockchain/local_deployment.json` hoặc `blockchain/sepolia_deployment.json` chứa địa chỉ và ABI của hợp đồng theo mạng. Không xóa file triển khai Sepolia nếu muốn tiếp tục sử dụng các hợp đồng đã triển khai.

`.venv`, `hardhat/node_modules`, cache và artifacts là môi trường/thư viện hoặc dữ liệu sinh tự động, không phải mã nguồn cần sửa. Một số thư mục này được ẩn trong Explorer theo `.vscode/settings.json`.

## 9. Kiểm thử

Từ thư mục chứa `app.py`:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest tests -q
```

Kiểm thử hợp đồng:

```powershell
cd hardhat
npm test
cd ..
```

Các kiểm thử bao gồm tính tái lập, công thức giá, bảo toàn tiền/cổ phiếu, ràng buộc giao dịch, suy luận bậc k, chia nhóm A/B, mã băm và commit–reveal. Kiểm thử kỹ thuật không thay thế việc đối chiếu mô hình với dữ liệu thị trường thực.

## 10. Giới hạn và lưu ý

- Các hệ số giá, hàm lợi ích và quy tắc hành vi là giả định thiết kế của mô hình; chưa được hiệu chỉnh để dự báo thị trường thực.
- Dự án có liên hệ với tài chính hành vi và suy luận chiến lược, nhưng không triển khai nguyên vẹn mô hình De Long hoặc thực nghiệm Nagel.
- Một lần chạy minh họa cơ chế trong cấu hình cụ thể, không đủ để khẳng định tác động thống kê tổng quát. Phiên bản hiện tại không cung cấp p-value hay thống kê tự động nhiều seed.
- Khi so sánh, giữ nguyên seed, quy mô, số phiên và các tham số khác; chỉ thay biến cần nghiên cứu. Thay seed có thể làm đổi cả cơ cấu nhóm và diễn biến ngẫu nhiên.
- Không đưa `.env`, `.streamlit/secrets.toml`, private key, seed phrase hay biên nhận commit có salt bí mật lên GitHub. Tài khoản Hardhat công khai chỉ dùng thử nghiệm local.
- Nếu vừa sửa code mà web vẫn báo lỗi import từ module cũ, dừng Streamlit bằng `Ctrl+C` rồi khởi chạy lại.

Tham khảo thêm [Kịch bản demo](docs/KICH_BAN_DEMO.md).
