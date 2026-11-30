"""Network selection, signing and receipt checks without public transactions."""
import os
import unittest
from unittest.mock import MagicMock, patch

from web3.exceptions import TimeExhausted

from blockchain import hardhat_local as chain


class BlockchainNetworkTests(unittest.TestCase):
    def test_wrong_rpc_chain_is_rejected(self):
        with patch.dict(os.environ, {'SEPOLIA_RPC_URL': 'https://example.invalid'}):
            with patch('web3.Web3') as web3:
                web3.return_value.eth.chain_id = 31337
                with self.assertRaisesRegex(ConnectionError, '11155111'):
                    chain.connect('sepolia')

    def test_sepolia_cannot_mine(self):
        with patch.object(chain, 'connect') as connect:
            with self.assertRaises(ValueError):
                chain.mine(8, 'sepolia')
            connect.assert_not_called()

    def test_read_only_accounts_need_no_private_key(self):
        with patch.object(chain, 'connect', return_value=(MagicMock(), None, None)):
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(chain.accounts('sepolia'), [])

    def test_signed_transaction_uses_pending_nonce(self):
        w3, fn, signer = MagicMock(), MagicMock(), MagicMock()
        signer.address = '0xSender'
        w3.to_checksum_address.side_effect = lambda value: value
        w3.eth.get_transaction_count.return_value = 7
        w3.to_hex.return_value = '0x1234'
        w3.eth.wait_for_transaction_receipt.side_effect = TimeExhausted('pending')
        with patch.object(chain, 'connect', return_value=(w3, None, None)):
            with patch.object(chain, 'signing_account', return_value=signer):
                with self.assertRaises(chain.PendingTransaction):
                    chain.send(fn, signer.address, 'sepolia')
        w3.eth.get_transaction_count.assert_called_once_with(signer.address, 'pending')
        fn.build_transaction.assert_called_once_with({
            'from': signer.address, 'chainId': 11155111, 'nonce': 7,
        })
        w3.eth.send_raw_transaction.assert_called_once()
        fn.transact.assert_not_called()

    def test_pending_commit_preserves_salt_and_network(self):
        game = MagicMock()
        game.address = '0xGame'
        pending = chain.PendingTransaction('0x1234')
        with patch.object(chain, 'connect', return_value=(MagicMock(), None, game)):
            with patch.object(chain, 'commitment', return_value=b'commitment'):
                with patch.object(chain, 'send', side_effect=pending):
                    with self.assertRaises(chain.PendingTransaction) as result:
                        chain.commit(1, '0xSender', 34, 'sepolia')
        receipt = result.exception.commit_receipt
        self.assertEqual(len(receipt['salt']), 66)
        self.assertEqual(receipt['chain_id'], 11155111)
        self.assertEqual(receipt['contract_address'], game.address)

    def test_local_receipt_cannot_reveal_on_sepolia(self):
        receipt = {'round_id': 1, 'account': '0xSender', 'guess': 34,
                   'salt': '0x' + '01' * 32}
        with patch.object(chain, 'connect', return_value=(MagicMock(), None, MagicMock())):
            with patch.object(chain, 'send') as send:
                with self.assertRaisesRegex(ValueError, 'mạng blockchain khác'):
                    chain.reveal(receipt, 'sepolia')
                send.assert_not_called()

    def test_duplicate_reveal_sends_no_transaction(self):
        receipt = {'round_id': 6, 'account': '0xSender', 'guess': 55,
                   'salt': '0x' + '01' * 32, 'chain_id': 11155111,
                   'contract_address': '0xGame'}
        w3, game = MagicMock(), MagicMock()
        w3.to_checksum_address.return_value = receipt['account']
        game.address = receipt['contract_address']
        game.functions.revealed.return_value.call.return_value = True
        with patch.object(chain, 'connect', return_value=(w3, None, game)):
            with patch.object(chain, 'send') as send:
                with self.assertRaisesRegex(ValueError, 'đã Reveal thành công'):
                    chain.reveal(receipt, 'sepolia')
                send.assert_not_called()


if __name__ == '__main__':
    unittest.main()
