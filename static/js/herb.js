/* static/js/herb.js —— 防抖异步搜索 + 局部重绘 */
document.addEventListener('DOMContentLoaded', () => {
  const input = document.querySelector('#live-search');
  const tbody = document.querySelector('#herb-tbody');
  const hint = document.querySelector('#search-hint');
  const esc = window.escapeHtml;

  if (input && tbody) {
    const render = rows => {
      if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:24px;color:var(--ink-soft)">未找到匹配的药材</td></tr>`;
        return;
      }
      tbody.innerHTML = rows.map(r => `
        <tr>
          <td data-label="编号">${r.id}</td>
          <td data-label="药材"><a class="link-strong" href="/herbs/${r.id}/">${esc(r.name)}</a></td>
          <td data-label="功效分类"><span class="tag tag--cat">${esc(r.category)}</span></td>
          <td data-label="四气">${esc(r.nature)}</td>
          <td data-label="五味">—</td>
          <td data-label="归经">—</td>
          <td data-label="毒性">—</td>
          <td data-label="操作"><a class="btn btn-sm btn-ghost" href="/herbs/${r.id}/edit/">编辑</a>
              <form method="post" action="/herbs/${r.id}/delete/" class="inline-form" style="display:none">
                <input type="hidden" name="csrfmiddlewaretoken" value="">
              </form></td>
        </tr>`).join('');
    };

    input.addEventListener('input', debounce(async () => {
      const q = input.value.trim();
      if (!q) { location.reload(); return; }
      hint.textContent = '搜索中…';
      try {
        const res = await fetch(`/api/herbs/search/?q=${encodeURIComponent(q)}`);
        const json = await res.json();
        render(json.data || []);
        hint.textContent = `找到 ${json.data.length} 条建议`;
      } catch {
        hint.textContent = '搜索暂不可用，请使用「筛选」按钮';
      }
    }, 250));
  }
});
