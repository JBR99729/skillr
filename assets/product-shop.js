(function () {
  'use strict';

  const pageSize = 24;
  const storeHost = 'www.teacherspayteachers.com';
  const marketLabels = { au: 'Australia', us: 'US' };
  const subjectLabels = { maths: 'Maths / Math', english: 'English', science: 'Science', 'maths-science': 'Maths / Math & Science' };
  const formatLabels = { worksheets: 'Worksheets & workbooks', slides: 'Teaching slides', bundle: 'Bundle' };
  const matchesMarket = (product, market) => !market || product.market === market ||
    (market === 'us' && Boolean(product.usCurriculumCodes?.length));
  const accessLabels = { paid: 'Paid resources', free: 'Free samples' };

  function parseState(params) {
    const option = (key, labels) => Object.hasOwn(labels, params.get(key)) ? params.get(key) : '';
    const year = params.get('year') || '';
    const page = Number(params.get('page'));
    return {
      q: (params.get('q') || '').trim().slice(0, 160),
      market: option('market', marketLabels),
      year: /^\d{1,2}$/.test(year) ? year : '',
      subject: option('subject', subjectLabels),
      format: params.get('format') === 'all' ? 'all' : option('format', formatLabels),
      access: option('access', accessLabels),
      page: Number.isSafeInteger(page) && page > 0 ? page : 1,
    };
  }

  function listingId(destination) {
    try {
      const url = new URL(destination);
      if (url.protocol !== 'https:' || url.host !== storeHost) return '';
      return url.pathname.match(/^\/Product\/[^/]+-(\d{7,10})\/?$/)?.[1] || '';
    } catch (_) {
      return '';
    }
  }

  function formatOf(product) {
    if (product.isBundle || product.resourceType === 'bundle') return 'bundle';
    if (product.hasSlides || ['teaching-slides', 'teaching-sample'].includes(product.resourceType)) return 'slides';
    return 'worksheets';
  }

  function prepareProducts(items) {
    const unique = new Map();
    for (const product of items) {
      const id = listingId(product.tptUrl);
      if (!product.available || !id || unique.has(id)) continue;
      const format = formatOf(product);
      const standards = [...(product.curriculumCodes || []), ...(product.usCurriculumCodes || [])];
      unique.set(id, {
        ...product, id, format,
        tokens: [product.title, ...standards, ...(product.topics || [])].join(' ').toLowerCase(),
        codes: standards.map(compactCode),
      });
    }
    return [...unique.values()];
  }

  function compactCode(value) {
    return value.toLowerCase().replace(/[^a-z0-9]/g, '');
  }

  function filteredProducts(products, state) {
    const query = state.q.toLowerCase();
    const terms = query.split(/\s+/).filter(Boolean);
    const code = compactCode(query);
    const exact = product => code && product.codes.includes(code);
    return products.filter(product =>
      matchesMarket(product, state.market) &&
      (!state.year || String(product.year) === state.year) &&
      (!state.subject || product.subject === state.subject) &&
      (!state.format || state.format === 'all' || product.format === state.format) &&
      (!state.access || (state.access === 'free') === Boolean(product.free)) &&
      (exact(product) || terms.every(term => product.tokens.includes(term)))
    ).sort((left, right) =>
      Number(Boolean(exact(right))) - Number(Boolean(exact(left))) ||
      Number(Boolean(left.free)) - Number(Boolean(right.free)) ||
      left.title.localeCompare(right.title, 'en', { numeric: true })
    );
  }

  if (typeof module !== 'undefined') module.exports = { parseState, listingId, prepareProducts, filteredProducts };
  if (typeof document === 'undefined') return;

  const finder = document.querySelector('.shop-finder');
  const form = finder?.querySelector('form');
  const results = document.querySelector('#shop-results');
  if (!form || !results) return;

  const grid = results.querySelector('[data-shop-grid]');
  const heading = results.querySelector('h2');
  const status = results.querySelector('[role="status"]');
  const pagination = results.querySelector('nav');
  const featured = document.querySelector('[data-shop-featured]');
  const shortcuts = [...finder.querySelectorAll('[data-shop-query]')].map(link => ({
    link, query: new URL(link.href).searchParams,
  }));
  let products = [];
  let state = parseState(new URLSearchParams(location.search));
  let ready = false;

  function make(tag, text, className) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function productCard(product) {
    const card = make('article', '', 'shop-card');
    card.dataset.shopPlacement = 'results';
    card.dataset.productId = product.id;
    function marketplaceLink(text, className) {
      const link = make('a', text, className);
      link.href = product.tptUrl;
      link.target = '_blank';
      link.rel = 'noopener';
      return link;
    }
    const cover = marketplaceLink('', 'shop-cover');
    cover.setAttribute('aria-label', product.title + ' on Teachers Pay Teachers');
    const image = make('img');
    image.src = product.image;
    image.alt = '';
    image.width = 525;
    image.height = 525;
    image.loading = 'lazy';
    image.decoding = 'async';
    cover.append(image);
    const body = make('div', '', 'shop-card-body');
    const type = product.format === 'bundle' && product.packCount ? product.packCount + '-resource bundle' : formatLabels[product.format];
    const region = product.usCurriculumCodes?.length ? 'Australia & US' : marketLabels[product.market];
    const level = product.usCurriculumCodes?.length && state.market === 'us'
      ? (product.year ? 'Grade ' + product.year : 'Kindergarten') : product.yearLabel;
    const meta = [region, level, product.free ? 'Free sample' : type].filter(Boolean).join(' · ');
    const title = make('h3');
    title.append(marketplaceLink(product.free ? product.title : product.title.replace(/^FREE\s+/i,'')));
    body.append(make('p', meta, 'shop-card-meta'), title);
    if (product.description) body.append(make('p', product.description, 'shop-card-description'));
    const actions = make('div', '', 'shop-card-actions');
    actions.append(marketplaceLink(product.free ? 'Get free sample on TpT' : 'View price on TpT', 'shop-button'));
    const detailUrl = product.previewUrl || product.url;
    if (detailUrl?.startsWith('/products/') && detailUrl.endsWith('/')) {
      const details = make('a', product.previewImages?.length ? 'Look inside' : 'Resource details', 'shop-secondary');
      details.href = detailUrl;
      actions.append(details);
    }
    body.append(actions);
    card.append(cover, body);
    return card;
  }

  function setLevels() {
    const select = form.elements.namedItem('year');
    const levels = [...new Set(products.filter(p => matchesMarket(p, state.market)).map(p => Number(p.year)))].sort((a, b) => a - b);
    select.replaceChildren(new Option('All levels', ''));
    for (const level of levels) {
      const label = state.market === 'us' ? (level ? 'Grade ' + level : 'Kindergarten') :
        state.market === 'au' ? (level ? 'Year ' + level : 'Foundation') :
        (level ? 'Year / Grade ' + level : 'Foundation / Kindergarten');
      select.add(new Option(label, String(level)));
    }
    if (!levels.some(level => String(level) === state.year)) state.year = '';
  }

  function urlFor(next) {
    const target = new URL(location.href);
    for (const [key, value] of Object.entries(next)) {
      if (!value || (key === 'page' && value === 1)) target.searchParams.delete(key);
      else target.searchParams.set(key, value);
    }
    target.hash = '';
    return target;
  }

  function update(next, focus) {
    state = next;
    const url = urlFor(next);
    if (url.href !== location.href) history.pushState(null, '', url);
    render(focus);
  }

  function render(focus) {
    setLevels();
    for (const key of ['q', 'market', 'year', 'subject', 'format', 'access']) {
      form.elements.namedItem(key).value = key === 'format' && state[key] === 'all' ? '' : state[key];
    }
    for (const { link, query } of shortcuts) {
      const next = { ...state, format: query.get('format') || 'all', access: query.get('access') || '', page: 1 };
      link.href = urlFor(next);
      if (state.format === next.format && state.access === next.access) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
    const showResults = Boolean(state.q || state.market || state.year || state.subject || state.format || state.access || state.page > 1);
    featured.hidden = showResults;
    results.hidden = !showResults;
    if (!showResults) {
      if (focus) form.elements.namedItem('q').focus();
      return;
    }
    const filtered = filteredProducts(products, state);
    const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (state.page > pages) {
      state.page = pages;
      history.replaceState(null, '', urlFor(state));
    }
    heading.textContent = state.q ? 'Results for “' + state.q + '”' : state.access === 'free' ? 'Free samples' : 'Teaching resources';
    const count = filtered.length;
    status.textContent = count ? count + (count === 1 ? ' resource' : ' resources') + (pages > 1 ? ' · Page ' + state.page + ' of ' + pages : '') :
      'No resources match these filters. Try a shorter search or clear a filter.';
    const offset = (state.page - 1) * pageSize;
    grid.replaceChildren(...filtered.slice(offset, offset + pageSize).map(productCard));
    pagination.replaceChildren();
    if (state.page > 1) addPageLink('Previous page', state.page - 1);
    if (state.page < pages) addPageLink('Next page', state.page + 1);
    if (focus) heading.focus();
  }

  function addPageLink(label, page) {
    const link = make('a', label, 'shop-button shop-button-light');
    link.dataset.shopQuery = '';
    link.href = urlFor({ ...state, page });
    pagination.append(link);
  }

  function submitFilters(focus) {
    const values = new URLSearchParams(new FormData(form));
    if (!values.get('format')) values.set('format', 'all');
    update(parseState(values), focus);
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    submitFilters(true);
  });
  form.addEventListener('change', event => {
    if (event.target.tagName === 'SELECT') submitFilters(false);
  });
  results.querySelector('[data-shop-reset]').addEventListener('click', () => {
    update(parseState(new URLSearchParams()), true);
  });
  window.addEventListener('popstate', () => {
    if (!ready) return;
    state = parseState(new URLSearchParams(location.search));
    render(false);
  });

  document.addEventListener('click', event => {
    const link = event.target.closest?.('a[href]');
    if (!link) return;
    if (ready && link.hasAttribute('data-shop-query') && event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      update(parseState(new URL(link.href).searchParams), true);
      return;
    }
    if (!window.skillrPublicAnalyticsStarted || typeof window.gtag !== 'function') return;
    const placement = link.closest('[data-shop-placement]')?.dataset.shopPlacement ||
      (link.closest('.shop-folder-fallback') ? 'folders' : '');
    const id = listingId(link.href);
    if (id && placement) window.gtag('event', 'tpt_listing_click', { tpt_product_id: id, placement });
    if (placement === 'store') window.gtag('event', 'tpt_store_click', { placement });
  });

  fetch('/data/print-and-go-products.json')
    .then(response => {
      if (!response.ok) throw new Error('Catalogue unavailable');
      return response.json();
    })
    .then(items => {
      products = prepareProducts(items);
      ready = true;
      finder.hidden = false;
      render(false);
      if (['#shop-folders', '#shop-results'].includes(location.hash) && !results.hidden) heading.focus();
    })
    .catch(() => {
      document.querySelector('.shop-load-error').hidden = false;
      document.querySelector('.shop-folder-fallback').open = true;
    });
}());
