# catalog/views.py —— 全部视图
import csv
import json
from django.contrib import messages
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import constants as C, forms as F, store
from .utils import safe_int, parse_items, check_incompatibility, EXPORT_FIELDS


def _get_or_404(table, pk):
    obj = store.get(table, pk)
    if obj is None:
        raise Http404(f'{table} 中不存在 id={pk} 的记录')
    return obj


def _qs(request):
    params = request.GET.copy()
    params.pop('page', None)
    return params.urlencode()


# ---------- 首页 ----------
def index(request):
    return render(request, 'home.html', {'stats': store.stats()})


# ---------- 全局搜索 ----------
def global_search(request):
    q = str(request.GET.get('q') or '').strip()
    herbs = store.search('herbs', q, limit=20) if q else []
    formulas = store.search('formulas', q, limit=20) if q else []
    cases = store.search('cases', q, limit=20) if q else []
    return render(request, 'search.html', {
        'q': q, 'herbs': herbs, 'formulas': formulas, 'cases': cases,
    })


# ---------- 药材 ----------
def herb_list(request):
    g = request.GET
    page = safe_int(g.get('page'), 1, 1, 9999)
    sort = g.get('sort', 'id')
    if sort not in ('id', 'name', 'updated_at', 'category'):
        sort = 'id'
    result = store.list_all(
        'herbs',
        filters={k: g.get(k, '') for k in ('q', 'category', 'nature', 'channel', 'flavor', 'toxicity')},
        sort=sort,
        desc=g.get('order', 'desc') != 'asc',
        page=page, per_page=10,
    )
    return render(request, 'herbs/list.html', {
        **result,
        'query': g, 'query_string': _qs(request),
        'categories': C.HERB_CATEGORIES,
        'natures': C.FOUR_QI,
        'channels': C.CHANNELS,
        'flavors': C.FIVE_FLAVORS,
        'page_title': '中药材库',
    })


def herb_detail(request, pk):
    herb = _get_or_404('herbs', pk)
    related = store.referenced_by('formulas', 'herb_id', pk)
    return render(request, 'herbs/detail.html', {'herb': herb, 'related_formulas': related})


def herb_form(request, pk=None):
    obj = _get_or_404('herbs', pk) if pk else None
    if request.method == 'POST':
        form = F.HerbForm(request.POST, initial={'id': pk} if pk else {})
        if form.is_valid():
            record = form.to_record()
            if obj:
                store.update('herbs', pk, record)
                messages.success(request, f'《{record["name"]}》已更新')
                target = pk
            else:
                target = store.create('herbs', record)['id']
                messages.success(request, f'《{record["name"]}》已录入药材库')
            return redirect('catalog:herb_detail', pk=target)
        messages.error(request, '请检查表单中标红的内容')
    else:
        form = F.HerbForm(initial=obj or {})
    return render(request, 'herbs/form.html', {
        'form': form, 'obj': obj, 'is_edit': bool(obj),
        'page_title': '编辑药材' if obj else '新增药材',
    })


@require_POST
def herb_delete(request, pk):
    herb = _get_or_404('herbs', pk)
    used = store.referenced_by('formulas', 'herb_id', pk)
    if used:
        names = '、'.join(f['name'] for f in used[:3])
        messages.error(request, f'《{herb["name"]}》被 {len(used)} 首方剂（{names}…）引用，请先在方剂中移除后再删除')
        return redirect('catalog:herb_detail', pk=pk)
    store.delete('herbs', pk)
    messages.success(request, f'《{herb["name"]}》已删除')
    return redirect('catalog:herb_list')


def herb_export(request):
    g = request.GET
    rows = store.list_all('herbs',
                          filters={k: g.get(k, '') for k in ('q', 'category', 'nature')},
                          page=1, per_page=10**6)['items']
    resp = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    resp['Content-Disposition'] = 'attachment; filename="herbs.csv"'
    writer = csv.DictWriter(resp, fieldnames=EXPORT_FIELDS, extrasaction='ignore')
    writer.writeheader()
    for r in rows:
        r = dict(r)
        r['flavors'] = '、'.join(r.get('flavors', []))
        r['channels'] = '、'.join(r.get('channels', []))
        writer.writerow(r)
    return resp


# ---------- 方剂 ----------
def formula_list(request):
    g = request.GET
    page = safe_int(g.get('page'), 1, 1, 9999)
    sort = g.get('sort', 'id')
    if sort not in ('id', 'name', 'updated_at', 'category'):
        sort = 'id'
    result = store.list_all(
        'formulas',
        filters={k: g.get(k, '') for k in ('q', 'category')},
        sort=sort,
        desc=g.get('order', 'desc') != 'asc',
        page=page, per_page=10,
    )
    return render(request, 'formulas/list.html', {
        **result,
        'query': g, 'query_string': _qs(request),
        'categories': C.FORMULA_CATEGORIES,
        'page_title': '方剂库',
    })


def formula_detail(request, pk):
    formula = _get_or_404('formulas', pk)
    # 按君臣佐使排序
    order = {'君': 0, '臣': 1, '佐': 2, '使': 3}
    formula['items'].sort(key=lambda x: order.get(x.get('role', '佐'), 2))
    related_cases = [c for c in store.all_rows('cases') if c.get('formula_id') == pk]
    return render(request, 'formulas/detail.html', {
        'formula': formula, 'related_cases': related_cases,
    })


