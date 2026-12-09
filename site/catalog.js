(() => {
  'use strict';

  const PAGE_SIZE = 24;
  const byName = new Intl.Collator('zh-CN', {numeric: true, sensitivity: 'base'});
  const decimal = new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 1});
  const integer = new Intl.NumberFormat('zh-CN');
  const sourceDefault = 'https://fdc.nal.usda.gov/data-documentation/';
  const kindNames = {dish: '菜品', food: '食物', drink: '饮品', condiment: '调味料'};
  const categoryOrder = new Map([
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
  const state = {data: [], categories: [], category: '', page: 1};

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
    const entries = [['', state.data.length], ...state.categories];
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

  function dishRow(dish, weight) {
    const item = create('article', 'dish-line');
    const header = create('div', 'dish-content');
    header.append(create('h4', 'dish-title', dish.nameZh || dish.name));
    const secondary = [dish.nameZh ? dish.name : '', kindNames[dish.kind], dish.categoryEnglish].filter(Boolean);
    if (secondary.length) header.append(create('p', 'dish-subtitle', secondary.join(' · ')));

    const energy = create('div', 'dish-energy');
    const value = weight === null ? dish.kcalPer100g : dish.kcalPer100g * weight / 100;
    const primary = create('strong', 'energy-value', decimal.format(value));
    primary.append(create('small', '', ' 千卡'));
    energy.append(primary);
    if (weight !== null && weight !== 100) {
      energy.append(create('small', 'energy-basis', '原值 ' + decimal.format(dish.kcalPer100g) + '／百克'));
    }

    const fallback = /^\d+$/.test(String(dish.id)) ? 'https://fdc.nal.usda.gov/food-details/' + dish.id + '/nutrients' : sourceDefault;
    const link = create('a', 'dish-source', '来源原文');
    link.href = trustedSource(dish.sourceUrl, fallback);
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', '查看 ' + (dish.nameZh || dish.name) + ' 的来源原文');
    item.append(header, energy, link);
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
    const filtered = state.data.filter(dish =>
      (!state.category || dish.category === state.category) && (!query || matches(dish, query)));
    if (order === 'asc') filtered.sort((a, b) => a.kcalPer100g - b.kcalPer100g || byName.compare(a.name, b.name));
    if (order === 'desc') filtered.sort((a, b) => b.kcalPer100g - a.kcalPer100g || byName.compare(a.name, b.name));
    const maxPage = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
    state.page = Math.min(state.page, maxPage);
    const first = (state.page - 1) * PAGE_SIZE;
    const visible = filtered.slice(first, first + PAGE_SIZE);
    title.textContent = state.category || '全部菜品';
    summary.textContent = integer.format(filtered.length) + ' 条结果' +
      (filtered.length ? ' · 当前显示 ' + integer.format(first + 1) + ' 至 ' + integer.format(first + visible.length) + ' 条' : '');
    energyLabel.textContent = '千卡 / ' + decimal.format(weight ?? 100) + ' 克';
    const hint = find('#grams-hint');
    hint.textContent = weight === null ? '请输入 0.1 至 10,000 克。当前显示每百克数值。' : '请输入 0.1 至 10,000 克。';
    hint.className = weight === null ? 'weight-warning' : 'sr-only';
    syncCategory();

    if (!visible.length) {
      showEmpty('没有找到符合条件的菜品。可试试英文原名、常见食材或来源编号。', '清除筛选', () => {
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

  function indexDish(dish) {
    if (typeof dish.name !== 'string' || !dish.name.trim() || typeof dish.category !== 'string' || !dish.category.trim() ||
        typeof dish.kcalPer100g !== 'number' || !Number.isFinite(dish.kcalPer100g) || dish.kcalPer100g < 0) return null;
    return {...dish, searchIndex: normalized([dish.name, dish.nameZh, dish.category, dish.categoryEnglish, dish.id, kindNames[dish.kind]].join(' '))};
  }

  async function start() {
    const inputs = [search, sort, category, grams];
    inputs.forEach(input => { input.disabled = true; });
    try {
      const response = await fetch('../data/dishes.json');
      if (!response.ok) throw new Error('catalog response');
      const collection = await response.json();
      if (!Array.isArray(collection.dishes)) throw new Error('catalog format');
      const data = collection.dishes.map(indexDish).filter(Boolean);
      if (!data.length) throw new Error('catalog empty');
      state.data = data.sort((a, b) =>
        ((categoryOrder.get(a.category) ?? categoryOrder.size) - (categoryOrder.get(b.category) ?? categoryOrder.size)) ||
        byName.compare(a.category, b.category) || Number(Boolean(b.nameZh)) - Number(Boolean(a.nameZh)) ||
        byName.compare(a.nameZh || a.name, b.nameZh || b.name));
      const counts = new Map();
      for (const dish of state.data) counts.set(dish.category, (counts.get(dish.category) ?? 0) + 1);
      state.categories = [...counts];
      find('[data-total]').textContent = integer.format(state.data.length);
      find('[data-category-count]').textContent = integer.format(counts.size);
      const source = collection.source || {};
      if (source.version) find('[data-dataset]').textContent += ' · ' + String(source.version);
      find('[data-source-url]').href = trustedSource(source.url, sourceDefault);
      drawCategoryMenu();
      inputs.forEach(input => { input.disabled = false; });
      drawResults();
    } catch {
      summary.textContent = '菜品资料暂未加载';
      showEmpty('暂时无法读取菜品资料。请重新加载，或直接下载目录数据。', '重新加载', start);
    }
  }

  search.addEventListener('input', () => { state.page = 1; drawResults(); });
  sort.addEventListener('change', () => { state.page = 1; drawResults(); });
  category.addEventListener('change', () => switchCategory(category.value));
  grams.addEventListener('input', drawResults);
  previous.addEventListener('click', () => changePage(-1));
  next.addEventListener('click', () => changePage(1));
  start();
})();
