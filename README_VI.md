# FinMind Lab 4.0 — Mesa + Hardhat Local + 3 chức năng Blockchain

## Triển khai lên Sepolia trên Windows

Chạy `.\START_SEPOLIA.ps1` từ thư mục chứa `app.py` để nhập RPC và khóa ví
thử nghiệm, triển khai hai hợp đồng và chạy dashboard tại cổng 8502.
Xem [hướng dẫn Sepolia](docs/SEPOLIA.md) để chuẩn bị ví, sử dụng mạng và tiếp tục
một lần triển khai bị gián đoạn.

## CHẠY NHANH TRÊN MAC (VS CODE)

Cài sẵn **Node.js 20 hoặc 22 LTS**, Python 3.11–3.13 và VS Code. Hardhat và Streamlit chạy trên localhost, không cần ví, ETH thật hoặc kết nối mạng công khai (nhưng cần internet để cài dependencies lần đầu).

**Mở trọn thư mục `FinMind_Lab_Hardhat_Local` bằng File → Open Folder trong VS Code. Mở BA Terminal riêng:**

**Terminal 1 — chạy mạng Hardhat:**

```bash
cd hardhat
npm install
npm run chain
```

Giữ terminal này mở. Mạng chạy ở **http://127.0.0.1:8545**, chain ID **31337**.

**Terminal 2 — biên dịch và triển khai smart contract:**

```bash
cd hardhat
npm run compile
npm run deploy
npm test
```

Nếu Terminal 2 bắt đầu ở thư mục `hardhat` từ trước thì không chạy lại `cd hardhat`. Script deploy tạo file `blockchain/local_deployment.json` cho Python tự đọc. Mỗi lần khởi động lại node Hardhat trắng, **chạy `npm run deploy` lại**.

**Terminal 3 — chạy dashboard Python:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

Mở **http://localhost:8501**, vào menu **▣ Blockchain** để sử dụng.

### 3 chức năng đã thiết kế

1. **Ghi & xác minh kết quả Mesa:** Chạy mô phỏng, vào Blockchain → `01 · GHI KẾT QUẢ`, bấm Ghi hash, sau đó bấm Kiểm chứng. Có thể tải file `mesa_experiment.json`.
2. **Trò chơi 2/3 commit–reveal:** Vào `02 · BEAUTY CONTEST`, tạo vòng, chọn tài khoản số 1, chọn số bí mật và bấm Commit, tải biên nhận JSON; chuyển tài khoản số 2 và số 3 để commit tiếp. Bấm **Đào thêm 8 block** để vào giai đoạn Reveal; chọn lại từng tài khoản, dùng biên nhận của tài khoản tương ứng (upload nếu cần), bấm Reveal; bấm Đào thêm 8 block lần nữa rồi chọn Chốt vòng. Hợp đồng tìm người có số gần 2/3 trung bình nhất, có xử lý đồng hạng.
3. **Nhật ký thí nghiệm on-chain:** Ở `03 · NHẬT KÝ THÍ NGHIỆM` xem các bản ghi trong hợp đồng, xuất CSV, và tải lại một file JSON để đối chiếu SHA-256.

**Lưu ý:** Biên nhận chứa `salt` bí mật. Giữ riêng, đừng công khai trước khi Reveal. Nếu không Reveal trước hạn, lựa chọn không được tính. `evm_mine` chỉ dùng được trên mạng local.

### Kiểm thử và giới hạn

- `cd hardhat && npm test` để kiểm thử các smart contract.
- `python3 -m pytest -q` để kiểm thử phần Python (cần cài `pytest`).
- Hardhat node mặc định dùng tài khoản thử nghiệm công khai; **không chuyển tiền thật vào những tài khoản này**.
- Blockchain local chỉ tồn tại khi node đang chạy và không lưu vĩnh viễn sau khi khởi động lại từ đầu. Để trình bày lưu trữ bất biến phân tán, cần deploy lên testnet/public chain riêng; bản này dành riêng cho mô phỏng và kiểm chứng trên Hardhat Local.
- Hash chỉ cho biết dữ liệu có trùng với bản đã ghi; không chứng minh kết quả mô hình có tính dự báo hoặc đúng với thị trường thật.

---

Đồ án mô phỏng trò chơi **Beauty Contest 2/3** và tâm lý đám đông chứng khoán bằng mô hình đa tác nhân **Mesa 3.x**, giao diện **Streamlit + Plotly** và cơ chế xác minh kết quả bằng **SHA-256**. Có hợp đồng **Solidity** để ghi hash lên Ethereum Sepolia khi người dùng chủ động triển khai.

## 1. Chạy trên Mac bằng VS Code

1. Giải nén thư mục `FinMind_Lab_3`, kéo thả nguyên thư mục vào VS Code.
2. Mở Terminal → New Terminal, chạy:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

3. Truy cập http://localhost:8501 trên máy đó.

Nếu không muốn tạo môi trường ảo:

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

> Khuyến nghị Python 3.11–3.13. Nếu máy không tải được thư viện, cần kết nối Internet. Phần lớn thư viện không cài sẵn trên Mac.

## 2. Giao diện demo