def formula_form(request, pk=None):
    obj = _get_or_404('formulas', pk) if pk else None
    if request.method == 'POST':
        form = F.FormulaForm(request.POST)
        items, item_error = parse_items(request.POST, store)
        if form.is_valid() and not item_error:
            record = form.to_record()
            record['items'] = items
            conflicts = check_incompatibility(items)
            if conflicts:
                messages.warning(request, '配伍提示：' + '；'.join(conflicts))
            if obj:
                store.update('formulas', pk, record)
                target = pk
                messages.success(request, f'《{record["name"]}》已更新')
            else:
                target = store.create('formulas', record)['id']
                messages.success(request, f'《{record["name"]}》已新增')
            return redirect('catalog:formula_detail', pk=target)
        if item_error:
            form.add_error(None, item_error)
    else:
        form = F.FormulaForm(initial=obj or {})
    return render(request, 'formulas/form.html', {
        'form': form, 'obj': obj, 'is_edit': bool(obj),
        'items_json': json.dumps((obj or {}).get('items', []), ensure_ascii=False),
        'herb_options': store.all_rows('herbs'),
        'roles': C.ROLES,
        'page_title': '编辑方剂' if obj else '新增方剂',
    })


@require_POST
def formula_delete(request, pk):
    formula = _get_or_404('formulas', pk)
    used = [c for c in store.all_rows('cases') if c.get('formula_id') == pk]
    if used:
        names = '、'.join(c['patient_code'] for c in used[:3])
        messages.error(request, f'《{formula["name"]}》被 {len(used)} 则医案（{names}…）引用，请先处理后再删除')
        return redirect('catalog:formula_detail', pk=pk)
    store.delete('formulas', pk)
    messages.success(request, f'《{formula["name"]}》已删除')
    return redirect('catalog:formula_list')


# ---------- 医案 ----------
def case_list(request):
    g = request.GET
    page = safe_int(g.get('page'), 1, 1, 9999)
    sort = g.get('sort', 'id')
    if sort not in ('id', 'patient_code', 'visit_date', 'syndrome'):
        sort = 'id'
    result = store.list_all(
        'cases',
        filters={k: g.get(k, '') for k in ('q', 'syndrome')},
        sort=sort,
        desc=g.get('order', 'desc') != 'asc',
        page=page, per_page=10,
    )
    # 附加关联方剂名
    for item in result['items']:
        fid = item.get('formula_id')
        if fid:
            f = store.get('formulas', fid)
            item['formula_name'] = f['name'] if f else '(已删除)'
        else:
            item['formula_name'] = '自拟方'
    return render(request, 'cases/list.html', {
        **result,
        'query': g, 'query_string': _qs(request),
        'syndromes': C.SYNDROMES,
        'page_title': '医案录',
    })


def case_detail(request, pk):
    case = _get_or_404('cases', pk)
    formula = store.get('formulas', case['formula_id']) if case.get('formula_id') else None
    return render(request, 'cases/detail.html', {'case': case, 'formula': formula})


def case_form(request, pk=None):
    obj = _get_or_404('cases', pk) if pk else None
    if request.method == 'POST':
        form = F.CaseForm(request.POST)
        if form.is_valid():
            record = form.to_record()
            if obj:
                store.update('cases', pk, record)
                target = pk
                messages.success(request, f'医案《{record["patient_code"]}》已更新')
            else:
                target = store.create('cases', record)['id']
                messages.success(request, f'医案《{record["patient_code"]}》已录入')
            return redirect('catalog:case_detail', pk=target)
        messages.error(request, '请检查表单中标红的内容')
    else:
        form = F.CaseForm(initial=obj or {})
    return render(request, 'cases/form.html', {
        'form': form, 'obj': obj, 'is_edit': bool(obj),
        'page_title': '编辑医案' if obj else '新增医案',
    })


@require_POST
def case_delete(request, pk):
    case = _get_or_404('cases', pk)
    store.delete('cases', pk)
    messages.success(request, f'医案《{case["patient_code"]}》已删除')
    return redirect('catalog:case_list')


# ---------- JSON 接口 ----------
def api_herb_search(request):
    q = request.GET.get('q', '')
    rows = store.search('herbs', q, limit=8)
    return JsonResponse({
        'ok': True,
        'data': [{'id': r['id'], 'name': r['name'], 'category': r['category'],
                  'nature': r['nature']} for r in rows],
    }, json_dumps_params={'ensure_ascii': False})


def api_check_rx(request):
    names = [n.strip() for n in request.GET.getlist('herbs') if n.strip()]
    conflicts = check_incompatibility([{'herb_name': n} for n in names])
    return JsonResponse({'ok': True, 'conflicts': conflicts},
                        json_dumps_params={'ensure_ascii': False})


# ---------- 数据重置 ----------
@require_POST
def data_reset(request):
    store.reset()
    messages.success(request, '已恢复为初始演示数据')
    return redirect('catalog:index')
