(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  const key = 'splify2-theme';
  let mode = 'system';
  try {
    const saved = localStorage.getItem(key);
    if (saved === 'light' || saved === 'dark') mode = saved;
  } catch { /* Выбор действует до перезагрузки. */ }

  function paint() {
    const dark = mode === 'system' ? system.matches : mode === 'dark';
    root.dataset.theme = dark ? 'dark' : 'light';
    document.querySelectorAll('[data-mode]').forEach(button => {
      button.setAttribute('aria-pressed', button.dataset.mode === mode);
    });
    document.querySelectorAll('[data-shot]').forEach(link => {
      const source = link.querySelector('source');
      source.media = dark ? 'all' : 'not all';
      link.href = dark ? source.srcset : link.querySelector('img').src;
    });
  }
  root.classList.add('js');
  paint();
  system.addEventListener('change', paint);

  document.addEventListener('DOMContentLoaded', () => {
    paint();
    const bar = document.querySelector('.bar');
    if (!bar) return;
    const burger = bar.querySelector('.burger');
    const menus = bar.querySelectorAll('details');
    const closeNav = () => burger.setAttribute('aria-expanded', 'false');
    burger.hidden = false;
    burger.addEventListener('click', () => {
      burger.setAttribute('aria-expanded', burger.getAttribute('aria-expanded') !== 'true');
    });
    document.addEventListener('click', event => {
      menus.forEach(menu => {
        if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false;
      });
      if (!bar.contains(event.target) || event.target.closest('a,.themes')) closeNav();
    });
    document.addEventListener('focusin', event => {
      menus.forEach(menu => {
        if (!menu.contains(event.target)) menu.open = false;
      });
      if (!bar.contains(event.target)) closeNav();
    });
    document.addEventListener('keydown', event => {
      if (event.key !== 'Escape') return;
      const menu = bar.querySelector('details[open]');
      if (menu) {
        menu.open = false;
        menu.querySelector('summary').focus();
      } else if (burger.getAttribute('aria-expanded') === 'true') {
        closeNav();
        burger.focus();
      }
    });
    bar.querySelectorAll('[data-mode]').forEach(button => {
      button.onclick = () => {
        mode = button.dataset.mode;
        try { localStorage.setItem(key, mode); } catch { /* Хранилище отключено. */ }
        paint();
        button.closest('details').open = false;
        bar.querySelector('.themes summary').focus();
      };
    });

    const feedback = document.querySelector('#feedback');
    let timer;
    document.querySelectorAll('.copy').forEach(button => {
      button.hidden = false;
      button.onclick = async () => {
        const code = button.parentElement.querySelector('code');
        try {
          await navigator.clipboard.writeText(code.textContent);
          feedback.textContent = 'Скопировано';
        } catch {
          const range = document.createRange();
          range.selectNodeContents(code);
          getSelection().removeAllRanges();
          getSelection().addRange(range);
          feedback.textContent = 'Текст выделен. Скопируйте его вручную.';
        }
        clearTimeout(timer);
        timer = setTimeout(() => { feedback.textContent = ''; }, 3200);
      };
    });

    const arch = document.querySelector('#arch');
    if (arch) {
      arch.parentElement.hidden = false;
      const examples = [...document.querySelectorAll('.package code')].map(code => ({
        code, template: code.textContent, copy: code.closest('.snippet').querySelector('.copy')
      }));
      function setPackages() {
        document.querySelector('#arch-info').hidden = Boolean(arch.value);
        examples.forEach(({code, template, copy}) => {
          code.textContent = template.replace('ARCH', arch.value || 'ARCH');
          copy.disabled = !arch.value;
        });
      }
      arch.addEventListener('change', setPackages);
      setPackages();
    }

    const search = document.querySelector('.filter input');
    if (search) {
      search.parentElement.hidden = false;
      const sections = [...document.querySelectorAll('.guide section')];
      const normalize = s => s.toLowerCase().replaceAll('ё', 'е');
      function filter() {
        const words = normalize(search.value).trim().split(/\s+/);
        for (const section of sections) {
          const group = section.querySelector('h2').textContent;
          section.querySelectorAll('li').forEach(row => {
            const text = normalize([group, row.textContent, row.dataset.terms].join(' '));
            row.hidden = !words.every(word => text.includes(word));
          });
          section.hidden = !section.querySelector('li:not([hidden])');
        }
        document.querySelector('.empty').hidden = sections.some(section => !section.hidden);
      }
      search.addEventListener('input', filter);
      filter();
    }
  });
})();
