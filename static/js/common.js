/* static/js/common.js —— Toast / 确认框 / 表单校验 / 侧栏 / Chip */
const $  = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

const csrf = () => {
  try { return JSON.parse($('#csrf-token').textContent).token; } catch { return ''; }
};
const debounce = (fn, wait = 250) => {
  let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), wait); };
};
const escapeHtml = s => String(s).replace(/[&<>"']/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---- Toast ---- */
function toast(text, type = 'success') {
  const el = document.createElement('div');
  el.className = `toast toast--${type}`;
  el.setAttribute('role', 'status');
  el.innerHTML = `<span class="toast__dot"></span><span>${escapeHtml(text)}</span>`;
  $('#toast-root').appendChild(el);
  requestAnimationFrame(() => el.classList.add('is-in'));
  setTimeout(() => { el.classList.remove('is-in'); setTimeout(() => el.remove(), 250); }, 3500);
}

/* ---- 服务端 messages → Toast ---- */
document.addEventListener('DOMContentLoaded', () => {
  $$('.msg-stack .alert').forEach(a => {
    const type = a.className.includes('error') ? 'error'
               : a.className.includes('warning') ? 'warning' : 'success';
    toast(a.textContent.trim(), type);
    a.remove();
  });
});

/* ---- 二次确认模态框 ---- */
document.addEventListener('submit', e => {
  const btn = e.submitter || $$('button[type=submit]', e.target)[0];
  const msg = btn && (btn.dataset.confirm || e.target.dataset.confirm);
  if (!msg || e.target.dataset.confirmed === '1') return;
  e.preventDefault();
  const root = $('#modal-root');
  root.innerHTML = `
    <div class="modal-mask" role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div class="modal">
        <h2 id="modal-title">请确认</h2>
        <p>${escapeHtml(msg)}</p>
        <div class="modal__actions">
          <button class="btn btn-ghost" data-act="cancel">取消</button>
          <button class="btn btn-danger" data-act="ok">确认</button>
        </div>
      </div>
    </div>`;
  const close = () => { root.innerHTML = ''; };
  $('[data-act=cancel]', root).onclick = close;
  $('.modal-mask', root).onclick = ev => { if (ev.target === ev.currentTarget) close(); };
  $('[data-act=ok]', root).onclick = () => {
    e.target.dataset.confirmed = '1';
    close();
    e.target.requestSubmit ? e.target.requestSubmit(btn) : e.target.submit();
  };
  document.addEventListener('keydown', function esc(ev) {
    if (ev.key === 'Escape') { close(); document.removeEventListener('keydown', esc); }
  });
  $('[data-act=ok]', root).focus();
});

/* ---- 表单即时校验 ---- */
document.addEventListener('DOMContentLoaded', () => {
  $$('form[data-validate]').forEach(form => {
    form.addEventListener('submit', e => {
      let ok = true;
      $$('[required]', form).forEach(input => {
        const invalid = input.type === 'checkbox'
          ? !$$(`[name="${input.name}"]:checked`, form).length
          : !String(input.value).trim();
        input.classList.toggle('input-invalid', invalid);
        if (invalid) ok = false;
      });
      const lo = $('[name=dose_min]', form), hi = $('[name=dose_max]', form);
      if (lo && hi && lo.value && hi.value && +lo.value > +hi.value) {
        hi.classList.add('input-invalid'); toast('最大剂量不能小于最小剂量', 'error'); ok = false;
      }
      if (!ok) { e.preventDefault(); toast('请检查标红的表单项', 'error'); }
    });
  });

  /* ---- Chip 多选 ---- */
  $$('.chip').forEach(chip => {
    const box = $('input[type=checkbox]', chip);
    if (!box) return;
    const sync = () => chip.classList.toggle('is-on', box.checked);
    box.addEventListener('change', sync);
    sync();
  });

  /* ---- 移动端侧栏 ---- */
  $('#nav-toggle')?.addEventListener('click', () => $('#sidebar')?.classList.toggle('is-open'));
});
