"""Experiment verification and commit–reveal on Sepolia or Hardhat Local."""
import json
import pandas as pd
import streamlit as st

from blockchain import hardhat_local as local
from blockchain.audit import fingerprint


def _alert_call(operation, network='localhost'):
    try:
        return operation()
    except local.PendingTransaction as error:
        if error.commit_receipt:
            st.session_state[f'commit_receipt_{network}'] = error.commit_receipt
        st.info(str(error))
        if network == 'sepolia':
            st.link_button('Xem giao dịch đang chờ', f'https://sepolia.etherscan.io/tx/{error.tx_hash}')
        return None
    except Exception as error:
        st.error(f'Không thực hiện được: {error}')
        return None


def _connection():
    network = st.selectbox(
        'Mạng blockchain', ['sepolia', 'localhost'],
        format_func=lambda value: local.NETWORKS[value]['name'],
        key='blockchain_network',
    )
    name = local.NETWORKS[network]['name']
    try:
        w3, registry, game = local.connect(network)
        if network == 'localhost':
            accounts = list(w3.eth.accounts)
        else:
            signer = local.signing_account(w3)
            accounts = [signer.address] if signer else []
    except Exception as error:
        st.warning(f'{name} chưa sẵn sàng: {error}')
        if network == 'sepolia':
            st.caption('Chạy START_SEPOLIA.ps1 trong thư mục dự án để nhập RPC, ví thử nghiệm và triển khai hợp đồng.')
        else:
            st.code('cd hardhat\nnpm run chain', language='powershell')
            st.caption('Trong terminal khác, từ thư mục hardhat chạy npm run deploy.')
        return None

    st.success(f'Đang kết nối {name} · chain ID {w3.eth.chain_id} · block #{w3.eth.block_number}')
    a, b, c = st.columns(3)
    a.metric('NETWORK', name)
    b.metric('BLOCK HIỆN TẠI', str(w3.eth.block_number))
    c.metric('THÍ NGHIỆM ON-CHAIN', str(registry.functions.count().call()))
    st.caption(f'Registry: `{registry.address}` · Beauty Contest: `{game.address}`')
    if network == 'sepolia':
        st.link_button('Xem hợp đồng nhật ký trên Sepolia', f'https://sepolia.etherscan.io/address/{registry.address}')
        st.link_button('Xem hợp đồng trò chơi trên Sepolia', f'https://sepolia.etherscan.io/address/{game.address}')
    account = None
    if accounts:
        account = st.selectbox('Tài khoản gửi giao dịch', accounts, key=f'account_{network}')
    else:
        st.info('Có thể đọc và kiểm chứng dữ liệu. Để gửi giao dịch, cấu hình DEMO_TESTNET_PRIVATE_KEY trong tiến trình chạy ứng dụng.')
    return game, account, network


def _show_transaction(tx_hash, network):
    st.code(tx_hash, language='text')
    if network == 'sepolia':
        st.link_button('Xem giao dịch trên Sepolia', f'https://sepolia.etherscan.io/tx/{tx_hash}')


