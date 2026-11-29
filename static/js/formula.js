/* static/js/formula.js —— 动态组成行 + 配伍禁忌实时校验 */
document.addEventListener('DOMContentLoaded', () => {
  const tpl = document.querySelector('#item-row-tpl');
  const box = document.querySelector('#items-body');
  const addBtn = document.querySelector('#add-item');
  const warn = document.querySelector('#rx-warning');
  const initialNode = document.querySelector('#initial-items');
  const herbNode = document.querySelector('#herb-options');
  if (!tpl || !box) return;

  const initial = JSON.parse(initialNode?.textContent || '[]');
  const herbOptions = JSON.parse(herbNode?.textContent || '[]');

  function addRow(data = {}) {
    const tr = tpl.content.firstElementChild.cloneNode(true);
    const sel = tr.querySelector('[name="herb_id[]"]');
    herbOptions.forEach(h => {
      const o = document.createElement('option');
      o.value = h.id; o.textContent = `${h.name}（${h.category}）`;
      if (String(h.id) === String(data.herb_id)) o.selected = true;
      sel.appendChild(o);
    });
    tr.querySelector('[name="dose[]"]').value = data.dose ?? '';
    tr.querySelector('[name="role[]"]').value = data.role ?? '佐';
    box.appendChild(tr);
    checkRx();
  }

  addBtn?.addEventListener('click', () => addRow());
  box?.addEventListener('click', e => {
    if (e.target.closest('[data-act=remove]')) { e.target.closest('tr').remove(); checkRx(); }
  });
  box?.addEventListener('change', () => checkRx());

  initial.forEach(addRow);
  if (!initial.length) addRow();

  const checkRx = debounce(async () => {
    const names = [...box.querySelectorAll('[name="herb_id[]"]')]
      .map(s => { const opt = s.selectedOptions[0]; return opt ? opt.textContent.split('（')[0] : ''; })
      .filter(Boolean);
    if (names.length < 2) { warn.hidden = true; return; }
    const qs = new URLSearchParams();
    names.forEach(n => qs.append('herbs', n));
    try {
      const res = await fetch(`/api/formulas/check/?${qs}`);
      const { conflicts } = await res.json();
      warn.hidden = !conflicts.length;
      warn.textContent = conflicts.length ? '⚠ 配伍提示：' + conflicts.join('；') : '';
      [...box.querySelectorAll('tr')].forEach(tr => {
        const n = tr.querySelector('[name="herb_id[]"]')?.selectedOptions[0];
        const nStr = n ? n.textContent.split('（')[0] : '';
        tr.classList.toggle('row-conflict', conflicts.some(c => c.includes(nStr)));
      });
    } catch { warn.hidden = true; }
  }, 300);
});
