/* AI Infra 高级工程师面试通关课（50W+ 档位）—— 原生 JS 单页应用（无依赖） */
(function () {
  'use strict';
  var C = window.COURSE;
  if (!C) { document.getElementById('pages').innerHTML = '<div class="noscript">数据文件 data.js 未加载。</div>'; return; }
  var META = C.meta, ANCH = META.anchors;

  // ------------------------------------------------------------------ utils
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function lsGet(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* ignore */ } }
  function fmt(n, d) {
    if (!isFinite(n)) return '—';
    var s = Number(n).toFixed(d == null ? 2 : d);
    return s.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }
  function citeChip(id) {
    var a = ANCH[id];
    if (!a) return '';
    return '<span class="cite" data-a="' + id + '" tabindex="0">' + esc(a.display) + '<em>' + esc(a.symbol || a.path) + '</em></span>';
  }
  function credBadge(cred) {
    var map = { source: ['源码明确实现', 'b-ok'], comment: ['注释说明', 'b-brand'], docs: ['官方文档', 'b-violet'], infer: ['推断', 'b-warn'], unconfirmed: ['未确认', 'b-bad'] };
    var m = map[cred] || map.infer;
    return '<span class="badge ' + m[1] + '">' + m[0] + '</span>';
  }
  function checkStatusClass(s) {
    return { '源码明确实现': 'b-ok', '注释说明': 'b-brand', '官方文档': 'b-violet', '推断': 'b-warn', '未确认': 'b-bad' }[s] || 'b-warn';
  }

  // ------------------------------------------------------------------ state
  var state = {
    page: 'overview',
    flow: { path: 'slow', idx: 0, playing: false, speed: 1, timer: null },
    params: { q: '', project: 'all', tag: 'all', impact: 'all', sort: 'default' },
    struct: { cur: 'SchedulerConfig', q: '' },
    qbank: { cat: 'all', type: 'all', diff: 'all', q: '', open: {}, mastered: lsGet('ai-infra-interview-senior:qbank', {}) },
    glossary: { q: '' },
    calc: {}
  };

  // ------------------------------------------------------------------ arch svg
  function archSvg() {
    var A = C.arch, out = [];
    out.push('<svg class="arch-svg" viewBox="0 0 ' + A.width + ' ' + A.height + '" role="img" aria-label="AI Infra 六层技术栈全景图，节点可点击">');
    out.push('<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="var(--brand)"/></marker></defs>');
    // 层间小箭头
    for (var i = 0; i < A.layers.length - 1; i++) {
      var cur = A.layers[i], nxt = A.layers[i + 1];
      var x = 540, y1 = cur.y + cur.h, y2 = nxt.y;
      out.push('<line class="arch-flow" x1="' + x + '" y1="' + (y1 - 2) + '" x2="' + x + '" y2="' + (y2 + 2) + '"/>');
    }
    A.layers.forEach(function (L) {
      out.push('<g class="arch-layer-g">');
      out.push('<rect class="arch-layer" x="' + L.x + '" y="' + L.y + '" width="' + L.w + '" height="' + L.h + '" rx="14"/>');
      out.push('<text class="arch-layer-title" x="' + (L.x + 16) + '" y="' + (L.y + 22) + '">' + esc(L.name) + ' <tspan class="arch-layer-en">· ' + esc(L.en) + '</tspan></text>');
      L.nodes.forEach(function (N) {
        var target = N.module === 'tips' ? 'tips' : 'modules';
        var anchor = N.module === 'tips' ? '' : N.module;
        var fs = N.w <= 150 ? 10.5 : 12;
        var lines = String(N.label).split('\n');
        var cx = N.x + N.w / 2;
        var lh = fs + 2.5;
        var startY = N.y + N.h / 2 - (lines.length - 1) * lh / 2 + fs * 0.35;
        out.push('<g class="arch-node-g" role="button" tabindex="0" data-goto="' + target + '" data-anchor="' + anchor + '" aria-label="' + esc(N.label.replace(/\n/g, ' ')) + ' → 跳转模块">');
        out.push('<rect class="arch-node" x="' + N.x + '" y="' + N.y + '" width="' + N.w + '" height="' + N.h + '" rx="11"/>');
        lines.forEach(function (t, k) {
          out.push('<text class="arch-node-label" x="' + cx + '" y="' + (startY + k * lh) + '" text-anchor="middle" font-size="' + fs + '">' + esc(t) + '</text>');
        });
        out.push('</g>');
      });
      out.push('</g>');
    });
    out.push('</svg>');
    return out.join('');
  }

  // ------------------------------------------------------------------ pages
  function overviewHtml() {
    var k = META.counts, h = [];
    h.push('<div class="hero">');
    h.push('<div class="eyebrow">' + esc(META.eyebrow) + '</div>');
    h.push('<h1 class="page-title">' + esc(META.title) + '</h1>');
    h.push('<p class="sub">' + esc(META.subtitle) + '</p>');
    h.push('<p class="page-lead">' + esc(META.description) + '</p>');
    h.push('<div class="stat-row">' +
      [['anchors', '源码锚点'], ['refs', '外部参考'], ['modules', '知识模块'], ['questions', '高频题'], ['params', '精选参数'], ['glossary', '术语'], ['checks', '可信度自检']].map(function (p) {
        return '<div class="stat"><b>' + k[p[0]] + '</b><span>' + p[1] + '</span></div>';
      }).join('') + '</div>');
    h.push('<div class="actions"><a class="btn primary" href="#/flow">▶ 从主流程动画开始</a><a class="btn" href="#/tips">面试作战室</a><a class="btn" href="#/qbank">刷高频题库</a><a class="btn" href="#/tools">用计算器算账</a></div>');
    h.push('</div>');

    h.push('<h2 class="sec">六层全景架构图 <small>点击任意节点 → 跳到对应模块 / 面试作战室</small></h2>');
    h.push('<div class="arch-wrap">' + archSvg() + '</div>');
    h.push('<div class="grid g2" style="margin-top:12px">');
    C.arch.layers.forEach(function (L) {
      h.push('<div class="card tight"><div class="badge b-brand">' + esc(L.name) + ' · ' + esc(L.en) + '</div><p class="small" style="margin:6px 0 4px">' + esc(L.hint) + '</p><div class="pill-list">' +
        L.nodes.map(function (N) {
          var t = N.module === 'tips' ? 'tips' : 'modules', a = N.module === 'tips' ? '' : N.module;
          return '<button class="btn sm ghost" data-goto="' + t + '" data-anchor="' + a + '">' + esc(N.label.replace(/\n/g, ' ')) + ' →</button>';
        }).join('') + '</div></div>');
    });
    h.push('</div>');

    h.push('<h2 class="sec">怎么用这份课 <small>建议按「动画 → 模块 → 题库 → 计算器」的顺序</small></h2>');
    h.push('<div class="grid g3">');
    META.howto.forEach(function (x) {
      h.push('<div class="card tight"><h3 class="sub" style="margin-top:0">' + x[0] + '</h3><p class="small">' + x[1] + '</p><a class="small" href="' + x[2] + '">进入 →</a></div>');
    });
    h.push('</div>');

    h.push('<h2 class="sec">源码与仓库基线 <small>固定提交；行号与默认值由 tools/scan.py 扫描生成</small></h2>');
    h.push('<div class="table-wrap"><table class="tbl"><thead><tr><th>仓库</th><th>本地目录</th><th>固定提交</th><th>提交日期</th><th>最新提交主题</th></tr></thead><tbody>');
    META.repos.forEach(function (r) {
      h.push('<tr><td class="mono">' + esc(r.key) + '</td><td class="mono">~/git/' + esc(r.dir) + '</td><td class="mono">' + esc(r.commit) + '</td><td>' + esc(r.date) + '</td><td class="small">' + esc(r.subject || '') + '</td></tr>');
    });
    h.push('</tbody></table></div>');
    h.push('<p class="small muted">事实生成时间：' + esc(META.generated_at) + '。所有结构性事实（字段表、行号、默认值）由 <code>tools/scan.py</code> 从本地仓库解析，<code>tools/build_data.py</code> 装配，<code>tools/check_course.py</code> 逐条回读校验。</p>');
    if (META.refs && META.refs.length) {
      h.push('<h2 class="sec">外部参考基线 <small>论文 / 官方文档 / 工程博客；引用处标「官方文档」，不冒充本仓库源码结论</small></h2>');
      h.push('<div class="table-wrap"><table class="tbl"><thead><tr><th>类型</th><th>标题</th><th>机构</th><th>年份</th><th>链接</th></tr></thead><tbody>');
      META.refs.forEach(function (r) {
        h.push('<tr><td><span class="badge b-violet">' + esc(r.kindLabel) + '</span></td><td>' + esc(r.title) + '</td><td class="small">' + esc(r.org) + '</td><td class="mono">' + esc(r.year || '—') + '</td><td><a class="small" href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label || '打开 ↗') + '</a></td></tr>');
      });
      h.push('</tbody></table></div>');
    }

    h.push('<h2 class="sec">可信度标注 <small>每条结论都标了来源类型</small></h2><div class="grid g2">');
    META.credibility.forEach(function (c) { h.push('<div class="card tight"><span class="badge ' + credBadge(c.id).match(/b-\w+/)[0] + '">' + esc(c.name) + '</span><p class="small" style="margin:6px 0 0">' + esc(c.desc) + '</p></div>'); });
    h.push('</div>');

    h.push('<h2 class="sec">' + esc(META.roadmapTitle || '冲刺路线') + ' <small>每天 2-3 小时；按阶段推进，不需要等确认</small></h2><div class="timeline">');
    C.roadmap.forEach(function (r) {
      h.push('<div class="tl-item"><h4>' + esc(r.phase) + ' · ' + esc(r.title) + '</h4><ul class="clean small">' + r.items.map(function (i) { return '<li>' + esc(i) + '</li>'; }).join('') + '</ul></div>');
    });
    h.push('</div>');

    h.push('<div class="callout warn"><b>与已有课程的边界：</b>本课面向 50W+ 高级岗，重心从「知道是什么」升级为「讲清机制边界 × 当场算容量 × 做架构取舍 × 定位长尾故障」。主流程、KV Cache 基础不熟先把 <a href="/course/ai-infra-interview/index.html">中级面试通关课</a> 过一遍；本课不重复逐步源码导读，源码锚点只保留最关键的证据位，其余延伸用<a href="#/overview">外部参考</a>（论文 / 官方文档 / 工程博客）补齐并明确标注出处。</div>');
    return h.join('');
  }

  // ---- tips page ----
  function tipsHtml() {
    var T = C.tips, h = [];
    h.push('<div class="eyebrow">Interview Playbook</div><h1 class="page-title">面试作战室 <small style="font-size:14px;color:var(--muted);font-weight:400">· 50W+ 档位：能力模型、架构题、深挖面、谈薪与职级</small></h1>');
    h.push('<p class="page-lead">技术决定你能不能答上来，技巧决定你能拿多少。本页是可背诵的「作战手册」，每个模块都可以配合「高频题库」做口头演练。</p>');

    h.push('<h2 class="sec">能力模型 <small>' + esc(T.profile.title) + '</small></h2><div class="card">');
    h.push('<p>' + esc(T.profile.summary) + '</p>');
    T.profile.dims.forEach(function (d) {
      h.push('<div style="margin:10px 0"><div style="display:flex;justify-content:space-between;font-size:13.5px"><b>' + esc(d.name) + ' <span class="muted small">' + esc(d.what) + '</span></b><span class="mono">' + d.weight + '%</span></div><div class="bar"><i style="width:' + d.weight + '%"></i></div></div>');
    });
    h.push('<div class="callout ok">' + esc(T.profile.floor) + '</div></div>');

    h.push('<h2 class="sec">面试流程与每轮准备动作 <small>5 轮常见流程，不同公司可能合并</small></h2><div class="timeline">');
    T.rounds.forEach(function (r) {
      h.push('<div class="tl-item"><h4>' + esc(r.name) + '</h4><p class="small muted" style="margin:0 0 4px">考察：' + esc(r.focus) + '</p><ul class="clean small">' + r.todos.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>');
    });
    h.push('</div>');

    h.push('<h2 class="sec">90 秒自我介绍 <small>高级岗结构 = 现状 + 一个高杠杆亮点（带数字）+ 匹配点 + 判断力证据</small></h2><div class="grid g2">');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">模板</h3><div class="formula">' + esc(T.intro.template) + '</div><h3 class="sub">要点</h3><ul class="clean small">' + T.intro.notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul></div>');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">示例（按你的真实经历替换数字）</h3><p class="small">' + esc(T.intro.example) + '</p><div class="callout warn small">示例里的数字是格式演示，必须换成你自己的真实数据，并准备好被追问口径。</div></div>');
    h.push('</div>');

    h.push('<h2 class="sec">项目包装：STAR + 数字 <small>面试官只信「定位过程 + 量化结果」</small></h2><div class="grid g2">');
    h.push('<div class="card"><div class="timeline">' + T.star.steps.map(function (s) { return '<div class="tl-item"><h4>' + esc(s.k) + '</h4><p class="small" style="margin:0">' + esc(s.tpl) + '</p></div>'; }).join('') + '</div></div>');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">可量化的指标</h3><div class="pill-list">' + T.star.metrics.map(function (m) { return '<span class="badge">' + esc(m) + '</span>'; }).join('') + '</div><h3 class="sub">常见坑</h3><ul class="clean small">' + T.star.pitfalls.map(function (m) { return '<li>' + esc(m) + '</li>'; }).join('') + '</ul></div>');
    h.push('</div>');

    h.push('<h2 class="sec">' + T.frameworks.length + ' 类答题框架 <small>概念 / 排障 / 设计 / 判断 / 算账——先给骨架再填内容</small></h2><div class="grid g2">');
    T.frameworks.forEach(function (f) {
      h.push('<div class="card"><h3 class="sub" style="margin-top:0">' + esc(f.type) + '</h3><ol class="clean small">' + f.steps.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ol><div class="callout small">例：' + esc(f.example) + '</div></div>');
    });
    h.push('</div>');

    if (T.systemDesign) {
      h.push('<h2 class="sec">系统设计题：' + esc(T.systemDesign.title) + ' <small>高级岗必考，答题时间 25-40 分钟</small></h2><div class="grid g2">');
      h.push('<div class="card"><h3 class="sub" style="margin-top:0">七步骨架</h3><ol class="clean small">' + T.systemDesign.steps.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ol></div>');
      h.push('<div class="card"><h3 class="sub" style="margin-top:0">示例：' + esc(T.systemDesign.exampleTitle) + '</h3><ul class="clean small">' + T.systemDesign.example.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul><div class="callout warn small" style="margin-bottom:0">' + esc(T.systemDesign.warning) + '</div></div>');
      h.push('</div>');
    }
    if (T.judgment) {
      h.push('<h2 class="sec">技术判断题：' + esc(T.judgment.title) + ' <small>高级岗区分度最高：没有标准答案，但有清晰取舍</small></h2><div class="card"><ul class="clean small">' + T.judgment.principles.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul></div>');
      h.push('<div class="grid g2">' + T.judgment.cases.map(function (c) { return '<div class="card"><h3 class="sub" style="margin-top:0">' + esc(c.q) + '</h3><ol class="clean small">' + c.take.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ol></div>'; }).join('') + '</div>');
    }
    if (T.deepDive) {
      h.push('<h2 class="sec">项目深挖与压力面 <small>' + esc(T.deepDive.title) + '</small></h2><div class="card"><ul class="clean small">' + T.deepDive.questions.map(function (d) { return '<li><b>' + esc(d.q) + '</b> <span class="muted">（' + esc(d.why) + '）</span><br>' + esc(d.hint) + '</li>'; }).join('') + '</ul><div class="callout warn small" style="margin-bottom:0">' + esc(T.deepDive.warning) + '</div></div>');
    }
    if (T.leveling) {
      h.push('<h2 class="sec">职级与总包对标 <small>' + esc(T.leveling.note) + '</small></h2><div class="table-wrap"><table class="tbl"><thead><tr><th>总包档位</th><th>典型职级（供参考）</th><th>能力画像</th><th>谈薪锚点</th></tr></thead><tbody>' + T.leveling.rows.map(function (r) { return '<tr><td><b>' + esc(r[0]) + '</b></td><td class="small">' + esc(r[1]) + '</td><td class="small">' + esc(r[2]) + '</td><td class="small">' + esc(r[3]) + '</td></tr>'; }).join('') + '</tbody></table></div>');
    }

    h.push('<h2 class="sec">追问与压力面 <small>三层不够：高级岗会追到第四层——源码 / 论文 → 边界 → 反例 → 你的判断</small></h2><div class="card"><ul class="clean">' + T.followups.map(function (f) { return '<li>' + esc(f) + '</li>'; }).join('') + '</ul></div>');

    h.push('<h2 class="sec">手撕代码清单与模板 <small>先写契约与边界，再写实现；模板是通用算法，不属于任何仓库源码</small></h2><div class="card">');
    h.push('<div class="pill-list">' + T.coding.list.map(function (c) { return '<span class="badge b-brand">' + esc(c) + '</span>'; }).join('') + '</div>');
    T.coding.solutions.forEach(function (s) {
      h.push('<details class="acc"><summary>' + esc(s.title) + '</summary><p class="small">' + esc(s.explain) + '</p><pre class="code"><code>' + esc(s.code) + '</code></pre></details>');
    });
    h.push('</div>');

    h.push('<h2 class="sec">反问清单与谈薪 <small>50W+ 谈的是总包、职级与 scope，不是月薪</small></h2><div class="grid g2">');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">反问清单</h3><ul class="clean">' + T.askBack.map(function (q) { return '<li>' + esc(q) + '</li>'; }).join('') + '</ul></div>');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">谈薪要点</h3><ul class="clean">' + T.salary.points.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('') + '</ul><div class="formula">' + esc(T.salary.script) + '</div></div>');
    h.push('</div>');

    h.push('<div class="grid g2"><div class="card"><h3 class="sub" style="margin-top:0">危险信号（自查）</h3><ul class="clean">' + T.redFlags.map(function (f) { return '<li>' + esc(f) + '</li>'; }).join('') + '</ul></div>');
    h.push('<div class="card"><h3 class="sub" style="margin-top:0">面试后复盘</h3><ul class="clean">' + T.postmortem.map(function (f) { return '<li>' + esc(f) + '</li>'; }).join('') + '</ul></div></div>');
    return h.join('');
  }

  // ---- flow page ----
  function currentSteps() { return state.flow.path === 'fast' ? C.fastPath.steps : C.steps; }

  function flowBodyHtml() {
    var S = currentSteps(), i = state.flow.idx, st = S[i], h = [];
    h.push('<div class="flow-top"><div class="seg" role="tablist" aria-label="路径切换">' +
      ['slow', 'fast'].map(function (p) {
        return '<button data-act="flow-path" data-path="' + p + '" class="' + (state.flow.path === p ? 'on' : '') + '" role="tab" aria-selected="' + (state.flow.path === p) + '">' + (p === 'slow' ? '冷路径（' + C.steps.length + ' 步）' : '热循环（' + C.fastPath.steps.length + ' 步）') + '</button>';
      }).join('') + '</div><span class="badge ' + (state.flow.path === 'slow' ? 'b-warn' : 'b-ok') + '">' + esc(C.paths[state.flow.path].label) + '</span></div>');
    h.push('<p class="small muted" style="margin:2px 0 8px">' + esc(C.paths[state.flow.path].desc) + '</p>');

    h.push('<div class="player">');
    h.push('<button class="btn" data-act="flow-prev" ' + (i === 0 ? 'disabled' : '') + '>← 上一步</button>');
    h.push('<span class="pos">' + (i + 1) + ' / ' + S.length + '</span>');
    h.push('<button class="btn primary" data-act="flow-next" ' + (i === S.length - 1 ? 'disabled' : '') + '>下一步 →</button>');
    h.push('<button class="btn" data-act="flow-play">' + (state.flow.playing ? '⏸ 暂停' : '▶ 自动播放') + '</button>');
    h.push('<label class="small muted">速度 <select data-change="flow-speed" aria-label="播放速度">' +
      [[0.6, '0.6× 慢'], [1, '1× 标准'], [1.6, '1.6× 快'], [2.4, '2.4× 冲刺']].map(function (o) {
        return '<option value="' + o[0] + '" ' + (state.flow.speed === o[0] ? 'selected' : '') + '>' + o[1] + '</option>';
      }).join('') + '</select></label>');
    h.push('</div>');
    h.push('<div class="dots" aria-label="步骤列表">' + S.map(function (s, k) {
      return '<button data-act="flow-jump" data-i="' + k + '" class="' + (k === i ? 'on' : (k < i ? 'done' : '')) + '" title="' + esc(s.title) + '">' + (k + 1) + '</button>';
    }).join('') + '</div>');

    // step card
    h.push('<div class="card step-card fade-in" id="stepCard">');
    h.push('<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center"><span class="badge b-brand">STEP ' + (i + 1) + '</span><h3 class="sub" style="margin:0;font-size:19px">' + esc(st.title) + '</h3><span class="small muted">' + esc(st.en) + '</span>' + credBadge(st.cred) + '</div>');
    h.push('<div class="step-io">');
    h.push('<div class="io-box"><div class="k">输入 INPUT</div>' + esc(st.input) + '</div>');
    h.push('<div class="io-box"><div class="k mid">处理 PROCESS</div>' + st.process + '</div>');
    h.push('<div class="io-box"><div class="k out">输出 OUTPUT</div>' + esc(st.output) + '</div>');
    h.push('</div>');
    h.push('<div class="cite-row"><span class="small muted" style="margin-right:4px">源码锚点：</span>' + (st.anchors || []).map(citeChip).join('') + '</div>');
    h.push('<div class="qa"><div class="q">🎤 面试官可能这样问：' + esc(st.ask) + '</div><ul>' + st.answer.map(function (a) { return '<li>' + a + '</li>'; }).join('') + '</ul></div>');
    h.push('<div class="callout warn small" style="margin-bottom:0"><b>容易踩的坑：</b>' + st.trap + '</div>');
    h.push('<div class="step-nav"><button class="btn sm" data-act="flow-prev" ' + (i === 0 ? 'disabled' : '') + '>← 上一步</button><span class="small muted">键盘 ← → 可切换步骤 · 当前第 ' + (i + 1) + ' 步</span><button class="btn sm" data-act="flow-next" ' + (i === S.length - 1 ? 'disabled' : '') + '>下一步 →</button></div>');
    h.push('</div>');
    return h.join('');
  }

  function flowHtml() {
    var h = [];
    h.push('<div class="eyebrow">Request Flow</div><h1 class="page-title">主流程分步动画：一条请求的 ' + C.steps.length + ' 步冷路径与 ' + C.fastPath.steps.length + ' 步热循环</h1>');
    h.push('<p class="page-lead">高级岗不会满足于「调度 → 执行 → 采样」六个字。冷路径沿一次「首请求 + 长 prompt + 高并发」走完 ' + C.steps.length + ' 步：从实例拉起与显存测绘、网关与队列、调度与块分配、抢占重算、KV Connector 与 PD 传输，到采样、记账、SSE、取消与异常；热循环展示稳态 decode 下「零开销调度 overlap + CUDA Graph 回放 + 投机解码校验」如何把每 token 成本压到带宽下限。每一步都给了源码锚点或外部出处、面试官追问、答题要点与减分陷阱。</p>');
    h.push('<div id="flowBody">' + flowBodyHtml() + '</div>');
    h.push('<h2 class="sec">两条路径的差别 <small>同一个引擎，不同的瓶颈</small></h2>');
    h.push('<div class="table-wrap"><table class="tbl"><thead><tr><th>维度</th><th>冷路径（首请求 / 长 prompt）</th><th>热循环（稳态 decode）</th></tr></thead><tbody>' +
      [['处理对象', '整个 prompt 的 prefill，长度不定；可能跨多个调度步', '每请求每步 1 个 token（投机解码时 γ+1 个候选）'],
       ['CPU 开销', '同步路径：schedule → execute → update，调度开销直接暴露在步时间里', '零开销 overlap：CPU 准备下一批元数据的同时 GPU 在跑当前批'],
       ['批形状', 'prefill / 混合批，形状随 token 数变化；chunked prefill 按 token 预算切', '规整 decode 批；命中 capture size 则整图回放，否则 eager / piecewise'],
       ['关键参数', 'max_num_batched_tokens、max_num_seqs、enable_chunked_prefill、block_size', 'cudagraph_mode、cudagraph_capture_sizes、async_scheduling、enable_prefix_caching'],
       ['算账口径', 'TTFT ≈ 排队 + (prompt_tokens / 有效 prefill 吞吐) + 传输/调度', 'TPOT ≈ max(权重+KV 读取 / HBM 带宽, 2PB / 峰值算力) + 校验/通信开销'],
       ['面试落点', '讲清每一步的因果与代价（块分配、抢占重算、PD 传输）', '讲清零开销 overlap 的边界与 CUDA Graph 失效条件']].map(function (r) { return '<tr><td><b>' + esc(r[0]) + '</b></td><td>' + esc(r[1]) + '</td><td>' + esc(r[2]) + '</td></tr>'; }).join('') +
      '</tbody></table></div>');
    h.push('<div class="callout small"><b>提示：</b>高级岗的答法：先给「稳态成本」（decode 每 token 受 HBM 带宽约束，算 roofline），再给「冷启动成本」（prefill 与排队决定 TTFT），最后讲「怎么通过 PD 分离 / 前缀缓存 / 投机解码 / 量化把两部分分别优化，以及各自的代价」。</div>');
    return h.join('');
  }

  function flowPaint() {
    var box = $('#flowBody');
    if (box) box.innerHTML = flowBodyHtml();
  }
  function flowStop() { if (state.flow.timer) { clearInterval(state.flow.timer); state.flow.timer = null; } state.flow.playing = false; }
  function flowPlay() {
    var S = currentSteps();
    if (state.flow.idx >= S.length - 1) state.flow.idx = 0;
    state.flow.playing = true;
    state.flow.timer = setInterval(function () {
      var arr = currentSteps();
      if (state.flow.idx >= arr.length - 1) { flowStop(); flowPaint(); return; }
      state.flow.idx += 1; flowPaint();
    }, Math.round(5200 / state.flow.speed));
    flowPaint();
  }
  function flowAct(act, el) {
    var S = currentSteps();
    if (act === 'flow-prev') { flowStop(); state.flow.idx = Math.max(0, state.flow.idx - 1); flowPaint(); }
    else if (act === 'flow-next') { flowStop(); state.flow.idx = Math.min(S.length - 1, state.flow.idx + 1); flowPaint(); }
    else if (act === 'flow-play') { if (state.flow.playing) { flowStop(); flowPaint(); } else flowPlay(); }
    else if (act === 'flow-jump') { flowStop(); state.flow.idx = Number(el.getAttribute('data-i')); flowPaint(); }
    else if (act === 'flow-path') {
      flowStop(); state.flow.path = el.getAttribute('data-path'); state.flow.idx = 0; flowPaint();
    }
  }

  // ---- modules ----
  function moduleHtml(m) {
    var h = [];
    h.push('<section class="card mod" id="' + m.id + '">');
    h.push('<div class="mod-head"><div class="mod-num">' + m.num + '</div><div><h2>' + esc(m.title) + ' <span class="en">' + esc(m.en) + '</span></h2><p class="mod-tagline">' + esc(m.tagline) + '</p></div></div>');
    h.push('<div class="analogy-box"><b>生活化类比：</b>' + esc(m.analogy) + '</div>');
    h.push('<div class="def-box"><b>技术定义：</b>' + esc(m.definition) + '</div>');
    h.push('<dl class="six">');
    h.push('<dt>作用是什么</dt><dd>' + m.role + '</dd>');
    h.push('<dt>关键文件·结构体·函数</dt><dd><div class="table-wrap"><table class="tbl"><thead><tr><th>文件:行号</th><th>符号</th><th>说明</th></tr></thead><tbody>');
    (m.files || []).forEach(function (f) {
      h.push('<tr><td><button class="anchor-btn" data-a="' + f.id + '">' + esc(f.display) + '</button></td><td class="mono">' + esc(f.symbol || '—') + '</td><td>' + esc(f.note) + '</td></tr>');
    });
    h.push('</tbody></table></div></dd>');
    h.push('<dt>关键参数与默认值</dt><dd>' + m.paramNotes + '</dd>');
    h.push('<dt>调用链 / 数据流</dt><dd>' + m.dataflow + '</dd>');
    h.push('<dt>为什么这样设计</dt><dd><ul class="clean">' + m.why.map(function (w) { return '<li>' + w + '</li>'; }).join('') + '</ul></dd>');
    h.push('<dt>常见误区</dt><dd><div class="callout warn" style="margin-top:2px"><ul class="clean" style="margin:0">' + m.pitfalls.map(function (p) { return '<li>' + p + '</li>'; }).join('') + '</ul></div></dd>');
    h.push('</dl>');
    h.push('<h3 class="sub">面试怎么答 <small>（' + m.interview.length + ' 个高频追问）</small></h3>');
    m.interview.forEach(function (qa, i) {
      h.push('<details class="acc"' + (i === 0 ? ' open' : '') + '><summary>Q' + (i + 1) + '. ' + esc(qa.q) + '</summary><p class="small" style="margin:6px 0 0">' + qa.a + '</p></details>');
    });
    if (m.id === 'm2') {
      h.push('<h3 class="sub">' + C.steps.length + ' 步一页速记表 <small>（面试前 3 分钟过一遍）</small></h3><div class="table-wrap"><table class="tbl"><thead><tr><th>#</th><th>步骤</th><th>一句话</th><th>锚点</th></tr></thead><tbody>');
      C.steps.forEach(function (s, i) {
        h.push('<tr><td>' + (i + 1) + '</td><td><b>' + esc(s.title) + '</b></td><td>' + esc(s.output) + '</td><td>' + (s.anchors || []).slice(0, 2).map(citeChip).join(' ') + '</td></tr>');
      });
      h.push('</tbody></table></div>');
    }
    h.push('<div class="cite-row" style="margin-top:12px"><span class="small muted">本模块锚点：</span>' + (m.anchorIds || []).map(citeChip).join('') + '</div>');
    h.push('</section>');
    return h.join('');
  }

  function modulesHtml() {
    var h = [];
    h.push('<div class="eyebrow">' + C.modules.length + ' Modules</div><h1 class="page-title">十大知识模块 <small style="font-size:14px;color:var(--muted);font-weight:400">· 每块固定六件事：作用 / 关键文件·函数 / 参数默认值 / 调用链 / 动机 / 误区</small></h1>');
    h.push('<p class="page-lead">按高级岗面试权重排序：M2 主流程深潜篇幅加倍；M3 KV 分层缓存、M4 并行与 MoE、M5 性能工程、M7 网络与 KV 传输是 50W+ 面试的主战场；M6 训练系统、M8 平台调度、M9 网关可观测、M10 国产异构用于拉宽「系统面」。每个模块末尾的「面试怎么答」都按高级岗追问深度写。</p>');
    h.push('<div class="mod-nav">' + C.modules.map(function (m) { return '<a class="btn sm" href="#/modules/' + m.id + '">M' + m.num + ' ' + esc(m.title) + '</a>'; }).join('') + '</div>');
    C.modules.forEach(function (m) { h.push(moduleHtml(m)); });
    return h.join('');
  }

  // ---- calculators ----
  function calcHtml() {
    var h = [];
    h.push('<div class="eyebrow">Interview Calculators</div><h1 class="page-title">面试计算器：把「算账题」当场算给面试官看</h1>');
    h.push('<p class="page-lead">高级岗的算账题从「能不能放下」升级为「瓶颈在哪、值不值」：roofline 判瓶颈、MFU 判训练效率、PD 配比与 KV 传输判架构、投机解码判加速比、MoE 判 AllToAll 带宽。以下公式均为通用推导（<span class="badge b-warn">推断/通用公式</span>），不含激活峰值、碎片、块对齐、协议与调度开销；面试回答时先说假设、再给数量级、最后说误差来源。</p>');
    C.calculators.forEach(function (c) {
      var vals = state.calc[c.id] || (state.calc[c.id] = {});
      h.push('<section class="card calc-card" data-calc="' + c.id + '">');
      h.push('<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center"><h2 class="sub" style="margin:0;font-size:18px">' + esc(c.title) + '</h2><span class="small muted">' + esc(c.en) + '</span>' + credBadge(c.cred) + '</div>');
      h.push('<p class="small" style="margin:6px 0 4px">' + esc(c.desc) + '</p>');
      h.push('<div class="calc-inputs">' + c.inputs.map(function (inp) {
        var v = (vals[inp.key] != null ? vals[inp.key] : inp.default);
        return '<label class="field">' + esc(inp.label) + (inp.unit ? '（' + esc(inp.unit) + '）' : '') +
          '<input type="number" step="' + (inp.step || 1) + '" min="' + (inp.min != null ? inp.min : '') + '"' + (inp.max != null ? ' max="' + inp.max + '"' : '') +
          ' data-calc-in="' + c.id + '" data-ck="' + inp.key + '" value="' + esc(v) + '"></label>';
      }).join('') + '</div>');
      h.push('<div class="calc-out" id="calcOut-' + c.id + '"></div>');
      h.push('<div class="formula"><b>公式：</b>' + esc(c.formula) + '</div>');
      h.push('<div class="callout small" style="margin-bottom:0"><b>面试怎么用：</b>' + esc(c.hint) + '</div>');
      h.push('</section>');
    });
    return h.join('');
  }
  function calcValues(c) {
    var vals = state.calc[c.id] || {}, out = {};
    c.inputs.forEach(function (i) { var v = parseFloat(vals[i.key] != null ? vals[i.key] : i.default); out[i.key] = isFinite(v) ? v : i.default; });
    return out;
  }
  function calcCompute(id) {
    var c = C.calculators.filter(function (x) { return x.id === id; })[0];
    if (!c) return [];
    var v = calcValues(c), r = [];
    if (id === 'roofline') {
      var P = Math.max(0.1, v.params), bpp = Math.max(0.5, v.bpp), B = Math.max(1, v.batch);
      var kvbTok = Math.max(0, v.kvtok) * 1024;
      var peakF = Math.max(1, v.peak) * 1e12, bwB = Math.max(1, v.bw) * 1e9;
      var wBytes = P * 1e9 * bpp, kvBytes = B * kvbTok * Math.max(1, v.ctx);
      var bytes = wBytes + kvBytes, flops = 2 * P * 1e9 * B;
      var tMem = bytes / bwB, tComp = flops / peakF;
      var ai = flops / bytes, ridge = peakF / bwB;
      var denom = 2 * P * 1e9 - ridge * kvbTok * Math.max(1, v.ctx);
      var bRidge = denom > 0 ? (ridge * P * 1e9 * bpp / denom) : NaN;
      r = [
        ['单步权重读取', fmt(wBytes / 1e9, 2) + ' GB', 'P × 每参数字节（每步都要读一遍）'],
        ['单步 KV 读取', fmt(kvBytes / 1e9, 2) + ' GB', 'batch × KV/token × 平均上下文'],
        ['算术强度 AI', fmt(ai, 1) + ' FLOPs/B', '2PB / 总字节；机器拐点 ' + fmt(ridge, 0) + ' FLOPs/B'],
        ['带宽下限', fmt(tMem * 1000, 2) + ' ms', '总字节 / HBM 带宽'],
        ['算力下限', fmt(tComp * 1000, 2) + ' ms', '2PB / 峰值算力'],
        ['瓶颈判断', tMem >= tComp ? '访存受限（memory-bound）' : '算力受限（compute-bound）', 'decode 多数情况下受 HBM 带宽约束'],
        ['变为算力受限的 batch', isFinite(bRidge) && bRidge > 0 ? fmt(Math.ceil(bRidge), 0) + ' 路' : 'KV 项主导，增大 batch 也难变算力受限', '令 AI = 拐点解出；未计激活、碎片与块对齐']
      ];
    } else if (id === 'mfu') {
      var Pm = Math.max(0.1, v.params), Tm = Math.max(0.01, v.tokens) * 1e6, G = Math.max(1, v.gpus);
      var pk = Math.max(1, v.peak) * 1e12, st = Math.max(0.001, v.step);
      var fStep = 6 * Pm * 1e9 * Tm, fAct = fStep / st, fPeak = G * pk;
      var tps = Tm / st, days1T = 1e12 / Math.max(1, tps) / 86400;
      r = [
        ['单步 FLOPs', fmt(fStep / 1e15, 1) + ' PFLOPs', '6 × 参数 × token 数（训练近似）'],
        ['实测有效算力', fmt(fAct / 1e15, 1) + ' PFLOPS', '单步 FLOPs / step 时间'],
        ['集群峰值算力', fmt(fPeak / 1e15, 1) + ' PFLOPS', '卡数 × 单卡峰值'],
        ['MFU', fmt(fAct / fPeak * 100, 1) + ' %', '有效算力 / 峰值；训练效率核心指标'],
        ['聚合 token 吞吐', fmt(tps, 0) + ' tokens/s', 'tokens_per_step / step 时间'],
        ['1T token 训练天数', fmt(days1T, 1) + ' 天', '按当前吞吐线性外推，未计故障与重启'],
        ['若 MFU 到 45%', fmt(1e12 / Math.max(1, fPeak * 0.45 / (6 * Pm * 1e9)) / 86400, 1) + ' 天', '反推 1T token 所需天数（仅供参考）']
      ];
    } else if (id === 'pd') {
      var qps = Math.max(0.01, v.qps), lin = Math.max(1, v.lin), lout = Math.max(1, v.lout);
      var mg = Math.max(0.1, v.margin), pt = Math.max(1, v.pt), dt = Math.max(1, v.dt);
      var pCards = Math.ceil(qps * lin * mg / pt), dCards = Math.ceil(qps * lout * mg / dt);
      var kvGB = lin * v.kvkb * 1024 / 1e9, xferMs = kvGB / Math.max(0.001, v.bw) * 1000;
      var prefillMs = lin / pt * 1000 * pCards;
      r = [
        ['Prefill 卡数', pCards + ' 卡', 'ceil(QPS × 输入 token × 余量 / 单卡 prefill 吞吐)'],
        ['Decode 卡数', dCards + ' 卡', 'ceil(QPS × 输出 token × 余量 / 单卡 decode 吞吐)'],
        ['P : D 比例', pCards + ' : ' + dCards + '（约 ' + fmt(pCards / Math.max(1, dCards), 2) + ' : 1）', '按吞吐需求配比；实际还要看 KV 显存约束并发'],
        ['每请求 KV 体积', fmt(kvGB, 3) + ' GB', '输入 token × KV/token（未计块对齐）'],
        ['单请求 KV 传输', fmt(xferMs, 1) + ' ms', 'KV 体积 / 有效带宽'],
        ['KV 聚合带宽需求', fmt(qps * kvGB, 2) + ' GB/s', 'QPS × 每请求 KV 体积'],
        ['网络是否成为瓶颈', xferMs > 50 ? '传输耗时偏高，需 RDMA / 提高带宽 / 前缀复用' : '传输耗时可控（相对 prefill 计算）', '参考：prefill 单卡处理该输入的时长约 ' + fmt(lin / pt * 1000, 0) + ' ms']
      ];
    } else if (id === 'spec') {
      var g = Math.max(1, Math.round(v.gamma)), a = Math.max(0, Math.min(0.999, v.alpha)), cs = Math.max(0, v.cost);
      var acc = (1 - Math.pow(a, g + 1)) / Math.max(1e-9, 1 - a);
      var roundCost = 1 + g * cs, sp = acc / roundCost;
      var be = NaN;
      for (var x = 0.01; x < 0.999; x += 0.01) { if ((1 - Math.pow(x, g + 1)) / (1 - x) / roundCost >= 1) { be = x; break; } }
      r = [
        ['每轮期望接受 token', fmt(acc, 2), '(1 − α^(γ+1)) / (1 − α)'],
        ['每轮相对耗时', fmt(roundCost, 2) + ' ×', '1 次 target 校验 + γ 次 draft（每次成本 ' + fmt(cs, 2) + '×）'],
        ['理论加速比', fmt(sp, 2) + ' ×', '接受 token 数 / 每轮耗时'],
        ['单 token 成本', fmt(100 / Math.max(0.01, sp), 1) + ' %（相对无投机）', '每输出 token 摊销的 target step'],
        ['加速比 = 1 的接受率阈值', isFinite(be) ? fmt(be * 100, 0) + ' %' : '当前 draft 成本下不划算', 'α 低于该值投机反而变慢'],
        ['若 α 提升到 ' + fmt(Math.min(0.95, a + 0.1) * 100, 0) + '%', fmt(((1 - Math.pow(Math.min(0.95, a + 0.1), g + 1)) / (1 - Math.min(0.95, a + 0.1))) / roundCost, 2) + ' ×', '只改接受率、不改 γ 与 draft 成本']
      ];
    } else if (id === 'xfer') {
      var kb = Math.max(0.1, v.kvkb), sq = Math.max(1, v.seq), nb = Math.max(1, v.batch), bwx = Math.max(0.1, v.bw);
      var oneGB = kb * 1024 * sq / 1e9, oneMs = oneGB / bwx * 1000;
      r = [
        ['每请求 KV 体积', fmt(oneGB, 3) + ' GB', 'KV/token × 序列长度'],
        ['单请求传输耗时', fmt(oneMs, 1) + ' ms', 'KV 体积 / 有效带宽（' + fmt(bwx, 0) + ' GB/s）'],
        ['并发总传输耗时', fmt(nb * oneGB / bwx * 1000, 1) + ' ms', '并发数 × KV 体积 / 带宽（共享同一网卡）'],
        ['折合每 token 传输', fmt(oneGB / sq * 1e6 / bwx * 1e3, 1) + ' µs', '传输开销是否可被 prefill 计算掩盖'],
        ['100GbE（12.5 GB/s）单请求', fmt(oneGB / 12.5 * 1000, 1) + ' ms', '无 RDMA 时的乐观下界'],
        ['400G IB（50 GB/s 理论）单请求', fmt(oneGB / 50 * 1000, 1) + ' ms', '理论线速；实际需乘协议与利用率折扣']
      ];
    } else if (id === 'moe') {
      var E = Math.max(1, v.experts), k = Math.max(1, v.topk), ep = Math.max(1, v.ep);
      var eper = Math.max(0.01, v.eper), bppM = Math.max(0.5, v.bpp), hid = Math.max(1, v.hidden);
      var perGpuExp = E / ep + Math.max(0, v.redun);
      var wGB = perGpuExp * eper * 1e6 * bppM / 1e9;
      var perTok = k * hid * bppM * (ep - 1) / ep;
      var sendGB = perTok * Math.max(1, v.tokens) / 1e9;
      var needBw = sendGB / Math.max(0.001, v.stime);
      r = [
        ['每卡专家数', fmt(perGpuExp, 1) + ' 个', 'E / EP + 冗余专家'],
        ['专家权重显存/卡', fmt(wGB, 2) + ' GB', '每卡专家数 × 单专家参数 × 字节'],
        ['权重后剩余显存', fmt(Math.max(0, v.mem - wGB), 1) + ' GB', '单卡显存 − 专家权重（还要放 attention / KV / 激活）'],
        ['每 token AllToAll 发送', fmt(perTok / 1024, 1) + ' KB', 'topk × hidden × 字节 × (EP−1)/EP（仅估算远端专家占比）'],
        ['单步发送量', fmt(sendGB, 3) + ' GB', '每步 token 数 × 每 token 发送量'],
        ['所需单向带宽', fmt(needBw, 1) + ' GB/s', '单步发送量 / 单步时间；对比网卡有效带宽 ' + fmt(v.bw, 0) + ' GB/s'],
        ['带宽是否够用', needBw > v.bw ? '不够：需降 topk / 增互联带宽 / 用节点内 EP / 重叠通信' : '理论够用：仍需看 AllToAll 尾延迟与负载不均', '实际还要考虑多卡并发、拥塞与协议开销']
      ];
    } else if (id === 'kv') {
      var tp = Math.max(1, v.tp);
      var wgb = v.params * v.wbytes / tp;                       // params 以 B 计，*B 字节 / 1e9 = GB
      var kvtok = 2 * v.layers * v.kv_heads * v.head_dim * v.kvbytes / tp; // bytes / token
      var usable = v.gpu * v.util;
      var kvgb = Math.max(0, usable - wgb);
      var maxtok = kvgb * 1e9 / kvtok;
      r = [
        ['权重显存/卡', fmt(wgb, 2) + ' GB', 'params × wbytes / TP'],
        ['每 token KV', fmt(kvtok / 1024, 1) + ' KB', '2 × 层 × KV头 × head_dim × 字节 / TP'],
        ['可用预算/卡', fmt(usable, 1) + ' GB', '单卡显存 × gpu_memory_utilization'],
        ['KV 预算/卡', fmt(kvgb, 2) + ' GB', '可用预算 − 权重（未计激活）'],
        ['最大 KV token', fmt(maxtok, 0), 'KV 预算 / 每 token KV'],
        ['最大并发 @上下文', fmt(maxtok / Math.max(1, v.seq), 1) + ' 路', '最大 KV token / 上下文长度'],
        ['单请求 KV', fmt(kvtok * v.seq / (1024 * 1024 * 1024), 2) + ' GB', '每 token KV × 上下文']
      ];
    } else if (id === 'train') {
      var dp = Math.max(1, v.dp), tp2 = Math.max(1, v.tp), pp = Math.max(1, v.pp), z = Math.max(0, Math.min(3, Math.round(v.zero)));
      var bpp = z === 0 ? 16 : z === 1 ? (4 + 12 / dp) : z === 2 ? (2 + 14 / dp) : (16 / dp);
      var per = v.params * bpp / (tp2 * pp);
      r = [
        ['每参数字节（含分片）', fmt(bpp, 2) + ' B', '16B/param → ZeRO-' + z],
        ['每卡静态显存', fmt(per, 1) + ' GB', 'params × 字节 / (TP × PP)'],
        ['总静态显存', fmt(v.params * bpp, 1) + ' GB', 'params × 字节'],
        ['80GB 卡余量', per <= 80 ? fmt(80 - per, 1) + ' GB（留给激活）' : '放不下（差 ' + fmt(per - 80, 1) + ' GB，需加 TP/PP）', '未计激活/通信缓冲']
      ];
    } else if (id === 'comm') {
      var n = Math.max(2, v.n), m = v.m, bw = Math.max(0.001, v.bw);
      var ar = 2 * (n - 1) / n * m;
      var ag = (n - 1) / n * m;
      r = [
        ['Ring AllReduce 每卡', fmt(ar, 1) + ' MB', '2(N−1)/N × M'],
        ['AllReduce 总发送量', fmt(ar * n, 1) + ' MB', '每卡 × N'],
        ['AllGather / ReduceScatter 每卡', fmt(ag, 1) + ' MB', '(N−1)/N × M'],
        ['AllReduce 耗时', fmt(ar / 1024 / bw * 1000, 2) + ' ms', '每卡字节 / 有效带宽'],
        ['AllGather 耗时', fmt(ag / 1024 / bw * 1000, 2) + ' ms', '(N−1)/N × M / 带宽']
      ];
    } else if (id === 'latency') {
      var conc = Math.max(1, v.conc), out = Math.max(1, v.out);
      var total = (v.ttft + (out - 1) * v.tpot) / 1000; // s
      var qps = conc / Math.max(0.0001, total);
      var tps = conc * 1000 / Math.max(0.001, v.tpot);
      r = [
        ['单请求总延迟', fmt(total * 1000, 0) + ' ms', 'TTFT + (out−1) × TPOT'],
        ['QPS（Little\'s Law）', fmt(qps, 2) + ' req/s', '并发 / 单请求总延迟'],
        ['聚合输出吞吐', fmt(tps, 0) + ' tokens/s', '并发 × 1000 / TPOT（上界）'],
        ['同时满足 QPS 的请求数', conc + ' 路（假设）', '要更高 QPS 需增并发或降延迟']
      ];
    }
    return r;
  }
  function calcPaint(id) {
    var box = $('#calcOut-' + id);
    if (!box) return;
    box.innerHTML = calcCompute(id).map(function (o) {
      return '<div class="out-box"><b>' + esc(o[1]) + '</b><span>' + esc(o[0]) + '</span><div class="small muted" style="font-size:11px">' + esc(o[2]) + '</div></div>';
    }).join('');
  }
  function calcPaintAll() { C.calculators.forEach(function (c) { calcPaint(c.id); }); }

  // ---- params ----
  function paramTagClass(t) { return { '影响大': 'b-bad', '常调': 'b-brand', '易误解': 'b-warn' }[t] || ''; }
  function filteredParams() {
    var p = state.params, q = p.q.trim().toLowerCase();
    var rows = C.params.filter(function (x) {
      if (p.project !== 'all' && x.project !== p.project) return false;
      if (p.tag !== 'all' && x.tags.indexOf(p.tag) < 0) return false;
      if (p.impact !== 'all' && x.impact !== p.impact) return false;
      if (q) {
        var hay = (x.name + ' ' + x.project + ' ' + x.cls + ' ' + (x.default || '') + ' ' + (x.summary || '') + ' ' + (x.trap || '') + ' ' + (x.tags || []).join(' ')).toLowerCase();
        if (hay.indexOf(q) < 0) return false;
      }
      return true;
    });
    var rank = { '高': 0, '中': 1, '低': 2 };
    if (p.sort === 'name') rows.sort(function (a, b) { return a.name.localeCompare(b.name); });
    else if (p.sort === 'impact') rows.sort(function (a, b) { return (rank[a.impact] - rank[b.impact]) || a.project.localeCompare(b.project) || a.name.localeCompare(b.name); });
    else if (p.sort === 'line') rows.sort(function (a, b) { return a.file.localeCompare(b.file) || a.line - b.line; });
    return rows;
  }
  function paramsListHtml() {
    var rows = filteredParams(), h = [];
    h.push('<div class="count" style="margin:4px 0 6px">显示 <b>' + rows.length + '</b> / ' + C.params.length + ' 个精选参数（结构体全量字段见「结构体浏览器」，共 ' + META.counts.structFields + ' 个字段）</div>');
    rows.forEach(function (x) {
      h.push('<div class="p-row">');
      h.push('<div><div class="p-name">' + esc(x.name) + '</div><div class="p-meta">' + esc(x.project) + ' · ' + esc(x.cls) + '</div><div class="p-tags">' + x.tags.map(function (t) { return '<span class="badge ' + paramTagClass(t) + '">' + esc(t) + '</span>'; }).join('') + '<span class="badge">影响：' + esc(x.impact) + '</span></div></div>');
      h.push('<div><div class="p-summary">' + esc(x.summary) + '</div><div style="margin:5px 0"><span class="p-def">声明默认：' + esc(x.default == null ? '—' : x.default) + '</span>' + (x.resolved ? ' <span class="p-def">解析后：' + esc(x.resolved) + '</span>' : '') + '</div>' +
        (x.resolved_display ? '<div class="p-meta">解析依据：' + citeChip(x.resolved_anchor) + ' <code>' + esc(x.resolved_snippet || '') + '</code></div>' : '') +
        '<div class="p-answer"><b>面试一句话：</b>' + esc(x.interview) + '</div><div class="p-trap"><b>易误解：</b>' + esc(x.trap) + '</div></div>');
      h.push('<div><button class="anchor-btn" data-a="' + anchorIdFor(x.file, x.line) + '" data-fallback="' + esc(x.file + ':' + x.line) + '">' + esc(x.file + ':' + x.line) + '</button>' + (x.doc ? '<div class="p-meta" style="margin-top:4px">' + esc(x.doc) + '</div>' : '') + '</div>');
      h.push('</div>');
    });
    if (!rows.length) h.push('<p class="muted">没有匹配的参数，试试清空搜索或切换筛选。</p>');
    return h.join('');
  }
  // 根据 file+line 找锚点 id；找不到则返回空串（点击时走 fallback 文本）
  var anchorByLoc = {};
  Object.keys(ANCH).forEach(function (id) { var a = ANCH[id]; anchorByLoc[a.path + ':' + a.line] = id; });
  function anchorIdFor(file, line) { return anchorByLoc[file + ':' + line] || ''; }

  function paramsHtml() {
    var h = [];
    h.push('<div class="eyebrow">Parameter Handbook</div><h1 class="page-title">参数手册 <small style="font-size:14px;color:var(--muted);font-weight:400">' + C.params.length + ' 个高级岗必问参数，默认值由脚本从源码扫描</small></h1>');
    h.push('<p class="page-lead">筛选仍按三个标准：<b>影响大</b>（改动会改变显存 / 吞吐 / 延迟量级或正确性）、<b>常调</b>（生产排障与容量规划真要改）、<b>易误解</b>（声明默认 / 生效默认 / 命名有坑）。高级岗额外要求：不只说默认值，还要说出它进入的是哪段调度或执行逻辑、改大改小的代价是什么、以及和哪些参数耦合。</p>');
    h.push('<div class="card tight"><b>高级岗容易翻车的「声明默认 ≠ 生效默认」：</b> vLLM 的 <code>block_size</code> 声明 None → 解析 64；<code>gpu_memory_utilization</code> 声明 None → 解析 0.92；<code>cudagraph_mode</code> 声明 None，启用与否取决于编译模式与 attention backend 的 CUDA Graph 支持，<code>resolve_cudagraph_mode_and_sizes</code> 会降级甚至落回 NONE；<code>async_scheduling</code> 声明 None；SGLang 的 <code>mem_fraction_static</code> 声明 None → 运行时按显存公式计算，<code>chunked_prefill_size</code> 声明 None → 按显存档位取 2048 / 4096 / 8192。点参数行右侧的「文件:行号」可查看原话代码。</div>');
    h.push('<div class="card tight"><div class="controls">');
    h.push('<input type="search" id="paramQ" data-filter="param-q" placeholder="搜索参数名 / 摘要 / 误区…" value="' + esc(state.params.q) + '" aria-label="搜索参数">');
    h.push('<select data-filter="param-project" aria-label="按项目筛选"><option value="all">全部项目</option><option value="vLLM" ' + (state.params.project === 'vLLM' ? 'selected' : '') + '>vLLM</option><option value="SGLang" ' + (state.params.project === 'SGLang' ? 'selected' : '') + '>SGLang</option></select>');
    h.push('<select data-filter="param-tag" aria-label="按标签筛选"><option value="all">全部标签</option>' + ['影响大', '常调', '易误解'].map(function (t) { return '<option value="' + t + '" ' + (state.params.tag === t ? 'selected' : '') + '>' + t + '</option>'; }).join('') + '</select>');
    h.push('<select data-filter="param-impact" aria-label="按影响程度筛选"><option value="all">全部影响程度</option>' + ['高', '中', '低'].map(function (t) { return '<option value="' + t + '" ' + (state.params.impact === t ? 'selected' : '') + '>' + t + '</option>'; }).join('') + '</select>');
    h.push('<select data-filter="param-sort" aria-label="排序"><option value="default">排序：默认（按项目）</option><option value="impact" ' + (state.params.sort === 'impact' ? 'selected' : '') + '>排序：影响程度</option><option value="name" ' + (state.params.sort === 'name' ? 'selected' : '') + '>排序：名称</option><option value="line" ' + (state.params.sort === 'line' ? 'selected' : '') + '>排序：文件与行号</option></select>');
    h.push('<button class="btn sm" data-act="param-reset">重置筛选</button>');
    h.push('</div><div id="paramList">' + paramsListHtml() + '</div></div>');
    return h.join('');
  }
  function paramRepaint() { var box = $('#paramList'); if (box) box.innerHTML = paramsListHtml(); }

  // ---- structs ----
  function structNames() { return Object.keys(C.structs); }
  function structHtml() {
    var names = structNames();
    if (!C.structs[state.struct.cur]) state.struct.cur = names[0];
    var s = C.structs[state.struct.cur];
    var q = state.struct.q.trim().toLowerCase();
    var fields = s.fields.filter(function (f) { return !q || (f.name + ' ' + (f.type || '') + ' ' + (f.default || '') + ' ' + (f.doc || '')).toLowerCase().indexOf(q) >= 0; });
    var h = [];
    h.push('<div class="tabs">' + names.map(function (n) {
      return '<button data-act="struct-tab" data-name="' + esc(n) + '" class="' + (n === state.struct.cur ? 'on' : '') + '">' + esc(n) + '<i>' + C.structs[n].fields.length + '</i></button>';
    }).join('') + '</div>');
    h.push('<div class="controls"><input type="search" data-filter="struct-q" placeholder="搜索字段名 / 类型 / 默认值 / 说明…" value="' + esc(state.struct.q) + '" aria-label="搜索字段"><span class="count">显示 <b>' + fields.length + '</b> / ' + s.fields.length + ' 个字段</span></div>');
    h.push('<div class="card tight"><div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center"><b class="mono">' + esc(s.name) + '</b><span class="badge">' + esc(s.repo) + '</span><button class="anchor-btn" data-a="' + (anchorIdFor(s.file, s.line) || '') + '" data-fallback="' + esc(s.file + ':' + s.line) + '">' + esc(s.file + ':' + s.line) + '</button></div>' + (s.doc ? '<p class="small muted" style="margin:6px 0 0">' + esc(s.doc) + '</p>' : '') + '</div>');
    h.push('<div class="table-wrap"><table class="tbl"><thead><tr><th>字段</th><th>类型</th><th>声明默认</th><th>行号</th><th>说明（字段上方注释 / docstring）</th></tr></thead><tbody>');
    fields.forEach(function (f) {
      h.push('<tr><td class="mono"><b>' + esc(f.name) + '</b></td><td class="mono small">' + esc(f.type || '') + '</td><td class="mono">' + esc(f.default == null ? '—' : f.default) + '</td><td class="mono small">' + esc(s.file.split('/').pop()) + ':' + f.line + '</td><td class="small">' + esc(f.doc || '') + '</td></tr>');
    });
    h.push('</tbody></table></div>');
    return h.join('');
  }
  function structsHtml() {
    var h = [];
    h.push('<div class="eyebrow">Data Structure Explorer</div><h1 class="page-title">结构体浏览器 <small style="font-size:14px;color:var(--muted);font-weight:400">· ' + META.counts.structs + ' 个结构体、' + META.counts.structFields + ' 个字段，AST 扫描生成</small></h1>');
    h.push('<p class="page-lead">字段名、类型、声明默认值、行号与注释全部由 <code>tools/scan.py</code> 用 Python AST 提取，未手抄。高级岗建议重点看 SchedulerOutput（调度器给执行器的数据契约）、KVCacheBlock / SchedulerConfig / CacheConfig（KV 治理）、ParallelConfig 与 KVTransferConfig（并行与 PD 传输）——面试追问「下游怎么知道这一步要算什么」时，答案就在这些字段里。</p>');
    h.push('<div class="callout warn"><b>读表提醒：</b>「声明默认」是 dataclass/Struct 定义处的值，不一定是最终生效值（block_size→64、gpu_memory_utilization→0.92、SGLang mem_fraction_static→动态公式）。面试说默认值时要带一句「声明默认 / 解析后」。</div>');
    h.push('<div id="structTable">' + structHtml() + '</div>');
    return h.join('');
  }
  function structRepaint() { var box = $('#structTable'); if (box) box.innerHTML = structHtml(); }

  // ---- qbank ----
  function qFiltered() {
    var f = state.qbank, q = f.q.trim().toLowerCase();
    return C.qbank.filter(function (x) {
      if (f.cat !== 'all' && x.cat !== f.cat) return false;
      if (f.type !== 'all' && x.type !== f.type) return false;
      if (f.diff !== 'all' && x.diff !== f.diff) return false;
      if (q && (x.q + ' ' + x.answer.join(' ') + ' ' + x.cat).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
  }
  function diffClass(d) { return { '基础': 'b-ok', '进阶': 'b-brand', '高级': 'b-violet', '压轴': 'b-bad' }[d] || ''; }
  function qListHtml() {
    var rows = qFiltered(), f = state.qbank, h = [];
    var masteredCount = Object.keys(f.mastered).filter(function (k) { return f.mastered[k]; }).length;
    h.push('<div class="count" style="margin:4px 0 6px">显示 <b>' + rows.length + '</b> / ' + C.qbank.length + ' 题 · 已掌握 <b>' + masteredCount + '</b> 题（保存在本机 localStorage）</div>');
    rows.forEach(function (x) {
      var open = !!f.open[x.id], done = !!f.mastered[x.id];
      h.push('<div class="q-card ' + (done ? 'done' : '') + '" id="q-' + x.id + '">');
      h.push('<div class="q-head"><span class="badge b-violet">' + esc(x.cat) + '</span><span class="badge">' + esc(x.type) + '</span><span class="badge ' + diffClass(x.diff) + '">' + esc(x.diff) + '</span><span class="small muted">' + esc(x.id) + '</span>' + (done ? '<span class="badge b-ok">已掌握</span>' : '') + '</div>');
      h.push('<div class="q-text">' + esc(x.q) + '</div>');
      if (open) {
        h.push('<div class="q-body"><b class="small">答题要点：</b><ul>' + x.answer.map(function (a) { return '<li>' + a + '</li>'; }).join('') + '</ul>');
        if (x.followups && x.followups.length) h.push('<div class="q-follow"><b>可能的追问：</b>' + x.followups.map(esc).join('　') + '</div>');
        if (x.anchors && x.anchors.length) h.push('<div class="cite-row">' + x.anchors.map(function (a) { return citeChip(a.id); }).join('') + '</div>');
        if (x.mistake) h.push('<div class="q-mistake"><b>常见减分回答：</b>' + esc(x.mistake) + '</div>');
        if (x.cred && x.cred !== 'source') h.push('<div class="small muted" style="margin-top:4px">可信度：' + credBadge(x.cred) + '</div>');
        h.push('</div>');
      }
      h.push('<div class="q-actions"><button class="btn sm" data-act="q-toggle" data-id="' + x.id + '">' + (open ? '收起答案' : '显示答案') + '</button><button class="btn sm" data-act="q-master" data-id="' + x.id + '">' + (done ? '取消已掌握' : '✓ 标记已掌握') + '</button></div>');
      h.push('</div>');
    });
    if (!rows.length) h.push('<p class="muted">没有匹配的题目，试试重置筛选。</p>');
    return h.join('');
  }
  function qbankHtml() {
    var f = state.qbank, Q = C.qbankMeta, h = [];
    h.push('<div class="eyebrow">Question Bank</div><h1 class="page-title">高频题库 <small style="font-size:14px;color:var(--muted);font-weight:400">· ' + C.qbank.length + ' 题，按模块 / 类型 / 难度筛选</small></h1>');
    h.push('<p class="page-lead">' + esc(Q.intro) + '</p>');
    h.push('<div class="card tight"><div class="controls">');
    h.push('<input type="search" data-filter="q-q" placeholder="搜索题目 / 答案关键词…" value="' + esc(f.q) + '" aria-label="搜索题目">');
    h.push('<select data-filter="q-cat" aria-label="按分类筛选"><option value="all">全部分类</option>' + Q.categories.map(function (c) { return '<option ' + (f.cat === c ? 'selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select>');
    h.push('<select data-filter="q-type" aria-label="按题型筛选"><option value="all">全部题型</option>' + Q.types.map(function (c) { return '<option ' + (f.type === c ? 'selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select>');
    h.push('<select data-filter="q-diff" aria-label="按难度筛选"><option value="all">全部难度</option>' + Q.diffs.map(function (c) { return '<option ' + (f.diff === c ? 'selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select>');
    h.push('<button class="btn sm" data-act="q-reset">重置筛选</button><button class="btn sm primary" data-act="q-random">🎲 随机抽一题（模拟面试）</button></div>');
    h.push('<div id="qList">' + qListHtml() + '</div></div>');
    return h.join('');
  }
  function qRepaint() { var box = $('#qList'); if (box) box.innerHTML = qListHtml(); }

  // ---- glossary ----
  function gListHtml() {
    var q = state.glossary.q.trim().toLowerCase();
    var rows = C.glossary.filter(function (g) { return !q || (g.term + ' ' + g.en + ' ' + g.def + ' ' + g.say).toLowerCase().indexOf(q) >= 0; });
    var h = ['<div class="count" style="margin:4px 0">显示 <b>' + rows.length + '</b> / ' + C.glossary.length + ' 条术语</div><div class="g-grid">'];
    rows.forEach(function (g) {
      h.push('<div class="g-card"><div><span class="t">' + esc(g.term) + '</span><span class="e">' + esc(g.en) + '</span></div><div class="d">' + esc(g.def) + '</div><div class="s">面试一句话：' + esc(g.say) + '</div></div>');
    });
    h.push('</div>');
    return h.join('');
  }
  function glossaryHtml() {
    var h = [];
    h.push('<div class="eyebrow">Glossary</div><h1 class="page-title">中英术语表 <small style="font-size:14px;color:var(--muted);font-weight:400">· ' + C.glossary.length + ' 条，首次出现请给中英对照</small></h1>');
    h.push('<p class="page-lead">每条给三样：中文名、英文全称、一句话定义，以及「面试一句话」的现成表达。高级岗背定义不加分：要能顺手带出边界、数字与出处，再补一句「什么时候不适用」。</p>');
    h.push('<div class="controls"><input type="search" data-filter="g-q" placeholder="搜索术语 / 英文 / 定义…" value="' + esc(state.glossary.q) + '" aria-label="搜索术语"><button class="btn sm" data-act="g-reset">重置</button></div><div id="gList">' + gListHtml() + '</div>');
    return h.join('');
  }
  function gRepaint() { var box = $('#gList'); if (box) box.innerHTML = gListHtml(); }

  // ---- checks ----
  function checksHtml() {
    var list = C.checks, order = ['源码明确实现', '注释说明', '官方文档', '推断', '未确认'];
    var cnt = {}; order.forEach(function (s) { cnt[s] = 0; });
    list.forEach(function (c) { cnt[c.status] = (cnt[c.status] || 0) + 1; });
    var h = [];
    h.push('<div class="eyebrow">Self-Check</div><h1 class="page-title">自检清单 <small style="font-size:14px;color:var(--muted);font-weight:400">· ' + list.length + ' 条结论逐条标注可信度</small></h1>');
    h.push('<p class="page-lead">这份清单既是课程结论的索引，也是「哪些能当结论背、哪些只能说『这是我的推断』」的边界。源码类结论由 <code>tools/scan.py</code> 定位行号、<code>tools/check_course.py</code> 回读校验；推断与未确认项不会伪装成源码事实。</p>');
    h.push('<div class="stat-row">' + order.map(function (s) { return '<div class="stat"><b>' + (cnt[s] || 0) + '</b><span>' + s + '</span></div>'; }).join('') + '</div>');
    h.push('<div class="card tight">');
    list.forEach(function (c, i) {
      h.push('<div class="check"><div><span class="badge ' + checkStatusClass(c.status) + '">' + esc(c.status) + '</span></div><div><b>' + (i + 1) + '. ' + c.t + '</b><div class="d">' + (c.detail || '') + '</div></div></div>');
    });
    h.push('</div>');
    h.push('<div class="callout small"><b>复现校验：</b>在 <code>~/git/hexo/source/course/ai-infra-interview-senior</code> 下运行 <code>python3 tools/build_data.py &amp;&amp; python3 tools/check_course.py</code>：facts.json 复用中级课的扫描结果（重新扫仓库要在 <code>../ai-infra-interview</code> 跑 <code>python3 tools/scan.py</code> 后复制过来）；校验会逐条回读锚点行、核对参数默认值、外部参考引用与计数。</div>');
    return h.join('');
  }

  // ------------------------------------------------------------------ router
  var PAGES = {
    overview: { label: '全景图', html: overviewHtml, after: null },
    tips: { label: '面试作战室', html: tipsHtml, after: null },
    flow: { label: '主流程动画', html: flowHtml, after: null },
    modules: { label: '十大知识模块', html: modulesHtml, after: null },
    tools: { label: '面试计算器', html: calcHtml, after: calcPaintAll },
    params: { label: '参数手册', html: paramsHtml, after: null },
    structs: { label: '结构体浏览器', html: structsHtml, after: null },
    qbank: { label: '高频题库', html: qbankHtml, after: null },
    glossary: { label: '术语表', html: glossaryHtml, after: null },
    checks: { label: '自检清单', html: checksHtml, after: null }
  };

  function parseHash() {
    var raw = (location.hash || '#/overview').replace(/^#\/?/, '');
    var parts = raw.split('/');
    var page = parts[0] || 'overview';
    if (!PAGES[page]) page = 'overview';
    return { page: page, anchor: parts[1] || '' };
  }

  function renderNav(page) {
    var nav = $('#nav');
    nav.innerHTML = C.nav.map(function (n) {
      return '<a href="#/' + n.id + '" class="' + (n.id === page ? 'on' : '') + '"><span>' + esc(n.label) + '</span><small>' + esc(n.en) + '</small></a>';
    }).join('');
  }

  function route() {
    var r = parseHash();
    flowStop();
    state.page = r.page;
    var P = PAGES[r.page];
    $('#crumb').innerHTML = 'AI Infra 高级面试课 / <b>' + esc(P.label) + '</b>';
    renderNav(r.page);
    var box = $('#pages');
    box.innerHTML = P.html();
    if (P.after) P.after();
    document.body.classList.remove('nav-open');
    $('#menuBtn').setAttribute('aria-expanded', 'false');
    if (r.anchor) {
      var target = document.getElementById(r.anchor);
      if (target) { setTimeout(function () { target.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 30); }
    } else {
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  }

  function go(page, anchor) {
    var h = '#/' + page + (anchor ? '/' + anchor : '');
    if (location.hash === h) route(); else location.hash = h;
  }

  // ------------------------------------------------------------------ anchor modal
  var lastFocus = null;
  function highlightSnippet(snippet, symbol) {
    var s = esc(snippet || '');
    if (!symbol) return s;
    var key = String(symbol).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (!key) return s;
    try { return s.replace(new RegExp('(' + key + ')'), '<mark style="background:var(--warn-soft);color:inherit">$1</mark>'); } catch (e) { return s; }
  }
  function openAnchor(id) {
    if (!id) return;
    var a = ANCH[id];
    if (!a) return;
    lastFocus = document.activeElement;
    var repo = META.repos.filter(function (r) { return r.key === a.repo; })[0] || {};
    var box = $('#modalBox');
    box.innerHTML = '<button class="btn sm modal-close" data-act="modal-close" aria-label="关闭">✕ 关闭</button>' +
      '<div class="eyebrow">Source Anchor · ' + esc(a.repo) + '</div>' +
      '<h3>' + esc(a.path) + ':' + (a.line || '') + '</h3>' +
      '<dl class="kv"><dt>符号</dt><dd class="mono">' + esc(a.symbol || '—') + '</dd>' +
      '<dt>仓库目录</dt><dd class="mono">~/git/' + esc(repo.dir || a.repoDir || '') + '</dd>' +
      '<dt>固定提交</dt><dd class="mono">' + esc(a.commit || '') + ' · ' + esc(a.datetime || '') + '</dd>' +
      '<dt>锚点类型</dt><dd>' + esc(a.kind === 'text' ? '文本匹配（常量/注释/宏/入口文本）' : a.kind === 'class' ? '类/结构体定义' : a.kind === 'def' ? '函数/方法定义' : '文件探针') + '</dd>' +
      '<dt>可信度</dt><dd>' + credBadge('source') + '</dd></dl>' +
      '<div class="small muted" style="margin:6px 0 4px">该行原文（脚本回读）：</div>' +
      '<pre><code>' + highlightSnippet(a.snippet, a.symbol) + '</code></pre>' +
      '<div class="small muted">校验方式：tools/check_course.py 会重新打开文件、确认该行仍包含符号/文本，并核对正文引用的行号与数据一致。</div>';
    $('#modal').classList.add('open');
    document.body.style.overflow = 'hidden';
    var btn = box.querySelector('[data-act="modal-close"]');
    if (btn) btn.focus();
  }
  function closeModal() {
    $('#modal').classList.remove('open');
    document.body.style.overflow = '';
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) { /* ignore */ } }
  }

  // ------------------------------------------------------------------ events
  document.addEventListener('click', function (ev) {
    var t = ev.target;
    var el;
    // cite chip / anchor button
    el = t.closest ? t.closest('.cite, .anchor-btn') : null;
    if (el) {
      ev.preventDefault();
      var aid = el.getAttribute('data-a');
      if (aid && ANCH[aid]) openAnchor(aid);
      else {
        var fb = el.getAttribute('data-fallback');
        if (fb) {
          var box = $('#modalBox');
          box.innerHTML = '<button class="btn sm modal-close" data-act="modal-close">✕ 关闭</button><div class="eyebrow">Source Anchor</div><h3>' + esc(fb) + '</h3><p class="small muted">该位置来自结构体/字段扫描结果，没有单独注册为正文锚点；行号由 tools/scan.py 生成。</p>';
          $('#modal').classList.add('open'); document.body.style.overflow = 'hidden';
        }
      }
      return;
    }
    // goto (arch nodes, layer buttons)
    el = t.closest ? t.closest('[data-goto]') : null;
    if (el) { go(el.getAttribute('data-goto'), el.getAttribute('data-anchor') || ''); return; }
    // modal close
    el = t.closest ? t.closest('[data-act="modal-close"]') : null;
    if (el) { closeModal(); return; }
    if (t.id === 'modal') { closeModal(); return; }
    // actions
    el = t.closest ? t.closest('[data-act]') : null;
    if (el) {
      var act = el.getAttribute('data-act');
      if (act.indexOf('flow-') === 0) { flowAct(act, el); return; }
      if (act === 'param-reset') { state.params = { q: '', project: 'all', tag: 'all', impact: 'all', sort: 'default' }; go('params'); return; }
      if (act === 'struct-tab') { state.struct.cur = el.getAttribute('data-name'); state.struct.q = ''; structRepaint(); return; }
      if (act === 'q-toggle') { var id = el.getAttribute('data-id'); state.qbank.open[id] = !state.qbank.open[id]; qRepaint(); return; }
      if (act === 'q-master') {
        var mid = el.getAttribute('data-id'); state.qbank.mastered[mid] = !state.qbank.mastered[mid];
        lsSet('ai-infra-interview:qbank', state.qbank.mastered); qRepaint(); return;
      }
      if (act === 'q-reset') { state.qbank.cat = 'all'; state.qbank.type = 'all'; state.qbank.diff = 'all'; state.qbank.q = ''; go('qbank'); return; }
      if (act === 'q-random') {
        var pool = qFiltered(); if (!pool.length) pool = C.qbank;
        var pick = pool[Math.floor(Math.random() * pool.length)];
        state.qbank.open[pick.id] = false; qRepaint();
        var card = document.getElementById('q-' + pick.id);
        if (card) { card.scrollIntoView({ behavior: 'smooth', block: 'center' }); card.style.outline = '2px solid var(--brand)'; setTimeout(function () { card.style.outline = ''; }, 1800); }
        return;
      }
      if (act === 'g-reset') { state.glossary.q = ''; go('glossary'); return; }
    }
  });

  // keyboard support for cite chips and arch nodes
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && $('#modal').classList.contains('open')) { closeModal(); return; }
    var t = ev.target;
    if ((ev.key === 'Enter' || ev.key === ' ') && t && t.classList && (t.classList.contains('cite') || t.classList.contains('arch-node-g'))) {
      ev.preventDefault(); t.click(); return;
    }
    if (state.page === 'flow') {
      if (ev.key === 'ArrowRight') { ev.preventDefault(); flowAct('flow-next'); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); flowAct('flow-prev'); }
    }
  });

  // input delegation (search boxes & calculator inputs)
  document.addEventListener('input', function (ev) {
    var t = ev.target;
    if (!t || !t.getAttribute) return;
    var ck = t.getAttribute('data-calc-in');
    if (ck) {
      var cid = ck, key = t.getAttribute('data-ck');
      if (!state.calc[cid]) state.calc[cid] = {};
      state.calc[cid][key] = t.value === '' ? '' : parseFloat(t.value);
      calcPaint(cid); return;
    }
    var f = t.getAttribute('data-filter');
    if (!f) return;
    if (f === 'param-q') { state.params.q = t.value; paramRepaint(); }
    else if (f === 'struct-q') { state.struct.q = t.value; structRepaint(); }
    else if (f === 'q-q') { state.qbank.q = t.value; qRepaint(); }
    else if (f === 'g-q') { state.glossary.q = t.value; gRepaint(); }
  });

  // change delegation (selects)
  document.addEventListener('change', function (ev) {
    var t = ev.target;
    if (!t || !t.getAttribute) return;
    var f = t.getAttribute('data-filter'), ch = t.getAttribute('data-change');
    if (ch === 'flow-speed') { state.flow.speed = parseFloat(t.value) || 1; if (state.flow.playing) { flowStop(); flowPlay(); } return; }
    if (f === 'param-project') { state.params.project = t.value; paramRepaint(); }
    else if (f === 'param-tag') { state.params.tag = t.value; paramRepaint(); }
    else if (f === 'param-impact') { state.params.impact = t.value; paramRepaint(); }
    else if (f === 'param-sort') { state.params.sort = t.value; paramRepaint(); }
    else if (f === 'q-cat') { state.qbank.cat = t.value; qRepaint(); }
    else if (f === 'q-type') { state.qbank.type = t.value; qRepaint(); }
    else if (f === 'q-diff') { state.qbank.diff = t.value; qRepaint(); }
  });

  // theme & menu
  function applyTheme(th) {
    document.documentElement.setAttribute('data-theme', th);
    var b = $('#themeBtn');
    if (b) b.textContent = th === 'dark' ? '◑ 浅色' : '◐ 深色';
    lsSet('ai-infra-interview-senior:theme', th);
  }
  $('#themeBtn').addEventListener('click', function () {
    applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  });
  $('#menuBtn').addEventListener('click', function () {
    var open = document.body.classList.toggle('nav-open');
    this.setAttribute('aria-expanded', String(open));
  });
  $('#scrim').addEventListener('click', function () { document.body.classList.remove('nav-open'); $('#menuBtn').setAttribute('aria-expanded', 'false'); });

  window.addEventListener('hashchange', route);

  // footer + boot
  var kb = META.counts;
  $('#footer').innerHTML = 'AI Infra 高级工程师面试通关课（50W+ 档位） · ' + esc(META.version) + ' · 事实生成 ' + esc(META.generated_at) + ' · ' + kb.anchors + ' 个源码锚点 / ' + kb.refs + ' 篇外部参考 / ' + kb.structFields + ' 个结构体字段 / ' + kb.questions + ' 道题 · 行号与默认值由 tools/scan.py 生成并由 tools/check_course.py 校验 · 无后端、无外部 JS/CSS；论文与文档以外链方式引用。';
  var savedTheme = lsGet('ai-infra-interview-senior:theme', 'light');
  applyTheme(savedTheme === 'dark' ? 'dark' : 'light');
  route();
})();
