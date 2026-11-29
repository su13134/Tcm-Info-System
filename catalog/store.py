# catalog/store.py —— 模拟数据访问层：JSON 文件持久化 + 内存索引
from __future__ import annotations

import copy
import json
import os
import threading
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
TABLES = ('herbs', 'formulas', 'cases')

SEARCH_FIELDS = {
    'herbs': ('name', 'alias', 'pinyin', 'efficacy', 'origin', 'category'),
    'formulas': ('name', 'alias', 'source', 'efficacy', 'indication', 'category'),
    'cases': ('patient_code', 'chief_complaint', 'syndrome', 'method', 'prescription'),
}

_lock = threading.RLock()
_cache: dict[str, list[dict]] = {}
_seq: dict[str, int] = {}

SEED: dict[str, list[dict]] = {}  # 由 seed.py 覆盖


def _check(table: str) -> None:
    if table not in TABLES:
        raise ValueError(f'未知数据表: {table}')


def _file(table: str) -> Path:
    return DATA_DIR / f'{table}.json'


def _load(table: str) -> list[dict]:
    if table in _cache:
        return _cache[table]
    path = _file(table)
    if path.exists():
        rows = json.loads(path.read_text(encoding='utf-8'))
    else:
        rows = copy.deepcopy(SEED.get(table, []))
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _flush_rows(table, rows)
    _cache[table] = rows
    _seq[table] = max((int(r.get('id', 0)) for r in rows), default=0)
    return rows


def _flush_rows(table: str, rows: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path, tmp = _file(table), _file(table).with_suffix('.json.tmp')
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def _flush(table: str) -> None:
    _flush_rows(table, _cache[table])


def _now() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _haystack(table: str, row: dict) -> str:
    parts = [str(row.get(f, '')) for f in SEARCH_FIELDS[table]]
    parts.extend(str(row.get('flavors', '')) + str(row.get('channels', '')))
    if table == 'formulas':
        parts.extend(i.get('herb_name', '') for i in row.get('items', []))
    return ' '.join(parts).lower()


def get(table: str, pk: int) -> dict | None:
    _check(table)
    with _lock:
        for row in _load(table):
            if row['id'] == int(pk):
                return copy.deepcopy(row)
    return None


def all_rows(table: str) -> list[dict]:
    _check(table)
    with _lock:
        return copy.deepcopy(_load(table))


def count(table: str) -> int:
    _check(table)
    with _lock:
        return len(_load(table))


def list_all(table, filters=None, sort='id', desc=True, page=1, per_page=10) -> dict:
    _check(table)
    filters = filters or {}
    with _lock:
        rows = copy.deepcopy(_load(table))

    q = str(filters.get('q') or '').strip().lower()
    if q:
        rows = [r for r in rows if q in _haystack(table, r)]

    for key in ('category', 'nature', 'toxicity', 'dosage_form', 'syndrome'):
        val = filters.get(key)
        if val:
            rows = [r for r in rows if r.get(key) == val]
    for key in ('flavor', 'channel', 'part'):
        val = filters.get(key)
        if val:
            field = {'flavor': 'flavors', 'channel': 'channels', 'part': 'part'}[key]
            rows = [r for r in rows if val in (r.get(field) or []) or r.get(field) == val]

    rows.sort(key=lambda r: (r.get(sort) is None, r.get(sort)), reverse=desc)
    total = len(rows)
    page, per_page = max(1, int(page)), max(1, int(per_page))
    start = (page - 1) * per_page
    return {
        'items': rows[start:start + per_page],
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': max(1, (total + per_page - 1) // per_page),
        'has_prev': page > 1,
        'has_next': page * per_page < total,
    }


def search(table: str, q: str, limit: int = 8) -> list[dict]:
    _check(table)
    q = (q or '').strip().lower()
    with _lock:
        rows = copy.deepcopy(_load(table))
    if not q:
        return rows[:limit]
    return [r for r in rows if q in _haystack(table, r)][:limit]


def create(table: str, payload: dict) -> dict:
    _check(table)
    with _lock:
        rows = _load(table)
        _seq[table] += 1
        row = copy.deepcopy(payload)
        row['id'] = _seq[table]
        row['created_at'] = row['updated_at'] = _now()
        rows.append(row)
        _flush(table)
        return copy.deepcopy(row)


def update(table: str, pk: int, payload: dict) -> dict | None:
    _check(table)
    with _lock:
        for idx, row in enumerate(_load(table)):
            if row['id'] == int(pk):
                merged = {**row, **copy.deepcopy(payload)}
                merged['id'] = row['id']
                merged['created_at'] = row['created_at']
                merged['updated_at'] = _now()
                _cache[table][idx] = merged
                _flush(table)
                return copy.deepcopy(merged)
    return None


def delete(table: str, pk: int) -> bool:
    _check(table)
    with _lock:
        rows = _load(table)
        kept = [r for r in rows if r['id'] != int(pk)]
        if len(kept) == len(rows):
            return False
        _cache[table] = kept
        _flush(table)
        return True


def exists(table: str, field: str, value, exclude_pk=None) -> bool:
    _check(table)
    with _lock:
        return any(
            r.get(field) == value and r['id'] != exclude_pk
            for r in _load(table)
        )


def referenced_by(table: str, field: str, value) -> list[dict]:
    _check(table)
    with _lock:
        rows = copy.deepcopy(_load(table))
    found = []
    for r in rows:
        if r.get(field) == value:
            found.append(r)
        for item in r.get('items', []):
            if item.get(field) == value:
                found.append(r)
                break
    return found


def stats() -> dict:
    with _lock:
        herbs, formulas, cases = (_load(t) for t in TABLES)
    dist: dict[str, int] = {}
    for h in herbs:
        dist[h.get('category', '未分类')] = dist.get(h.get('category', '未分类'), 0) + 1
    return {
        'herb_count': len(herbs),
        'formula_count': len(formulas),
        'case_count': len(cases),
        'category_count': len(dist),
        'category_distribution': sorted(dist.items(), key=lambda x: -x[1]),
        'latest_herbs': sorted(herbs, key=lambda r: r.get('updated_at', ''), reverse=True)[:5],
    }


def reset() -> None:
    with _lock:
        for table in TABLES:
            rows = copy.deepcopy(SEED.get(table, []))
            _cache[table] = rows
            _seq[table] = max((int(r.get('id', 0)) for r in rows), default=0)
            _flush_rows(table, rows)


# 注入种子数据
from .seed import SEED_DATA as SEED  # noqa: E402