def render_experiment(payload):
    connection = _connection()
    if connection is None:
        return
    _, account, network = connection
    tab_record, tab_history = st.tabs(['Ghi và kiểm chứng', 'Nhật ký thí nghiệm'])
    with tab_record:
        st.subheader('Ghi và kiểm chứng kết quả thí nghiệm')
        st.markdown('Ứng dụng tạo mã băm SHA-256 từ **cấu hình và chuỗi giá mô phỏng**. Chỉ mã băm và nhãn thí nghiệm được lưu trên chain.')
        digest = fingerprint(payload)
        st.code(digest, language='text')
        name = st.text_input('Tên thí nghiệm', value='FOMO · Mesa · bản demo', max_chars=90)
        left, right = st.columns(2)
        with left:
            if st.button('⛓ Ghi hash lên blockchain', type='primary', disabled=account is None, use_container_width=True):
                result = _alert_call(lambda: local.record_experiment(payload, name, account, network), network)
                if result:
                    st.success('Đã ghi kết quả vào smart contract!')
                    _show_transaction(result['tx_hash'], network)
        with right:
            if st.button('✓ Kiểm chứng dữ liệu đang hiển thị', use_container_width=True):
                result = _alert_call(lambda: local.verify_experiment(payload, network))
                if result:
                    if result['found']:
                        st.success(f"Dữ liệu trùng khớp! Experiment ID: {result['id']}")
                    else:
                        st.info('Mã băm này chưa được ghi trên mạng đã chọn.')
        st.download_button('⬇ Tải dữ liệu JSON để kiểm chứng lại',
                           json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8'),
                           'mesa_experiment.json', 'application/json')


    with tab_history:
        st.subheader('Nhật ký thí nghiệm on-chain')
        st.markdown('Các bản ghi được truy vấn trực tiếp từ hợp đồng FinMindRegistry trên mạng đã chọn.')
        if network == 'localhost':
            st.caption('Lịch sử Hardhat Local mất khi node khởi động lại.')
        entries = _alert_call(lambda: local.experiments(network))
        if entries is not None:
            if entries:
                st.dataframe(pd.DataFrame(entries),hide_index=True,use_container_width=True)
                st.download_button('⬇ Xuất nhật ký CSV',pd.DataFrame(entries).to_csv(index=False).encode('utf-8-sig'),
                                   'finmind_onchain_experiments.csv','text/csv')
            else:
                st.info('Chưa có kết quả nào được ghi on-chain. Hãy ghi kết quả thí nghiệm để tạo bản ghi đầu tiên.')
        st.markdown('#### Kiểm chứng lại một thí nghiệm đã lưu')
        file = st.file_uploader('Chọn file mesa_experiment.json',type='json',key='verify_payload')
        if file:
            try:
                candidate=json.load(file)
                st.code(fingerprint(candidate),language='text')
                if st.button('Kiểm chứng file với smart contract'):
                    result = _alert_call(lambda: local.verify_experiment(candidate, network))
                    if result:
                        st.success(f"Trùng khớp bản ghi #{result['id']}") if result['found'] else st.error('Không tìm thấy mã băm trên chain. Dữ liệu có thể đã thay đổi hoặc chưa được ghi.')
            except (UnicodeDecodeError,ValueError,TypeError) as error:
                st.error(f'File JSON không hợp lệ: {error}')


