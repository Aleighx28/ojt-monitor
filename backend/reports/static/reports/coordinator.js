function initializePlacements(main) {
  const search = main.querySelector('#placement-search');
  if (!search) return;
  search.setAttribute('aria-keyshortcuts', '/');
  main.querySelector('.search-key').hidden = false;
  const count = main.querySelector('#placement-count');
  const clear = main.querySelector('#clear-placement-filters');
  const empty = main.querySelector('#no-placement-matches');
  const rows = [...main.querySelectorAll('[data-placement]')];
  const statuses = [...main.querySelectorAll('button[data-status]')];
  const metrics = [...main.querySelectorAll('button[data-metric]')];
  let status = '', metric = '';

  function update() {
    const terms = search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const row of rows) {
        const data = row.dataset;
        const matchesMetric = !metric || (metric === 'active'
          ? data.status === 'active'
          : data[metric] === 'true' || Number(data[metric]) > 0);
        row.hidden = Boolean((status && data.status !== status) || !matchesMetric ||
          !terms.every(term => data.search.toLowerCase().includes(term)));
        if (!row.hidden) visible++;
    }
    count.textContent = `${visible} record${visible === 1 ? '' : 's'}`;
    empty.hidden = visible > 0 || rows.length === 0;
    clear.hidden = !(terms.length || status || metric);
    for (const button of statuses) button.setAttribute('aria-pressed', button.dataset.status === status);
    for (const button of metrics) button.setAttribute('aria-pressed', button.dataset.metric === metric);
  }

  search.addEventListener('input', update);
  for (const button of statuses) button.addEventListener('click', () => {
    status = button.dataset.status;
    metric = '';
    update();
  });
  for (const button of metrics) button.addEventListener('click', () => {
    metric = metric === button.dataset.metric ? '' : button.dataset.metric;
    status = metric === 'active' ? 'active' : '';
    update();
  });
  clear.addEventListener('click', () => {
    search.value = status = metric = '';
    update();
    search.focus();
  });
  for (const button of main.querySelectorAll('.view-placement')) {
    button.addEventListener('click', () => document.getElementById(button.dataset.dialog).showModal());
  }
}

const main = document.querySelector('#main-content');
const moduleLinks = [...document.querySelectorAll('[data-module-link]')];
const modulePaths = new Set(moduleLinks.map(link => new URL(link.href).pathname));
const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
let pending;
let entrance;
let renderedUrl = new URL(location.href);

initializePlacements(main);

document.addEventListener('keydown', event => {
  if (event.defaultPrevented || event.key !== '/' || event.repeat ||
      event.ctrlKey || event.metaKey || event.altKey ||
      event.target.closest('input, textarea, select, [contenteditable], dialog')) return;
  const search = main.querySelector('#placement-search');
  if (!search || main.querySelector('dialog[open]')) return;
  event.preventDefault();
  search.focus();
});

function isModule(url) {
  return url.origin === location.origin && modulePaths.has(url.pathname) && !url.hash;
}

async function openModule(url, { fromHistory = false } = {}) {
  pending?.abort();
  const request = new AbortController();
  pending = request;
  main.setAttribute('aria-busy', 'true');

  try {
    const response = await fetch(url, { signal: request.signal, headers: { Accept: 'text/html' } });
    if (!response.ok || response.redirected) throw new Error('Full navigation required');
    const html = new DOMParser().parseFromString(await response.text(), 'text/html');
    const content = html.querySelector('#main-content');
    if (request.signal.aborted) return;
    if (!content || !html.querySelector('[data-module-link][aria-current="page"]')) {
      throw new Error('Dashboard module required');
    }

    if (!fromHistory) history.pushState(null, '', url);
    for (const link of moduleLinks) {
      const current = new URL(link.href).pathname === url.pathname;
      link.classList.toggle('active', current);
      if (current) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    document.title = html.title;
    renderedUrl = url;
    entrance?.cancel();
    main.replaceChildren(...content.childNodes);
    initializePlacements(main);
    window.scrollTo({ top: 0, behavior: 'instant' });
    main.focus({ preventScroll: true });
    if (!motion.matches && main.animate) {
      entrance = main.animate([{ opacity: 0.86 }, { opacity: 1 }], {
        duration: 150,
        easing: 'ease-out',
      });
    }
  } catch {
    if (!request.signal.aborted) {
      if (fromHistory) location.replace(url);
      else location.assign(url);
    }
  } finally {
    if (pending === request) {
      main.removeAttribute('aria-busy');
      pending = undefined;
    }
  }
}

if (moduleLinks.length) {
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[data-module-link], a[data-module-action]');
    if (!link || link.target || link.hasAttribute('download')) return;
    const url = new URL(link.href);
    if (!isModule(url)) return;
    event.preventDefault();
    if (url.href === location.href) pending?.abort();
    else openModule(url);
  });

  window.addEventListener('popstate', () => {
    const url = new URL(location.href);
    if (url.pathname === renderedUrl.pathname && url.search === renderedUrl.search) {
      pending?.abort();
      return;
    }
    if (isModule(url)) openModule(url, { fromHistory: true });
    else location.reload();
  });
}
