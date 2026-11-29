/* static/js/chart.js —— 原生 SVG 分类分布图 */
document.addEventListener('DOMContentLoaded', () => {
  const dataNode = document.querySelector('#dist-data');
  const holder = document.querySelector('#dist-chart');
  if (!dataNode || !holder) return;
  try {
    const data = JSON.parse(dataNode.textContent).slice(0, 10);
    const max = Math.max(...data.map(d => d[1]), 1);
    const rowH = 34, W = 560, labelW = 110, barW = 380;
    const H = data.length * rowH + 20;
    const rows = data.map(([name, n], i) => {
      const y = i * rowH + 10, w = Math.max(2, n / max * barW);
      return `<text x="0" y="${y + 16}" class="svg-label">${escapeHtml(name)}</text>
              <rect x="${labelW}" y="${y + 3}" width="${barW}" height="18" rx="4" fill="#f0ece1"/>
              <rect x="${labelW}" y="${y + 3}" width="${w}" height="18" rx="4" fill="#3f6f5f"/>
              <text x="${labelW + barW + 10}" y="${y + 16}" class="svg-value">${n}</text>`;
    }).join('');
    holder.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="药材功效分类分布" class="dist-svg">${rows}</svg>`;
  } catch(e) { holder.innerHTML = '<p class="muted small">图表数据加载失败</p>'; }
});
