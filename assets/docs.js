// Документация: раскрытие дерева на телефоне, поиск, подсветка оглавления.
(() => {
  const toggle = document.querySelector('.tree-toggle');
  if (toggle) toggle.onclick = () => toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true');

  const input = document.querySelector('#doc-q');
  const list = document.querySelector('#doc-results');
  let pages = null;
  const norm = s => s.toLowerCase().replaceAll('ё', 'е');
  const esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);

  async function load() {
    if (pages) return pages;
    const r = await fetch('/docs/search.json');
    pages = (await r.json()).map(p => ({...p, t: norm(p.title), h: p.heads.map(([id, t]) => [id, t, norm(t)]), x: norm(p.text)}));
    return pages;
  }

  function search(q) {
    const words = norm(q).trim().split(/\s+/).filter(Boolean);
    const hits = [];
    for (const p of pages) {
      const all = p.t + ' ' + p.h.map(h => h[2]).join(' ') + ' ' + p.x;
      if (!words.every(w => all.includes(w))) continue;
      let score = words.filter(w => p.t.includes(w)).length * 10;
      const head = p.h.find(h => words.every(w => h[2].includes(w))) || p.h.find(h => words.some(w => h[2].includes(w)));
      if (head) score += 5;
      hits.push({p, head, score});
    }
    return hits.sort((a, b) => b.score - a.score).slice(0, 12);
  }

  let pos = -1;
  function show(hits) {
    pos = -1;
    list.hidden = false;
    list.innerHTML = hits.length ? hits.map(({p, head}) =>
      `<li><a href="${p.url}${head ? '#' + head[0] : ''}">${esc(head ? head[1] : p.title)}<span>${esc(p.section)} · ${esc(p.title)}</span></a></li>`
    ).join('') : '<li class="none">Ничего не найдено</li>';
  }

  if (input) {
    input.addEventListener('input', async () => {
      const q = input.value.trim();
      if (q.length < 2) { list.hidden = true; return; }
      await load();
      show(search(q));
    });
    input.addEventListener('keydown', e => {
      const links = [...list.querySelectorAll('a')];
      if (e.key === 'Escape') { list.hidden = true; return; }
      if (!links.length || list.hidden) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        pos = (pos + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
        links.forEach((a, i) => a.setAttribute('aria-selected', i === pos));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        location.href = links[Math.max(pos, 0)].href;
      }
    });
    document.addEventListener('click', e => { if (!e.target.closest('.doc-search')) list.hidden = true; });
  }

  const toc = [...document.querySelectorAll('.doc-toc a')];
  if (toc.length && 'IntersectionObserver' in window) {
    const heads = toc.map(a => document.getElementById(a.hash.slice(1))).filter(Boolean);
    const seen = new Set();
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => e.isIntersecting ? seen.add(e.target) : seen.delete(e.target));
      const first = heads.find(h => seen.has(h));
      if (!first) return;
      toc.forEach(a => a.classList.toggle('on', a.hash === '#' + first.id));
    }, {rootMargin: '0px 0px -70% 0px'});
    heads.forEach(h => io.observe(h));
  }
})();
