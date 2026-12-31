/* ============================================================
   chibicc 全景源码课 · 渲染与交互
   数据全部来自 assets/data.js（tools/build_data.py 装配；
   行号由 tools/refs.py 在构建期逐条校验）
   ============================================================ */
(function () {
  const D = window.CHIBICC;
  if (!D) return;

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* ---------------- 引用徽标 ---------------- */
  function refBadge(loc) {
    if (!loc) return '';
    const i = loc.lastIndexOf(':');
    const line = i > 0 ? loc.slice(i + 1) : '';
    const p = i > 0 ? loc.slice(0, i) : loc;
    const seg = p.split('/');
    const short = seg.slice(-2).join('/');
    return '<a class="ref" href="javascript:void(0)" data-full="' + esc(loc) + '" title="' + esc(loc) + '（点击复制路径）">' + esc(short) + (line ? ':' + esc(line) : '') + '</a>';
  }
  function refBadges(loc) {
    if (!loc) return '';
    return String(loc).split(' · ').map(refBadge).join(' ');
  }

  document.addEventListener('click', (e) => {
    const a = e.target.closest('a.ref');
    if (!a) return;
    const t = a.getAttribute('data-full');
    if (navigator.clipboard) navigator.clipboard.writeText(t).catch(() => {});
    toast('已复制：' + t);
  });

  let toastTimer;
  function toast(msg) {
    let el = $('#toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.style.cssText = 'position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 14px;border-radius:9px;font-size:12.5px;z-index:99;opacity:0;transition:.2s;pointer-events:none;max-width:90vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap';
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.style.opacity = '1';
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (el.style.opacity = '0'), 1600);
  }

  /* ---------------- 通用块渲染 ---------------- */
  const NOTE_LABEL = { src: '源码明确', comment: '注释原话', infer: '推断', warn: '注意' };
  function block(b) {
    switch (b.t) {
      case 'p': return '<p>' + b.x + '</p>';
      case 'h': return '<h4 class="mini">' + b.x + '</h4>';
      case 'ul': return '<ul>' + b.x.map((i) => '<li>' + i + '</li>').join('') + '</ul>';
      case 'note': return '<div class="note ' + b.kind + '"><span class="tag">' + (NOTE_LABEL[b.kind] || b.kind) + '</span>' + b.x + '</div>';
      case 'table':
      case 'tbl': {
        const title = b.title ? '<div class="tbl-title">' + b.title + '</div>' : '';
        const head = '<tr>' + b.head.map((h) => '<th>' + h + '</th>').join('') + '</tr>';
        const rows = b.rows.map((r) => '<tr>' + r.map((c) => '<td>' + c + '</td>').join('') + '</tr>').join('');
        return title + '<div class="tbl-wrap"><table class="tbl"><thead>' + head + '</thead><tbody>' + rows + '</tbody></table></div>';
      }
      default: return '';
    }
  }

  /* ---------------- 侧栏与路由 ---------------- */
  const SECTIONS = [
    { id: 'p0', idx: '00', nav: '全景与读法', group: '开始' },
    { id: 'm1', idx: '01', nav: '整体架构：两个进程一条流水线', group: '主线' },
    { id: 'm2', idx: '02', nav: '主流程：return 42 的 16 步', group: null },
    { id: 'm3', idx: '03', nav: '词法分析：字符 → Token 链', group: '四阶段' },
    { id: 'm4', idx: '04', nav: '预处理器：hideset 与 include', group: null },
    { id: 'm5', idx: '05', nav: '语法分析：递归下降与类型', group: null },
    { id: 'm6', idx: '06', nav: '类型系统与代码生成引擎', group: '引擎' },
    { id: 'm7', idx: '07', nav: '快路径与设计取舍', group: null },
    { id: 'm8', idx: '08', nav: '资源控制：作用域·栈·报错', group: null },
    { id: 'm9', idx: '09', nav: 'CLI · 构建 · 测试 · 调试', group: '工程' },
    { id: 'p10', idx: '10', nav: '数据结构与枚举浏览器', group: '工具' },
    { id: 'p11', idx: '11', nav: '参数手册（可搜索筛选排序）', group: null },
    { id: 'p12', idx: '12', nav: '术语表', group: null },
    { id: 'p13', idx: '13', nav: '实跑样本室', group: null },
    { id: 'p14', idx: '14', nav: '自检清单', group: null },
  ];

  function buildNav() {
    $('#nav').innerHTML = SECTIONS.map((s) => {
      const g = s.group ? '<div class="nav-group">' + s.group + '</div>' : '';
      return g + '<a href="#' + s.id + '" data-id="' + s.id + '"><span class="idx">' + s.idx + '</span>' + s.nav + '</a>';
    }).join('');
  }

  function activate(id) {
    if (!SECTIONS.some((s) => s.id === id)) id = 'p0';
    $$('section.page').forEach((p) => p.classList.toggle('active', p.id === id));
    $$('#nav a').forEach((a) => a.classList.toggle('active', a.dataset.id === id));
    const s = SECTIONS.find((x) => x.id === id);
    $('#crumb').innerHTML = '<b>' + s.idx + ' · ' + s.nav + '</b>';
    if (id === 'm2') anim.onShow();
    closeDrawer();
    window.scrollTo(0, 0);
    requestAnimationFrame(() => window.scrollTo(0, 0));
  }

  function fillPager(el, id) {
    const i = SECTIONS.findIndex((x) => x.id === id);
    const prev = SECTIONS[i - 1], next = SECTIONS[i + 1];
    el.innerHTML =
      (prev ? '<a href="#' + prev.id + '">← ' + prev.idx + ' ' + prev.nav + '</a>' : '<span></span>') +
      (next ? '<a href="#' + next.id + '">' + next.idx + ' ' + next.nav + ' →</a>' : '<span></span>');
  }

  /* ---------------- 主题 ---------------- */
  function initTheme() {
    const qp = new URLSearchParams(location.search).get('theme');
    if (qp === 'dark' || qp === 'light') document.documentElement.dataset.theme = qp;
    const saved = qp || localStorage.getItem('chibicc-theme');
    const dark = qp ? qp === 'dark' : saved ? saved === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    updateThemeBtn();
    $('#themeBtn').onclick = () => {
      const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem('chibicc-theme', next); } catch (e) {}
      updateThemeBtn();
    };
  }
  function updateThemeBtn() {
    const d = document.documentElement.dataset.theme === 'dark';
    $('#themeBtn').textContent = d ? '◑ 浅色' : '◐ 深色';
  }

  /* ---------------- 抽屉 ---------------- */
  function closeDrawer() {
    $('#sidebar').classList.remove('open');
    $('#scrim').classList.remove('on');
  }
  function initDrawer() {
    $('#menuBtn').onclick = () => {
      $('#sidebar').classList.toggle('open');
      $('#scrim').classList.toggle('on');
    };
    $('#scrim').onclick = closeDrawer;
  }

  /* ---------------- 首页：全景架构图 ---------------- */
  function node(g, x, y, w, h, title, sub, go, data, dashed) {
    const cls = 'node' + (data ? ' data' : '');
    const dash = dashed ? ' stroke-dasharray="5 4"' : '';
    const t2 = sub ? '<text class="sub" x="' + (x + w / 2) + '" y="' + (y + h / 2 + 15) + '" text-anchor="middle">' + esc(sub) + '</text>' : '';
    const ty = sub ? y + h / 2 - 2 : y + h / 2 + 4;
    return '<g class="' + cls + '" data-go="' + go + '" tabindex="0" role="button" aria-label="' + esc(title) + '">' +
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="9"' + dash + '></rect>' +
      '<text x="' + (x + w / 2) + '" y="' + ty + '" text-anchor="middle">' + esc(title) + '</text>' + t2 + '</g>';
  }
  function arrow(d, hot) {
    return '<path class="arrow' + (hot ? ' hot' : '') + '" d="' + d + '" marker-end="url(#ah)"></path>';
  }

  function archSVG() {
    return '' +
    '<div class="arch-wrap"><svg class="arch" viewBox="0 0 960 600" role="img" aria-label="chibicc 全景架构图：driver 进程与 cc1 进程、外部 as/ld、运行期">' +
    '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="currentColor"></path></marker></defs>' +
    // zones
    '<rect class="zone" x="14" y="14" width="252" height="330" rx="12"></rect>' +
    '<text class="zone-label" x="28" y="36">driver 进程 · main.c（拆选项 + 调度）</text>' +
    '<rect class="zone" x="296" y="14" width="424" height="420" rx="12"></rect>' +
    '<text class="zone-label" x="310" y="36">cc1 进程（同一二进制带 -cc1 重入）· 四阶段流水线</text>' +
    '<rect class="zone" x="744" y="14" width="202" height="420" rx="12"></rect>' +
    '<text class="zone-label" x="758" y="36">运行期（内核）</text>' +
    '<rect class="zone" x="296" y="456" width="424" height="124" rx="12"></rect>' +
    '<text class="zone-label" x="310" y="478">外部程序（fork + execvp，各一次）</text>' +
    // driver nodes
    node(1, 30, 54, 220, 42, 'main()', 'atexit(cleanup) → parse_args', 'm1') +
    node(1, 30, 106, 220, 36, 'parse_args', '51 条 if 链 → opt_*', 'm9') +
    node(1, 30, 152, 220, 36, 'run_cc1', 'argv += -cc1 -cc1-input/output', 'm2') +
    node(1, 30, 198, 220, 36, 'run_subprocess', 'fork → execvp → wait', 'm2') +
    node(1, 30, 258, 104, 40, 'assemble', 'as -c', 'm2') +
    node(1, 146, 258, 106, 40, 'run_linker', '拼 ld 命令', 'm2') +
    // cc1 nodes
    node(2, 310, 56, 124, 46, 'tokenize_file', '读文件 + 规范化', 'm3') +
    node(2, 450, 56, 124, 46, 'tokenize', '字符 → Token 链', 'm3') +
    node(2, 590, 56, 122, 46, 'preprocess', '宏 / #include / 条件', 'm4') +
    node(2, 310, 142, 124, 46, 'Token 链表', 'loc/len + hideset', 'm3', true) +
    node(2, 450, 142, 124, 46, 'parse', '递归下降 + 作用域', 'm5') +
    node(2, 590, 142, 122, 46, 'Obj / Node 树', '函数 + AST + 类型', 'm5', true) +
    node(2, 310, 228, 124, 46, 'type.c', '16 种 TypeKind', 'm6') +
    node(2, 450, 228, 124, 46, 'codegen', 'AST → x86-64 汇编', 'm6') +
    node(2, 590, 228, 122, 46, '汇编文本', '.data / .text', 'm6', true) +
    node(2, 450, 314, 124, 44, 'fwrite → tmp1.s', 'open_memstream 一次写盘', 'm2') +
    // runtime nodes
    node(3, 758, 56, 174, 46, '_start（crt1.o）', '内核把控制权交给它', 'm2') +
    node(3, 758, 132, 174, 46, 'main()', '你写的入口', 'm2') +
    node(3, 758, 208, 174, 46, '退出码 42', 'main 的返回值', 'm2') +
    '<text class="alabel" x="758" y="300">.s 由 as 变成 .o</text>' +
    '<text class="alabel" x="758" y="320">.o + libc + crt 由 ld 拼成 a.out</text>' +
    '<text class="alabel" x="758" y="340">./a.out 时内核加载并跳到 _start</text>' +
    '<text class="alabel" x="758" y="360">（chibicc 对 main 补 mov $0,%rax）</text>' +
    // external nodes
    node(4, 316, 500, 116, 48, 'as', 'as -c tmp1.s -o tmp2.o', 'm2') +
    node(4, 456, 500, 116, 48, 'ld', 'crt + .o + -lc -lgcc', 'm2') +
    node(4, 596, 500, 116, 48, 'a.out', '-o 指定或默认', 'm2') +
    // arrows driver
    arrow('M140 96 L140 106') + arrow('M140 142 L140 152') + arrow('M140 188 L140 198') +
    '<path class="arrow hot" d="M250 216 L282 216 L282 79 L310 79" marker-end="url(#ah)"></path>' +
    '<text class="alabel" x="256" y="210">-cc1 重入</text>' +
    // arrows cc1
    arrow('M434 79 L450 79') + arrow('M574 79 L590 79') +
    '<path class="arrow hot" d="M651 102 L651 122 L574 122 L574 142" marker-end="url(#ah)"></path>' +
    arrow('M434 165 L450 165') + arrow('M574 165 L590 165') +
    arrow('M372 188 L372 228') + arrow('M434 251 L450 251') + arrow('M574 251 L590 251') +
    arrow('M512 274 L512 314') +
    '<text class="alabel" x="520" y="300">emit_data / emit_text</text>' +
    // arrows to external
    arrow('M574 358 L574 480 L374 480 L374 500') +
    arrow('M374 548 L456 548') + arrow('M572 548 L596 548') +
    '<text class="alabel" x="380" y="492">.s</text>' +
    '<text class="alabel" x="440" y="542">tmp2.o</text>' +
    // driver to as / ld
    '<path class="arrow" d="M82 298 L82 548 L316 548" marker-end="url(#ah)"></path>' +
    '<path class="arrow" d="M199 298 L199 470" marker-end="url(#ah)"></path>' +
    // a.out to runtime
    '<path class="arrow hot" d="M712 524 L740 524 L740 79 L758 79" marker-end="url(#ah)"></path>' +
    '<text class="alabel" x="712" y="516">./a.out</text>' +
    '</svg></div>' +
    '<p class="arch-tip">点击任意节点跳到对应模块（虚线框 = 数据/产物，实线框 = 代码里的函数或进程）</p>';
  }

  function renderHome() {
    const m = D.meta;
    const cards = [
      [m.cFiles + ' + ' + m.hFiles, '个 .c + .h', '共 ' + m.totalLines.toLocaleString() + ' 行（scan.py 逐文件统计）'],
      [m.moduleCount, '个模块讲解', '从架构到测试，每个模块六件事：作用 / 关键符号 / 参数 / 调用链 / 为什么 / 误区'],
      [m.stepCount, '步主流程动画', 'return 42 的完整旅程；快速路径只看核心编译 8 步'],
      [m.cliCount, '条 CLI 选项模式', '其中 ' + m.ignoredCount + ' 条被明确忽略；' + m.symbolCount + ' 个符号有行号'],
      [m.structFieldCount + '', '个结构体字段', m.structCount + ' 个结构体 + ' + m.nodeKindCount + ' 种 NodeKind + ' + m.typeKindCount + ' 种 TypeKind'],
      [m.testFiles, '个 test/*.c', '另有 driver.sh 312 行、63 处 check；test-stage2 用自举编译器重跑全部'],
    ];
    const nav = SECTIONS.filter((s) => s.id !== 'p0').map((s) =>
      '<a class="btn" href="#' + s.id + '">' + s.idx + ' ' + s.nav + '</a>').join(' ');
    $('#p0').innerHTML = '' +
      '<div class="hero">' +
      '<div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">CHIBICC · SOURCE WALKTHROUGH</div>' +
      '<h2>chibicc 全景源码课：一行 <code>return 42;</code> 怎样变成退出码 42</h2>' +
      '<p>chibicc 是 rui314（Rui Ueyama）为「一本书」写的 C11 编译器参考实现：<b>9 个 .c + 1 个 .h，共 ' + m.totalLines.toLocaleString() + ' 行</b>，没有 IR、没有优化器、没有多线程。它靠「driver 进程 fork 自己带 <code>-cc1</code> 重入 + 四阶段单遍流水线」把 C 源码直接翻成 x86-64 AT&T 汇编，再 exec 系统的 <code>as</code> 与 <code>ld</code>。本课的目标是<b>不改一行源码</b>，先建立心智模型，再带你把每个关键函数定位到行。</p>' +
      '<div class="meta-row">' +
      '<span class="pill">基线 <b>commit ' + esc(m.commit) + '</b> · ' + esc(m.date) + '</span>' +
      '<span class="pill">源码 <b>' + esc(m.repo) + '</b></span>' +
      '<span class="pill">脚本扫描 <b>' + m.symbolCount + '</b> 个符号 · <b>' + m.structCount + '</b> 个结构体 · <b>' + m.cliCount + '</b> 条 CLI</span>' +
      '<span class="pill">实跑采样 <b>' + Object.keys(D.samples).length + '</b> 组（macOS + open_memstream 垫片）</span>' +
      '</div></div>' +

      '<h3 class="sec">全景架构图 <span class="sub">click any node</span></h3>' +
      archSVG() +

      '<h3 class="sec">这门课怎么读 <span class="sub">reading path</span></h3>' +
      '<div class="prose"><ul>' +
      '<li><b>先看 02 主流程</b>：先看动画把 16 步走一遍（「完整 16 步」和「核心编译 8 步」各看一次），再对一眼下面的时序图，脑子里先有「谁在什么时候把什么交给谁」。</li>' +
      '<li><b>再看 01 架构与 03–06 四阶段</b>：词法（Token 链）→ 预处理（宏/include）→ 语法（AST+类型）→ 代码生成（%rax 累加器）。每节固定六件事：作用、关键文件·函数、关键参数、调用链、为什么这样设计、常见误区。</li>' +
      '<li><b>07–09 是三个横切面</b>：快路径（哪里是真正做过取舍的地方）、资源控制（作用域/栈帧/alloca/报错）、工程面（CLI/构建/测试/调试）。</li>' +
      '<li><b>最后用工具页查</b>：10 号页按结构体/枚举/关键字/调用约定翻数据；11 号页按「影响大/常调/易误解」筛参数；13 号页直接看 chibicc 真实跑出来的汇编；14 号页是全部结论的可信度清单。</li>' +
      '</ul></div>' +

      '<h3 class="sec">先记住六个数字 <span class="sub">by the numbers</span></h3>' +
      '<div class="cards">' + cards.map((c) =>
        '<div class="card"><div class="n">' + esc(c[0]) + '</div><div class="l">' + c[1] + '</div><div class="d">' + c[2] + '</div></div>').join('') + '</div>' +

      '<h3 class="sec">可信度约定 <span class="sub">how to read the claims</span></h3>' +
      '<div class="note src"><span class="tag">源码明确</span>结论直接对应某行源码或某个函数体，后面跟 <a class="ref" href="javascript:void(0)" data-full="main.c:700">main.c:700</a> 这样的徽标（点击复制路径）；徽标里的行号由 <code>tools/refs.py</code> 在构建时读取真实文件校验，对不上就构建失败。</div>' +
      '<div class="note comment"><span class="tag">注释原话</span>结论来自源码注释里的原话，会带上引号内的原文，方便你回仓库 grep。</div>' +
      '<div class="note infer"><span class="tag">推断</span>由源码结构推出的结论（例如「不释放内存靠进程退出回收」），不是某一行直接写明的。</div>' +
      '<div class="note warn"><span class="tag">注意</span>样本、常量、行号、字段表全部由脚本从源码或实跑获得（<code>tools/scan.py</code>、<code>tools/capture_samples.py</code>），讲解文字里若与脚本产物冲突，以脚本与源码为准。</div>' +

      '<h3 class="sec">全部章节 <span class="sub">jump to</span></h3>' +
      '<div class="jump">' + nav + '</div>' +

      '<div class="footer">chibicc 全景源码课 · 基线 commit ' + esc(m.commit) + '（' + esc(m.date) + '）· 数据由 tools/scan.py + capture_samples.py + build_data.py 生成；所有源码引用经 refs.py 构建期校验 · 与 COOLMSF 技术博客的 CPython / llama.cpp 源码课同一体例。</div>';
  }

  /* ---------------- 模块页 ---------------- */
  function renderModules() {
    D.modules.forEach((m) => {
      const host = document.getElementById(m.id);
      if (!host) return;
      const extra = m.id === 'm2' ? animHTML() + seqMainSVG() + tailSVG() : (m.id === 'm4' ? seqHidesetSVG() : (m.id === 'm6' ? seqCodegenSVG() : ''));
      host.innerHTML = '' +
        '<div class="hero">' +
        '<div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">' + m.id.toUpperCase() + ' · ' + m.tag + '</div>' +
        '<h2>' + m.title + '</h2>' +
        '<p>' + m.lead + '</p>' +
        '</div>' +
        '<div class="analogy"><div class="k">生活化类比</div><p>' + m.analogy + '</p></div>' +
        '<div class="lead-box"><div class="k">技术定义</div><p>' + m.defn + '</p></div>' +

        '<h3 class="sec">作用是什么 <span class="sub">what it does</span></h3>' +
        '<div class="prose">' + m.purpose.map(block).join('') + '</div>' +
        extra +

        '<h3 class="sec">关键文件与函数 <span class="sub">where to read</span></h3>' +
        '<ul class="files">' + m.files.map((f) => '<li>' + refBadge(f.loc) + '<span class="w">' + f.what + '</span></li>').join('') + '</ul>' +

        '<h3 class="sec">关键参数与默认值 <span class="sub">what to tune</span></h3>' +
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>参数</th><th>默认值</th><th>为什么重要</th><th>来源</th></tr></thead><tbody>' +
        m.params.map((p) => '<tr><td><code>' + esc(p.name) + '</code></td><td><code style="color:var(--ok)">' + esc(p.default) + '</code></td><td>' + p.note + '</td><td>' + refBadge(p.loc) + '</td></tr>').join('') +
        '</tbody></table></div>' +

        '<h3 class="sec">调用链 / 数据流 <span class="sub">in → process → out</span></h3>' +
        '<div class="prose"><ul class="flow">' + m.flow.map((f, i) => '<li><b>' + (i + 1) + '.</b> ' + f + '</li>').join('') + '</ul></div>' +

        '<h3 class="sec">为什么这样设计 <span class="sub">motivation</span></h3>' +
        '<div class="prose">' + m.why.map(block).join('') + '</div>' +

        '<h3 class="sec">常见误区 <span class="sub">common traps</span></h3>' +
        '<div class="pit">' + m.pitfalls.map((p) => '<div class="row"><div class="wrong"><span class="lab">误区</span>' + p.wrong + '</div><div class="right"><span class="lab">实际</span>' + p.right + (p.loc ? '<br>' + refBadges(p.loc) : '') + '</div></div>').join('') + '</div>' +
        '<div class="pager" id="pager-' + m.id + '"></div>';
    });
    D.modules.forEach((m) => fillPager($('#pager-' + m.id), m.id));
    anim.bind();
  }

  /* ---------------- 时序图（SVG） ---------------- */
  function seqMainSVG() {
    const actors = ['driver(main)', 'cc1 子进程', 'tmp1.s', 'as', 'tmp2.o', 'ld / 内核'];
    const x = (i) => 70 + i * 150;
    const lines = actors.map((a, i) => '<text class="actor" x="' + x(i) + '" y="20" text-anchor="middle">' + a + '</text><line x1="' + x(i) + '" y1="30" x2="' + x(i) + '" y2="330" stroke-dasharray="3 3"/>').join('');
    const hot = (d, tx, ty, s) => '<path class="hot" d="' + d + '" marker-end="url(#ah2)"/><text x="' + tx + '" y="' + ty + '">' + s + '</text>';
    return '<h3 class="sec">时序图 <span class="sub">return 42 的接力（省略号 = 多步合并）</span></h3>' +
      '<div class="seq"><svg viewBox="0 0 900 350">' +
      '<defs><marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="currentColor"></path></marker></defs>' + lines +
      hot('M70 48 H220', 78, 42, '1-2 parse_args + create_tmpfile x2') +
      hot('M70 80 H220', 78, 74, '3 fork/exec 自己：-cc1 -cc1-input hello.c -cc1-output tmp1.s') +
      hot('M220 112 H70', 78, 106, '4-11 tokenize → preprocess → parse → codegen（内存流）') +
      hot('M220 144 H370', 228, 138, '12 fwrite 汇编') +
      hot('M370 176 H520', 378, 170, '13 as -c tmp1.s -o tmp2.o') +
      hot('M520 208 H670', 528, 202, '14 ld … -o a.out') +
      hot('M670 240 H220', 300, 234, '15 子进程退出 → 父进程 wait → atexit cleanup 删临时文件') +
      hot('M670 272 H70', 80, 266, '16 你执行 ./a.out：内核 → _start → main() 返回 42 → 退出码 42') +
      '</svg></div>';
  }
  function tailSVG() {
    return '<h3 class="sec">快慢路径对照 <span class="sub">哪几步真的在写产物</span></h3>' +
      '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>路径</th><th>走到哪一站</th><th>关键差别</th></tr></thead><tbody>' +
      '<tr><td><code>-E</code> / <code>-M</code></td><td>tokenize + preprocess 后返回</td><td>不 parse、不 codegen、不产生 .s/.o；-E 打印 token 文本</td></tr>' +
      '<tr><td><code>-S</code>（核心编译 8 步）</td><td>一直走到 fwrite tmp1.s</td><td>不 as、不 ld；动画里的「核心编译 8 步」就是它</td></tr>' +
      '<tr><td><code>-c</code></td><td>cc1 + as</td><td>多一个 tmp.s → tmp.o 的汇编步骤</td></tr>' +
      '<tr><td>默认</td><td>cc1 + as + ld</td><td>两个临时文件；最后 a.out 与 libc/crt 链接</td></tr>' +
      '</tbody></table></div>';
  }
  function seqHidesetSVG() {
    return '<h3 class="sec">一次递归宏的终止 <span class="sub">#define T U · #define U T</span></h3>' +
      '<div class="seq"><svg viewBox="0 0 860 230">' +
      '<defs><marker id="ah3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="currentColor"></path></marker></defs>' +
      ['读到 token T', '查 macros:T→U', '替换为 U 并把 T 放进 hideset', '查 macros:U→T', '替换为 T 并把 U 并入 {T} → {T,U}', '遇到 T 但 hideset 含 T → 停止'].map((s, i) => {
        const y = 34 + i * 32;
        return '<rect x="20" y="' + (y - 18) + '" width="330" height="26" rx="7" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".5"/>' +
          '<text x="34" y="' + y + '">' + (i + 1) + '. ' + s + '</text>' +
          (i < 5 ? '<path class="hot" d="M185 ' + (y + 10) + ' V' + (y + 13) + '" marker-end="url(#ah3)"/>' : '');
      }).join('') +
      '<text x="390" y="60">hideset 随 token 一路传递：</text>' +
      '<text x="390" y="84">hideset_contains(tok, "T") → 不再展开</text>' +
      '<text x="390" y="108">hideset_union / hideset_intersection 做并/交</text>' +
      '<text x="390" y="132">宏替换（subst）后 token 的 hideset =</text>' +
      '<text x="390" y="156">原 hideset ∪ 宏名（函数式宏再 ∩ 实参 hideset）</text>' +
      '<text x="390" y="180">源码注释原话：a macro is applied only once for each token</text>' +
      '</svg></div>';
  }
  function seqCodegenSVG() {
    return '<h3 class="sec">一条 a+b 的代码生成 <span class="sub">单累加器 %rax + 机器栈</span></h3>' +
      '<div class="seq"><svg viewBox="0 0 860 240">' +
      '<defs><marker id="ah4" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="currentColor"></path></marker></defs>' +
      ['gen_expr(rhs) → b 值在 %rax', 'push %rax; depth++', 'gen_expr(lhs) → a 值在 %rax', 'pop %rdi; depth--', 'add %edi, %eax → 结果在 %rax'].map((s, i) => {
        const y = 38 + i * 36;
        return '<rect x="20" y="' + (y - 20) + '" width="330" height="28" rx="7" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".5"/>' +
          '<text x="30" y="' + y + '">' + (i + 1) + '. ' + s + '</text>';
      }).join('') +
      '<text x="390" y="52">调用函数前：</text>' +
      '<text x="390" y="76">若 (depth + stack) 为奇数 → sub $8,%rsp</text>' +
      '<text x="390" y="100">实参从右往左求值压栈</text>' +
      '<text x="390" y="124">再从栈弹进 rdi/rsi/rdx/rcx/r8/r9 与 xmm0-7</text>' +
      '<text x="390" y="148">mov %rax,%r10; mov $fp,%rax; call *%r10</text>' +
      '<text x="390" y="172">add $stack*8,%rsp 清掉栈实参</text>' +
      '<text x="390" y="200">函数体生成完 assert(depth == 0)</text>' +
      '</svg></div>';
  }

  /* ---------------- 16 步动画 ---------------- */
  function animHTML() {
    const s = D.steps;
    const phases = [];
    s.forEach((x) => { if (phases.indexOf(x.phase) < 0) phases.push(x.phase); });
    return '<h3 class="sec">分步动画 <span class="sub">' + s.length + ' 步 · 可单步 / 自动播放 / 切完整或核心 8 步</span></h3>' +
      '<div class="anim" id="anim">' +
      '<div class="anim-head">' +
      '<div class="t">第 <b id="aCur">1</b> / <span id="aTot">' + s.length + '</span> 步 · <span id="aPhase"></span></div>' +
      '<div class="seg" id="aPath"><button data-path="all" class="on">完整 ' + s.length + ' 步</button><button data-path="fast">核心编译 8 步</button></div>' +
      '<div class="seg" id="aSpeed"><button data-speed="slow" class="on">慢</button><button data-speed="fast">快</button></div>' +
      '</div>' +
      '<div class="phase-row" id="aPhases">' + phases.map((p) => '<span class="phase" data-p="' + p + '">' + p + '</span>').join('') + '</div>' +
      '<div class="track"><div class="rail"></div><div class="rail-fill" id="aFill" style="width:0%"></div><div class="dots" id="aDots"></div></div>' +
      '<div class="step-card" id="aCard"></div>' +
      '<div class="anim-foot">' +
      '<button class="btn" id="aPrev">← 上一步</button>' +
      '<button class="btn primary" id="aPlay">▶ 自动播放</button>' +
      '<button class="btn" id="aNext">下一步 →</button>' +
      '<span class="sp"></span>' +
      '<button class="btn" id="aReset">↺ 重置</button>' +
      '</div></div>' +
      '<p class="scroll-hint">← 左右滑动时间轴，或直接把窗口横向滚动 →</p>';
  }

  const anim = (function () {
    let path = 'all', speed = 'slow', cur = 0, timer = null, playing = false, bound = false, shown = false;
    const INTERVALS = { slow: 2600, fast: 900 };

    function list() { return path === 'fast' ? D.steps.filter((s) => s.fast) : D.steps; }

    function stop() {
      playing = false;
      clearInterval(timer);
      timer = null;
      const b = $('#aPlay');
      if (b) b.textContent = '▶ 自动播放';
    }
    function play() {
      if (playing) { stop(); return; }
      playing = true;
      $('#aPlay').textContent = '⏸ 暂停';
      timer = setInterval(() => {
        const L = list();
        if (cur >= L.length - 1) { stop(); return; }
        cur++;
        draw();
      }, INTERVALS[speed]);
    }
    function draw() {
      const L = list();
      if (cur >= L.length) cur = L.length - 1;
      if (cur < 0) cur = 0;
      const s = L[cur];
      const dots = L.map((x, i) => '<div class="dot' + (x.fast ? ' fast' : '') + (i < cur ? ' done' : '') + (i === cur ? ' cur' : '') + '" data-i="' + i + '" title="第 ' + x.n + ' 步：' + esc(x.title) + '">' + x.n + '</div>').join('');
      $('#aDots').innerHTML = dots;
      $('#aDots').style.minWidth = '100%';
      $('#aCur').textContent = s.n;
      $('#aTot').textContent = L.length;
      $('#aPhase').textContent = s.phase + (path === 'fast' ? ' · 核心编译路径' : ' · 完整路径');
      $('#aFill').style.width = (L.length > 1 ? (cur / (L.length - 1)) * 100 : 0) + '%';
      $$('#aPhases .phase').forEach((el) => el.classList.toggle('on', el.dataset.p === s.phase));
      $('#aCard').innerHTML = '' +
        '<div class="h"><span class="no">' + s.n + '</span><span class="actor">' + esc(s.actor) + '</span>' +
        (s.fast ? '<span class="fast-tag">核心编译 8 步</span>' : '<span class="fast-tag ghost">外围步骤</span>') +
        '<h5>' + s.title + '</h5></div>' +
        '<div class="io"><b>输入 → 输出：</b>' + s.io + '</div>' +
        '<div class="why">' + s.why + '</div>' +
        '<div class="fl">源码：' + refBadges(s.loc) + '</div>';
      $('#aPrev').disabled = cur === 0;
      $('#aNext').disabled = cur === L.length - 1;
    }
    function bind() {
      if (bound) return;
      const root = $('#anim');
      if (!root) return;
      bound = true;
      $('#aPrev').onclick = () => { stop(); cur--; draw(); };
      $('#aNext').onclick = () => { stop(); cur++; draw(); };
      $('#aPlay').onclick = () => play();
      $('#aReset').onclick = () => { stop(); cur = 0; draw(); };
      $('#aPath').addEventListener('click', (e) => {
        const b = e.target.closest('button'); if (!b) return;
        stop();
        $$('#aPath button').forEach((x) => x.classList.toggle('on', x === b));
        path = b.dataset.path; cur = 0; draw();
      });
      $('#aSpeed').addEventListener('click', (e) => {
        const b = e.target.closest('button'); if (!b) return;
        $$('#aSpeed button').forEach((x) => x.classList.toggle('on', x === b));
        speed = b.dataset.speed;
        if (playing) { clearInterval(timer); timer = setInterval(() => {
          const L = list();
          if (cur >= L.length - 1) { stop(); return; }
          cur++; draw();
        }, INTERVALS[speed]); }
      });
      $('#aDots').addEventListener('click', (e) => {
        const d = e.target.closest('.dot'); if (!d) return;
        stop(); cur = parseInt(d.dataset.i, 10); draw();
      });
      draw();
    }
    return { bind, draw, onShow() { if (!bound) bind(); else if (!shown) draw(); shown = true; }, reset() { stop(); cur = 0; draw(); } };
  })();

  /* ---------------- 10 结构体与枚举浏览器 ---------------- */
  function renderStructs() {
    const st = D.structs;
    const en = (arr) => arr.map((x) => '<span class="kw" title="' + esc(x.note || '') + '">' + esc(x.name) + '<small>:' + x.line + '</small></span>').join('');
    $('#p10').innerHTML = '' +
      '<div class="hero"><div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">REFERENCE · STRUCT & ENUM EXPLORER</div>' +
      '<h2>数据结构与枚举浏览器</h2><p>全部字段、行号、枚举值与注释由 <code>tools/scan.py</code> 直接解析源码得到（' + st.length + ' 个结构体共 ' + D.meta.structFieldCount + ' 个字段；' + D.tokenKinds.length + ' 种 TokenKind、' + D.typeKinds.length + ' 种 TypeKind、' + D.nodeKinds.length + ' 种 NodeKind、' + D.keywords.length + ' 个关键字、' + D.puncts.length + ' 个标点）。这里没有手抄数据。</p></div>' +
      '<div class="seg" id="stMode" style="margin-bottom:12px">' +
      '<button data-mode="struct" class="on">结构体 ' + st.length + '</button>' +
      '<button data-mode="enum">枚举与种类</button>' +
      '<button data-mode="lex">关键字 / 标点</button>' +
      '<button data-mode="abi">调用约定 / 内建类型</button>' +
      '<button data-mode="expr">表达式优先级链</button>' +
      '<button data-mode="tests">测试文件</button>' +
      '</div>' +
      '<div id="stBody"></div>';

    function showStruct() {
      if ($('#sList')) return;
      $('#stBody').innerHTML = '<div class="split"><div class="tlist" id="sList">' + st.map((s, i) =>
        '<button data-i="' + i + '"' + (i === 0 ? ' class="on"' : '') + '>' + esc(s.name) + '<small>' + s.path + ':' + s.line + ' · ' + s.fields.length + ' 字段</small></button>').join('') +
        '</div><div id="sDetail"></div></div>';
      function detail(i) {
        const s = st[i];
        $('#sDetail').innerHTML = '<div class="pcard"><div class="top"><span class="nm">struct ' + esc(s.name) + '</span><span class="cp">' + refBadge(s.path + ':' + s.line) + ' · ' + s.fields.length + ' 个字段</span></div>' +
          '<div class="x">' + (s.desc ? esc(s.desc) : '（源码未附结构体级说明）') + '</div>' +
          '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>字段</th><th>类型</th><th>源码注释</th><th>行</th></tr></thead><tbody>' +
          s.fields.map((f) => '<tr><td><code>' + esc(f.name) + '</code></td><td><code>' + esc(f.type) + '</code></td><td>' + (f.note ? esc(f.note) : '<span style="color:var(--ink-3)">—</span>') + '</td><td>' + refBadge(s.path + ':' + f.line) + '</td></tr>').join('') +
          '</tbody></table></div></div>';
      }
      $('#sList').addEventListener('click', (e) => {
        const b = e.target.closest('button'); if (!b) return;
        $$('#sList button').forEach((x) => x.classList.toggle('on', x === b));
        detail(parseInt(b.dataset.i, 10));
      });
      detail(0);
    }
    function showEnum() {
      const sec = (t, sub, arr, cls) => '<h3 class="sec">' + t + ' <span class="sub">' + sub + ' · ' + arr.length + ' 项</span></h3><div class="kw-cloud">' + en(arr) + '</div>';
      $('#stBody').innerHTML =
        '<div class="note src"><span class="tag">源码明确</span>TokenKind 7 个（chibicc.h:53-59）、TypeKind 16 个（chibicc.h:302-317）、NodeKind 48 个（chibicc.h:177 起）。每块右下角小字是定义行号；悬停可看源码注释。</div>' +
        sec('TokenKind', 'token 的种类', D.tokenKinds) +
        sec('TypeKind', '类型的种类（unsigned 是标志不是种类）', D.typeKinds) +
        sec('NodeKind', 'AST 节点种类（表达式 / 语句 / 内部操作）', D.nodeKinds);
    }
    function showLex() {
      $('#stBody').innerHTML =
        '<div class="note comment"><span class="tag">注释原话</span>关键字与标点都在 tokenize.c 的两张静态表里：<code>kw[]</code>（is_keyword）与 <code>read_punct</code> 里的 3 字符最长匹配表。扫描结果如下（含定义行）。</div>' +
        '<h3 class="sec">关键字 <span class="sub">' + D.keywords.length + ' 个 · tokenize.c:162 附近</span></h3><div class="kw-cloud">' + D.keywords.map((k) => '<span class="kw">' + esc(k.name) + '<small>:' + k.line + '</small></span>').join('') + '</div>' +
        '<h3 class="sec">标点 <span class="sub">' + D.puncts.length + ' 个 · 最长匹配优先（3 字符 → 2 字符 → 1 字符）</span></h3><div class="kw-cloud">' + D.puncts.map((k) => '<span class="kw">' + esc(k.name) + '<small>:' + k.line + '</small></span>').join('') + '</div>';
    }
    function showAbi() {
      $('#stBody').innerHTML =
        '<h3 class="sec">整数实参寄存器 <span class="sub">argreg8/16/32/64 · 四张表按宽度存放同一组寄存器</span></h3>' +
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>宽度</th><th>0</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>定义行</th></tr></thead><tbody>' +
        ['8', '16', '32', '64'].map((w) => '<tr><td><code>' + w + ' bit</code></td>' + D.argregs[w].regs.map((r) => '<td><code>' + esc(r) + '</code></td>').join('') + '<td>' + refBadge('codegen.c:' + D.argregs[w].line) + '</td></tr>').join('') +
        '</tbody></table></div>' +
        '<div class="note src"><span class="tag">源码明确</span>GP_MAX=6（前 6 列），浮点另用 xmm0–xmm7（FP_MAX=8）。按 psABI，走栈的实参从右到左压栈，栈实参区按 16 字节对齐；可变参数函数在 %al 里报告用掉的浮点寄存器个数。</div>' +
        '<h3 class="sec">13 个内建类型单例 <span class="sub">type.c:3-18</span></h3>' +
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>变量</th><th>TypeKind</th><th>size</th><th>align</th><th>符号</th><th>定义行</th></tr></thead><tbody>' +
        D.builtinTypes.map((t) => '<tr><td><code>' + t.name + '</code></td><td><code>' + t.kind + '</code></td><td>' + t.size + '</td><td>' + t.align + '</td><td>' + (t.unsigned ? 'unsigned' : 'signed') + '</td><td>' + refBadge('type.c:' + t.line) + '</td></tr>').join('') +
        '</tbody></table></div>';
    }
    function showExpr() {
      $('#stBody').innerHTML =
        '<div class="note src"><span class="tag">源码明确</span>表达式层共有 ' + D.exprChain.length + ' 个递归函数，每个函数吃掉一层优先级、再调用下一层。<code>parse.c</code> 的语法注释逐行给出了文法。下表由 scan.py 解析源码注释生成。</div>' +
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>层</th><th>函数</th><th>源码里的文法注释</th><th>行</th></tr></thead><tbody>' +
        D.exprChain.map((e, i) => '<tr><td>' + (i + 1) + '</td><td><code>' + esc(e.fn) + '</code></td><td><code style="white-space:pre-wrap">' + esc(e.grammar) + '</code></td><td>' + refBadge('parse.c:' + e.line) + '</td></tr>').join('') +
        '</tbody></table></div>';
    }
    function showTests() {
      const tf = D.testFiles.filter((f) => /\.c$/.test(f.name)).sort((a, b) => a.name.localeCompare(b.name));
      const total = tf.reduce((a, b) => a + b.lines, 0);
      $('#stBody').innerHTML =
        '<div class="note src"><span class="tag">源码明确</span>test/ 目录下共 ' + tf.length + ' 个 .c 测试文件、合计 ' + total + ' 行（另有 test/common 119 行、test/test.h 14 行、test/driver.sh 312 行与 4 个 include*.h）。每个 .c 都 <code>#include "test.h"</code>，用 <code>ASSERT(期望, 表达式)</code> 做断言。</div>' +
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>#</th><th>文件</th><th>行数</th><th>覆盖的特性（按文件名）</th></tr></thead><tbody>' +
        tf.map((t, i) => '<tr><td>' + (i + 1) + '</td><td><code>test/' + esc(t.name) + '</code></td><td>' + t.lines + '</td><td>' + esc(t.name.replace(/\.c$/, '')) + '</td></tr>').join('') +
        '</tbody></table></div>';
    }
    const modes = { struct: showStruct, enum: showEnum, lex: showLex, abi: showAbi, expr: showExpr, tests: showTests };
    $('#stMode').addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      $$('#stMode button').forEach((x) => x.classList.toggle('on', x === b));
      modes[b.dataset.mode]();
    });
    modes.struct();
  }

  /* ---------------- 11 参数手册 ---------------- */
  function renderParams() {
    const cats = [];
    D.params.forEach((p) => { if (cats.indexOf(p.c) < 0) cats.push(p.c); });
    $('#p11').innerHTML = '' +
      '<div class="hero"><div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">REFERENCE · PARAMETER HANDBOOK</div>' +
      '<h2>参数手册：' + D.params.length + ' 条（CLI ' + D.meta.cliCount + ' 条模式 + 编译期常量）</h2>' +
      '<p>每条带三个评分：<b>I 影响大</b>（1–3）、<b>F 常调</b>（1–3）、<b>T 易误解</b>。评分标准写在下面，而不是拍脑袋。支持搜索、按类别筛选、按影响/常用度/字母排序。</p></div>' +
      '<h3 class="sec">筛选标准 <span class="sub">criteria</span></h3>' +
      '<div class="cards">' + D.criteria.map((c) => '<div class="card"><div class="l" style="font-weight:700;color:var(--ink);font-size:12.5px">' + c.k + '</div><div class="d">' + c.x + '</div></div>').join('') + '</div>' +
      '<div class="toolbar">' +
      '<input type="search" id="pq" placeholder="搜索参数名 / 默认值 / 说明 / 源码位置…" aria-label="搜索参数">' +
      '<select id="pcat" aria-label="按类别筛选"><option value="">全部类别</option>' + cats.map((c) => '<option value="' + c + '">' + c + '</option>').join('') + '</select>' +
      '<select id="psort" aria-label="排序"><option value="def">默认顺序（源码出现顺序）</option><option value="I">I 影响大 降序</option><option value="F">F 常调 降序</option><option value="name">按字母</option></select>' +
      '<span class="cnt" id="pcnt"></span></div>' +
      '<div class="chips" id="pchips">' +
      '<span class="chip on" data-f="all">全部</span>' +
      '<span class="chip" data-f="I">影响大 I=3</span>' +
      '<span class="chip" data-f="F">常调 F=3</span>' +
      '<span class="chip" data-f="T">易误解 T</span>' +
      '<span class="chip" data-f="ign">被忽略</span>' +
      '</div>' +
      '<div id="plist"></div>';

    let state = { q: '', cat: '', sort: 'def', f: 'all' };
    function render() {
      let arr = D.params.slice();
      const q = state.q.trim().toLowerCase();
      if (q) arr = arr.filter((p) => (p.n + ' ' + p.d + ' ' + p.x + ' ' + p.c + ' ' + p.loc).toLowerCase().indexOf(q) >= 0);
      if (state.cat) arr = arr.filter((p) => p.c === state.cat);
      if (state.f === 'I') arr = arr.filter((p) => p.I >= 3);
      if (state.f === 'F') arr = arr.filter((p) => p.F >= 3);
      if (state.f === 'T') arr = arr.filter((p) => p.T);
      if (state.f === 'ign') arr = arr.filter((p) => p.c === '被忽略');
      if (state.sort === 'I') arr.sort((a, b) => b.I - a.I || b.F - a.F);
      if (state.sort === 'F') arr.sort((a, b) => b.F - a.F || b.I - a.I);
      if (state.sort === 'name') arr.sort((a, b) => a.n.localeCompare(b.n));
      $('#pcnt').textContent = '显示 ' + arr.length + ' / ' + D.params.length + ' 条';
      $('#plist').innerHTML = arr.length ? arr.map((p) => {
        const sc = '<span class="sc' + (p.I >= 3 ? ' hi' : '') + '">I ' + p.I + '</span>' +
          '<span class="sc' + (p.F >= 3 ? ' hi' : '') + '">F ' + p.F + '</span>' +
          (p.T ? '<span class="sc trap">T 易误解</span>' : '');
        return '<div class="pcard"><div class="top"><span class="nm">' + esc(p.n) + '</span><span class="dv">' + esc(p.d) + '</span><span class="cp">' + esc(p.c) + ' · ' + refBadge(p.loc) + '</span></div><div class="x">' + p.x + '</div><div class="scores">' + sc + '</div></div>';
      }).join('') : '<div class="empty">没有匹配的参数。试试清空搜索或切回「全部」。</div>';
    }
    $('#pq').addEventListener('input', (e) => { state.q = e.target.value; render(); });
    $('#pcat').addEventListener('change', (e) => { state.cat = e.target.value; render(); });
    $('#psort').addEventListener('change', (e) => { state.sort = e.target.value; render(); });
    $('#pchips').addEventListener('click', (e) => {
      const c = e.target.closest('.chip'); if (!c) return;
      $$('#pchips .chip').forEach((x) => x.classList.toggle('on', x === c));
      state.f = c.dataset.f; render();
    });
    render();
  }

  /* ---------------- 12 术语表 ---------------- */
  function renderGlossary() {
    $('#p12').innerHTML = '' +
      '<div class="hero"><div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">REFERENCE · GLOSSARY</div>' +
      '<h2>术语表：' + D.glossary.length + ' 个词</h2><p>每个词都尽量给出「英文 / 中文 / 一句话说清它在这份源码里指什么」，能被源码引用的尽量带定位。搜索框支持中英文与释义内容。</p></div>' +
      '<div class="toolbar"><input type="search" id="gq" placeholder="搜索术语（英文 / 中文 / 释义）…" aria-label="搜索术语"><span class="cnt" id="gcnt"></span></div>' +
      '<div class="gloss" id="glist"></div>';
    function draw() {
      const q = ($('#gq').value || '').trim().toLowerCase();
      const arr = D.glossary.filter((g) => !q || (g.en + ' ' + g.cn + ' ' + g.x).toLowerCase().indexOf(q) >= 0);
      $('#gcnt').textContent = '显示 ' + arr.length + ' / ' + D.glossary.length + ' 个';
      $('#glist').innerHTML = arr.length ? arr.map((g) => '<div class="gcard"><div class="en">' + esc(g.en) + '</div><div class="cn">' + esc(g.cn) + '</div><div class="x">' + g.x + '</div></div>').join('') : '<div class="empty">没有匹配的术语。</div>';
    }
    $('#gq').addEventListener('input', draw);
    draw();
  }

  /* ---------------- 13 实跑样本室 ---------------- */
  let sampleKey = 't1';
  function renderSamples() {
    const keys = ['t1', 't4', 't2', 'fold', 't3', 'hash3', 'optO', 'idirafter', 'help'];
    const label = { t1: 't1 · main() -S', t4: 't4 · main(void) -S', t2: 't2 · 全局+调用 -S', fold: 'fold · 2*3+4 -S', t3: 't3 · 宏展开 -E', hash3: 'hash3 · -###', optO: 'optO · -S vs -O2', idirafter: 'idirafter · -idirafter 目录', help: 'help · --help' };
    $('#p13').innerHTML = '' +
      '<div class="hero"><div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">LAB · REAL RUN SAMPLES</div>' +
      '<h2>实跑样本室：这些输出不是手写的，是 chibicc 真跑出来的</h2>' +
      '<p>基线 chibicc 依赖 glibc 的 <code>open_memstream</code>，在 macOS 上不能直接编译。本课用一个 <code>funopen</code> 垫片实现了同名函数（<code>tools/capture_samples.py</code> 里 30 行 C），把 9 个源文件原样编成可执行文件后真实执行 <code>-S</code>/<code>-E</code>/<code>-###</code>/<code>--help</code>，产物存入 <code>data/samples.json</code>。所有输出路径已脱敏为 <code>/work</code>。样本展示的是 chibicc 生成的 <b>x86-64 Linux 汇编文本</b>（由 macOS 上的 clang 编出的 chibicc 产生，未经过 Linux 的 as）。</p></div>' +
      '<div class="seg" id="smpTabs" style="flex-wrap:wrap;margin-bottom:12px">' + keys.map((k, i) => '<button data-k="' + k + '"' + (i === 0 ? ' class="on"' : '') + '>' + label[k] + '</button>').join('') + '</div>' +
      '<div id="smpBody"></div>';
    function lineNo(text) {
      const ls = String(text || '').split('\n');
      if (ls.length > 1 && ls[ls.length - 1] === '') ls.pop();
      return ls.map((l, i) => '<span class="ln">' + (i + 1) + '</span>' + esc(l)).join('\n');
    }
    function draw() {
      const s = D.samples[sampleKey];
      const extra = sampleKey === 't1' || sampleKey === 't4'
        ? '<div class="note src"><span class="tag">源码明确</span>空括号 <code>int main()</code> 被 <code>func_params</code> 判成可变参数（<code>if (cur == &amp;head) is_variadic = true</code>），于是分配 <code>__va_area__</code> 并在序言保存 14 个寄存器；写成 <code>main(void)</code> 后栈帧从 144 字节缩到 16 字节。切换 t1 / t4 两个页签直接对比：t1 共 62 行、t4 共 42 行。</div>'
        : (sampleKey === 'optO' ? '<div class="note warn"><span class="tag">注意</span><code>-O2</code> 落在 parse_args 的忽略分支里（<code>!strncmp(argv[i], "-O", 2)</code>），两次输出逐字节相同。</div>'
          : (sampleKey === 'idirafter' ? '<div class="note warn"><span class="tag">注意</span>正常应能在 <code>dir</code> 下找到 <code>zz.h</code>；实际报 <code>cannot open file</code>，因为 <code>main.c:285</code> 把 <code>argv[i++]</code>（字面量 <code>-idirafter</code>）压进列表并跳过了目录参数。driver.sh 里的 -idirafter 用例同时给了 -I，因此没有暴露。</div>'
            : (sampleKey === 'hash3' ? '<div class="note warn"><span class="tag">注意</span><code>-###</code> 打印两条命令行后<strong>照常</strong> fork/exec：cc1 正常跑完，随后 as 在 macOS 上因不认 ELF 伪指令报错，样本记录的退出码为 1。</div>' : '')));
      $('#smpBody').innerHTML = '<div class="pcard"><div class="top"><span class="nm">' + esc(label[sampleKey]) + '</span>' +
        (s.mode ? '<span class="dv">' + esc(s.mode) + '</span>' : '') +
        (s.lines ? '<span class="sc">' + s.lines + ' 行输出</span>' : '') +
        (s.rc !== undefined ? '<span class="sc' + (s.rc === 0 ? '' : ' trap') + '">退出码 ' + s.rc + '</span>' : '') +
        '</div><div class="x">' + esc(s.note || '') + '</div>' +
        (s.src ? '<div class="snip"><div class="k">输入源码</div><pre class="code sm">' + lineNo(s.src) + '</pre></div>' : '') +
        '<div class="snip"><div class="k">' + (s.src ? '实际输出' : '输出') + '</div><pre class="code sm">' + (s.out ? lineNo(s.out) : '（空）') + '</pre></div>' +
        extra + '</div>';
    }
    $('#smpTabs').addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      $$('#smpTabs button').forEach((x) => x.classList.toggle('on', x === b));
      sampleKey = b.dataset.k; draw();
    });
    draw();
  }

  /* ---------------- 14 自检清单 ---------------- */
  function renderChecklist() {
    const kinds = ['源码支撑', '注释原话', '推断', '未确认'];
    const cls = { '源码支撑': 'b-src', '注释原话': 'b-cmt', '推断': 'b-inf', '未确认': 'b-unk' };
    $('#p14').innerHTML = '' +
      '<div class="hero"><div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">SELF-CHECK · TRUST AUDIT</div>' +
      '<h2>自检清单：' + D.checklist.length + ' 条结论逐条标可信度</h2>' +
      '<p>这一页是整门课的「审计表」：每条结论都标了它是<b>源码明确写着的</b>、<b>源码注释的原话</b>、<b>推断</b>，还是<b>未在源码中确认</b>。带定位的条目，行号同样经过构建期校验。</p></div>' +
      '<div class="legend">' +
      '<span><span class="badge b-src">源码支撑</span> 能在某行源码或函数体直接核对</span>' +
      '<span><span class="badge b-cmt">注释原话</span> 来自源码注释原文（n 列给出原话）</span>' +
      '<span><span class="badge b-inf">推断</span> 由源码结构推出，没有单行直写</span>' +
      '<span><span class="badge b-unk">未确认</span> 本课没有验证，不编数字</span>' +
      '</div>' +
      '<div class="chips" id="ckChips"><span class="chip on" data-k="all">全部 ' + D.checklist.length + '</span>' +
      kinds.map((k) => '<span class="chip" data-k="' + k + '">' + k + ' ' + D.checklist.filter((c) => c.c === k).length + '</span>').join('') + '</div>' +
      '<div id="ckList"></div>';
    function draw(k) {
      const arr = D.checklist.filter((c) => k === 'all' || c.c === k);
      $('#ckList').innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>#</th><th>结论</th><th>可信度</th><th>定位</th><th>依据 / 备注</th></tr></thead><tbody>' +
        arr.map((c) => '<tr><td>' + (D.checklist.indexOf(c) + 1) + '</td><td>' + c.i + '</td><td><span class="badge ' + cls[c.c] + '">' + c.c + '</span></td><td>' + (c.loc ? refBadges(c.loc) : '<span style="color:var(--ink-3)">—</span>') + '</td><td>' + c.n + '</td></tr>').join('') +
        '</tbody></table></div>';
    }
    $('#ckChips').addEventListener('click', (e) => {
      const c = e.target.closest('.chip'); if (!c) return;
      $$('#ckChips .chip').forEach((x) => x.classList.toggle('on', x === c));
      draw(c.dataset.k);
    });
    draw('all');
  }

  /* ---------------- 启动 ---------------- */
  function boot() {
    const m = D.meta;
    $('#ver').textContent = 'commit ' + m.commit + ' · ' + m.date + ' · ' + m.totalLines.toLocaleString() + ' 行';
    buildNav();
    initTheme();
    initDrawer();
    renderHome();
    renderModules();
    renderStructs();
    renderParams();
    renderGlossary();
    renderSamples();
    renderChecklist();
    window.addEventListener('hashchange', () => activate((location.hash || '#p0').slice(1)));
    activate((location.hash || '#p0').slice(1));
    // 首页架构节点点击：跳转到对应模块/工具页
    document.addEventListener('click', (e) => {
      const g = e.target.closest('.arch .node');
      if (!g) return;
      const go = g.getAttribute('data-go');
      if (go) location.hash = '#' + go;
    });
    document.addEventListener('keydown', (e) => {
      const g = document.activeElement && document.activeElement.closest && document.activeElement.closest('.arch .node');
      if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); location.hash = '#' + g.getAttribute('data-go'); }
      if (e.key === 'Escape') closeDrawer();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
