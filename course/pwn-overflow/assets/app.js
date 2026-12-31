/* Pwn 溢出课 · 交互脚本（单页，无第三方依赖） */
(function () {
  'use strict';
  var D = window.PWN_COURSE;
  if (!D) {
    document.body.insertAdjacentHTML('afterbegin',
      '<p style="padding:20px;font-family:sans-serif">数据未加载：请确认 assets/data.js 存在（可运行 tools/build_data.py 重新生成）。</p>');
    return;
  }

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function hex(n) { return '0x' + Number(n).toString(16); }
  function pad(n, w) { var s = String(n); while (s.length < w) s = '0' + s; return s; }

  /* ---------------------------------------------------------------- refs */
  var REFS = [];
  function refPills(refs) {
    if (!refs || !refs.length) return '';
    return '<div class="refs">' + refs.map(function (r) {
      REFS.push(r);
      var i = REFS.length - 1;
      return '<button type="button" class="ref-pill" data-ref="' + i + '" title="查看源码锚点（' + esc(r.loc) + '）">' + esc(r.loc) + '</button>';
    }).join('') + '</div>';
  }

  /* ---------------------------------------------------------------- theme */
  var themeBtn = $('#themeBtn');
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    themeBtn.textContent = t === 'dark' ? '浅色' : '深色';
    try { localStorage.setItem('pwn-theme', t); } catch (e) { /* ignore */ }
  }
  (function initTheme() {
    var t = null;
    try { t = localStorage.getItem('pwn-theme'); } catch (e) { /* ignore */ }
    if (!t) t = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
    applyTheme(t);
  })();
  themeBtn.addEventListener('click', function () {
    applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  });

  /* ---------------------------------------------------------------- nav */
  var navEl = $('#nav');
  (function buildNav() {
    var groups = [
      { title: '全景', ids: ['p0'] },
      { title: '九个模块', ids: D.modules.map(function (m) { return m.id; }) },
      { title: '手册与自检', ids: ['p10', 'p11', 'p12', 'p13'] }
    ];
    var byId = {};
    D.pages.forEach(function (p) { byId[p.id] = p; });
    var html = '';
    groups.forEach(function (g) {
      html += '<div class="nav-title">' + esc(g.title) + '</div>';
      g.ids.forEach(function (id) {
        var p = byId[id]; if (!p) return;
        var num = p.kind === 'module' ? p.short : (id === 'p10' ? '§A' : id === 'p11' ? '§B' : id === 'p12' ? '§C' : id === 'p13' ? '§D' : '◎');
        var label = p.kind === 'module' ? (D.modules.filter(function (m) { return m.id === id; })[0] || {}).title : p.label;
        html += '<a href="#' + id + '" data-nav="' + id + '"><span class="num">' + esc(num) + '</span><span>' + esc(label || p.label) + '</span></a>';
      });
    });
    navEl.innerHTML = html;
  })();

  var menuBtn = $('#menuBtn'), scrim = $('#scrim');
  function closeNav() { document.body.classList.remove('nav-open'); menuBtn.setAttribute('aria-expanded', 'false'); }
  menuBtn.addEventListener('click', function () {
    var open = document.body.classList.toggle('nav-open');
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  scrim.addEventListener('click', closeNav);

  /* ---------------------------------------------------------------- helpers for content */
  function paramChips(names) {
    if (!names || !names.length) return '';
    return '<div class="chips">' + names.map(function (n) {
      return '<button type="button" class="chip param-chip" data-param="' + esc(n) + '">参数 · ' + esc(n) + '</button>';
    }).join('') + '</div>';
  }
  function refsOf(arr) { return (arr || []).map(function (x) { return x.ref || x; }); }

  /* ---------------------------------------------------------------- panorama */
  function panoNode(o) {
    return '<g class="pano-node ' + o.cls + '" data-goto="' + o.goto + '"' + (o.flow ? ' data-flow="' + o.flow + '"' : '') +
      ' tabindex="0" role="button" aria-label="' + esc(o.title + '：' + o.sub) + '">' +
      '<rect x="' + o.x + '" y="' + o.y + '" width="' + o.w + '" height="' + o.h + '" rx="13"/>' +
      (o.k ? '<text class="k" x="' + (o.x + 14) + '" y="' + (o.y + 20) + '">' + esc(o.k) + '</text>' : '') +
      '<text class="t" x="' + (o.x + 14) + '" y="' + (o.y + (o.k ? 42 : 30)) + '">' + esc(o.title) + '</text>' +
      (o.sub ? '<text class="s" x="' + (o.x + 14) + '" y="' + (o.y + (o.k ? 62 : 52)) + '">' + esc(o.sub) + '</text>' : '') +
      '</g>';
  }
  function panoSvg() {
    var s = '<svg class="pano" viewBox="0 0 1120 742" role="img" aria-label="课程全景架构图：输入边界、栈内剧本、堆内剧本与手册入口，全部节点可点击">';
    s += '<defs>' +
      '<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--line-strong)"/></marker>' +
      '<marker id="arrowStack" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--stack)"/></marker>' +
      '<marker id="arrowHeap" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--heap)"/></marker>' +
      '</defs>';
    // input band
    s += panoNode({ x: 40, y: 26, w: 1040, h: 82, cls: 'input', k: '04 · INPUT INTERFACE', title: '输入边界：argv / envp / stdin 或 socket fd　+　分配器接口 malloc(n) / free(p)', sub: '所有字节都从这两个契约穿过；溢出来自“长度”与“容量/元数据”不匹配', goto: 'm4' });
    // bands
    s += '<rect class="pano-band" x="40" y="150" width="500" height="432" rx="16"/>';
    s += '<rect class="pano-band" x="580" y="150" width="500" height="432" rx="16"/>';
    s += '<text class="pano-band-t" x="58" y="176">STACK · 栈内剧本（向低地址增长）</text>';
    s += '<text class="pano-band-t" x="598" y="176">HEAP · 堆内剧本（向高地址增长）</text>';
    // stack column
    s += panoNode({ x: 60, y: 194, w: 460, h: 86, cls: 'stack', k: '01 · ARCHITECTURE', title: '栈帧与地址空间', sub: 'buf 在 rbp-0x20 → saved rbp → 返回地址；chunk2mem = chunk+0x10', goto: 'm1' });
    s += panoNode({ x: 60, y: 304, w: 460, h: 86, cls: 'stack', k: '05 · EXECUTION ENGINE', title: '执行引擎：retq 与 Canary 比较', sub: 'call/retq · fs:0x28 → __stack_chk_fail → __fortify_fail', goto: 'm5' });
    s += panoNode({ x: 60, y: 414, w: 460, h: 86, cls: 'stack', k: '02 · MAIN FLOW · STACK', title: '主流程动画：栈溢出 ret2text / 保护分支', sub: '上一步 · 下一步 · 自动播放 · 快慢路径；偏移来自生成的汇编', goto: 'm2', flow: 'stack|main' });
    // heap column
    s += panoNode({ x: 600, y: 194, w: 460, h: 86, cls: 'heap', k: '03 · HEAP STATE / CONFIG', title: '堆的账本：chunk · arena · bins · tcache', sub: 'malloc_chunk 0x30 · malloc_state 0x898 · tcache 0x280 · mp_', goto: 'm3' });
    s += panoNode({ x: 600, y: 304, w: 460, h: 86, cls: 'heap', k: '06 · FAST PATHS', title: '分配器引擎与高性能路径', sub: 'tcache 免锁 · fastbin 头插 · stash 搬运 · binmap 跳空', goto: 'm6' });
    s += panoNode({ x: 600, y: 414, w: 460, h: 86, cls: 'heap', k: '02 · MAIN FLOW · HEAP', title: '主流程动画：malloc / free / 堆利用', sub: '快路径 tcache；慢路径 fastbin→smallbin→unsorted→binmap→top→sysmalloc', goto: 'm2', flow: 'heapexp|main' });
    s += panoNode({ x: 600, y: 510, w: 460, h: 56, cls: 'heap', k: '2.31 ↔ 2.35', title: '差异：明文 next ↔ safe-linking + 对齐检查 + key 随机化', sub: '', goto: 'p13' });
    // edges
    s += '<path class="pano-edge stack" d="M200 108 C200 140 200 160 200 192"/>';
    s += '<path class="pano-edge stack" d="M290 280 L290 302"/>';
    s += '<path class="pano-edge stack" d="M290 390 L290 412"/>';
    s += '<path class="pano-edge heap" d="M720 108 C720 140 720 160 720 192"/>';
    s += '<path class="pano-edge heap" d="M830 280 L830 302"/>';
    s += '<path class="pano-edge heap" d="M830 390 L830 412"/>';
    // bottom tools row
    var tools = [
      { k: '07', t: '资源控制', g: 'm7' }, { k: '08', t: '运维入口', g: 'm8' }, { k: '09', t: '构建与调试', g: 'm9' },
      { k: '§A', t: '结构体浏览器', g: 'p10' }, { k: '§B', t: '参数手册', g: 'p11' }, { k: '§C', t: '术语表', g: 'p12' }, { k: '§D', t: '基线与自检', g: 'p13' }
    ];
    tools.forEach(function (o, i) {
      var x = 40 + i * 150;
      s += panoNode({ x: x, y: 606, w: 140, h: 70, cls: 'meta', k: o.k, title: o.t, sub: '', goto: o.g });
    });
    s += '<text x="40" y="704" font-size="11.5" fill="var(--ink-faint)">点击任意节点跳转；带「02」的节点会同时切换到对应主流动画。箭头方向表示学习顺序，不是运行时调用关系。</text>';
    s += '<text x="40" y="726" font-size="11.5" fill="var(--ink-faint)">基线：glibc 2.35（2022-02-03）+ glibc 2.31 对照 + how2heap 固定提交；全部引用由 refs.py 在装配期回读校验。</text>';
    s += '</svg>';
    return s;
  }

  /* ---------------------------------------------------------------- diagrams for modules */
  function findStruct(id) { return D.structs.filter(function (s) { return s.id === id; })[0]; }

  function stackFrameBlock(st, x, y, w) {
    if (!st) return '';
    var total = st.sizeBytes;
    var scale = (w - 20) / total;
    var colors = { 'buf[0..31]': 'var(--stack)', 'padding': 'var(--line-strong)', 'canary': 'var(--warn)', 'saved rbp': 'var(--engine)', 'return address': 'var(--accent)' };
    var out = '<text x="' + x + '" y="' + (y - 8) + '" font-size="12.5" font-weight="650" fill="var(--ink)">' + esc(st.title) + '</text>';
    st.fields.forEach(function (f) {
      var fx = x + 10 + f.offset * scale, fw = Math.max(24, f.size * scale - 2);
      out += '<rect x="' + fx.toFixed(1) + '" y="' + y + '" width="' + fw.toFixed(1) + '" height="42" rx="7" fill="color-mix(in srgb, ' + (colors[f.name] || 'var(--line)') + ' 22%, var(--panel))" stroke="' + (colors[f.name] || 'var(--line-strong)') + '" stroke-width="1.4"/>';
      out += '<text x="' + (fx + 6).toFixed(1) + '" y="' + (y + 18) + '" font-size="11" fill="var(--ink)">' + esc(f.name.replace('buf[0..31]', 'buf[32]')) + '</text>';
      out += '<text x="' + (fx + 6).toFixed(1) + '" y="' + (y + 33) + '" font-size="10" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">+' + hex(f.offset) + ' · ' + f.size + 'B</text>';
    });
    out += '<text x="' + x + '" y="' + (y + 60) + '" font-size="11" fill="var(--ink-faint)">' + esc(st.desc) + '</text>';
    return out;
  }

  function diagramMemory() {
    var no = findStruct('stack_frame_noCanary'), yes = findStruct('stack_frame_canary');
    var s = '<svg viewBox="0 0 1120 500" role="img" aria-label="进程地址空间与两种栈帧布局对比图" style="display:block;width:100%;height:auto">';
    s += '<defs><marker id="memArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--ink-soft)"/></marker></defs>';
    // left: address space
    var regions = [
      ['内核空间（用户态不可见）', '高地址 0xffff…', 'var(--line)', 70],
      ['栈 Stack ↓ 向低地址增长', '初始栈：argc / argv / envp；函数栈帧（buf · saved rbp · ret）', 'var(--stack)', 92],
      ['mmap 区', 'libc.so / ld-linux / 线程栈 / 大块 malloc（M 位）', 'var(--heap)', 72],
      ['堆 Heap ↑ 向高地址增长', 'chunk → chunk → top chunk；brk（sbrk）扩展', 'var(--heap)', 86],
      ['.bss / .data', '全局变量、静态缓冲区', 'var(--engine)', 56],
      ['.text / .rodata（低地址）', '代码与只读数据；-no-pie 时地址固定', 'var(--input)', 54]
    ];
    var y = 44;
    s += '<text x="24" y="22" font-size="12" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-faint)">进程虚拟地址空间（示意，非等比例）</text>';
    regions.forEach(function (r) {
      var h = r[3];
      s += '<rect x="24" y="' + y + '" width="330" height="' + h + '" rx="10" fill="color-mix(in srgb, ' + r[2] + ' 12%, var(--panel))" stroke="' + r[2] + '" stroke-width="1.4"/>';
      s += '<text x="38" y="' + (y + 23) + '" font-size="13" font-weight="650" fill="var(--ink)">' + esc(r[0]) + '</text>';
      s += '<text x="38" y="' + (y + 44) + '" font-size="11" fill="var(--ink-soft)">' + esc(r[1]) + '</text>';
      y += h + 6;
    });
    s += '<path d="M330 166 L330 126" stroke="var(--stack)" stroke-width="2" fill="none" marker-end="url(#memArrow)"/>';
    s += '<path d="M330 310 L330 412" stroke="var(--heap)" stroke-width="2" fill="none" marker-end="url(#memArrow)"/>';
    s += '<text x="338" y="300" font-size="10.5" fill="var(--ink-soft)">brk 向上长</text>';
    // right: stack frames
    s += '<rect x="380" y="20" width="716" height="452" rx="14" fill="var(--panel)" stroke="var(--line)"/>';
    s += '<text x="398" y="46" font-size="12" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-faint)">栈帧对比 · 偏移由 labs/build/*.s 解析</text>';
    s += stackFrameBlock(no, 398, 86, 680);
    s += stackFrameBlock(yes, 398, 206, 680);
    s += '<text x="398" y="316" font-size="12.5" font-weight="650" fill="var(--ink)">怎么读这两行</text>';
    s += '<text x="398" y="338" font-size="12" fill="var(--ink-soft)">· 数组下标增大 = 向高地址写：buf[32] 之后就是 saved rbp（+0x20），再 8 字节是返回地址（+0x28）。</text>';
    s += '<text x="398" y="358" font-size="12" fill="var(--ink-soft)">· 开启 -fstack-protector-all 后，编译器把 Canary 放进 rbp-0x8（本汇编位于 buf 之后 +0x28），返回地址被推到 +0x38。</text>';
    s += '<text x="398" y="378" font-size="12" fill="var(--ink-soft)">· 先撞 Canary 才能碰到返回地址：Canary 比较失败 → __stack_chk_fail → abort，不会执行被覆盖的 retq。</text>';
    s += '<text x="398" y="398" font-size="12" fill="var(--ink-soft)">· 堆侧：malloc 返回的是 chunk+0x10（用户区起点），头部 prev_size / size 在返回指针之前，负偏移或相邻溢出都能碰到它。</text>';
    s += '<text x="398" y="426" font-size="11.5" fill="var(--ink-faint)">注意：不同编译器/优化级别布局不同；本课偏移只对 clang -O0 -fno-pie 生成的 labs/build/stack_demo*.s 负责。</text>';
    s += '</svg>';
    return s;
  }

  function diagramHeap() {
    var mc = findStruct('glibc-2.35:malloc_chunk'), tp = findStruct('glibc-2.35:tcache_perthread_struct'), ms = findStruct('glibc-2.35:malloc_state');
    var s = '<svg viewBox="0 0 1120 520" role="img" aria-label="chunk 头、tcache_perthread_struct 与 malloc_state 的布局关系图" style="display:block;width:100%;height:auto">';
    s += '<text x="24" y="24" font-size="12" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-faint)">chunk 布局（0x30 字节，用户拿到的指针 = chunk + 0x10）</text>';
    if (mc) {
      mc.fields.forEach(function (f, i) {
        var x = 24 + i * 108, y = 40;
        var isUser = f.offset >= 0x10;
        s += '<rect x="' + x + '" y="' + y + '" width="102" height="58" rx="9" fill="color-mix(in srgb, ' + (isUser ? 'var(--heap)' : 'var(--stack)') + ' 16%, var(--panel))" stroke="' + (isUser ? 'var(--heap)' : 'var(--stack)') + '" stroke-width="1.5"/>';
        s += '<text x="' + (x + 8) + '" y="' + (y + 20) + '" font-size="11.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink)">' + esc(f.name.replace('mchunk_', '')) + '</text>';
        s += '<text x="' + (x + 8) + '" y="' + (y + 38) + '" font-size="10.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">+' + hex(f.offset) + '</text>';
        s += '<text x="' + (x + 8) + '" y="' + (y + 52) + '" font-size="10" fill="var(--ink-faint)">' + (isUser ? (i === 2 ? 'fd / 用户数据' : 'bk / 用户数据') : f.size + 'B 头部') + '</text>';
      });
      s += '<path d="M312 112 L312 132 L312 132" stroke="var(--heap)" stroke-width="0" fill="none"/>';
      s += '<path d="M330 128 C330 150 330 155 330 172" stroke="var(--heap)" stroke-width="2" fill="none" marker-end="url(#memArrow2)"/>';
      s += '<defs><marker id="memArrow2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--heap)"/></marker></defs>';
      s += '<text x="344" y="150" font-size="11.5" fill="var(--heap)">malloc() 返回这里（chunk2mem）：sizeof(chunk)=0x30，用户可用 0x20（size=0x8 低 3 位是 P/M/A 标志）</text>';
    }
    // tcache struct
    s += '<rect x="24" y="182" width="500" height="150" rx="13" fill="var(--panel)" stroke="var(--line)"/>';
    s += '<text x="40" y="206" font-size="12.5" font-weight="650" fill="var(--ink)">tcache_perthread_struct · 每线程一份（static __thread），共 0x280</text>';
    s += '<rect x="40" y="220" width="140" height="52" rx="8" fill="color-mix(in srgb, var(--engine) 16%, var(--panel))" stroke="var(--engine)" stroke-width="1.4"/>';
    s += '<text x="48" y="240" font-size="11.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink)">counts[64]</text>';
    s += '<text x="48" y="258" font-size="10.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">+0x0 · uint16_t · 128B</text>';
    s += '<rect x="186" y="220" width="322" height="52" rx="8" fill="color-mix(in srgb, var(--heap) 16%, var(--panel))" stroke="var(--heap)" stroke-width="1.4"/>';
    s += '<text x="194" y="240" font-size="11.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink)">entries[64]</text>';
    s += '<text x="194" y="258" font-size="10.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">+0x80 · tcache_entry * · 512B</text>';
    s += '<text x="40" y="296" font-size="11.5" fill="var(--ink-soft)">' + esc(tp ? tp.desc : '') + '</text>';
    s += '<text x="40" y="316" font-size="11" fill="var(--ink-faint)">每格默认最多 7 个（TCACHE_FILL_COUNT）；counts 与 entries 下标都是 csize2tidx(chunk_size)。</text>';
    // arena
    s += '<rect x="540" y="182" width="556" height="320" rx="13" fill="var(--panel)" stroke="var(--line)"/>';
    s += '<text x="556" y="206" font-size="12.5" font-weight="650" fill="var(--ink)">malloc_state · arena 账本（main_arena，静态全局，共 0x898）</text>';
    var keyFields = ['mutex', 'have_fastchunks', 'fastbinsY', 'top', 'last_remainder', 'bins', 'binmap', 'next', 'system_mem'];
    var fy = 224;
    if (ms) {
      ms.fields.forEach(function (f) {
        if (keyFields.indexOf(f.name) < 0) return;
        s += '<rect x="556" y="' + fy + '" width="290" height="24" rx="6" fill="var(--panel-2)" stroke="var(--line)"/>';
        s += '<text x="564" y="' + (fy + 16) + '" font-size="11.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink)">' + esc(f.name) + '</text>';
        s += '<text x="840" y="' + (fy + 16) + '" text-anchor="end" font-size="10.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">+' + hex(f.offset) + ' · ' + f.size + 'B</text>';
        fy += 28;
      });
      var notes = [
        'fastbinsY[10]：10 个单链表，',
        '默认挂 ≤ 0x80 的小块；',
        '2.35 的 fd 也被 safe-linking 编码。',
        'bins[254] = 127 个 bin 的 fd/bk 对：',
        'bin1 = unsorted；bin2..64 = small；',
        'bin65..127 = large bins。',
        'binmap[4]：每个 bin 一位，',
        '每字 32 位，空桶整块跳过。',
        'top：堆顶余料；不够走 sysmalloc。',
        'bin_at() 用 offsetof(fd) 伪装链表头。'
      ];
      notes.forEach(function (line, i) {
        s += '<text x="860" y="' + (240 + i * 19) + '" font-size="10.5" fill="var(--ink-soft)">' + esc(line) + '</text>';
      });
    }
    s += '<text x="24" y="366" font-size="11.5" fill="var(--ink-soft)">阅读顺序：free 把块挂进 tcache（counts&lt;7）→ 满了进 fastbin（≤0x80）→ 否则合并后进 unsorted；</text>';
    s += '<text x="24" y="386" font-size="11.5" fill="var(--ink-soft)">malloc 依次翻 tcache → fastbin → smallbin → unsorted → large/binmap → top → sysmalloc。</text>';
    s += '<text x="24" y="414" font-size="11.5" fill="var(--ink-soft)">malloc_par mp_（0x88）里是阈值：trim 0x0 / top_pad 0x8 / mmap_threshold 0x10 / arena_test 0x18 /</text>';
    s += '<text x="24" y="434" font-size="11.5" fill="var(--ink-soft)">arena_max 0x20 / tcache_bins 0x68 / tcache_count 0x78 / tcache_unsorted_limit 0x80（后三者在 USE_TCACHE 下）。</text>';
    s += '<text x="24" y="468" font-size="11.5" fill="var(--ink-faint)">以上偏移全部来自 tools/scan.py 对 glibc 2.35 malloc.c 的解析（data/facts.json），不是手抄。</text>';
    s += '</svg>';
    return s;
  }

  function renderDiagram(name) {
    if (name === 'memoryLayout') return diagramMemory();
    if (name === 'heapStructures') return diagramHeap();
    return '';
  }

  /* ---------------------------------------------------------------- flow player */
  var flowState = { route: 0, mode: 0, step: 0, playing: false, speed: 1 };
  var flowTimer = null;
  var SPEEDS = [{ label: '慢', ms: 3000 }, { label: '中', ms: 1900 }, { label: '快', ms: 1100 }];

  function curRoute() { return D.flows[flowState.route]; }
  function curMode() { return curRoute().modes[flowState.mode]; }

  function flowPanelHtml() {
    var r = curRoute();
    var routeBtns = D.flows.map(function (f, i) {
      return '<button type="button" class="route-btn' + (i === flowState.route ? ' active' : '') + '" data-route="' + i + '" style="--c:' + f.color + '"><span class="dot"></span>' + esc(f.name) + '</button>';
    }).join('');
    return '<div class="flow-panel" id="flowPanel">' +
      '<div class="flow-top"><div class="route-tabs" role="tablist" aria-label="选择路线">' + routeBtns + '</div>' +
      '<div class="mode-tabs" id="modeTabs" role="tablist" aria-label="选择快慢路径"></div></div>' +
      '<p class="flow-hint" id="flowHint"></p>' +
      '<div class="stage-box" id="flowStage"></div>' +
      '<div class="step-card" id="flowStep" aria-live="polite"></div>' +
      '<div class="flow-controls">' +
      '<button type="button" class="btn" id="flowPrev">← 上一步</button>' +
      '<button type="button" class="btn primary" id="flowPlay">自动播放</button>' +
      '<button type="button" class="btn" id="flowNext">下一步 →</button>' +
      '<button type="button" class="btn ghost" id="flowReset">重置</button>' +
      '<div class="progress" aria-hidden="true"><i id="flowBar"></i></div>' +
      '<span class="flow-count" id="flowCount"></span>' +
      '<label class="speed">速度 <select id="flowSpeed" aria-label="播放速度">' +
      SPEEDS.map(function (s, i) { return '<option value="' + i + '"' + (i === flowState.speed ? ' selected' : '') + '>' + s.label + '</option>'; }).join('') +
      '</select></label></div>' +
      '<div class="dots" id="flowDots" aria-label="步骤跳转"></div>' +
      '</div>';
  }

  function stageStack(route, modeId, step) {
    var st = findStruct(modeId === 'branch' ? 'stack_frame_canary' : 'stack_frame_noCanary');
    if (!st) return '';
    var W = 760, x0 = 56, frameW = 648, total = st.sizeBytes;
    var scale = frameW / total;
    var out = '<svg viewBox="0 0 760 250" role="img" aria-label="栈帧写入进度示意">';
    out += '<defs><marker id="stArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--accent)"/></marker></defs>';
    // written bytes by step
    var written;
    if (modeId === 'branch') {
      written = [0, 40, 40, 40, 48, 48][step] || 0;
    } else {
      written = [18, 32, 40, 48, 48, 48][step] || 0;
    }
    // input stream arrow on top
    out += '<text x="24" y="26" font-size="12" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-faint)">输入字节流（read(0, buf, 128)）→ 向高地址写</text>';
    out += '<path d="M24 40 L' + (24 + 712 * Math.min(1, written / total)) + ' 40" stroke="var(--accent)" stroke-width="4" stroke-linecap="round" opacity="' + (written ? .85 : .15) + '"/>';
    out += '<text x="24" y="60" font-size="11.5" font-family="ui-monospace,Menlo,monospace" fill="var(--ink-soft)">已写 ' + written + ' 字节（0x' + written.toString(16) + '）</text>';
    // frame boxes
    var colors = { 'buf[0..31]': 'var(--stack)', 'padding': 'var(--line-strong)', 'canary': 'var(--warn)', 'saved rbp': 'var(--engine)', 'return address': 'var(--accent)' };
    st.fields.forEach(function (f) {
      var fx = x0 + f.offset * scale, fw = f.size * scale - 3;
      var fill = Math.max(0, Math.min(f.size, written - f.offset));
      var cls = '';
      if (f.name === 'canary' && modeId === 'branch') {
        if (step >= 1 && step <= 3) cls = 'bad'; else if (step >= 4) cls = 'done';
      } else if (fill >= f.size && f.name === 'return address' && step >= 3) {
        cls = (modeId === 'main' && step >= 4) ? 'active' : 'warn';
      } else if (fill > 0) {
        cls = 'warn';
      }
      if (f.name === 'canary' && step === 0) cls = 'active';
      out += '<rect class="st-box ' + cls + '" x="' + fx.toFixed(1) + '" y="86" width="' + fw.toFixed(1) + '" height="56" rx="8"/>';
      // fill portion
      if (fill > 0) {
        var fwFill = (fw * fill / f.size);
        out += '<rect x="' + fx.toFixed(1) + '" y="86" width="' + fwFill.toFixed(1) + '" height="56" rx="8" fill="color-mix(in srgb, var(--accent) 26%, transparent)"/>';
      }
      var label = f.name.replace('buf[0..31]', 'buf[32]');
      out += '<text class="st-t" x="' + (fx + 7).toFixed(1) + '" y="108">' + esc(label) + '</text>';
      out += '<text class="st-s" x="' + (fx + 7).toFixed(1) + '" y="126">+' + hex(f.offset) + ' (' + f.size + 'B)</text>';
      if (f.name === 'canary' && modeId === 'branch') {
        out += '<text class="st-s" x="' + (fx + 7).toFixed(1) + '" y="141" fill="var(--warn)">fs:0x28</text>';
      }
      if (f.name === 'return address' && fill >= f.size) {
        out += '<text class="st-s" x="' + (fx + 7).toFixed(1) + '" y="141" fill="var(--accent)">被覆盖</text>';
      }
    });
    // annotations
    if (route === 'stack' && modeId === 'main') {
      if (step >= 4) {
        out += '<rect class="st-box ' + (step >= 5 ? 'done' : 'active') + '" x="508" y="170" width="250" height="48" rx="10"/>';
        out += '<text class="st-t" x="522" y="190">retq 弹出 RIP</text>';
        out += '<text class="st-s" x="522" y="208">' + (step >= 5 ? 'RIP = 0x4011a9 (win) → 控制流被劫持' : 'RIP ← [rsp] = 被覆盖的 8 字节') + '</text>';
        out += '<path class="st-arrow done" d="M' + (x0 + 0x2c * scale).toFixed(1) + ' 144 C' + (x0 + 0x2c * scale).toFixed(1) + ' 190 470 194 504 194"/>';
      } else if (step >= 2) {
        out += '<text x="24" y="182" font-size="12" fill="var(--ink-soft)">写穿 buf 末尾后，依次到达 saved rbp（偏移 0x20）与返回地址（偏移 0x28 = 40 字节）。</text>';
        out += '<text x="24" y="202" font-size="12" fill="var(--ink-soft)">exploit_stack.py 的 padding = 0x28 就是“buf 到返回地址”的距离。</text>';
      } else {
        out += '<text x="24" y="182" font-size="12" fill="var(--ink-soft)">read 的长度来自 edx=128，而 buf 只有 32 字节：容量与长度由两处独立决定。</text>';
        out += '<text x="24" y="202" font-size="12" fill="var(--ink-soft)">前 32 字节还在 buf 内，程序行为完全正常——溢出需要足够长的输入。</text>';
      }
    } else if (route === 'stack' && modeId === 'branch') {
      if (step === 2 || step === 3) {
        out += '<rect class="st-box ' + (step === 3 ? 'bad' : 'active') + '" x="360" y="170" width="398" height="52" rx="10"/>';
        out += '<text class="st-t" x="374" y="190">' + (step === 2 ? '尾声：重新读 fs:0x28，与 [rbp-0x8] 比较' : '不等 → call __stack_chk_fail@PLT → __fortify_fail → __libc_message(do_abort)') + '</text>';
        out += '<text class="st-s" x="374" y="210">' + (step === 2 ? 'cmpq -8(%rbp), %rdx; je 跳过失败分支' : '不返回：进程被终止，被覆盖的返回地址不会生效') + '</text>';
      } else if (step === 4) {
        out += '<rect class="st-box done" x="360" y="170" width="398" height="52" rx="10"/>';
        out += '<text class="st-t" x="374" y="190">绕过思路：先泄漏 Canary（如读未初始化内存/格式化字符串），再原样写回</text>';
        out += '<text class="st-s" x="374" y="210">覆盖 ret 前必须保持 canary 不变；本题只演示布局，不提供泄漏原语</text>';
      } else if (step === 5) {
        out += '<rect class="st-box active" x="360" y="170" width="398" height="52" rx="10"/>';
        out += '<text class="st-t" x="374" y="190">即使保住 Canary：NX 让栈不可执行 → 改走 ret2libc / ROP</text>';
        out += '<text class="st-s" x="374" y="210">复用 libc 已有代码；需要泄漏 libc 基址并布置参数（rdi/rsi/rdx）</text>';
      } else {
        out += '<text x="24" y="182" font-size="12" fill="var(--ink-soft)">-fstack-protector-all 在 buf 与 saved rbp 之间插入 8 字节 Canary（本汇编位于 buf 后 0x28）。</text>';
        out += '<text x="24" y="202" font-size="12" fill="var(--ink-soft)">它由 __libc_start_main 用 _dl_setup_stack_chk_guard(_dl_random) 生成并写入 TCB（fs:0x28）。</text>';
      }
    }
    out += '</svg>';
    return out;
  }

  var PIPELINE = {
    malloc: {
      stages: [['__libc_malloc', 'tbytes / tc_idx'], ['tcache', 'counts>0 ? 弹出'], ['_int_malloc', '进入慢路径'], ['fastbin', '小 chunk 单链'], ['smallbin', '精确尺寸'], ['unsorted', '扫描 + 分拣'], ['large/binmap', '位图跳空'], ['top', '堆顶切分'], ['sysmalloc', 'brk / mmap'], ['chunk2mem', '返回 ptr']],
      fast: [0, 1, 1, 9], slow: [2, 3, 4, 5, 6, 7, 8, 9]
    },
    free: {
      stages: [['__libc_free', '入口 / mmap 分流'], ['_int_free checks', 'size / 对齐 / top'], ['tcache', 'counts<7 入桶'], ['fastbin', '延迟合并'], ['coalesce', '前 / 后合并'], ['unsorted / top', '入链或并入 top'], ['consolidate', '合并 fastbin / trim']],
      fast: [0, 1, 2, 2], slow: [2, 3, 1, 4, 5, 5, 6]
    },
    heapexp: {
      main: [['free a, b', '两次同尺寸释放'], ['poison next', '改写 b->next'], ['malloc → b', '弹出 b'], ['malloc → target', '链表头 = 目标'], ['任意写', '劫持控制流']],
      safe: [['free：编码 next', 'PROTECT_PTR'], ['malloc：解码 + 对齐', 'REVEAL_PTR / aligned_OK'], ['堆泄漏', '先拿到 chunk 地址'], ['malloc → target', '第二次弹出目标'], ['解密还原', '无泄漏时反推明文']]
    }
  };

  function stagePipeline(route, modeId, step) {
    var cfg = PIPELINE[route];
    var stages, active;
    if (route === 'heapexp') {
      if (modeId === 'safe') { stages = cfg.safe; active = Math.min(step, stages.length - 1); }
      else { stages = cfg.main; active = Math.min(step, stages.length - 1); }
    } else {
      stages = cfg.stages; active = Math.min(cfg[modeId][step] || 0, stages.length - 1);
    }
    var cols = 5, bw = 134, bh = 54, gapX = 10, gapY = 12, x0 = 18, y0 = 26;
    var out = '<svg viewBox="0 0 760 ' + (y0 + Math.ceil(stages.length / cols) * (bh + gapY) + 26) + '" role="img" aria-label="分配器路径阶段示意">';
    out += '<defs><marker id="stArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--line-strong)"/></marker></defs>';
    stages.forEach(function (st, i) {
      var r = Math.floor(i / cols), c = i % cols;
      var x = x0 + c * (bw + gapX), y = y0 + r * (bh + gapY);
      var cls = i < active ? 'done' : (i === active ? 'active' : '');
      out += '<rect class="st-box ' + cls + '" x="' + x + '" y="' + y + '" width="' + bw + '" height="' + bh + '" rx="10"/>';
      out += '<text class="st-t" x="' + (x + 9) + '" y="' + (y + 22) + '"' + (st[0].length > 16 ? ' font-size="10.5"' : '') + '>' + esc(st[0]) + '</text>';
      out += '<text class="st-s" x="' + (x + 9) + '" y="' + (y + 40) + '">' + esc(st[1]) + '</text>';
      if (c < cols - 1 && i < stages.length - 1) {
        out += '<path class="st-arrow' + (i < active ? ' done' : '') + '" d="M' + (x + bw + 1) + ' ' + (y + bh / 2) + ' L' + (x + bw + gapX - 2) + ' ' + (y + bh / 2) + '"/>';
      }
    });
    out += '<text x="18" y="' + (out.match(/viewBox="0 0 760 (\d+)/)[1] - 8) + '" font-size="11" fill="var(--ink-faint)">高亮 = 当前步骤所在阶段；绿色 = 已经过的阶段。同一份 malloc/free 代码，只有状态（tcache 是否满、尺寸落在哪个 bin）不同。</text>';
    out += '</svg>';
    return out;
  }

  function renderFlow() {
    var panel = $('#flowPanel');
    if (!panel) return;
    var r = curRoute(), md = curMode();
    // route buttons active
    $$('.route-btn', panel).forEach(function (b) { b.classList.toggle('active', Number(b.dataset.route) === flowState.route); });
    // mode buttons
    var mt = $('#modeTabs', panel);
    mt.innerHTML = r.modes.map(function (m, i) {
      return '<button type="button" class="mode-btn' + (i === flowState.mode ? ' active' : '') + '" data-mode="' + i + '"><span class="kind">' + esc(m.kind) + '</span>' + esc(m.label) + '</button>';
    }).join('');
    $('#flowHint', panel).textContent = r.summary + '　·　' + md.hint;
    // stage
    var steps = md.steps;
    var step = Math.max(0, Math.min(flowState.step, steps.length - 1));
    flowState.step = step;
    var stageEl = $('#flowStage', panel);
    if (r.id === 'stack') stageEl.innerHTML = stageStack(r.id, md.id, step);
    else stageEl.innerHTML = stagePipeline(r.id, md.id, step);
    // step card
    var st = steps[step];
    $('#flowStep', panel).innerHTML = '<div class="step-title">' + (step + 1) + ' / ' + steps.length + '　' + esc(st.title) + '</div>' +
      '<div class="step-text">' + st.text + '</div>' + refPills(st.refs);
    // controls
    var bar = $('#flowBar', panel);
    bar.style.width = ((step + 1) / steps.length * 100).toFixed(1) + '%';
    $('#flowCount', panel).textContent = (step + 1) + ' / ' + steps.length;
    $('#flowPlay', panel).textContent = flowState.playing ? '暂停' : '自动播放';
    $('#flowPrev', panel).disabled = step === 0;
    $('#flowNext', panel).disabled = step === steps.length - 1;
    var dots = $('#flowDots', panel);
    dots.innerHTML = steps.map(function (s, i) {
      return '<button type="button" data-step="' + i + '" class="' + (i === step ? 'on' : '') + '" aria-label="跳到第 ' + (i + 1) + ' 步" title="' + esc(s.title) + '"></button>';
    }).join('');
    // if refs added, keep counter of registered refs fine.
  }

  function stopFlow() {
    flowState.playing = false;
    if (flowTimer) { clearInterval(flowTimer); flowTimer = null; }
  }
  function startFlow() {
    var steps = curMode().steps.length;
    if (flowState.step >= steps - 1) flowState.step = 0;
    flowState.playing = true;
    if (flowTimer) clearInterval(flowTimer);
    flowTimer = setInterval(function () {
      var s = curMode().steps.length;
      if (flowState.step >= s - 1) { stopFlow(); renderFlow(); return; }
      flowState.step += 1;
      renderFlow();
    }, SPEEDS[flowState.speed].ms);
    renderFlow();
  }
  function bindFlowPanel() {
    var panel = $('#flowPanel');
    if (!panel) return;
    panel.addEventListener('click', function (ev) {
      var t = ev.target.closest ? ev.target.closest('button') : null;
      if (!t) return;
      if (t.dataset.route != null) {
        stopFlow(); flowState.route = Number(t.dataset.route); flowState.mode = 0; flowState.step = 0; renderFlow();
      } else if (t.dataset.mode != null) {
        stopFlow(); flowState.mode = Number(t.dataset.mode); flowState.step = 0; renderFlow();
      } else if (t.id === 'flowPrev') {
        stopFlow(); flowState.step = Math.max(0, flowState.step - 1); renderFlow();
      } else if (t.id === 'flowNext') {
        stopFlow(); flowState.step = Math.min(curMode().steps.length - 1, flowState.step + 1); renderFlow();
      } else if (t.id === 'flowPlay') {
        if (flowState.playing) { stopFlow(); renderFlow(); } else startFlow();
      } else if (t.id === 'flowReset') {
        stopFlow(); flowState.step = 0; renderFlow();
      } else if (t.dataset.step != null) {
        stopFlow(); flowState.step = Number(t.dataset.step); renderFlow();
      }
    });
    panel.addEventListener('change', function (ev) {
      if (ev.target && ev.target.id === 'flowSpeed') {
        flowState.speed = Number(ev.target.value);
        if (flowState.playing) startFlow();
      }
    });
  }
  function setFlow(routeId, modeId) {
    var ri = D.flows.findIndex(function (f) { return f.id === routeId; });
    if (ri < 0) return;
    var mi = D.flows[ri].modes.findIndex(function (m) { return m.id === modeId; });
    if (mi < 0) mi = 0;
    stopFlow();
    flowState.route = ri; flowState.mode = mi; flowState.step = 0;
    renderFlow();
  }

  /* ---------------------------------------------------------------- module pages */
  function renderModule(m, idx) {
    var el = document.getElementById(m.id);
    if (!el) return;
    var html = '';
    html += '<div class="page-head"><div class="eyebrow">' + esc(m.tag) + '</div>' +
      '<h2><span class="mod-num">' + esc(m.n) + '</span>' + esc(m.title) + '</h2>' +
      '<p class="purpose">' + m.purpose + '</p></div>';
    if (m.id === 'm2') html += flowPanelHtml();
    if (m.diagram) html += '<div class="card wide" style="margin-top:14px"><h3>结构图：' + (m.diagram === 'memoryLayout' ? '进程地址空间与栈帧' : 'chunk · tcache · arena 账本') + '</h3>' + renderDiagram(m.diagram) + '</div>';
    if (m.extra) html += m.extra;
    html += '<div class="grid-2" style="margin-top:14px">' +
      '<article class="card analogy"><h3>生活化类比</h3><p>' + m.analogy + '</p></article>' +
      '<article class="card"><h3>技术定义</h3><p>' + m.definition + '</p></article></div>';
    // files
    html += '<h3 class="sec">关键文件 · 结构体 · 函数（点击行号看原文）</h3><div class="card"><ul class="files">';
    (m.files || []).forEach(function (f) {
      html += '<li class="file-item"><div class="file-label">' + f.label + '</div>' + refPills(f.refs) + '</li>';
    });
    html += '</ul></div>';
    // flow
    html += '<h3 class="sec">调用链 / 数据流</h3><div class="card"><ol class="flow-list">';
    (m.flow || []).forEach(function (s) {
      html += '<li><div>' + s.text + '</div>' + refPills(s.refs) + '</li>';
    });
    html += '</ol></div>';
    // why
    html += '<h3 class="sec">为什么这样设计（动机）</h3><div class="card why">' + m.why + '</div>';
    // pitfalls
    html += '<h3 class="sec">常见误区</h3><div class="card"><ul class="pitfalls">' + (m.pitfalls || []).map(function (p) { return '<li>' + p + '</li>'; }).join('') + '</ul></div>';
    // params
    if (m.paramNames && m.paramNames.length) {
      html += '<h3 class="sec">相关参数（点击跳到参数手册并筛选）</h3><div class="card">' + paramChips(m.paramNames) + '</div>';
    }
    // prev / next
    var pages = D.pages;
    var pi = pages.findIndex(function (p) { return p.id === m.id; });
    var prev = pages[pi - 1], next = pages[pi + 1];
    html += '<div class="prevnext">' + (prev ? '<a href="#' + prev.id + '">← ' + esc(prev.kind === 'module' ? prev.short + ' · ' + prev.label : prev.label) + '</a>' : '<span></span>') +
      (next ? '<a href="#' + next.id + '">' + esc(next.kind === 'module' ? next.short + ' · ' + next.label : next.label) + ' →</a>' : '<span></span>') + '</div>';
    el.innerHTML = html;
  }

  /* ---------------------------------------------------------------- p0 */
  function renderHome() {
    var el = document.getElementById('p0');
    var c = D.meta.counts;
    var html = '<div class="hero"><div class="eyebrow">BINARY SECURITY / PWN · INTERACTIVE SOURCE COURSE</div>' +
      '<h1>栈溢出与堆溢出全景：<br>从一块 32 字节的栈缓冲区，到 glibc 的 0x280 字节账本</h1>' +
      '<p class="lead">写给会 C/C++、操作系统、网络与安全基础、但还没接触过 Pwn 核心概念的你：先用类比和流程图建立心智模型，再把每一条结论钉到固定版本的源码行号或真实汇编指令上。基线 <b>glibc 2.35</b>，配 <b>glibc 2.31</b> 对照与 <b>how2heap</b> 实验。</p>' +
      '<div class="stats">' +
      '<span class="stat"><b>' + c.modules + '</b>模块</span>' +
      '<span class="stat"><b>' + c.flowModes + '</b>动画模式</span>' +
      '<span class="stat"><b>' + c.flowSteps + '</b>动画步骤</span>' +
      '<span class="stat"><b>' + c.structs + '</b>结构体</span>' +
      '<span class="stat"><b>' + (c.params + c.scannedParams) + '</b>参数条目</span>' +
      '<span class="stat"><b>' + c.refs + '</b>源码引用</span>' +
      '<span class="stat"><b>' + c.checks + '</b>自检项</span>' +
      '</div>' +
      '<div class="hero-actions"><a class="btn primary" href="#m1" style="text-decoration:none">从模块 01 开始 →</a><a class="btn" href="#m2" style="text-decoration:none">直接看主流动画</a><a class="btn" href="#p11" style="text-decoration:none">参数手册</a></div></div>';

    html += '<h3 class="sec">全景架构图（点击节点跳转）</h3><div class="pano-wrap">' + panoSvg() + '</div>';

    html += '<h3 class="sec">怎么读这份课程</h3><div class="grid-3">' +
      '<article class="card"><h3>三步走</h3><p>每个模块都是 <b>生活化类比 → 技术定义 → 落到源码</b>。先看类比建立直觉，再用定义对准术语，最后点开 <code>§ 路径:行号</code> 看原文。</p></article>' +
      '<article class="card"><h3>三种可信度</h3><p><span class="badge src">源码明确</span> 能指到具体实现；<span class="badge note">注释说明</span> 引原话并标注位置；<span class="badge infer">推断</span> 与 <span class="badge unknown">未确认</span> 会明确写出依据与边界。</p></article>' +
      '<article class="card"><h3>事实怎么来</h3><p>结构体偏移、宏默认值、栈帧偏移由 <code>tools/scan.py</code> 从源码与真实汇编解析；引用由 <code>refs.py</code> 装配期回读校验，不手抄。</p></article>' +
      '</div>';

    html += '<h3 class="sec">推荐路线</h3><div class="grid-2">' +
      '<article class="card"><h3>栈线：先理解“返回地址为什么会被覆盖”</h3><p><a href="#m1">01 架构</a> → <a href="#m4">04 输入接口</a> → <a href="#m5">05 执行引擎</a> → <a href="#m2">02 主流程（栈溢出）</a>，再进入堆线。</p></article>' +
      '<article class="card"><h3>堆线：再理解“分配器为什么信任被写坏的数据”</h3><p><a href="#m3">03 堆账本</a> → <a href="#m2">02 主流程（malloc / free / 堆利用）</a> → <a href="#m6">06 高性能路径</a> → <a href="#m7">07 资源控制</a> → <a href="#m8">08 运维入口</a> → <a href="#m9">09 构建与调试</a>。</p></article>' +
      '</div>';
    html += '<div class="card wide" style="margin-top:14px"><h3>范围与安全声明</h3><p>全部实验仅用于 <b>本地靶场与授权教学</b>：<code>labs/</code> 里的靶场需要你自己在 Linux x86-64 上编译运行（本机为 macOS，未实际执行 ELF 与 pwntools）。涉及内核、网络协议栈、外部工具的部分明确标为“未在源码中确认”。</p></div>';
    el.innerHTML = html;
  }

  /* ---------------------------------------------------------------- p10 structs */
  var structState = { idx: 0 };
  function fieldRow(f, i) {
    return '<tr><td class="num">' + i + '</td><td><code>' + esc(f.name) + '</code></td><td class="num">' + esc(f.type) + (f.array ? '[' + esc(f.array) + ']' : '') + '</td>' +
      '<td class="num">' + hex(f.offset) + '</td><td class="num">' + f.size + '</td><td>' + (f.cond ? '<span class="tag">' + esc(f.cond) + '</span>' : '<span class="muted">—</span>') + '</td>' +
      '<td>' + esc(f.desc || '') + (f.ref ? refPills([f.ref]) : '') + '</td></tr>';
  }
  function renderStructs() {
    var el = document.getElementById('p10');
    var s = D.structs[structState.idx] || D.structs[0];
    var html = '<div class="page-head"><div class="eyebrow">APPENDIX A / STRUCT BROWSER</div><h2>结构体浏览器：字段、偏移与条件编译</h2>' +
      '<p class="purpose">字段偏移由 <code>tools/scan.py</code> 从固定版本 <code>malloc.c</code> 解析（x86-64 LP64 计算），栈帧结构来自 <code>labs/build/*.s</code> 的指令。点击字段旁的行号看源码原文。</p></div>';
    html += '<div class="struct-tabs" id="structTabs">' + D.structs.map(function (st, i) {
      return '<button type="button" class="struct-tab' + (i === structState.idx ? ' active' : '') + '" data-struct="' + i + '">' + esc(st.title.replace(/ · /g, ' · ')) + '</button>';
    }).join('') + '</div>';
    html += '<div class="card" id="structCard"><div class="struct-tab-head"><span class="tag">' + esc(s.kind) + '</span> <span class="muted">' + esc(s.id) + '</span></div>';
    html += '<div class="struct-meta"><span>仓库：<b>' + esc(s.repo) + '</b></span><span>大小：<b class="mono">' + esc(s.size) + '（' + s.sizeBytes + ' 字节）</b></span><span>位置：' + (s.ref ? refPills([s.ref]).replace('class="refs"', 'class="refs" style="display:inline-flex"') : esc(s.loc)) + '</span></div>';
    html += '<p style="margin:4px 0 8px">' + esc(s.desc) + '</p>';
    // layout bar
    var total = Math.max(1, s.sizeBytes);
    var inner = '';
    s.fields.forEach(function (f) {
      var pct = Math.max(4, f.size / total * 100);
      inner += '<div class="layout-cell' + (f.cond ? ' cond' : '') + '" style="flex:0 0 ' + pct.toFixed(2) + '%" title="' + esc(f.name + ' @' + hex(f.offset) + ' (' + f.size + 'B)') + '"><b>' + esc(f.name.replace('mchunk_', '')) + '</b><span>+' + hex(f.offset) + '</span></div>';
    });
    html += '<div class="layout-bar">' + inner + '</div>';
    html += '<p class="muted" style="margin:0 0 10px">' + esc(s.note || '') + ' ' + esc(s.layoutBasis || '') + '</p>';
    html += '<div class="table-wrap"><table class="data"><thead><tr><th>#</th><th>字段</th><th>类型</th><th>偏移</th><th>字节</th><th>条件编译</th><th>说明 / 源码</th></tr></thead><tbody>' +
      s.fields.map(fieldRow).join('') + '</tbody></table></div></div>';
    html += '<h3 class="sec">另一份账本：malloc_par（mp_）各字段默认值</h3>';
    var mp = findStruct('glibc-2.35:malloc_par');
    if (mp) {
      html += '<div class="table-wrap"><table class="data"><thead><tr><th>字段</th><th>偏移</th><th>字节</th><th>条件编译</th><th>说明</th></tr></thead><tbody>' +
        mp.fields.map(function (f) { return '<tr><td><code>' + esc(f.name) + '</code></td><td class="num">' + hex(f.offset) + '</td><td class="num">' + f.size + '</td><td>' + (f.cond ? '<span class="tag">' + esc(f.cond) + '</span>' : '<span class="muted">—</span>') + '</td><td>' + esc(f.desc || '') + '</td></tr>'; }).join('') +
        '</tbody></table></div>';
    }
    el.innerHTML = html;
    var tabs = $('#structTabs', el);
    if (tabs) tabs.addEventListener('click', function (ev) {
      var b = ev.target.closest ? ev.target.closest('[data-struct]') : null;
      if (!b) return;
      structState.idx = Number(b.dataset.struct);
      renderStructs();
    });
  }

  /* ---------------------------------------------------------------- p11 params */
  var paramState = { q: '', cat: '全部', sort: 'order', page: 1, includeScanned: true, perPage: 8 };
  function paramAll() {
    var arr = D.params.slice();
    if (paramState.includeScanned) arr = arr.concat(D.scannedParams || []);
    return arr;
  }
  function paramFiltered() {
    var q = paramState.q.trim().toLowerCase();
    var arr = paramAll().filter(function (p) {
      if (paramState.cat !== '全部' && p.category !== paramState.cat) return false;
      if (!q) return true;
      return [p.name, p.value, p.group, p.desc, p.impact, p.source].join(' ').toLowerCase().indexOf(q) >= 0;
    });
    var sort = paramState.sort;
    if (sort === 'name') arr.sort(function (a, b) { return a.name.localeCompare(b.name); });
    else if (sort === 'cat') arr.sort(function (a, b) { return (a.category + a.name).localeCompare(b.category + b.name); });
    else if (sort === 'source') arr.sort(function (a, b) { return (a.source + a.name).localeCompare(b.source + b.name); });
    else arr.sort(function (a, b) { return (a.order || 0) - (b.order || 0) || a.name.localeCompare(b.name); });
    return arr;
  }
  function paramCard(p) {
    var verdictCls = /未在源码中确认/.test(p.source || '') ? 'unknown' : (/推断/.test(p.source || '') ? 'infer' : 'src');
    return '<article class="param-card"><h4>' + esc(p.name) +
      '<span class="param-val">' + esc(p.value) + '</span>' +
      '<span class="badge ' + verdictCls + '">' + esc(p.source || '源码明确') + '</span>' +
      '<span class="tag">' + esc(p.category) + '</span></h4>' +
      '<div class="param-line"><b>位置 / 分组：</b>' + esc(p.group || '') + '</div>' +
      '<div class="param-line"><b>是什么：</b>' + esc(p.desc || '') + '</div>' +
      '<div class="param-line"><b>影响：</b>' + esc(p.impact || '') + '</div>' + refPills(p.refs) + '</article>';
  }
  function renderParams() {
    var el = document.getElementById('p11');
    var cats = ['全部', '影响大', '常调', '易误解', '扫描事实'];
    var crit = D.criteria || {};
    var html = '<div class="page-head"><div class="eyebrow">APPENDIX B / PARAMETER MANUAL</div><h2>参数手册：阈值、容量与默认值</h2>' +
      '<p class="purpose">筛选标准不是“所有宏”，而是三条：<b>影响大</b>（改变 chunk 尺寸 / tc_idx / bin 归属 / 合并 / mmap 路径）、<b>常调</b>（编译选项、环境变量或 mallopt 会主动改）、<b>易误解</b>（名字、默认值、作用域或触发条件容易读错）。另有由脚本扫出的 <b>扫描事实</b>，只作核对、不逐项展开。</p></div>';
    html += '<div class="card" style="margin-bottom:12px"><div class="grid-2">' +
      Object.keys(crit).map(function (k) { return '<div><b>' + esc(k) + '</b>：' + esc(crit[k]) + '</div>'; }).join('') +
      '</div></div>';
    html += '<div class="toolbar"><div class="grow"><input class="search" id="paramSearch" type="search" placeholder="搜索参数名 / 值 / 说明 / 位置（如 tcache、mmap、arena、0x80）" value="' + esc(paramState.q) + '" aria-label="搜索参数"></div>' +
      '<div class="filter-group" id="paramCats">' + cats.map(function (c) { return '<button type="button" class="fbtn' + (paramState.cat === c ? ' active' : '') + '" data-cat="' + c + '">' + c + '</button>'; }).join('') + '</div>' +
      '<select class="select" id="paramSort" aria-label="排序方式">' +
      '<option value="order"' + (paramState.sort === 'order' ? ' selected' : '') + '>默认顺序（精选在前）</option>' +
      '<option value="name"' + (paramState.sort === 'name' ? ' selected' : '') + '>按名称 A→Z</option>' +
      '<option value="cat"' + (paramState.sort === 'cat' ? ' selected' : '') + '>按分类</option>' +
      '<option value="source"' + (paramState.sort === 'source' ? ' selected' : '') + '>按可信度</option></select>' +
      '<label class="speed"><input type="checkbox" id="paramScanned"' + (paramState.includeScanned ? ' checked' : '') + '> 含扫描事实</label></div>';
    var arr = paramFiltered();
    var pages = Math.max(1, Math.ceil(arr.length / paramState.perPage));
    if (paramState.page > pages) paramState.page = pages;
    var start = (paramState.page - 1) * paramState.perPage;
    var slice = arr.slice(start, start + paramState.perPage);
    html += '<p class="muted" id="paramCount">共 ' + arr.length + ' 项（精选 ' + D.params.length + ' + 扫描事实 ' + (D.scannedParams || []).length + '）· 第 ' + paramState.page + ' / ' + pages + ' 页</p>';
    html += '<div id="paramList" style="display:grid;gap:10px">' + (slice.length ? slice.map(paramCard).join('') : '<p class="muted">没有匹配的参数，试试清空搜索或切换分类。</p>') + '</div>';
    html += '<div class="pager"><button type="button" class="btn" id="paramPrev"' + (paramState.page <= 1 ? ' disabled' : '') + '>← 上一页</button><span class="muted">第 ' + paramState.page + ' / ' + pages + ' 页</span><button type="button" class="btn" id="paramNext"' + (paramState.page >= pages ? ' disabled' : '') + '>下一页 →</button></div>';
    html += '<h3 class="sec">版本差异断言（diffChecks，由脚本统计）</h3><div class="table-wrap"><table class="data"><thead><tr><th>检查项</th><th>结果</th><th>含义</th></tr></thead><tbody>' +
      Object.keys(D.facts.diffChecks).map(function (k) {
        var v = D.facts.diffChecks[k];
        var meaning = {
          protect_ptr_in_2_35: '2.35 的 malloc.c 中存在 PROTECT_PTR 宏定义 → 单链表 next/fd 被编码（safe-linking）',
          protect_ptr_in_2_31: '2.31 的 malloc.c 中不存在 PROTECT_PTR → tcache/fastbin 的 next/fd 为明文',
          free_hook_calls_in_2_35: '2.35 malloc.c 中调用 __free_hook 的次数：0（NEWS 声明 hooks 已移除）',
          free_hook_refs_in_2_31: '2.31 malloc.c 中引用 __free_hook 的次数：2（__libc_free 里仍生效）',
          tcache_key_is_uintptr_2_35: '2.35 的 tcache_entry.key 类型是 uintptr_t（随机值）',
          tcache_key_is_tcache_ptr_2_31: '2.31 的 tcache_entry.key 类型是 tcache_perthread_struct *'
        }[k] || '';
        return '<tr><td><code>' + esc(k) + '</code></td><td class="num">' + esc(String(v)) + '</td><td>' + esc(meaning) + '</td></tr>';
      }).join('') + '</tbody></table></div>';
    el.innerHTML = html;

    var search = $('#paramSearch', el);
    search.addEventListener('input', function () { paramState.q = search.value; paramState.page = 1; renderParams(); var s2 = $('#paramSearch'); if (s2) { s2.focus(); s2.setSelectionRange(s2.value.length, s2.value.length); } });
    $('#paramCats', el).addEventListener('click', function (ev) {
      var b = ev.target.closest ? ev.target.closest('[data-cat]') : null; if (!b) return;
      paramState.cat = b.dataset.cat; paramState.page = 1; renderParams();
    });
    var sortSel = $('#paramSort', el); sortSel.addEventListener('change', function () { paramState.sort = sortSel.value; paramState.page = 1; renderParams(); });
    var sc = $('#paramScanned', el); sc.addEventListener('change', function () { paramState.includeScanned = sc.checked; paramState.page = 1; renderParams(); });
    var pv = $('#paramPrev', el), nx = $('#paramNext', el);
    if (pv) pv.addEventListener('click', function () { paramState.page = Math.max(1, paramState.page - 1); renderParams(); });
    if (nx) nx.addEventListener('click', function () { paramState.page = paramState.page + 1; renderParams(); });
  }

  /* ---------------------------------------------------------------- p12 glossary */
  var glossState = { q: '' };
  function renderGlossary() {
    var el = document.getElementById('p12');
    var q = glossState.q.trim().toLowerCase();
    var arr = D.glossary.filter(function (g) {
      if (!q) return true;
      return (g.term + ' ' + g.en + ' ' + g.desc).toLowerCase().indexOf(q) >= 0;
    });
    var html = '<div class="page-head"><div class="eyebrow">APPENDIX C / GLOSSARY</div><h2>术语表：中英对照与一句话定义</h2>' +
      '<p class="purpose">首次出现的术语在模块里已给中英对照；这里集中列出，便于回头查。描述里带源码锚点的条目可直接点开核对。</p></div>';
    html += '<div class="toolbar"><div class="grow"><input class="search" id="glossSearch" type="search" placeholder="搜索术语（如 tcache、unlink、safe-linking、canary）" value="' + esc(glossState.q) + '" aria-label="搜索术语"></div><span class="muted" id="glossCount">' + arr.length + ' / ' + D.glossary.length + ' 条</span></div>';
    html += '<div class="gloss-list" id="glossList">' + (arr.length ? arr.map(function (g) {
      return '<article class="gloss-item"><div><span class="gloss-term">' + esc(g.term) + '</span><span class="gloss-en">' + esc(g.en) + '</span></div><p>' + g.desc + '</p>' + refPills(g.refs) + '</article>';
    }).join('') : '<p class="muted">没有匹配的术语。</p>') + '</div>';
    el.innerHTML = html;
    var s = $('#glossSearch', el);
    s.addEventListener('input', function () { glossState.q = s.value; renderGlossary(); var s2 = $('#glossSearch'); if (s2) { s2.focus(); s2.setSelectionRange(s2.value.length, s2.value.length); } });
  }

  /* ---------------------------------------------------------------- p13 audit */
  function verdictCls(v) {
    if (/未确认/.test(v)) return 'unknown';
    if (/推断/.test(v)) return 'infer';
    if (/注释/.test(v)) return 'note';
    return 'src';
  }
  function renderAudit() {
    var el = document.getElementById('p13');
    var c = D.meta.counts;
    var html = '<div class="page-head"><div class="eyebrow">APPENDIX D / BASELINE & SELF-AUDIT</div><h2>源码基线与自检清单</h2>' +
      '<p class="purpose">阶段 1 的基线确认与阶段 5 的自检结果。每条结论都标注可信度：<span class="badge src">源码明确</span> / <span class="badge note">注释说明</span> / <span class="badge infer">推断</span> / <span class="badge unknown">未确认</span>；事实（偏移、宏值、行号）由脚本解析，引用由装配期回读校验。</p></div>';
    html += '<div class="grid-3" style="margin-bottom:14px">' +
      '<div class="card"><h3>扫描事实</h3><p><b class="mono">' + c.factsConstants + '</b> 条宏常量 · <b class="mono">' + c.h2hReadmeRows + '</b> 行 how2heap 技术表 · <b class="mono">' + c.h2hFiles + '</b> 个重点实验文件</p><p class="muted">生成时间：' + esc(D.meta.factsGeneratedAt || '') + '</p></div>' +
      '<div class="card"><h3>装配产物</h3><p><b class="mono">' + c.refs + '</b> 条源码引用 · <b class="mono">' + c.modules + '</b> 模块 · <b class="mono">' + c.flowSteps + '</b> 动画步骤 · <b class="mono">' + c.glossary + '</b> 术语</p><p class="muted">页面生成：' + esc(D.meta.generatedAt) + '</p></div>' +
      '<div class="card"><h3>自检分布</h3><p>' + Object.keys(D.meta.verdicts).map(function (k) { return '<span class="badge ' + verdictCls(k) + '" style="margin:2px 4px 2px 0">' + esc(k) + ' × ' + D.meta.verdicts[k] + '</span>'; }).join('') + '</p></div></div>';

    html += '<h3 class="sec">源码基线（全部克隆到 ~/git）</h3><div class="table-wrap"><table class="data"><thead><tr><th>对象</th><th>仓库 / 引用</th><th>版本 / 日期</th><th>本地路径</th><th>用途</th></tr></thead><tbody>' +
      D.repos.map(function (r) {
        return '<tr><td><b>' + esc(r.name) + '</b></td><td><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.repo) + '</a><br><span class="muted mono">' + esc(r.ref) + '</span></td><td class="mono">' + esc(r.commit) + '<br><span class="muted">' + esc(r.kind) + '</span></td><td class="mono">' + esc(r.local) + '</td><td>' + esc(r.use) + '</td></tr>';
      }).join('') + '</tbody></table></div>';

    html += '<h3 class="sec">阶段 5 自检清单（逐条：源码支撑 / 推断 / 未确认）</h3><div class="table-wrap"><table class="data"><thead><tr><th>#</th><th>结论 / 检查项</th><th>可信度</th><th>取证方式与依据</th></tr></thead><tbody>' +
      D.checks.map(function (k, i) {
        return '<tr><td class="num">' + pad(i + 1, 2) + '</td><td>' + k.item + '</td><td><span class="badge ' + verdictCls(k.verdict) + '">' + esc(k.verdict) + '</span></td><td>' + esc(k.basis) + refPills(k.refs) + '</td></tr>';
      }).join('') + '</tbody></table></div>';

    // facts: functions + constants + how2heap table in details
    html += '<h3 class="sec">附录：脚本扫描出的锚点与常量（节选）</h3>';
    var fn = D.facts.functions || [];
    var fnSource = Array.isArray(fn) ? fn : Object.keys(fn).reduce(function (acc, repo) { return acc.concat(fn[repo] || []); }, []);
    if (fnSource.length) {
      html += '<details class="card" style="margin-bottom:10px"><summary><b>函数锚点（' + fnSource.length + ' 个，点击展开）</b></summary><div class="table-wrap" style="margin-top:10px"><table class="data"><thead><tr><th>函数</th><th>位置</th><th>所在行原文</th></tr></thead><tbody>' +
        fnSource.map(function (f) { return '<tr><td class="mono">' + esc(f.name) + '</td><td class="mono">' + esc(f.loc) + '</td><td><code>' + esc(f.code) + '</code></td></tr>'; }).join('') + '</tbody></table></div></details>';
    }
    var consts = D.facts.constants || [];
    html += '<details class="card" style="margin-bottom:10px"><summary><b>宏常量（' + consts.length + ' 条，扫描解析，点击展开）</b></summary><div class="table-wrap" style="margin-top:10px"><table class="data"><thead><tr><th>宏</th><th>值</th><th>位置</th><th>原文</th></tr></thead><tbody>' +
      consts.map(function (x) { return '<tr><td class="mono">' + esc(x.name) + '</td><td class="num">' + esc(x.value != null ? String(x.value) : '—') + '</td><td class="mono">' + esc(x.loc) + '</td><td><code>' + esc(x.raw) + '</code></td></tr>'; }).join('') + '</tbody></table></div></details>';
    var rows = D.facts.how2heap.readme || [];
    html += '<details class="card"><summary><b>how2heap README 技术表（' + rows.length + ' 行，脚本解析，点击展开）</b></summary><div class="table-wrap" style="margin-top:10px"><table class="data"><thead><tr><th>文件</th><th>技术说明（README 原文）</th><th>适用版本</th></tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><td class="mono">' + esc(r.path || r.name) + '</td><td>' + esc(r.desc) + '</td><td class="mono">' + esc(r.versions || '—') + '</td></tr>'; }).join('') + '</tbody></table></div></details>';

    html += '<h3 class="sec">复现步骤</h3><div class="card"><ol class="flow-list">' +
      '<li><div>在 Linux x86-64 上进入 <code>labs/</code> 执行 <code>make</code>，得到 <code>stack_demo</code>、<code>stack_demo_canary</code>、<code>stack_demo_execstack</code>、<code>heap_demo</code>；或用 <code>make asm</code> 在任意主机重新生成 <code>labs/build/*.s</code>。</div></li>' +
      '<li><div>在课程 <code>tools/</code> 下运行 <code>python3 scan.py</code> 重新解析 <code>data/facts.json</code>，再运行 <code>python3 build_data.py</code> 装配 <code>assets/data.js</code>（装配期会逐条校验引用锚文本，任何过期引用会直接报错）。</div></li>' +
      '<li><div>运行 <code>python3 check_course.py</code> 做静态自检（数据完整性、页面结构、JS 语法、引用计数）。</div></li>' +
      '<li><div>how2heap 侧：<code>make v2.35</code>、<code>./glibc_2.35/tcache_poisoning</code>，或 <code>./glibc_run.sh 2.35 tcache_poisoning -gdb</code> 在 gdb 中观察；用 <code>GLIBC_TUNABLES=glibc.malloc.tcache_count=0</code> 对比关闭 tcache 后的路径。</div></li>' +
      '</ol></div>';
    el.innerHTML = html;
  }

  /* ---------------------------------------------------------------- source dialog */
  var dialog = $('#sourceDialog'), sourceBody = $('#sourceBody'), sourceTitle = $('#sourceTitle');
  function openRef(i) {
    var r = REFS[i];
    if (!r) return;
    var isWeb = /^https?:\/\//.test(r.url || '');
    var html = '<div class="loc">' + esc(r.loc) + '</div>';
    if (r.note) html += '<p class="note">' + esc(r.note) + '</p>';
    html += '<pre><code>' + esc(r.code) + '</code></pre>';
    html += '<p>' + (isWeb ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener">在 GitHub / 固定提交查看该范围 ↗</a>' : '<span class="muted">本地文件：' + esc(r.url || r.path) + '（本课脚本生成的汇编，随课程发布）</span>') + '</p>';
    html += '<p class="muted">可信度：这是装配期从磁盘原文件回读并校验过锚文本的文本片段；行号范围与内容一致，否则构建会失败。</p>';
    sourceTitle.textContent = '源码锚点 · ' + (r.repo || '');
    sourceBody.innerHTML = html;
    if (dialog.showModal) { if (!dialog.open) dialog.showModal(); } else { dialog.setAttribute('open', ''); }
  }
  $('#closeDialog').addEventListener('click', function () { if (dialog.close) dialog.close(); else dialog.removeAttribute('open'); });
  dialog.addEventListener('click', function (ev) { if (ev.target === dialog) { if (dialog.close) dialog.close(); } });
  document.addEventListener('click', function (ev) {
    var pill = ev.target.closest ? ev.target.closest('[data-ref]') : null;
    if (pill) { openRef(Number(pill.dataset.ref)); return; }
    var goto = ev.target.closest ? ev.target.closest('[data-goto]') : null;
    if (goto) {
      if (goto.dataset.flow) {
        var parts = goto.dataset.flow.split('|');
        setFlow(parts[0], parts[1]);
      }
      location.hash = goto.dataset.goto;
      return;
    }
    var chip = ev.target.closest ? ev.target.closest('[data-param]') : null;
    if (chip) {
      paramState.q = chip.dataset.param; paramState.cat = '全部'; paramState.page = 1; paramState.includeScanned = true;
      if (location.hash === '#p11') { renderParams(); } else { location.hash = '#p11'; }
      return;
    }
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Enter' && ev.key !== ' ') return;
    var t = ev.target;
    if (t && t.matches && t.matches('[data-goto]')) { ev.preventDefault(); if (t.dataset.flow) { var p = t.dataset.flow.split('|'); setFlow(p[0], p[1]); } location.hash = t.dataset.goto; }
  });

  /* ---------------------------------------------------------------- router */
  var PAGE_IDS = D.pages.map(function (p) { return p.id; });
  function showPage(id, keepScroll) {
    if (PAGE_IDS.indexOf(id) < 0) id = 'p0';
    $$('.page').forEach(function (p) { p.classList.toggle('active', p.id === id); });
    $$('#nav a').forEach(function (a) { a.classList.toggle('active', a.dataset.nav === id); });
    var page = D.pages.filter(function (p) { return p.id === id; })[0];
    var crumb = $('#crumb');
    if (crumb && page) {
      if (page.kind === 'module') {
        var m = D.modules.filter(function (x) { return x.id === id; })[0];
        crumb.textContent = m ? ('模块 ' + m.n + ' · ' + m.title) : page.label;
      } else crumb.textContent = page.label;
    }
    document.title = (page ? page.label + ' · ' : '') + 'Pwn 溢出课：栈溢出与堆溢出全景';
    closeNav();
    if (!keepScroll) window.scrollTo(0, 0);
    if (id === 'p11') renderParams();
  }
  function gotoHash(keepScroll) {
    var h = (location.hash || '#p0').slice(1);
    if (PAGE_IDS.indexOf(h) < 0) h = 'p0';
    showPage(h, keepScroll);
  }
  window.addEventListener('hashchange', function () { gotoHash(false); });

  /* ---------------------------------------------------------------- toast */
  var toastEl = $('#toast'), toastTimer = null;
  function toast(msg) {
    toastEl.textContent = msg; toastEl.classList.add('show');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 2400);
  }

  /* ---------------------------------------------------------------- init */
  function init() {
    renderHome();
    D.modules.forEach(renderModule);
    bindFlowPanel();
    renderStructs();
    renderParams();
    renderGlossary();
    renderAudit();
    // initial flow render (m2)
    var mp = $('#flowPanel');
    if (mp) renderFlow();
    // initial page: route via hash; if hash has ?flow=... not supported; keep default.
    if (!location.hash && D.pages.length) { location.hash = '#p0'; } else { gotoHash(false); }
    if (!window.__pwnInitToast) { window.__pwnInitToast = true; toast('已加载 ' + D.meta.counts.refs + ' 条源码引用 · 点击 § 行号可看原文'); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
