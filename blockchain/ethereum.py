"""Optional real Ethereum Sepolia integration. No credentials stored in source."""
import os

ABI = [
    {'inputs':[{'internalType':'bytes32','name':'digest','type':'bytes32'}],
     'name':'registerResult','outputs':[], 'stateMutability':'nonpayable','type':'function'},
    {'inputs':[{'internalType':'bytes32','name':'digest','type':'bytes32'}],
     'name':'exists','outputs':[{'internalType':'bool','name':'','type':'bool'}],
     'stateMutability':'view','type':'function'},
]


def client():
    from web3 import Web3
    rpc = os.environ.get('SEPOLIA_RPC_URL')
    address = os.environ.get('CONTRACT_ADDRESS')
    if not rpc or not address:
        raise RuntimeError('Cần SEPOLIA_RPC_URL và CONTRACT_ADDRESS trong môi trường.')
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 15}))
    if not w3.is_connected() or w3.eth.chain_id != 11155111:
        raise RuntimeError('Không kết nối được mạng Sepolia (chainId 11155111).')
    return w3, w3.eth.contract(address=Web3.to_checksum_address(address), abi=ABI)


def exists(digest):
    _, contract = client()
    return contract.functions.exists(bytes.fromhex(digest[2:])).call()


def register(digest):
    """Requires an explicitly configured funded DEMO wallet; gas fees are testnet-only."""
    from web3 import Web3
    pk = os.environ.get('DEMO_TESTNET_PRIVATE_KEY')
    if not pk: raise RuntimeError('Chưa đặt DEMO_TESTNET_PRIVATE_KEY (chỉ ví testnet).')
    w3, contract = client()
    account = w3.eth.account.from_key(pk)
    tx = contract.functions.registerResult(bytes.fromhex(digest[2:])).build_transaction({
        'from':account.address, 'nonce':w3.eth.get_transaction_count(account.address),
        'chainId':11155111, 'gas':110000, 'gasPrice':w3.eth.gas_price})
    signed = account.sign_transaction(tx)
    hash_tx = w3.eth.send_raw_transaction(signed.raw_transaction)
    return {'transaction_hash': hash_tx.hex(), 'explorer': 'https://sepolia.etherscan.io/tx/' + hash_tx.hex()}
