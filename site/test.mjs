// Run from this repository with Node 22+. BYTIME_BROWSER selects Chrome or Edge.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {existsSync} from 'node:fs';
import {mkdir, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const browser = [
  process.env.BYTIME_BROWSER,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/chromium',
  '/usr/bin/google-chrome'
].filter(Boolean).find(existsSync);
assert.ok(browser, '需要已安装的 Chrome 或 Edge。');

const contentTypes = new Map([
  ['/site/', 'text/html'], ['/site/catalog.css', 'text/css'], ['/site/catalog.js', 'text/javascript'],
  ['/site/mark.svg', 'image/svg+xml'], ['/data/dishes.json', 'application/json']
]);
const catalog = JSON.parse(await readFile(join(root, 'data/dishes.json'), 'utf8'));
assert.ok(catalog.dishes.length > 24, '目录须有足够的数据覆盖分页。');
const waitUntil = async (check, message) => {
  for (let attempts = 0; attempts < 100; attempts++) {
    try { if (await check()) return; } catch {}
    await new Promise(resolve => setTimeout(resolve, 50));
  }
  throw new Error(message);
};

const server = createServer(async (request, response) => {
  const path = new URL(request.url, 'http://127.0.0.1').pathname;
  if (!contentTypes.has(path)) { response.writeHead(404).end(); return; }
  const body = await readFile(join(root, path === '/site/' ? 'site/index.html' : path.slice(1)));
  response.writeHead(200, {'Content-Type': contentTypes.get(path) + '; charset=utf-8'}).end(body);
});
const temp = await mkdtemp(join(tmpdir(), 'bytime-catalog-browser-'));
let processChrome, socket;
try {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const origin = 'http://127.0.0.1:' + server.address().port;
  processChrome = spawn(browser, [
    '--headless=new', '--disable-background-networking', '--disable-extensions', '--no-first-run',
    '--no-default-browser-check', '--remote-debugging-port=0', '--remote-debugging-address=127.0.0.1',
    '--user-data-dir=' + temp, 'about:blank'
  ], {windowsHide: true, stdio: 'ignore'});
  let debugPort;
  await waitUntil(async () => {
    debugPort = Number((await readFile(join(temp, 'DevToolsActivePort'), 'utf8')).split(/\r?\n/)[0]);
    return Boolean(debugPort);
  }, 'Chrome 调试地址未就绪');
  const debug = await fetch('http://127.0.0.1:' + debugPort + '/json/list').then(response => response.json());
  socket = new WebSocket(debug.find(view => view.type === 'page').webSocketDebuggerUrl);
  await new Promise((open, fail) => {
    socket.addEventListener('open', open, {once: true});
    socket.addEventListener('error', fail, {once: true});
  });
  const pending = new Map();
  const failures = [];
  const outside = [];
  let sequence = 0;
  socket.addEventListener('message', ({data}) => {
    const message = JSON.parse(data);
    if (message.id && pending.has(message.id)) {
      const {ok, fail, expiry} = pending.get(message.id);
      pending.delete(message.id);
      clearTimeout(expiry);
      if (message.error) fail(new Error(message.error.message));
      else ok(message.result);
    } else if (message.method === 'Runtime.exceptionThrown') {
      failures.push(message.params.exceptionDetails);
    } else if (message.method === 'Network.requestWillBeSent') {
      const url = message.params.request.url;
      if (url.startsWith('http') && new URL(url).origin !== origin) outside.push(url);
    }
  });
  const send = (method, params = {}) => new Promise((ok, fail) => {
    const id = ++sequence;
    const expiry = setTimeout(() => {
      pending.delete(id);
      fail(new Error('Chrome 指令超时 ' + method));
    }, 5000);
    pending.set(id, {ok, fail, expiry});
    socket.send(JSON.stringify({id, method, params}));
  });
  const evaluate = async expression => {
    const value = await send('Runtime.evaluate', {expression, returnByValue: true});
    assert.equal(value.exceptionDetails, undefined);
    return value.result.value;
  };
  const viewport = (width, height) => send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: width < 670
  });
  const setValue = (selector, value, type) => evaluate(
    '(()=>{const el=document.querySelector('+JSON.stringify(selector)+');el.value='+
    JSON.stringify(value)+';el.dispatchEvent(new Event('+JSON.stringify(type)+',{bubbles:true}))})()'
  );
  const shot = async name => {
    if (!process.env.BYTIME_CATALOG_SCREENSHOTS) return;
    const folder = resolve(process.env.BYTIME_CATALOG_SCREENSHOTS);
    await mkdir(folder, {recursive: true});
    const screenshot = await send('Page.captureScreenshot', {format: 'png'});
    await writeFile(join(folder, name + '.png'), Buffer.from(screenshot.data, 'base64'));
  };
  await send('Network.enable');
  await send('Page.enable');
  await send('Runtime.enable');
  await viewport(1360, 890);
  await send('Page.navigate', {url: origin + '/site/'});
  await waitUntil(() => evaluate('document.querySelectorAll(".dish-title").length>0'), '真实资料没有显示在页面。');
  assert.equal(await evaluate('Number(document.querySelector("[data-total]").textContent.replaceAll(",",""))'), catalog.dishes.length);
  assert.equal(await evaluate('document.documentElement.lang'), 'zh-CN');
  const headline = await evaluate('document.querySelector(".dish-title").textContent');
  await shot('nutrition-catalog-desktop');
  await evaluate('document.querySelector("[data-next]").click()');
  assert.notEqual(await evaluate('document.querySelector(".dish-title").textContent'), headline);

  const testedDish = catalog.dishes.find(row => row.kcalPer100g > 10 && row.kind === 'dish') ?? catalog.dishes.find(row => row.kcalPer100g > 10);
  await setValue('#search', String(testedDish.id), 'input');
  assert.equal(await evaluate('document.querySelector(".dish-title").textContent'), testedDish.nameZh || testedDish.name);
  await setValue('#grams', '150', 'input');
  const displayed = await evaluate('document.querySelector(".energy-value").firstChild.textContent');
  assert.equal(displayed, new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 1}).format(testedDish.kcalPer100g * 1.5));
  assert.ok((await evaluate('document.querySelector(".dish-source").href')).startsWith('https://'));

  await setValue('#search', '鸡肉', 'input');
  assert.ok(await evaluate('document.querySelectorAll(".dish-title").length>0'));
  await setValue('#search', '步时不存在的示例菜', 'input');
  assert.ok(await evaluate('document.querySelector(".empty").textContent.includes("没有找到")'));
  await evaluate('document.querySelector(".empty button").click()');
  await setValue('#grams', '100', 'input');
  await viewport(390, 844);
  await setValue('#category', testedDish.category, 'change');
  assert.equal(await evaluate('document.querySelector("#result-title").textContent'), testedDish.category);
  await setValue('#sort', 'asc', 'change');
  const values = await evaluate('Array.from(document.querySelectorAll(".energy-value"),el=>Number(el.firstChild.textContent.replaceAll(",","")))');
  assert.ok(values.length > 0);
  assert.deepEqual(values, [...values].sort((a, b) => a - b));
  await evaluate('window.scrollTo(0,0)');
  assert.ok(await evaluate('document.documentElement.scrollWidth<=innerWidth'));
  await shot('nutrition-catalog-mobile');
  assert.deepEqual(outside, [], '页面打开或使用筛选时不应访问外部站点');
  assert.deepEqual(failures, [], '浏览器不应抛出脚本异常');
  console.log('通过桌面和手机的目录加载、分类、中文食材词搜索、份量换算、排序、翻页与来源校验。');
} finally {
  socket?.close();
  if (processChrome?.exitCode === null) {
    const ended = once(processChrome, 'exit');
    processChrome.kill();
    await ended.catch(() => {});
  }
  await new Promise(resolveServer => server.close(resolveServer));
  if (dirname(resolve(temp)) === resolve(tmpdir()) && basename(temp).startsWith('bytime-catalog-browser-')) {
    await rm(temp, {recursive: true, force: true, maxRetries: 5, retryDelay: 150});
  }
}
