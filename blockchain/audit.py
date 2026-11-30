"""Local append-only hash chain for offline demo; NOT a real blockchain."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def fingerprint(payload):
    return '0x' + hashlib.sha256(canonical(payload).encode('utf-8')).hexdigest()


def add_local_record(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ledger = json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
    if not verify_chain(ledger):
        raise ValueError('Chuỗi kiểm chứng cũ không hợp lệ. Không ghi thêm.')
    record = {'index': len(ledger), 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'result_hash': fingerprint(payload),
              'previous_hash': ledger[-1]['block_hash'] if ledger else '0x' + '0'*64}
    record['block_hash'] = fingerprint(record)
    ledger.append(record)
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
    return record


def verify_chain(ledger):
    previous = '0x' + '0'*64
    for i, record in enumerate(ledger):
        fields = {k:v for k,v in record.items() if k != 'block_hash'}
        if (record.get('index') != i or record.get('previous_hash') != previous
                or record.get('block_hash') != fingerprint(fields)):
            return False
        previous = record['block_hash']
    return True
