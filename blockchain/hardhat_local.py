"""Web3.py access to the FinMind contracts on Hardhat Local and Sepolia."""
import json
import os
import threading
import secrets
from pathlib import Path

from blockchain.audit import fingerprint

ROOT = Path(__file__).resolve().parents[1]
DEPLOYMENT = ROOT / 'blockchain' / 'local_deployment.json'
RPC = 'http://127.0.0.1:8545'
CHAIN_ID = 31337


NETWORKS = {
    'localhost': {'chain_id': 31337, 'name': 'Hardhat Local', 'deployment': DEPLOYMENT},
    'sepolia': {'chain_id': 11155111, 'name': 'Sepolia',
                'deployment': ROOT / 'blockchain' / 'sepolia_deployment.json'},
}
_SEND_LOCK = threading.Lock()
_REVEAL_LOCK = threading.Lock()


class PendingTransaction(RuntimeError):
    def __init__(self, tx_hash):
        super().__init__(f'Giao dịch {tx_hash} đã gửi và đang chờ xác nhận. Kiểm tra trạng thái trước khi gửi lại.')
        self.tx_hash = tx_hash
        self.commit_receipt = None


def connect(network='localhost'):
    from web3 import Web3
    if network not in NETWORKS:
        raise ValueError('Chỉ hỗ trợ Hardhat Local và Sepolia.')
    config = NETWORKS[network]
    rpc = RPC if network == 'localhost' else os.environ.get('SEPOLIA_RPC_URL')
    if not rpc:
        raise ConnectionError('Chưa cấu hình SEPOLIA_RPC_URL. Chạy START_SEPOLIA.ps1.')
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 15}))
    try:
        chain_id = w3.eth.chain_id
    except Exception:
        raise ConnectionError(f"Không kết nối được {config['name']}. Kiểm tra RPC và kết nối mạng.") from None
    if chain_id != config['chain_id']:
        raise ConnectionError(f"Sai chain ID. Mạng đã chọn yêu cầu {config['chain_id']}.")
    deployment = config['deployment']
    if not deployment.exists():
        raise FileNotFoundError(f"Chưa triển khai hợp đồng cho {config['name']}.")
    info = json.loads(deployment.read_text(encoding='utf-8'))
    if info['chain_id'] != config['chain_id']:
        raise ValueError('File triển khai có chain ID không phù hợp.')
    if not info.get('registry') or not info.get('beauty_game'):
        raise ConnectionError('Triển khai chưa hoàn tất. Chạy lại lệnh deploy của mạng đã chọn.')
    registry = w3.eth.contract(address=info['registry'], abi=info['contracts']['registry_abi'])
    game = w3.eth.contract(address=info['beauty_game'], abi=info['contracts']['game_abi'])
    if not w3.eth.get_code(registry.address) or not w3.eth.get_code(game.address):
        raise ConnectionError('Không tìm thấy hợp đồng ở mạng đã chọn. Kiểm tra file triển khai.')
    return w3, registry, game


def signing_account(w3):
    key = os.environ.get('DEMO_TESTNET_PRIVATE_KEY')
    if not key:
        return None
    try:
        return w3.eth.account.from_key(key)
    except ValueError:
        raise ValueError('DEMO_TESTNET_PRIVATE_KEY không hợp lệ.') from None


def accounts(network='localhost'):
    w3, _, _ = connect(network)
    if network == 'localhost':
        return list(w3.eth.accounts)
    account = signing_account(w3)
    return [account.address] if account else []


def send(fn, sender, network='localhost'):
    from web3.exceptions import TimeExhausted
    w3, _, _ = connect(network)
    sender = w3.to_checksum_address(sender)
    with _SEND_LOCK:
        if network == 'localhost':
            if sender not in list(w3.eth.accounts):
                raise ValueError('Chỉ được dùng tài khoản do Hardhat Local mở khóa.')
            tx_hash = fn.transact({'from': sender, 'gas': 2_000_000})
        else:
            account = signing_account(w3)
            if account is None or account.address != sender:
                raise ValueError('Cần khóa ví Sepolia tương ứng với tài khoản gửi.')
            transaction = fn.build_transaction({
                'from': sender, 'chainId': NETWORKS[network]['chain_id'],
                'nonce': w3.eth.get_transaction_count(sender, 'pending'),
            })
            signed = account.sign_transaction(transaction)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    try:
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120 if network == 'sepolia' else 30)
    except TimeExhausted:
        raise PendingTransaction(w3.to_hex(tx_hash)) from None
    if receipt['status'] != 1:
        raise RuntimeError(f'Giao dịch thất bại: {w3.to_hex(tx_hash)}')
    return w3.to_hex(receipt['transactionHash'])


