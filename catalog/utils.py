# catalog/utils.py —— 视图辅助函数
from . import constants as C, store

EXPORT_FIELDS = ['id', 'name', 'alias', 'category', 'nature', 'flavors',
                 'channels', 'efficacy', 'part', 'origin', 'dose_min',
                 'dose_max', 'toxicity', 'contraindication', 'usage']


def safe_int(value, default=1, low=1, high=9999):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def parse_items(post, store_module):
    ids = post.getlist('herb_id[]')
    doses = post.getlist('dose[]')
    roles = post.getlist('role[]')
    items, errors = [], []
    if not ids:
        return [], '至少添加一味组成药材'
    for i, hid in enumerate(ids):
        herb = store_module.get('herbs', int(hid)) if str(hid).isdigit() else None
        if not herb:
            errors.append(f'第 {i+1} 行药材无效')
            continue
        try:
            dose = float(doses[i])
            if dose <= 0:
                raise ValueError
        except (IndexError, ValueError):
            errors.append(f'第 {i+1} 行剂量必须为正数')
            continue
        role = roles[i] if i < len(roles) else '佐'
        if role not in C.ROLES:
            errors.append(f'第 {i+1} 行角色非法')
            continue
        items.append({'herb_id': herb['id'], 'herb_name': herb['name'],
                      'dose': dose, 'role': role})
    return items, '；'.join(errors) if errors else ''


def check_incompatibility(items):
    names = {i.get('herb_name', '') for i in items}
    found = []
    for a, forbidden in C.INCOMPATIBLE_PAIRS:
        if a in names:
            hit = names & forbidden
            if hit:
                found.append(f'{a} 反 {"、".join(sorted(hit))}（十八反）')
    return found
