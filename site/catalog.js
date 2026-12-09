(() => {
  'use strict';

  const PAGE_SIZE = 24;
  const byName = new Intl.Collator('zh-CN', {numeric: true, sensitivity: 'base'});
  const decimal = new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 2});
  const integer = new Intl.NumberFormat('zh-CN');
  const sourceDefault = 'https://fdc.nal.usda.gov/data-documentation/';
  const kindNames = {dish: '菜品', food: '食物', drink: '饮品', condiment: '调味料'};
  const collections = {
    chinese: {
      label: '中餐配方库', file: 'chinese-dishes.json',
      basis: '中餐热量按示例配方估算，实值随食材、用油和做法变化。'
    },
    research: {
      label: '八大菜系研究', file: 'research-dishes.json',
      basis: '八大菜系研究按标准化菜谱和食物成分数据计算营养。'
    },
    usda: {
      label: '美国饮食调查', file: 'dishes.json',
      basis: '调查条目保留来源原名与分类，反映对应调查菜式和做法。'
    }
  };
  const categoryOrder = new Map([
    '牛羊肉', '猪肉', '禽蛋', '鱼虾海鲜', '蔬菜豆制品', '米饭面食', '家常汤粥', '中式点心',
    '亚洲风味', '米饭与面食', '肉禽与海鲜', '蔬菜与豆类', '汤品与炖菜', '汉堡、披萨与卷饼',
    '蛋类与早餐', '烘焙、甜点与零食', '乳品与水果', '饮品', '油脂与调味'
  ].map((label, index) => [label, index]));
  const searchTerms = new Map([
    ['米饭', ['rice']], ['炒饭', ['fried rice']], ['牛肉', ['beef']], ['鸡肉', ['chicken']],
    ['鸡胸肉', ['chicken breast']], ['猪肉', ['pork']], ['羊肉', ['lamb']], ['鸡蛋', ['egg']],
    ['面条', ['noodle']], ['意面', ['pasta', 'spaghetti']], ['牛肉面', ['beef noodle', 'noodle with beef', 'noodles with beef']],
    ['豆腐', ['tofu']], ['西兰花', ['broccoli']], ['胡萝卜', ['carrot']], ['番茄', ['tomato']],
    ['土豆', ['potato']], ['三文鱼', ['salmon']], ['金枪鱼', ['tuna']], ['虾', ['shrimp']], ['烤鱼', ['grilled fish', 'broiled fish']],
    ['披萨', ['pizza']], ['汉堡', ['hamburger', 'cheeseburger']], ['三明治', ['sandwich']],
    ['沙拉', ['salad']], ['饺子', ['dumpling', 'potsticker']], ['寿司', ['sushi']],
    ['燕麦', ['oat']], ['香蕉', ['banana']], ['苹果', ['apple']],
    ['酸奶', ['yogurt']], ['牛奶', ['milk']], ['咖啡', ['coffee']], ['豆浆', ['soy milk', 'soymilk']],
    ['冰淇淋', ['ice cream']], ['巧克力', ['chocolate']]
  ]);

  const find = selector => document.querySelector(selector);
  const search = find('#search');
  const sort = find('#sort');
  const category = find('#category');
  const grams = find('#grams');
  const title = find('#result-title');
  const summary = find('[data-result-summary]');
  const output = find('[data-results]');
  const groupButtons = find('[data-categories]');
  const paging = find('[data-paging]');
  const previous = find('[data-prev]');
  const next = find('[data-next]');
  const energyLabel = find('[data-energy-label]');
  const collectionButtons = [...document.querySelectorAll('[data-collection]')];
  const state = {data: [], collection: '', category: '', page: 1, expanded: new Set()};

  function create(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function normalized(text) {
    return String(text ?? '').normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
  }

  function trustedSource(url, fallback) {
    try {
      const address = new URL(url);
      if (address.protocol === 'https:' && /(^|\.)usda\.gov$/.test(address.hostname)) return address.href;
    } catch {
      // The default is an official USDA destination.
    }
    return fallback;
  }

  function showEmpty(message, action, handler) {
    const box = create('div', 'empty');
    box.append(create('p', '', message));
    if (action) {
      const button = create('button', '', action);
      button.type = 'button';
      button.addEventListener('click', handler);
      box.append(button);
    }
    output.replaceChildren(box);
  }

  function drawCategoryMenu() {
    const data = collectionRows();
    const counts = new Map();
    for (const dish of data) counts.set(dish.category, (counts.get(dish.category) ?? 0) + 1);
    const entries = [['', data.length], ...counts];
    groupButtons.replaceChildren();
    category.replaceChildren();
    for (const [key, count] of entries) {
      const label = key || '全部菜品';
      const button = create('button', 'cat-btn');
      button.type = 'button';
      button.dataset.category = key;
      button.append(create('span', '', label), create('small', '', integer.format(count)));
      button.addEventListener('click', () => switchCategory(key));
      groupButtons.append(button);

      const option = create('option', '', label + '（' + integer.format(count) + '）');
      option.value = key;
      category.append(option);
    }
  }

  function collectionRows() {
    return state.collection ? state.data.filter(dish => dish.collection === state.collection) : state.data;
  }

  function switchCollection(collection) {
    state.collection = collection;
    state.category = '';
    state.page = 1;
    for (const button of collectionButtons) {
      button.setAttribute('aria-pressed', String(button.dataset.collection === collection));
    }
    search.placeholder = collection === 'usda' ? '按菜名、分类或来源编号搜索' : '例如 红烧牛肉、鱼香肉丝';
    find('[data-result-basis]').textContent = collections[collection]?.basis ||
      '同名菜可能列出不同来源的参考值，实际热量随配方和用量变化。';
    drawCategoryMenu();
    drawResults();
  }

  function switchCategory(value) {
    state.category = value;
    state.page = 1;
    drawResults();
  }

  function syncCategory() {
    category.value = state.category;
    for (const button of groupButtons.children) {
      button.setAttribute('aria-pressed', String(button.dataset.category === state.category));
    }
  }

  function matches(item, query) {
    if (item.searchIndex.includes(query)) return true;
    const words = query.split(/[\s,，、]+/).filter(Boolean);
    return words.every(word =>
      item.searchIndex.includes(word) || (searchTerms.get(word) || []).some(candidate => item.searchIndex.includes(candidate)));
  }

  function servingWeight() {
    const value = grams.valueAsNumber;
    if (!grams.value) {
      grams.setAttribute('aria-invalid', 'false');
      return 100;
    }
    const valid = Number.isFinite(value) && grams.validity.valid;
    grams.setAttribute('aria-invalid', String(!valid));
    return valid ? value : null;
  }

  function officialFdc(id) {
    return /^\d+$/.test(String(id)) ? 'https://fdc.nal.usda.gov/food-details/' + id + '/nutrients' : sourceDefault;
  }

  function sourceLink(label, href) {
    const link = create('a', 'dish-source', label);
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  function recipePanel(dish) {
    const panel = create('div', 'recipe-panel');
    panel.id = 'recipe-' + dish.id;
    panel.hidden = !state.expanded.has(dish.id);
    panel.append(create('p', 'recipe-yield', '示例配方成品约 ' + decimal.format(dish.yieldGrams) + ' 克'));
    if (dish.note) panel.append(create('p', 'recipe-note', dish.note));
    const ingredients = create('ul', 'recipe-ingredients');
    for (const ingredient of dish.ingredients) {
      const entry = create('li', '');
      entry.append(sourceLink(ingredient.name, trustedSource(ingredient.sourceUrl, officialFdc(ingredient.fdcId))),
        create('span', '', decimal.format(ingredient.grams) + ' 克'));
      ingredients.append(entry);
    }
    panel.append(ingredients);
    const toggle = create('button', 'dish-source recipe-toggle', '查看配方');
    toggle.type = 'button';
    toggle.setAttribute('aria-controls', panel.id);
    function sync() {
      const label = panel.hidden ? '查看配方' : '收起配方';
      toggle.setAttribute('aria-expanded', String(!panel.hidden));
      toggle.setAttribute('aria-label', label + '，' + dish.name);
      toggle.textContent = label;
    }
    toggle.addEventListener('click', () => {
      if (panel.hidden) state.expanded.add(dish.id);
      else state.expanded.delete(dish.id);
      panel.hidden = !panel.hidden;
      sync();
    });
    sync();
    return [toggle, panel];
  }

  function dishRow(dish, weight) {
    const item = create('article', 'dish-line');
    const header = create('div', 'dish-content');
    header.append(create('h4', 'dish-title', dish.nameZh || dish.name));
    const recipeWeight = Number.isFinite(dish.referenceGrams) ? '原配方 ' + decimal.format(dish.referenceGrams) + ' 克' : '';
    const secondary = dish.collection === 'chinese' ? ['步时示例配方估算', dish.category] :
      dish.collection === 'research' ? ['八大菜系研究配方估算', dish.category, dish.preparation, recipeWeight].filter(Boolean) :
      ['美国饮食调查', kindNames[dish.kind], dish.nameZh ? dish.name : '', dish.categoryEnglish].filter(Boolean);
    if (secondary.length) header.append(create('p', 'dish-subtitle', secondary.join(' · ')));
    if (dish.collection === 'research' && dish.note) {
      header.append(create('p', 'recipe-note', dish.note));
    }

    const energy = create('div', 'dish-energy');
    const value = weight === null ? dish.kcalPer100g : dish.kcalPer100g * weight / 100;
    const primary = create('strong', 'energy-value', decimal.format(value));
    primary.append(create('small', '', ' 千卡'));
    energy.append(primary);
    if (weight !== null && weight !== 100) {
      energy.append(create('small', 'energy-basis', '原值 ' + decimal.format(dish.kcalPer100g) + '／百克'));
    }

    item.append(header, energy);
    if (dish.collection === 'chinese') {
      item.append(...recipePanel(dish));
    } else if (dish.collection === 'research') {
      const href = comparisonSource(dish.sourceUrl) || 'https://doi.org/10.6084/m9.figshare.32721765.v2';
      const link = sourceLink('研究来源', href);
      link.setAttribute('aria-label', '查看 ' + dish.name + ' 的研究来源');
      item.append(link);
    } else {
      const link = sourceLink('来源原文', trustedSource(dish.sourceUrl, officialFdc(dish.id)));
      link.setAttribute('aria-label', '查看 ' + (dish.nameZh || dish.name) + ' 的来源原文');
      item.append(link);
    }
    return item;
  }

  function table(items, weight) {
    const block = create('div', 'dish-table');
    const columns = create('div', 'dish-line column-label');
    columns.append(create('span', '', '菜品'), create('span', '', '能量'), create('span', '', '出处'));
    block.append(columns);
    for (const dish of items) block.append(dishRow(dish, weight));
    return block;
  }

  function rows(visible, order, weight) {
    const fragment = document.createDocumentFragment();
    if (order !== 'group') {
      fragment.append(table(visible, weight));
      return fragment;
    }
    const groups = new Map();
    for (const dish of visible) {
      if (!groups.has(dish.category)) groups.set(dish.category, []);
      groups.get(dish.category).push(dish);
    }
    for (const [label, items] of groups) {
      fragment.append(create('h3', 'dish-group', label), table(items, weight));
    }
    return fragment;
  }

  function drawResults() {
    const query = normalized(search.value).trim();
    const order = sort.value;
    const weight = servingWeight();
    const filtered = collectionRows().filter(dish =>
      (!state.category || dish.category === state.category) && (!query || matches(dish, query)));
    if (order === 'group' && query) {
      filtered.sort((a, b) => Number(b.exactNames.includes(query)) - Number(a.exactNames.includes(query)));
    }
    if (order === 'asc') filtered.sort((a, b) => a.kcalPer100g - b.kcalPer100g || byName.compare(a.name, b.name));
    if (order === 'desc') filtered.sort((a, b) => b.kcalPer100g - a.kcalPer100g || byName.compare(a.name, b.name));
    const maxPage = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
    state.page = Math.min(state.page, maxPage);
    const first = (state.page - 1) * PAGE_SIZE;
    const visible = filtered.slice(first, first + PAGE_SIZE);
    title.textContent = state.category || collections[state.collection]?.label || '全部菜品';
    summary.textContent = integer.format(filtered.length) + ' 条结果' +
      (filtered.length ? ' · 当前显示 ' + integer.format(first + 1) + ' 至 ' + integer.format(first + visible.length) + ' 条' : '');
    energyLabel.textContent = '千卡 / ' + decimal.format(weight ?? 100) + ' 克';
    const hint = find('#grams-hint');
    hint.textContent = weight === null ? '请输入 0.1 至 10,000 克。当前显示每百克数值。' : '请输入 0.1 至 10,000 克。';
    hint.className = weight === null ? 'weight-warning' : 'sr-only';
    syncCategory();

    if (!visible.length) {
      const hint = state.collection === 'usda' ? '可试试原名、常见食材或来源编号。' : '可试试菜名、别名或食材。';
      showEmpty('没有找到符合条件的菜品。' + hint, '清除筛选', () => {
        search.value = '';
        switchCategory('');
        search.focus();
      });
    } else {
      output.replaceChildren(rows(visible, order, weight));
    }
    paging.hidden = maxPage === 1;
    if (!paging.hidden) {
      find('[data-page]').textContent = '第 ' + integer.format(state.page) + ' / ' + integer.format(maxPage) + ' 页';
      previous.disabled = state.page === 1;
      next.disabled = state.page === maxPage;
    }
  }

  function changePage(delta) {
    state.page += delta;
    drawResults();
    const result = find('#results');
    result.scrollIntoView({block: 'start'});
    result.focus({preventScroll: true});
  }

  function indexDish(dish, collection, source) {
    if (collection === 'chinese' &&
        (!Array.isArray(dish.ingredients) || !dish.ingredients.length || !Number.isFinite(dish.yieldGrams))) return null;
    if (collection !== 'usda') dish = {...dish, kcalPer100g: dish.kcal, sourceUrl: dish.sourceUrl || source.url};
    if (typeof dish.name !== 'string' || !dish.name.trim() || typeof dish.category !== 'string' || !dish.category.trim() ||
        typeof dish.kcalPer100g !== 'number' || !Number.isFinite(dish.kcalPer100g) || dish.kcalPer100g < 0) return null;
    const names = [dish.name, dish.nameZh, ...(dish.aliases || [])].filter(Boolean);
    const terms = [...names, dish.category, ...(dish.ingredients || []).map(item => item.name)];
    if (collection === 'usda') terms.push(dish.categoryEnglish, dish.id, kindNames[dish.kind]);
    return {...dish, collection, exactNames: names.map(normalized), searchIndex: normalized(terms.join(' '))};
  }

  async function readCollection(key) {
    const response = await fetch('../data/' + collections[key].file);
    if (!response.ok) throw new Error('catalog response');
    const collection = await response.json();
    if (!Array.isArray(collection.dishes)) throw new Error('catalog format');
    const source = collection.source || {};
    const data = collection.dishes.map(dish => indexDish(dish, key, source)).filter(Boolean);
    if (!data.length) throw new Error('catalog empty');
    return {key, data, source};
  }

  function comparisonSource(url) {
    try {
      const address = new URL(url);
      if (address.protocol === 'https:' && !address.username && !address.password) return address.href;
    } catch {
      return null;
    }
    return null;
  }

  function showResearchSource(source) {
    const citation = find('[data-research-attribution]');
    const href = comparisonSource(source.url) || 'https://doi.org/10.6084/m9.figshare.32721765.v2';
    citation.replaceChildren(
      document.createTextNode((source.method || '八大菜系研究按标准菜谱计算') + '。'),
      sourceLink('原始资料', href),
      document.createTextNode(source.attribution ? ' · ' + source.attribution + '。' : '。'),
      document.createTextNode('本站整理了菜名、分类与每百克营养字段。')
    );
    if (source.license) {
      const licenseUrl = comparisonSource(source.licenseUrl);
      citation.append(licenseUrl ? sourceLink(source.license, licenseUrl) : document.createTextNode(source.license));
    }
    citation.hidden = false;
    find('[data-research-download]').hidden = false;
  }

  async function loadComparisons() {
    try {
      const response = await fetch('../data/source-comparisons.json');
      if (!response.ok) return;
      const {comparisons} = await response.json();
      if (!Array.isArray(comparisons)) return;
      const content = document.createDocumentFragment();
      for (const comparison of comparisons) {
        if (!comparison.name || !Array.isArray(comparison.entries) || !comparison.entries.length) continue;
        const card = create('article', 'comparison-card');
        card.append(create('h3', '', comparison.name), create('p', 'comparison-summary', comparison.summary));
        const entries = create('ul', 'comparison-entries');
        for (const source of comparison.entries) {
          const item = create('li', '');
          const context = create('div', '');
          const href = comparisonSource(source.url);
          context.append(href ? sourceLink(source.source, href) : create('strong', '', source.source),
            create('p', '', source.label));
          item.append(context, create('strong', 'comparison-value', source.value));
          entries.append(item);
        }
        card.append(entries);
        if (comparison.kind === '菜品') {
          const link = create('a', 'comparison-query', '在目录查看');
          link.href = '?q=' + encodeURIComponent(comparison.name);
          link.setAttribute('aria-label', '在目录查看 ' + comparison.name);
          card.append(link);
        }
        content.append(card);
      }
      if (!content.children.length) return;
      find('[data-comparisons]').replaceChildren(content);
      find('#source-comparisons').hidden = false;
      find('[data-comparison-jump]').hidden = false;
    } catch {
      // Comparison data is supplementary to the searchable catalogs.
    }
  }

  async function start() {
    const inputs = [search, sort, category, grams];
    inputs.forEach(input => { input.disabled = true; });
    collectionButtons.forEach(button => { button.disabled = true; });
    try {
      const results = await Promise.allSettled(Object.keys(collections).map(readCollection));
      const available = results.filter(result => result.status === 'fulfilled').map(result => result.value);
      if (!available.length) throw new Error('catalogs unavailable');
      const availableKeys = new Set(available.map(result => result.key));
      const collectionOrder = Object.keys(collections);
      state.data = available.flatMap(result => result.data).sort((a, b) =>
        collectionOrder.indexOf(a.collection) - collectionOrder.indexOf(b.collection) ||
        ((categoryOrder.get(a.category) ?? categoryOrder.size) - (categoryOrder.get(b.category) ?? categoryOrder.size)) ||
        byName.compare(a.category, b.category) || Number(Boolean(b.nameZh)) - Number(Boolean(a.nameZh)) ||
        byName.compare(a.nameZh || a.name, b.nameZh || b.name));
      const chineseCount = available.filter(result => result.key !== 'usda').reduce((total, result) => total + result.data.length, 0);
      find('[data-chinese-total]').textContent = chineseCount ? integer.format(chineseCount) : '—';
      find('[data-total]').textContent = integer.format(state.data.length);
      const usdaSource = available.find(result => result.key === 'usda')?.source;
      if (usdaSource?.version) find('[data-dataset]').textContent = '美国农业部食物与营养数据库 · ' + String(usdaSource.version);
      find('[data-source-url]').href = trustedSource(usdaSource?.url, sourceDefault);
      const research = available.find(result => result.key === 'research')?.source;
      if (research) showResearchSource(research);
      const missing = Object.keys(collections).filter(key => !availableKeys.has(key)).map(key => collections[key].label);
      const notice = find('[data-collection-notice]');
      notice.textContent = missing.length ? missing.join('、') + '暂未加载。可以刷新页面重试。' : '';
      notice.hidden = !missing.length;
      inputs.forEach(input => { input.disabled = false; });
      for (const button of collectionButtons) {
        button.disabled = Boolean(button.dataset.collection && !availableKeys.has(button.dataset.collection));
      }
      switchCollection('');
    } catch {
      summary.textContent = '菜品资料暂未加载';
      showEmpty('暂时无法读取菜品资料。请重新加载，或直接下载目录数据。', '重新加载', start);
    }
  }

  for (const button of collectionButtons) {
    button.addEventListener('click', () => switchCollection(button.dataset.collection));
  }
  search.addEventListener('input', () => { state.page = 1; drawResults(); });
  sort.addEventListener('change', () => { state.page = 1; drawResults(); });
  category.addEventListener('change', () => switchCategory(category.value));
  grams.addEventListener('input', drawResults);
  previous.addEventListener('click', () => changePage(-1));
  next.addEventListener('click', () => changePage(1));
  search.value = (new URLSearchParams(location.search).get('q') || '').slice(0, 100);
  Promise.all([start(), loadComparisons()]).then(() => {
    const comparisonSection = find('#source-comparisons');
    if (location.hash === '#source-comparisons' && !comparisonSection.hidden) comparisonSection.scrollIntoView();
  });
})();