def record_experiment(payload, label, sender, network='localhost'):
    _, registry, _ = connect(network)
    digest = fingerprint(payload)
    tx_hash = send(registry.functions.recordExperiment(bytes.fromhex(digest[2:]), label, payload['model']), sender, network)
    return {'digest': digest, 'tx_hash': tx_hash}


def verify_experiment(payload, network='localhost'):
    _, registry, _ = connect(network)
    digest = fingerprint(payload)
    found, id_number = registry.functions.verify(bytes.fromhex(digest[2:])).call()
    return {'found': found, 'id': int(id_number) if found else None, 'digest': digest}


def experiments(network='localhost'):
    _, registry, _ = connect(network)
    count = registry.functions.count().call()
    data = []
    for i in range(count):
        digest, author, timestamp, label, version = registry.functions.getExperiment(i).call()
        data.append({'ID': i, 'Tên thí nghiệm': label, 'Phiên bản': version,
                     'Mã băm': '0x' + bytes(digest).hex(),
                     'Người ghi': author, 'UTC timestamp': timestamp})
    return data


def create_round(sender, commit_blocks=None, reveal_blocks=None, network='localhost'):
    _, _, game = connect(network)
    duration = 60 if network == 'sepolia' else 8
    commit_blocks = duration if commit_blocks is None else commit_blocks
    reveal_blocks = duration if reveal_blocks is None else reveal_blocks
    tx_hash = send(game.functions.createRound(commit_blocks, reveal_blocks), sender, network)
    w3, _, _ = connect(network)
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    events = game.events.RoundCreated().process_receipt(receipt)
    return int(events[0]['args']['id'])


def commitment(round_id, sender, guess, salt, network='localhost'):
    from web3 import Web3
    # Solidity uses keccak256(abi.encode(id, player, guess, bytes32 salt))
    w3, _, _ = connect(network)
    if not 0 <= guess <= 100: raise ValueError('Số phải nằm trong 0..100')
    return Web3.keccak(w3.codec.encode(['uint256', 'address', 'uint8', 'bytes32'],
                                     [round_id, sender, guess, bytes.fromhex(salt[2:])]))


def commit(round_id, sender, guess, network='localhost'):
    _, _, game = connect(network)
    salt = '0x' + secrets.token_hex(32)
    digest = commitment(round_id, sender, guess, salt, network)
    receipt = {'round_id': round_id, 'account': sender, 'guess': guess, 'salt': salt,
               'chain_id': NETWORKS[network]['chain_id'], 'contract_address': game.address}
    try:
        receipt['tx_hash'] = send(game.functions.commit(round_id, digest), sender, network)
    except PendingTransaction as error:
        receipt['tx_hash'] = error.tx_hash
        error.commit_receipt = receipt
        raise
    return receipt


def reveal(receipt, network='localhost'):
    w3, _, game = connect(network)
    if receipt.get('chain_id', 31337) != NETWORKS[network]['chain_id']:
        raise ValueError('Biên nhận thuộc mạng blockchain khác.')
    if receipt.get('contract_address', game.address).lower() != game.address.lower():
        raise ValueError('Biên nhận thuộc hợp đồng khác.')
    sender = w3.to_checksum_address(receipt['account'])
    round_id = int(receipt['round_id'])
    with _REVEAL_LOCK:
        if game.functions.revealed(round_id, sender).call():
            raise ValueError('Tài khoản này đã Reveal thành công trong vòng đã chọn. Hãy cập nhật trạng thái.')
        return send(game.functions.reveal(round_id, int(receipt['guess']),
                                        bytes.fromhex(receipt['salt'][2:])), sender, network)


def mine(blocks, network='localhost'):
    if network != 'localhost':
        raise ValueError('Đào block thủ công chỉ hỗ trợ Hardhat Local.')
    w3, _, _ = connect(network)
    if not 1 <= blocks <= 1000: raise ValueError('Số block phải nằm trong 1..1000')
    for _ in range(blocks):
        w3.provider.make_request('evm_mine', [])
    return w3.eth.block_number


def settle(round_id, sender, network='localhost'):
    _, _, game = connect(network)
    return send(game.functions.settle(round_id), sender, network)


def game_state(round_id, network='localhost'):
    w3, _, game = connect(network)
    commit_end, reveal_end, total, count, settled = game.functions.getRound(round_id).call()
    players = game.functions.getPlayers(round_id).call()
    winners = game.functions.getWinners(round_id).call() if settled else []
    return {'block': w3.eth.block_number, 'commit_end': commit_end, 'reveal_end': reveal_end,
            'total': total, 'count': count, 'settled': settled,
            'commits': game.functions.getCommitmentCount(round_id).call(),
            'target': (2*total/(3*count)) if count else None,
            'players': [{'Tài khoản':a, 'Số chọn':game.functions.guesses(round_id, a).call()} for a in players],
            'winners': winners}
