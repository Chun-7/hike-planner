// Check a locally generated map. Never launch the system browser or use its profile.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { createRequire } = require('node:module');
const { Script } = require('node:vm');
const assert = require('node:assert/strict');

function findShell() {
  const home = os.homedir();
  const base = process.env.PLAYWRIGHT_BROWSERS_PATH && path.isAbsolute(process.env.PLAYWRIGHT_BROWSERS_PATH)
    ? process.env.PLAYWRIGHT_BROWSERS_PATH
    : process.platform === 'win32' ? path.join(home, 'AppData', 'Local', 'ms-playwright')
    : process.platform === 'darwin' ? path.join(home, 'Library', 'Caches', 'ms-playwright')
    : path.join(process.env.XDG_CACHE_HOME || path.join(home, '.cache'), 'ms-playwright');
  if (!fs.existsSync(base)) return;
  const dirs = fs.readdirSync(base).filter(s => /^chromium_headless_shell-\d+$/.test(s))
    .sort((a,b) => b.localeCompare(a, 'en', {numeric:true}));
  for (const dir of dirs) {
    const folder = path.join(base, dir);
    if (!fs.existsSync(path.join(folder, 'INSTALLATION_COMPLETE'))) continue;
    for (const name of ['chrome-headless-shell-win64/chrome-headless-shell.exe', 'chrome-win/headless_shell.exe',
      'chrome-headless-shell-linux64/chrome-headless-shell', 'chrome-linux/headless_shell',
      'chrome-headless-shell-mac-arm64/chrome-headless-shell', 'chrome-headless-shell-mac-x64/chrome-headless-shell',
      'chrome-mac/headless_shell']) {
      const file = path.join(folder, name);
      if (fs.existsSync(file) && fs.realpathSync(file) === file) return file;
    }
  }
}

function staticCheck(html) {
  const match = html.match(/<script\b[^>]*\bdata-route-data[^>]*>([\s\S]*?)<\/script>/i);
  assert(match, '未找到路线数据，请选择直接生成的地图或内嵌片段。');
  const {routes} = JSON.parse(match[1]);
  assert(Array.isArray(routes) && routes.length <= 2, '路线数异常');
  for (const [i, route] of routes.entries()) {
    assert.equal(route.color, i ? 'blue' : 'red');
    assert(route.start && route.finish && route.segments.length);
    for (const s of route.segments) {
      assert(s.path.length >= 2 && s.path.every(p => p.length === 2 && p.every(Number.isFinite)), '轨迹坐标异常');
    }
  }
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/gi)];
  assert(scripts.length, '没有地图交互脚本');
  for (const [, code] of scripts) new Script(code);
  return routes.length;
}

async function inspect() {
  const root = document.querySelector('[data-inline]');
  const get = name => root.querySelector('[data-' + name + ']');
  const {routes} = JSON.parse(get('route-data').textContent);
  if (!routes.length) {
    if (get('empty').hidden) throw Error('缺少空路线提示');
    return '无可绘制路线，已显示状态说明';
  }
  const wait = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  await wait();
  if (!get('world').hasAttribute('transform') || !root.querySelector('[data-marker=endpoint]'))
    throw Error('地图或起终点未渲染');
  if (get('legend').children.length !== routes.length + 1 || get('legend').lastChild.textContent !== '◎起终点')
    throw Error('图例异常');
  const buttons = get('modes').querySelectorAll('button');
  for (const [i, route] of routes.entries()) {
    buttons[i + 1].click();
    await wait();
    const line = root.querySelector('.hike-route[data-color=' + route.color + ']');
    if (getComputedStyle(line).strokeWidth !== (i ? '5px' : '8px') || line.style.display === 'none')
      throw Error('路线切换或线宽异常');
  }
  buttons[0].click();
  for (let i=0; i<6; i++) get('north').dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight'}));
  await wait();
  if (get('arrow').style.transform !== 'rotate(90deg)') throw Error('指南针旋转异常');
  get('north').click();
  await wait();
  if (get('arrow').style.transform !== 'rotate(0deg)') throw Error('指南针复位异常');
  return '离线交互检查通过，路线数 ' + routes.length;
}

async function checkMap(file, check = inspect, screenshot, width = 736, height = 740) {
  const html = fs.readFileSync(file, 'utf8');
  if (check === inspect) staticCheck(html);
  const executablePath = findShell();
  let chromium;
  for (const load of [createRequire(process.execPath), require]) {
    try { chromium = load('playwright-core').chromium; break; }
    catch (err) { if (err.code !== 'MODULE_NOT_FOUND') throw err; }
  }
  if (!executablePath || !chromium) {
    if (screenshot || check !== inspect) throw Error('缺少独立 Chromium Headless Shell 或 Playwright，未启动系统浏览器。');
    return '仅静态检查通过，缺少独立预览组件，未验证交互。';
  }
  const browser = await chromium.launch({executablePath, headless:true, chromiumSandbox:true,
    args:['--disable-background-networking','--disable-sync','--disable-extensions']});
  try {
    const context = await browser.newContext({offline:true, serviceWorkers:'block',
      acceptDownloads:false, viewport:{width, height}});
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.setContent(html, {waitUntil:'load', timeout:10000});
    const result = await page.evaluate(check);
    assert.deepEqual(errors, []);
    if (screenshot) await page.screenshot({path:screenshot, fullPage:true});
    return result;
  } finally {
    await browser.close();
  }
}
module.exports = {checkMap, staticCheck, findShell};
if (require.main === module) {
  checkMap(process.argv[2], inspect, process.argv[3]).then(console.log).catch(e => {
    console.error(e.message);
    process.exitCode = 1;
  });
}
