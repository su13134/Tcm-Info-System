from django import template

register = template.Library()


@register.filter
def join_list(value, sep='、'):
    if not value:
        return '—'
    if isinstance(value, (list, tuple)):
        return sep.join(str(v) for v in value)
    return str(value)


@register.filter
def toxicity_class(value):
    return 'tag--danger' if value in ('有毒', '大毒') else ('tag--warn' if value == '小毒' else 'tag--muted')


@register.filter
def role_badge(value):
    order = {'君': 'jun', '臣': 'chen', '佐': 'zuo', '使': 'shi'}
    return f'tag tag--role tag--role-{order.get(value, "shi")}'


@register.filter
def nature_class(value):
    mapping = {
        '寒': 'tag--nature-cold', '热': 'tag--nature-hot',
        '温': 'tag--nature-warm', '凉': 'tag--nature-cool', '平': 'tag--nature-neutral',
        '大寒': 'tag--nature-cold', '微寒': 'tag--nature-cool', '微温': 'tag--nature-warm',
    }
    return mapping.get(value, 'tag--nature-neutral')


@register.simple_tag
def dict_get(d, key):
    return d.get(key, '')
