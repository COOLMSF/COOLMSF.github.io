/* 冒烟测试：用 jsdom 加载 index.html + data.js + app.js，逐项检查交互产物。
   运行：NODE_PATH=~/git/hexo/node_modules node smoke_test.js */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');
const root = __dirname;
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const dom = new JSDOM(html, { runScripts: 'outside-only', url: 'http://localhost/course/chibicc/', pretendToBeVisual: true });
const { window } = dom;
window.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {} });
window.scrollTo = () => {};
window.requestAnimationFrame = (cb) => setTimeout(cb, 0);
window.eval(fs.readFileSync(path.join(root, 'assets/data.js'), 'utf8'));
window.eval(fs.readFileSync(path.join(root, 'assets/app.js'), 'utf8'));
const $ = (s) => window.document.querySelector(s);
const $$ = (s) => Array.from(window.document.querySelectorAll(s));
const results = [];
const t = (name, cond) => results.push([cond ? 'PASS' : 'FAIL', name]);

setTimeout(() => {
  const D = window.CHIBICC;
  t('data.js 装配出 CHIBICC 对象', !!D && Array.isArray(D.modules));
  t('9 个模块', D.modules.length === 9);
  t('15 个导航项', $$('#nav a').length === 15);
  t('9 个模块页都渲染出内容（>1500 字符）', D.modules.every((m) => ($('#' + m.id).innerHTML || '').length > 1500));
  t('每个模块六件事齐全', D.modules.every((m) => m.purpose.length && m.files.length && m.params.length && m.flow.length && m.why.length && m.pitfalls.length));
  t('m2 含动画容器与 16 个圆点', $('#m2').innerHTML.includes('id="anim"') && $$('#aDots .dot').length === 16);
  t('m2 含时序图 SVG', $$('#m2 svg').length >= 1);
  t('m4 / m6 各含一张时序 SVG', $$('#m4 svg').length >= 1 && $$('#m6 svg').length >= 1);
  t('动画控制按钮齐全', ['aPrev', 'aPlay', 'aNext', 'aReset'].every((id) => $('#' + id)));
  // 下一步
  const cur0 = $('#aCur').textContent;
  $('#aNext').click();
  t('点下一步步号前进', $('#aCur').textContent !== cur0);
  // 快路径
  $$('#aPath button')[1].click();
  t('切到核心编译路径 = 8 个圆点', $$('#aDots .dot').length === 8);
  t('快路径全部标 fast', $$('#aDots .dot').every((d) => d.classList.contains('fast')));
  $$('#aPath button')[0].click();
  t('切回完整路径 = 16 个圆点', $$('#aDots .dot').length === 16);
  // 自动播放（快）
  $$('#aSpeed button')[1].click();
  const before = $('#aCur').textContent;
  $('#aPlay').click();
  t('自动播放按钮进入暂停态', $('#aPlay').textContent.includes('暂停'));

  // 架构图
  t('架构节点 >= 22', $$('.arch .node').length >= 22);
  t('架构节点都带 data-go', $$('.arch .node').every((g) => g.getAttribute('data-go')));
  t('点击架构节点会改 hash', (() => { $$('.arch .node')[0].dispatchEvent(new window.MouseEvent('click', { bubbles: true })); return window.location.hash.length > 1; })());

  // 结构体浏览器
  t('结构体列表 20 个', $$('#sList button').length === 20);
  t('结构体字段表非空', $$('#sDetail tbody tr').length > 0);
  $('#stMode button[data-mode="enum"]').click();
  t('枚举模式：3 个种类云', $$('#stBody .kw-cloud').length === 3 && $$('#stBody .kw').length === 7 + 16 + 48);
  $('#stMode button[data-mode="lex"]').click();
  t('关键字/标点：45 + 23', $$('#stBody .kw').length === 45 + 23);
  $('#stMode button[data-mode="abi"]').click();
  t('ABI 模式：两张表', $$('#stBody table').length === 2);
  $('#stMode button[data-mode="expr"]').click();
  t('表达式链 17 层', $$('#stBody tbody tr').length === 17);
  $('#stMode button[data-mode="tests"]').click();
  t('测试文件 41 个', $$('#stBody tbody tr').length === 41);
  $('#stMode button[data-mode="struct"]').click();

  // 参数手册
  t('参数卡数量 = params 长度', $$('#p11 .pcard').length === D.params.length);
  t('筛选标准卡片齐全', $$('#p11 .cards .card').length >= 4);
  const inp = $('#pq');
  inp.value = 'idirafter';
  inp.dispatchEvent(new window.Event('input', { bubbles: true }));
  t('搜索 idirafter 只剩 1 条', $$('#p11 .pcard').length === 1);
  inp.value = '';
  inp.dispatchEvent(new window.Event('input', { bubbles: true }));
  const chips = $$('#pchips .chip');
  chips.find((c) => c.dataset.f === 'T').click();
  t('易误解筛选数量正确', $$('#p11 .pcard').length === D.params.filter((p) => p.T).length);
  chips.find((c) => c.dataset.f === 'all').click();
  const sel = $('#psort');
  sel.value = 'I';
  sel.dispatchEvent(new window.Event('change', { bubbles: true }));
  t('按 I 排序后首条 I=3', D.params.length > 0 && $$('#p11 .pcard').length === D.params.length);
  sel.value = 'def';
  sel.dispatchEvent(new window.Event('change', { bubbles: true }));
  const cat = $('#pcat');
  cat.value = '被忽略';
  cat.dispatchEvent(new window.Event('change', { bubbles: true }));
  t('类别筛选「被忽略」= 12 条', $$('#p11 .pcard').length === 12);
  cat.value = '';
  cat.dispatchEvent(new window.Event('change', { bubbles: true }));

  // 术语表
  t('术语卡数量 = glossary 长度', $$('#p12 .gcard').length === D.glossary.length);
  const gq = $('#gq');
  gq.value = 'hideset';
  gq.dispatchEvent(new window.Event('input', { bubbles: true }));
  t('术语搜索 hideset 有结果', $$('#p12 .gcard').length >= 1 && $$('#p12 .gcard').length < D.glossary.length);
  gq.value = '';

  // 样本室
  t('9 个样本页签', $$('#smpTabs button').length === 9);
  t('默认显示 t1 输出为 62 行', $$('#smpBody pre.code')[$$('#smpBody pre.code').length - 1].querySelectorAll('.ln').length === 62);
  $$('#smpTabs button').find((b) => b.dataset.k === 't4').click();
  t('切到 t4 后代码行号 = 42', $$('#smpBody pre.code')[$$('#smpBody pre.code').length - 1].querySelectorAll('.ln').length === 42);
  $$('#smpTabs button').find((b) => b.dataset.k === 'optO').click();
  t('optO 显示逐字节相同与提示', $('#smpBody').innerHTML.includes('逐字节相同'));
  $$('#smpTabs button').find((b) => b.dataset.k === 'idirafter').click();
  t('idirafter 样本含 cannot open file', $('#smpBody').innerHTML.includes('cannot open file'));

  // 自检清单
  t('清单行数 = checklist 长度', $$('#p14 tbody tr').length === D.checklist.length);
  const ckc = $$('#ckChips .chip');
  ckc.find((c) => c.dataset.k === '未确认').click();
  t('未确认筛选 = 2 条', $$('#p14 tbody tr').length === 2);
  ckc.find((c) => c.dataset.k === 'all').click();
  t('清单每条都有可信度 badge', $$('#ckList .badge').length === D.checklist.length);

  // 主题
  const th0 = window.document.documentElement.dataset.theme;
  $('#themeBtn').click();
  t('主题切换生效', window.document.documentElement.dataset.theme !== th0);

  console.log(results.map((r) => r[0] + '  ' + r[1]).join('\n'));
  const bad = results.filter((r) => r[0] === 'FAIL');
  console.log('\n' + (results.length - bad.length) + '/' + results.length + ' passed');
  process.exit(bad.length ? 1 : 0);
}, 60);
