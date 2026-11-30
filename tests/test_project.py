from models.beauty import score_game, reasoning_levels
from models.market import Settings, metrics
from blockchain.audit import add_local_record, verify_chain, fingerprint
import json
import pytest


def test_game_winner():
    game = score_game([80,60,40,30,20])
    assert game['winners'] == [3]
    assert abs(game['target'] - 30.6666667) < .001


def test_invalid_guesses():
    for x in [[-1], [101], [2.5], []]:
        with pytest.raises(ValueError): score_game(x)


def test_reasoning():
    assert reasoning_levels()[0] == 50
    assert reasoning_levels()[1] == 33.333


def test_settings():
    Settings().validate()
    with pytest.raises(ValueError): Settings(count=0).validate()


def test_chain_detects_tampering(tmp_path):
    path = tmp_path/'chain.json'
    add_local_record(path, {'a':1})
    add_local_record(path, {'a':2})
    ledger=json.loads(path.read_text())
    assert verify_chain(ledger)
    ledger[0]['result_hash']='tampered'
    assert not verify_chain(ledger)


def test_stable_hash():
    assert fingerprint({'x':1,'y':2}) == fingerprint({'y':2,'x':1})


def test_metrics():
    output=metrics([{'price':100},{'price':110},{'price':90}])
    assert output['total_return'] == pytest.approx(-10)
    assert output['max_drawdown'] == pytest.approx((90/110-1)*100)


def test_mesa_model_when_installed():
    pytest.importorskip('mesa')
    from models.market import StockMarket
    m=StockMarket(Settings(count=50,sessions=12,seed=7))
    rows=m.run()
    assert len(rows) == 13
    assert len(m.agent_rows) == 50
    assert all(r['price']>0 for r in rows)
    assert all(r['buy']+r['sell']+r['hold']==50 for r in rows)
    assert all(a['cash'] >= -1e-8 and a['shares'] >= 0 for a in m.agent_rows)