def render_game():
    connection = _connection()
    if connection is None:
        return
    game, account, network = connection
    st.subheader('Trò chơi 2/3 minh bạch: commit → reveal → settle')
    st.caption('Giữ bí mật lựa chọn đến giai đoạn Reveal. Smart contract tính mục tiêu 2/3 và tự tìm người gần nhất; đồng hạng được chấp nhận.')
    commit_blocks = reveal_blocks = 8
    if network == 'sepolia':
        durations = st.columns(2)
        with durations[0]:
            commit_blocks = st.number_input('Thời hạn Commit (block)', 2, 1000, 60, 1)
        with durations[1]:
            reveal_blocks = st.number_input('Thời hạn Reveal (block)', 2, 1000, 60, 1)
        st.caption('Sepolia tạo block tự động. Thời hạn tính bằng block; bấm Cập nhật trạng thái để xem giai đoạn hiện tại.')
    c1,c2,c3=st.columns(3)
    with c1:
        if st.button('① Tạo vòng mới', type='primary', disabled=account is None, use_container_width=True):
            round_id = _alert_call(lambda: local.create_round(account, commit_blocks, reveal_blocks, network), network)
            if round_id is not None:
                st.session_state[f'demo_round_id_{network}'] = round_id
                st.success(f'Đã tạo vòng #{round_id}')
    with c2:
        if network == 'localhost':
            if st.button('⛏ Đào thêm 8 block', use_container_width=True):
                result = _alert_call(lambda: local.mine(8))
                if result is not None:
                    st.success(f'Đang ở block #{result}')
        else:
            if st.button('Cập nhật trạng thái', use_container_width=True):
                st.rerun()
    with c3:
        current_round = int(game.functions.roundCount().call())
        st.metric('SỐ VÒNG ĐÃ TẠO', current_round)
    if current_round < 1:
        st.info('Nhấn "Tạo vòng mới" để bắt đầu.')
    else:
        round_id = st.number_input('Mã vòng muốn tham gia', min_value=1, max_value=current_round,
                                   value=min(int(st.session_state.get(f'demo_round_id_{network}', current_round)),current_round), step=1)
        state = _alert_call(lambda: local.game_state(round_id, network))
        if state:
            already_revealed = bool(account and game.functions.revealed(round_id, account).call())
            if already_revealed:
                st.success('Tài khoản đang chọn đã Reveal thành công trong vòng này.')
                last_reveal = st.session_state.get(f'last_reveal_{network}')
                if last_reveal and last_reveal['round_id'] == round_id:
                    _show_transaction(last_reveal['tx_hash'], network)
            if state['settled']: phase='ĐÃ CHỐT KẾT QUẢ'
            elif state['block'] <= state['commit_end']: phase='ĐANG COMMIT'
            elif state['block'] <= state['reveal_end']: phase='ĐANG REVEAL'
            else: phase='CHỜ SETTLE'
            st.info(f'Vòng #{round_id} · {phase} · Block {state["block"]}; Commit đến {state["commit_end"]}; Reveal đến {state["reveal_end"]}. Có {state["commits"]} cam kết và {state["count"]} lựa chọn đã tiết lộ.')
            if phase == 'ĐANG REVEAL':
                st.caption(f'Reveal ngay khi giai đoạn mở. Giao dịch phải được xác nhận chậm nhất ở block {state["reveal_end"]}.')
            elif phase == 'CHỜ SETTLE' and state['count'] == 0:
                st.warning('Vòng đã hết hạn Reveal và chưa có lựa chọn hợp lệ. Cần tạo vòng mới để chơi tiếp.')
            st.write('')
            a,b=st.columns(2)
            with a:
                guess=st.number_input('Số chọn bí mật (0–100)', 0,100,30,1,key='onchain_guess')
                if st.button('② Gửi cam kết bí mật', disabled=phase!='ĐANG COMMIT' or account is None, use_container_width=True):
                    receipt = _alert_call(lambda: local.commit(round_id, account, guess, network), network)
                    if receipt:
                        st.session_state[f'commit_receipt_{network}'] = receipt
                        st.success('Đã commit. Hãy tải biên nhận và bảo mật salt!')
                receipt=st.session_state.get(f'commit_receipt_{network}')
                if receipt:
                    st.download_button('⬇ Tải biên nhận (gồm salt bí mật)',
                        json.dumps(receipt,indent=2).encode('utf-8'), 'secret_commit_receipt.json', 'application/json')
                with st.expander('Đã mất phiên trình duyệt? Tải lại biên nhận JSON'):
                    uploaded=st.file_uploader('Biên nhận đã tải',type=['json'],key=f'receipt_upload_{network}')
                    if uploaded:
                        try:
                            candidate=json.loads(uploaded.getvalue())
                            if isinstance(candidate, dict) and set(['round_id','account','guess','salt']).issubset(candidate):
                                upload_hash = fingerprint(candidate)
                                if st.session_state.get(f'restored_receipt_{network}') != upload_hash:
                                    st.session_state[f'commit_receipt_{network}'] = candidate
                                    st.session_state[f'restored_receipt_{network}'] = upload_hash
                                st.success('Đã khôi phục biên nhận.')
                            else: st.error('Biên nhận thiếu thông tin.')
                        except (ValueError,UnicodeDecodeError): st.error('JSON không hợp lệ.')
            with b:
                if st.button('③ Reveal từ biên nhận', disabled=state['settled'] or account is None or already_revealed, use_container_width=True):
                    receipt=st.session_state.get(f'commit_receipt_{network}')
                    if state['block'] <= state['commit_end']:
                        st.warning(f'Chưa đến giai đoạn Reveal. Giai đoạn mở từ block {state["commit_end"] + 1}.')
                    elif state['block'] >= state['reveal_end']:
                        st.warning(f'Đã đến hoặc qua block cuối {state["reveal_end"]}. Giao dịch Reveal mới sẽ không kịp hạn; hãy tạo vòng mới.')
                    elif not receipt: st.warning('Bạn cần biên nhận từ bước Commit.')
                    elif receipt['round_id'] != round_id or receipt['account'] != account:
                        st.warning('Biên nhận không khớp với vòng hoặc tài khoản đã chọn.')
                    else:
                        tx = _alert_call(lambda: local.reveal(receipt, network), network)
                        if tx:
                            st.session_state[f'last_reveal_{network}'] = {'round_id': round_id, 'tx_hash': tx}
                            st.rerun()
                if st.button('④ Chốt vòng và công bố người thắng', disabled=phase!='CHỜ SETTLE' or account is None or state['count'] == 0,use_container_width=True):
                    tx = _alert_call(lambda: local.settle(round_id, account, network), network)
                    if tx:
                        st.rerun()
            if state['players']:
                st.dataframe(pd.DataFrame(state['players']),hide_index=True,use_container_width=True)
            if state['settled']:
                st.success(f"🏆 Mục tiêu = {state['target']:.3f} · Người thắng: {', '.join(state['winners'])}")
            if network == 'localhost':
                st.caption('Tạo vòng → commit từ các tài khoản → mine → reveal → mine → chốt vòng.')
            else:
                st.caption('Mỗi ví là một người chơi. Commit trước hạn, giữ biên nhận, reveal đúng hạn rồi chốt vòng. Cấu hình ví riêng ở mỗi phiên chạy để nhiều người tham gia.')