- **Tổng quan:** biểu đồ giá, tỷ trọng nhà đầu tư, áp lực mua/bán, drawdown và volatility.
- **Trò chơi 2/3:** chọn số nguyên, đối thủ mô phỏng nhiều cấp suy luận, xác định người thắng.
- **Mô hình Mesa:** 5 nhóm nhà đầu tư, tiền mặt, lượng cổ phiếu, tổng tài sản và hành động.
- **Phòng thí nghiệm:** so sánh hai tỷ lệ FOMO với cùng seed; xuất dữ liệu CSV.
- **Blockchain:** ghi và xác minh chuỗi hash cục bộ; Sepolia là chức năng tùy chọn.

## 3. Chi tiết khoa học

- Các agent ra quyết định BUY/SELL/HOLD với các hàm hành vi định sẵn; nhiễu do seed cố định.
- Giá cập nhật theo mức mất cân đối lệnh + tin tức + nhiễu, được chặn trong ±8%/phiên.
- Tác nhân có cash/shares, hạn chế bán khống và không vay margin.
- Việc 'execute' thực hiện theo giá mới như một phép xấp xỉ đơn giản. **Đây không phải sổ lệnh hoặc thị trường có cơ chế khớp lệnh thực**, và không có bảo đảm giao dịch được khớp đủ đối tác.
- 'Strategic' phỏng theo tâm lý dự đoán số đông; không suy ra bằng cách lấy 2/3 của giá cổ phiếu.
- Thí nghiệm cần lặp nhiều seed nếu muốn kết luận có ý nghĩa thống kê.

## 4. Blockchain Sepolia — tùy chọn, không bắt buộc cho demo

**Có sẵn mã Solidity nhưng chưa deploy sẵn.** Cơ chế local hash chain không phải blockchain thật.

1. Mở [Remix](https://remix.ethereum.org), tạo file `SimulationRegistry.sol` theo `blockchain/contracts/SimulationRegistry.sol`.
2. Compile với Solidity 0.8.20 hoặc phiên bản tương thích.
3. Kết nối ví testnet trong Remix và deploy lên **Sepolia**. Cần **test ETH** để trả phí.
4. Trên terminal (không ghi private key vào file code hoặc lên Git):

```bash
export SEPOLIA_RPC_URL='https://YOUR_SEPOLIA_RPC'
export CONTRACT_ADDRESS='0xYOUR_DEPLOYED_CONTRACT_ADDRESS'
# CHỈ NẾU muốn gửi transaction từ app; dùng ví testnet riêng
export DEMO_TESTNET_PRIVATE_KEY='0xYOUR_TESTNET_ONLY_PRIVATE_KEY'
python3 -m streamlit run app.py
```

5. Trong tab Blockchain, nhấn kiểm tra hash, hoặc tích xác nhận trước khi gửi transaction. Sau khi gửi, xem giao dịch trên explorer. Gửi không đồng nghĩa với xác nhận on-chain; mở explorer để kiểm tra trạng thái.

Không dùng private key ví chính, không đưa `.env`, khoá bí mật hoặc seed phrase lên GitHub. Với học phần, có thể chỉ demo local và trình bày Sepolia như phần tích hợp mở rộng.

## 5. Cấu trúc

```text
FinMind_Lab_3/
├── app.py                        # Dashboard Streamlit 5 trang
├── models/
│   ├── beauty.py                 # Lý thuyết trò chơi 2/3
│   └── market.py                 # Mesa Model + Investor Agent
├── blockchain/
│   ├── audit.py                  # Hash chain demo offline
│   ├── ethereum.py               # Web3.py / Sepolia (tùy chọn)
│   └── contracts/SimulationRegistry.sol
├── tests/test_project.py
├── docs/KICH_BAN_DEMO.md
├── requirements.txt
├── START_MAC.command
└── .streamlit/config.toml
```

## 6. Kiểm thử

```bash
python3 -m pip install pytest
python3 -m pytest -q
```

Nếu Mesa chưa cài, bài test Mesa được skip; các kiểm thử độc lập vẫn chạy. Hãy chạy lại đầy đủ sau khi cài `requirements.txt`.

## Giao diện phiên bản 3.1 — Financial Research Studio

Giao diện `app.py` đã được thiết kế lại toàn diện với phong cách Dark Fintech: logo riêng,
thanh điều hướng 5 trang, header trạng thái, banner hero riêng cho từng trang,
thẻ chỉ số đồng bộ, vùng biểu đồ Plotly tối màu, bảng và nút xuất dữ liệu.

5 trang chức năng:
1. **Tổng quan thị trường** — KPI, đồ thị giá, cơ cấu tác nhân, lực mua/bán.
2. **Trò chơi 2/3** — chọn số, đối thủ AI, biểu đồ phân phối, suy luận Nash.
3. **Mô hình Mesa** — 5 kiểu nhà đầu tư, danh sách tác nhân, công thức hành vi.
4. **Phòng thí nghiệm** — hai kịch bản FOMO, so sánh đường giá và xuất CSV.
5. **Blockchain** — hash kết quả, nhật ký kiểm chứng offline, Sepolia testnet.

Không cần thay bất kỳ file Python nào: mở thư mục và chạy `python3 -m streamlit run app.py`.
Hình ảnh minh họa trước đây không phải giao diện thực thi; bản 3.1 viết layout trực tiếp trong Streamlit.
