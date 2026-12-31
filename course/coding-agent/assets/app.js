/* Coding Agent 架构 · 交互式源码课 · 数据驱动渲染与交互 */
(function () {
  const D = window.CODING_AGENT;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const NOTE_LABEL = { src: "源码明确", comment: "注释原话", infer: "推断", warn: "未确认 / 注意" };
  const CHECK = { src: ["b-src", "源码支撑"], comment: ["b-cmt", "注释说明"], infer: ["b-inf", "推断"], unknown: ["b-unk", "未确认"] };
  const REPO = { oh: "OpenHands SDK", swe: "SWE-agent", aider: "Aider" };
  const MODE_LABEL = { "": "全部场景", oh: "OpenHands", swe: "SWE-agent", aider: "Aider", confirm: "确认 / 安全" };

  /* ---------------- 引用徽标 / 复制 ---------------- */
  function refBadge(loc) {
    if (!loc) return "";
    const i = loc.lastIndexOf(":"), line = i > 0 ? loc.slice(i + 1) : "";
    const p = i > 0 ? loc.slice(0, i) : loc, short = p.split("/").slice(-2).join("/");
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制）">${esc(short)}${line ? ":" + esc(line) : ""}</a>`;
  }
  function refBadgeShort(loc) {
    if (!loc) return "";
    const i = loc.lastIndexOf(":"), line = i > 0 ? loc.slice(i + 1) : "";
    const p = i > 0 ? loc.slice(0, i) : loc, base = p.split("/").slice(-1)[0];
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制）">${esc(base)}${line ? ":" + esc(line) : ""}</a>`;
  }
  let toastTimer;
  function toast(msg) {
    let el = $("#toast");
    if (!el) {
      el = document.createElement("div"); el.id = "toast";
      el.style.cssText = "position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 14px;border-radius:9px;font-size:12.5px;z-index:99;max-width:90vw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis";
      document.body.appendChild(el);
    }
    el.textContent = msg; clearTimeout(toastTimer); toastTimer = setTimeout(() => el.remove(), 2200);
  }
  document.addEventListener("click", e => {
    const a = e.target.closest("a.ref"); if (!a) return;
    const t = a.dataset.full;
    if (navigator.clipboard) navigator.clipboard.writeText(t).catch(() => {});
    toast("已复制：" + t);
  });

  /* ---------------- 内容块渲染 ---------------- */
  function block(b) {
    if (b.t === "p") return `<p>${b.x}</p>`;
    if (b.t === "ul") return `<ul>${b.x.map(x => `<li>${x}</li>`).join("")}</ul>`;
    if (b.t === "note") return `<div class="note ${esc(b.kind)}"><span class="tag">${NOTE_LABEL[b.kind] || esc(b.kind)}</span>${b.x}</div>`;
    return "";
  }

  /* ---------------- 章节表 ---------------- */
  const SECTIONS = [
    { id: "p0", idx: "00", nav: "全景与读法", group: "开始" },
    { id: "pA", idx: "01", nav: "主流程动画（29 步）", group: null },
    { id: "m1", idx: "02", nav: "整体架构与进程模型", group: "九个模块" },
    { id: "m2", idx: "03", nav: "主流程 · 篇幅加倍", group: null },
    { id: "m3", idx: "04", nav: "持久化与存储层", group: null },
    { id: "m4", idx: "05", nav: "对外协议栈", group: null },
    { id: "m5", idx: "06", nav: "底层执行引擎", group: "深入机制" },
    { id: "m6", idx: "07", nav: "高性能路径", group: null },
    { id: "m7", idx: "08", nav: "资源控制", group: null },
    { id: "m8", idx: "09", nav: "CLI 与运维入口", group: null },
    { id: "m9", idx: "10", nav: "构建、测试与调试", group: null },
    { id: "pS", idx: "11", nav: "数据结构浏览器", group: "工具页" },
    { id: "pP", idx: "12", nav: "参数手册", group: null },
    { id: "pR", idx: "13", nav: "三框架对照与清单", group: null },
    { id: "pG", idx: "14", nav: "术语表", group: null },
    { id: "pC", idx: "15", nav: "自检清单", group: null }
  ];
  const PAGE_TITLE = {};
  SECTIONS.forEach(s => PAGE_TITLE[s.id] = s.nav);

  function buildNav() {
    let html = "";
    SECTIONS.forEach(s => {
      if (s.group) html += `<div class="nav-group">${esc(s.group)}</div>`;
      html += `<a href="#${s.id}" data-goto="${s.id}"><span class="idx">${esc(s.idx)}</span><span>${esc(s.nav)}</span></a>`;
    });
    $("#nav").innerHTML = html;
  }
  function activate(id) {
    if (!PAGE_TITLE[id]) id = "p0";
    $$("section.page").forEach(el => el.classList.toggle("active", el.id === id));
    $$("#nav a").forEach(a => a.classList.toggle("active", a.dataset.goto === id));
    const cr = $("#crumb"), t = PAGE_TITLE[id];
    cr.innerHTML = `<b>${esc(t)}</b>`;
    document.title = t + " · Coding Agent 架构源码课";
    if ($("#sidebar").classList.contains("open")) $("#sidebar").classList.remove("open"), $("#scrim").classList.remove("show");
    window.scrollTo(0, 0);
    if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
  }
  document.addEventListener("click", e => {
    const g = e.target.closest("[data-goto]");
    if (g) { e.preventDefault(); activate(g.dataset.goto); }
  });
  window.addEventListener("hashchange", () => activate(location.hash.replace(/^#/, "")));

  /* ---------------- 主题 / 抽屉 ---------------- */
  function initTheme() {
    const btn = $("#themeBtn"), root = document.documentElement;
    const saved = localStorage.getItem("coding-agent-theme");
    if (saved === "dark" || (!saved && window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches)) root.dataset.theme = "dark";
    const paint = () => { btn.textContent = root.dataset.theme === "dark" ? "◐ 浅色" : "◐ 深色"; };
    paint();
    btn.onclick = () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("coding-agent-theme", root.dataset.theme); paint();
    };
  }
  function initDrawer() {
    $("#menuBtn").onclick = () => { $("#sidebar").classList.add("open"); $("#scrim").classList.add("show"); };
    $("#scrim").onclick = () => { $("#sidebar").classList.remove("open"); $("#scrim").classList.remove("show"); };
  }

  /* ---------------- 首页 ---------------- */
  function fmt(n) { return Number(n).toLocaleString("en-US"); }

  function archSVG() {
    const node = (x, y, w, h, title, sub, goto, cls) =>
      `<g class="node ${cls || ""}" data-goto="${goto}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="9"/>` +
      `<text x="${x + 10}" y="${y + 20}">${esc(title)}</text>` +
      `<text class="sub" x="${x + 10}" y="${y + 36}">${esc(sub)}</text></g>`;
    const zone = (x, y, w, h, lab) =>
      `<rect class="zone" x="${x}" y="${y}" width="${w}" height="${h}" rx="12"/>` +
      `<text class="zone-label" x="${x + 12}" y="${y + 17}">${esc(lab)}</text>`;
    let s = `<svg class="arch" viewBox="0 0 920 640" role="img" aria-label="OpenHands、SWE-agent、Aider 三框架全景架构图">`;
    // 区域 1：OpenHands
    s += zone(8, 8, 296, 306, "① OpenHands SDK（同进程或 Agent Server 内）");
    s += node(20, 40, 132, 46, "Conversation 工厂", "Local / Remote", "m1");
    s += node(164, 40, 132, 46, "ConversationState", "状态 + 事件日志", "m3");
    s += node(20, 96, 132, 46, "LocalConversation", "_run 主循环", "m2");
    s += node(164, 96, 132, 46, "Agent._step", "LLM + 响应分流", "m2");
    s += node(20, 152, 132, 46, "_ActionBatch", "截断·并发·发事件", "m5");
    s += node(164, 152, 132, 46, "ToolDefinition", "导出三种 schema", "m4");
    s += node(20, 208, 132, 46, "Condenser", "max_size=240", "m7");
    s += node(164, 208, 132, 46, "安全分析 + 确认", "ConfirmRisky", "m2");
    s += node(20, 264, 132, 46, "LLM（litellm）", "重试·流式·缓存", "m6");
    s += node(164, 264, 132, 46, "Event 树", "parent_id 分支", "m3");
    // 区域 2：SWE-agent
    s += zone(312, 8, 296, 306, "② SWE-agent 主进程");
    s += node(324, 40, 132, 46, "sweagent CLI", "run/batch/replay", "m8");
    s += node(468, 40, 132, 46, "RunSingle 等", "单实例 / 批量 / 回放", "m8");
    s += node(324, 96, 132, 46, "DefaultAgent", "step·forward·重问", "m2");
    s += node(468, 96, 132, 46, "ToolHandler", "解析·黑名单·保护", "m4");
    s += node(324, 152, 132, 46, "历史处理器", "LastNObservations", "m6");
    s += node(468, 152, 132, 46, "ActionSampler", "多候选择优", "m6");
    s += node(324, 208, 132, 46, "LiteLLM Model", "RetryConfig 20 次", "m7");
    s += node(468, 208, 132, 46, ".traj 轨迹", "save_trajectory", "m3");
    s += node(324, 264, 132, 46, "SWEEnv", "communicate → 容器", "m5");
    s += node(468, 264, 132, 46, "ToolBundle", "config.yaml 15 个", "pR");
    // 区域 3：Aider
    s += zone(616, 8, 296, 306, "③ Aider 进程（你的终端）");
    s += node(628, 40, 132, 46, "aider CLI", "args + main", "m8");
    s += node(772, 40, 132, 46, "Coder.create", "14 种 edit_format", "pR");
    s += node(628, 96, 132, 46, "Coder.run_one", "反思重试 max 3", "m2");
    s += node(772, 96, 132, 46, "消息分块", "system/repo/done", "m2");
    s += node(628, 152, 132, 46, "RepoMap", "PageRank + 缓存", "m6");
    s += node(772, 152, 132, 46, "EditBlockCoder", "SEARCH/REPLACE", "m5");
    s += node(628, 208, 132, 46, "Linter", "auto_lint", "m5");
    s += node(772, 208, 132, 46, "GitRepo", "auto/dirty commit", "m3");
    s += node(628, 264, 132, 46, "InputOutput", "确认 · 流式渲染", "m6");
    s += node(772, 264, 132, 46, "Commands", "斜杠命令", "m8");
    // 区域 4：执行边界
    s += zone(8, 324, 904, 146, "④ 执行边界（真正动手的地方：文件、终端、容器、git）");
    s += node(20, 354, 200, 46, "LocalWorkspace", "本机文件系统 + 终端", "m1");
    s += node(236, 354, 200, 46, "DockerWorkspace", "容器内 Agent Server", "m1");
    s += node(452, 354, 200, 46, "SWE-ReX 容器", "BashAction / 30s 超时", "m5");
    s += node(668, 354, 220, 46, "Agent Server（HTTP/WS）", "FastAPI，默认端口 8000", "m4");
    s += node(20, 410, 200, 46, "tmux / subprocess", "PS1 标记 + 软超时 30s", "m5");
    s += node(236, 410, 200, 46, "FileEditor", "str_replace 唯一匹配", "m5");
    s += node(452, 410, 200, 46, "ApplyPatch", "*** Begin Patch", "m5");
    s += node(668, 410, 220, 46, "Aider 写盘 + git", "write_text / commit", "m5");
    // 区域 5：持久化 / 运维
    s += zone(8, 482, 904, 150, "⑤ 持久化 · 可观测 · 工程守卫");
    s += node(20, 512, 200, 46, "events/ + base_state", "一事件一文件 + 状态快照", "m3");
    s += node(236, 512, 200, 46, "<id>.traj + preds", "每步落盘，可断点续跑", "m3");
    s += node(452, 512, 200, 46, "git commit + 历史 md", ".aider.chat.history.md", "m3");
    s += node(668, 512, 220, 46, "scripts/check_*.py", "分层依赖 + OpenAPI 契约", "m9");
    s += node(20, 570, 200, 46, "对话查看器 / 轨迹导出", "离线排障", "m9");
    s += node(236, 570, 200, 46, "run-replay / inspector", "轨迹回放与逐帧查看", "m9");
    s += node(452, 570, 200, 46, "--dry-run / /undo / /diff", "本地回滚", "m8");
    s += node(668, 570, 220, 46, "参数手册 / 对照表", "81 参数 · 38 结构体", "pP");
    s += `</svg>`;
    return s;
  }

  function pagerHTML(cur) {
    const i = SECTIONS.findIndex(s => s.id === cur);
    const prev = SECTIONS[i - 1], next = SECTIONS[i + 1];
    return `<div class="pager">` +
      (prev ? `<a href="#${prev.id}" data-goto="${prev.id}">← ${esc(prev.idx)} ${esc(prev.nav)}</a>` : `<span></span>`) +
      (next ? `<a href="#${next.id}" data-goto="${next.id}">${esc(next.idx)} ${esc(next.nav)} →</a>` : `<span></span>`) +
      `</div>`;
  }
  function footerHTML() {
    const m = D.meta;
    return `<footer>本课基于本地 clone 源码扫描生成：OpenHands SDK <code>${esc(m.ohsdk_commit)}</code>（${esc(m.ohsdk_date)}）、SWE-agent <code>${esc(m.swe_commit)}</code>（${esc(m.swe_date)}）、Aider <code>${esc(m.aider_commit)}</code>（${esc(m.aider_date)}）。` +
      `所有结构化事实（符号行号、参数默认值、结构体字段、编辑格式清单、工具目录、工具包）由 <code>tools/scan.py</code> 与 <code>tools/build_data.py</code> 从源码解析并校验，未手抄。结论标签：源码明确 / 注释原话 / 推断 / 未确认。</footer>`;
  }

  function renderHome() {
    const m = D.meta;
    const cards = D.modules.map(x =>
      `<div class="card" data-goto="${x.id}" style="cursor:pointer">
        <div class="kicker" style="font-size:10px;color:var(--accent);font-weight:700;letter-spacing:.1em">${esc(x.tag)}</div>
        <div style="font-size:13.6px;font-weight:650;margin:4px 0 5px;line-height:1.45">${esc(x.title)}</div>
        <div class="d">${x.lead.replace(/<[^>]+>/g, "").slice(0, 92)}…</div>
      </div>`).join("");
    $("#p0").innerHTML = `
      <div class="hero">
        <div class="kicker">交互式源码课 · Coding Agent · 三家对照</div>
        <h1>Coding Agent 架构：OpenHands × SWE-agent × Aider 源码课</h1>
        <p>面向“会 C/C++、操作系统、网络、安全，但没系统看过 Coding Agent 源码”的读者：先把三家放在一张图上建立心智模型，再落到 <code>路径:行号</code> 的源码证据。OpenHands SDK 是可嵌入的会话内核（事件溯源 + 状态机 + 工具协议 + Agent Server）；SWE-agent 是单进程循环加远端容器的批量评测机器；Aider 是终端里的结对编程 REPL，用编辑格式协议与 git 快照当语言和安全网。</p>
        <div class="badges">
          <span class="pill">OpenHands/software-agent-sdk ${esc(m.ohsdk_commit)} · ${esc(m.ohsdk_date)}</span>
          <span class="pill">SWE-agent ${esc(m.swe_commit)} · ${esc(m.swe_date)}</span>
          <span class="pill">Aider ${esc(m.aider_commit)} · ${esc(m.aider_date)}</span>
        </div>
      </div>

      <div class="lead-box"><div class="k">怎么读</div>
        <p>推荐顺序：① 先看<b>全景架构图</b>（点节点跳转）→ ② 看<b>主流程动画</b>（三框架 29 步，可切“完整 / 主线 / 快速”与场景：OpenHands / SWE-agent / Aider / 确认安全）→ ③ 按 <code>m1 → m9</code> 九个模块读细节，每模块固定讲“作用 / 关键文件·结构体·函数 / 关键参数与默认值 / 调用链·数据流 / 设计动机 / 常见误区”六件事 → ④ 用<b>数据结构浏览器</b>、<b>参数手册</b>、<b>三框架对照与清单</b>当字典查 → ⑤ 最后看<b>自检清单</b>，逐条标明哪些结论是源码明确、哪些是注释原话、哪些是推断、哪些未确认。</p></div>

      <div class="reading-steps">
        <div class="rs"><div class="no">STEP 1</div><b>建立地图</b><span>三块边界：OpenHands 的会话内核与服务端、SWE-agent 的主进程与容器、Aider 的单进程与本地仓库。</span></div>
        <div class="rs"><div class="no">STEP 2</div><b>跑一遍主流程</b><span>一轮对话：写消息 → 组上下文 → 调 LLM → 解析动作 → 护栏/确认 → 执行工具 → 回填事件 / 轨迹 / 提交。</span></div>
        <div class="rs"><div class="no">STEP 3</div><b>按模块深挖</b><span>每个结论都带 <code>路径:行号</code>，点引用可复制；标注“源码 / 注释 / 推断 / 未确认”。</span></div>
        <div class="rs"><div class="no">STEP 4</div><b>查表与自检</b><span>参数手册（${m.paramTotal} 个）、结构体浏览器（${m.structTotal} 个）、对照清单、术语表（${m.glossaryTotal} 条），以及 ${m.checklistTotal} 条自检清单。</span></div>
      </div>

      <h3 class="sec">全景架构图 <span class="hint">节点可点击，跳到对应模块</span></h3>
      <div class="arch-wrap">${archSVG()}</div>
      <div class="arch-note"><b>读图提示：</b>区域①②③是三个项目各自的<b>主进程</b>；区域④是它们真正动手的地方——OpenHands 的终端直接跑在本机（或容器里的 Agent Server），SWE-agent 的命令进 SWE-ReX 容器，Aider 直接写本地文件并提交 git；区域⑤是持久化、排障与工程守卫。注意：OpenHands 的隔离不是免费的，只有选了 DockerWorkspace 之类的远程工作区才有容器边界。</div>

      <h3 class="sec">九个模块 <span class="hint">点击卡片进入</span></h3>
      <div class="cards">${cards}</div>

      <h3 class="sec">本课数据基线 <span class="hint">脚本扫描，非手抄</span></h3>
      <div class="baseline"><div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>仓库</th><th>commit</th><th>日期</th><th>被扫描文件数</th><th>被扫描行数</th></tr></thead>
        <tbody>
          <tr><td><code>~/git/software-agent-sdk</code></td><td class="mono">${esc(m.ohsdk_commit)}</td><td>${esc(m.ohsdk_date)}</td><td class="mono">${m.sdkFiles} (sdk) + ${m.toolsFiles} (tools) + ${m.wsFiles} (workspace) + ${m.srvFiles} (agent_server)</td><td class="mono">${fmt(m.sdkLines + m.toolsLines + m.wsLines + m.srvLines)}</td></tr>
          <tr><td><code>~/git/swe-agent</code></td><td class="mono">${esc(m.swe_commit)}</td><td>${esc(m.swe_date)}</td><td class="mono">${m.sweFiles}</td><td class="mono">${fmt(m.sweLines)}</td></tr>
          <tr><td><code>~/git/aider</code></td><td class="mono">${esc(m.aider_commit)}</td><td>${esc(m.aider_date)}</td><td class="mono">${m.aiderFiles}</td><td class="mono">${fmt(m.aiderLines)}</td></tr>
        </tbody></table></div></div>
      <div class="cards">
        <div class="card"><div class="n">${fmt(m.symbolCount)}</div><div class="l">已定位符号（类 / 函数）</div><div class="d">保存在 <code>data/facts.json</code>，页面里的引用由它二次校验。</div></div>
        <div class="card"><div class="n">${m.paramCount}</div><div class="l">扫描到的参数默认值</div><div class="d">其中 ${m.paramAnnotated} 个附有人工讲解，${m.paramRated} 个有人工评分（I / F / T）。</div></div>
        <div class="card"><div class="n">${m.structCount}</div><div class="l">结构体（${m.structFieldCount} 个字段）</div><div class="d">字段名 / 类型 / 默认值 / 说明均取自 AST 解析。</div></div>
        <div class="card"><div class="n">${m.formatCount} + ${m.ohToolCount} + ${m.sweBundleCount}</div><div class="l">Aider 编辑格式 / OpenHands 工具目录 / SWE-agent 工具包</div><div class="d">全部由脚本扫描，详见「三框架对照与清单」页。</div></div>
      </div>
      <div class="lead-box"><div class="k">范围与边界</div><p>本课只覆盖上述三个仓库在对应 commit 的实现：OpenHands 以 <code>software-agent-sdk</code> 的四个包为准（主仓库 OpenHands 当前是 Agent Canvas 前端，仅在讲到 Agent Server 边界时提及）；SWE-agent 的 reviewer / retry loop 与 Aider 的 browser / voice / analytics 未展开，涉及处均标注“未确认”。参考课程模板沿用「生活化类比 → 技术定义 → 落到源码」的顺序。</p></div>
      ${pagerHTML("p0")}`;
  }

  /* ---------------- 主流程动画 ---------------- */
  const anim = { path: "full", mode: "", i: 0, playing: false, timer: null, speed: "slow" };
  function animSrc() { return D.steps; }
  function animList() {
    return animSrc().filter(s => {
      if (anim.mode && !(s.modes.indexOf(anim.mode) >= 0 || s.base)) return false;
      if (anim.path === "main" && !s.base) return false;
      if (anim.path === "fast" && !s.fast) return false;
      return true;
    });
  }
  function stopPlay() { if (anim.timer) { clearInterval(anim.timer); anim.timer = null; } anim.playing = false; }
  function startPlay() {
    stopPlay(); anim.playing = true;
    const ms = anim.speed === "fast" ? 700 : 2400;
    anim.timer = setInterval(() => {
      const list = animList();
      if (anim.i >= list.length - 1) { stopPlay(); paintAnim(); return; }
      anim.i++; paintAnim();
    }, ms);
    paintAnim();
  }
  function animModes() { return ["", "oh", "swe", "aider", "confirm"]; }

  function renderAnim() {
    $("#pA").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">01</span><span class="pill">MAIN FLOW ANIMATION</span></div>
      <h2>主流程分步动画：三框架合并的 ${D.steps.length} 步，从用户消息到落盘 / 提交</h2></div>
      <div class="lead-box"><div class="k">怎么看这个动画</div>
        <p>这条轨道把 OpenHands（步骤 1–12）、SWE-agent（13–21）、Aider（22–29）拼在一起。<b>完整</b>显示全部；<b>主线</b>只保留 <code>base=true</code> 的通用步骤；<b>快速</b>只保留源码里确实存在快路径说明的步骤（如默认 NeverConfirm 不走确认、_ActionBatch 整批执行、SWE-agent 无人工确认、Aider 解析成功直接写盘）。<b>场景</b>按钮按框架筛选，<code>确认 / 安全</code> 只额外展示 OpenHands 的确认与安全分析两步。每张卡片的“输入 → 处理 → 输出”与 <code>路径:行号</code> 都是核心；点击引用可复制。</p></div>
      <div class="anim">
        <div class="anim-head">
          <div class="t">轨道：<b id="animTrackTxt"></b></div>
          <div class="seg" id="segPath"><button data-path="full">完整</button><button data-path="main">主线</button><button data-path="fast">快速</button></div>
        </div>
        <div class="anim-head">
          <div class="t">场景：<b id="animModeTxt"></b></div>
          <div class="seg" id="segMode"></div>
          <div class="seg" id="segSpeed"><button data-speed="slow">慢速</button><button data-speed="fast">快速</button></div>
        </div>
        <div class="phase-row" id="animPhases"></div>
        <div class="track"><div class="rail"></div><div class="rail-fill" id="railFill" style="width:0"></div><div class="dots" id="dots"></div></div>
        <div class="step-card" id="stepCard"></div>
        <div class="anim-foot">
          <button class="btn" id="btnPrev">← 上一步</button>
          <button class="btn primary" id="btnNext">下一步 →</button>
          <button class="btn" id="btnPlay">▶ 自动播放</button>
          <button class="btn" id="btnReset">⟲ 重置</button>
          <span class="sp"></span>
          <span id="cnt" style="font-size:12px;color:var(--ink-3);font-family:var(--mono)"></span>
        </div>
      </div>
      <p class="anim-help">说明：动画的“快速/慢速”只改变自动播放的间隔（700ms / 2400ms），不改变步骤内容；“快速路径”是筛选，只显示源码中确实存在快路径条件的步骤。场景筛选下，标了 <code>base=true</code> 的通用步骤会保留（例如选 Aider 时仍能看到 OpenHands 的通用步骤）——这是为了让你对照“同一步在三家分别由谁做”；只想看某一家时把鼠标放到卡片顶部的“源码位置”上即可确认它属于哪条调用链。</p>
      ${pagerHTML("pA")}`;

    $("#segPath").addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      stopPlay(); anim.path = b.dataset.path; anim.i = 0; paintAnim();
    });
    $("#segSpeed").addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      anim.speed = b.dataset.speed; if (anim.playing) startPlay(); else paintAnim();
    });
    $("#segMode").addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      stopPlay(); anim.mode = b.dataset.mode; anim.i = 0; paintAnim();
    });
    $("#dots").addEventListener("click", e => {
      const d = e.target.closest(".dot"); if (!d) return;
      stopPlay(); anim.i = Number(d.dataset.i) || 0; paintAnim();
    });
    $("#btnPrev").onclick = () => { stopPlay(); anim.i = Math.max(0, anim.i - 1); paintAnim(); };
    $("#btnNext").onclick = () => { stopPlay(); const L = animList().length; anim.i = Math.min(L - 1, anim.i + 1); paintAnim(); };
    $("#btnPlay").onclick = () => { if (anim.playing) { stopPlay(); paintAnim(); } else startPlay(); };
    $("#btnReset").onclick = () => { stopPlay(); anim.i = 0; paintAnim(); };
    document.addEventListener("keydown", e => {
      if (!$("#pA").classList.contains("active")) return;
      if (e.key === "ArrowRight") { stopPlay(); anim.i = Math.min(animList().length - 1, anim.i + 1); paintAnim(); }
      if (e.key === "ArrowLeft") { stopPlay(); anim.i = Math.max(0, anim.i - 1); paintAnim(); }
    });
    paintAnim();
  }

  function paintAnim() {
    const list = animList();
    if (anim.i >= list.length) anim.i = Math.max(0, list.length - 1);
    const s = list[anim.i];
    $$("#segPath button").forEach(b => b.classList.toggle("on", b.dataset.path === anim.path));
    $$("#segSpeed button").forEach(b => b.classList.toggle("on", b.dataset.speed === anim.speed));
    $("#animTrackTxt").textContent = `三框架合并 · 共 ${D.steps.length} 步`;
    const modes = animModes();
    $("#segMode").innerHTML = modes.map(x => `<button data-mode="${x}" class="${x === anim.mode ? "on" : ""}">${esc(MODE_LABEL[x] || x)}</button>`).join("");
    $("#animModeTxt").textContent = MODE_LABEL[anim.mode] || "全部场景";
    const phases = [];
    list.forEach(x => { if (phases.indexOf(x.phase) < 0) phases.push(x.phase); });
    $("#animPhases").innerHTML = phases.map(p => `<span class="phase ${s && s.phase === p ? "on" : ""}">${esc(p)}</span>`).join("");
    $("#dots").innerHTML = list.map((x, i) => `<span class="dot ${x.fast ? "fast" : ""} ${i === anim.i ? "cur" : (i < anim.i ? "done" : "")}" data-i="${i}" title="${esc(x.title)}">${i + 1}</span>`).join("");
    const pct = list.length > 1 ? (anim.i / (list.length - 1)) * 100 : 0;
    $("#railFill").style.width = pct + "%";
    if (!s) {
      $("#stepCard").innerHTML = `<div class="empty">当前筛选下没有步骤，请切换路径或场景。</div>`;
      $("#cnt").textContent = "0 / 0";
    } else {
      $("#stepCard").innerHTML = `
        <div class="h"><span class="no">${anim.i + 1}</span><span class="actor">${esc(s.actor)}</span>${s.fast ? `<span class="fast-tag">快路径可走</span>` : ""}<h5>${esc(s.title)}</h5></div>
        <div class="io">${esc(s.io)}</div>
        <div class="why">${esc(s.why)}</div>
        ${s.fastNote ? `<div class="fl">⚡ 快路径说明：${esc(s.fastNote)}</div>` : ""}
        <div class="fl">源码位置：${refBadge(s.loc)} · 原始编号 #${s.n} · 通用步骤：${s.base ? "是" : "否"} ${s.modes.length ? "· 场景：" + s.modes.map(m => esc(MODE_LABEL[m] || m)).join(" / ") : ""}</div>`;
      $("#cnt").textContent = `${anim.i + 1} / ${list.length}` + (anim.playing ? " · 播放中" : "");
    }
    $("#btnPlay").textContent = anim.playing ? "⏸ 暂停" : "▶ 自动播放";
    $("#btnPrev").disabled = anim.i <= 0;
    $("#btnNext").disabled = anim.i >= list.length - 1;
  }

  /* ---------------- 九个模块 ---------------- */
  function filesTable(files) {
    return `<div class="tbl-wrap"><table class="tbl"><thead><tr><th style="width:34%">位置</th><th>是什么 / 在这条链路里的角色</th></tr></thead><tbody>` +
      files.map(x => `<tr><td>${refBadge(x.loc)}</td><td>${x.what}</td></tr>`).join("") + `</tbody></table></div>`;
  }
  function paramsTable(params) {
    const rated = params.some(p => p.rated);
    if (rated) {
      return `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>参数</th><th>默认值</th><th>评分（I/F/T）</th><th>说明</th></tr></thead><tbody>` +
        params.map(p => {
          const r = p.rated || {};
          const sc = `<span class="sc ${r.I >= 3 ? "hi" : ""}">I ${r.I || 0}</span> <span class="sc">F ${r.F || 0}</span> <span class="sc ${r.T ? "trap" : ""}">T ${r.T ? "是" : "否"}</span>`;
          return `<tr><td class="mono">${esc(p.name)}</td><td class="mono">${esc(p.default)}</td><td class="nw">${sc}</td><td>${esc(p.note)} ${refBadge(p.loc)}</td></tr>`;
        }).join("") + `</tbody></table></div>`;
    }
    return `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>参数</th><th>默认值</th><th>说明（默认值来自 AST 扫描）</th></tr></thead><tbody>` +
      params.map(p => `<tr><td class="mono">${esc(p.name)}</td><td class="mono nw">${esc(p.default)}</td><td>${esc(p.note)} ${refBadge(p.loc)}</td></tr>`).join("") + `</tbody></table></div>`;
  }
  function flowItem(st, idx, trackCls) {
    if (st.t === "txt") return `<div class="flow-item txt ${trackCls || ""}"><span><b>${idx + 1}.</b> ${st.x}</span></div>`;
    return `<div class="flow-item step ${trackCls || ""}">
      <div class="p">${esc(st.phase)}</div>
      <div class="ttl">${esc(st.title)}<span class="actor">${esc(st.actor)}</span></div>
      <div class="io">${st.io}</div>
      <div class="wy">${st.why}</div>
      <div class="rf">${refBadge(st.loc)}</div>
    </div>`;
  }
  function whyBlock(w) {
    if (w.kind) return block({ t: "note", kind: w.kind, x: w.x });
    return `<div class="qa"><div class="q">${w.t}</div><div class="a">${w.x}</div>${w.loc ? `<div class="rf">${refBadge(w.loc)}</div>` : ""}</div>`;
  }
  function pitRow(p) {
    return `<div class="row">
      <div class="wrong"><span class="lab">误区</span>${p.wrong}</div>
      <div class="right"><span class="lab">实际上</span>${p.right} ${p.loc ? refBadge(p.loc) : ""}</div>
    </div>`;
  }
  function renderModules() {
    D.modules.forEach((m, mi) => {
      const el = document.getElementById(m.id); if (!el) return;
      el.innerHTML = `
        <div class="mod-head">
          <div class="tagline"><span class="pill num">${SECTIONS.find(s => s.id === m.id).idx}</span><span class="pill">${esc(m.tag)}</span><span class="pill" style="background:var(--bg-soft);color:var(--ink-3)">模块 ${mi + 1} / 9</span></div>
          <h2>${esc(m.title)}</h2>
        </div>
        <div class="lead-box"><div class="k">这一节讲什么</div><p>${m.lead}</p></div>
        <div class="analogy"><div class="k">生活化类比（先建立直觉）</div><p>${m.analogy}</p></div>
        <div class="prose"><p><b>技术定义：</b>${m.def}</p></div>

        <h3 class="sec">① 作用 <span class="hint">它在系统里解决什么问题、站在哪一层</span></h3>
        ${m.purpose.map(block).join("")}

        <h3 class="sec">② 关键文件 · 结构体 · 函数 <span class="hint">点击引用可复制 路径:行号</span></h3>
        ${filesTable(m.files)}

        <h3 class="sec">③ 关键参数与默认值 <span class="hint">默认值来自 tools/scan.py 的 AST 扫描</span></h3>
        ${paramsTable(m.params)}

        <h3 class="sec">④ 调用链 / 数据流 <span class="hint">输入 → 处理 → 输出</span></h3>
        <div class="flow-list">${m.flow.map((st, i) => flowItem(st, i, "")).join("")}</div>

        <h3 class="sec">⑤ 设计动机</h3>
        ${m.why.map(whyBlock).join("")}

        <h3 class="sec">⑥ 常见误区</h3>
        <div class="pit">${m.pitfalls.map(pitRow).join("")}</div>
        ${pagerHTML(m.id)}`;
    });
  }

  /* ---------------- 数据结构浏览器 ---------------- */
  let stSel = 0, stQ = "";
  function structList() {
    const q = stQ.trim().toLowerCase();
    return D.structs.map((s, i) => ({ s, i })).filter(o => !q || o.s.cls.toLowerCase().indexOf(q) >= 0 || (o.s.doc || "").toLowerCase().indexOf(q) >= 0 || o.s.fields.some(f => f.name.toLowerCase().indexOf(q) >= 0));
  }
  function renderStructs() {
    $("#pS").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">11</span><span class="pill">DATA STRUCTURES</span></div>
      <h2>数据结构浏览器：${D.structs.length} 个关键结构体 / 数据类 · ${D.meta.structFieldCount} 个字段</h2></div>
      <div class="lead-box"><div class="k">这里是什么</div><p>全部条目来自 <code>tools/scan.py</code> 的 AST 解析（类名、继承、字段名、类型、默认值、字段行号、docstring 原话），没有手抄。左侧选中一个结构体，右侧看字段表；搜索框按类名、字段名或 docstring 过滤。</p></div>
      <div class="toolbar"><input type="search" id="stq" placeholder="搜索类名 / 字段名 / docstring…" style="flex:1;min-width:180px"><span class="cnt" id="stcnt"></span></div>
      <div class="split">
        <div class="list-search"><div class="tlist" id="stlist"></div></div>
        <div id="stdetail"></div>
      </div>
      ${pagerHTML("pS")}`;
    const paintList = () => {
      const list = structList();
      $("#stcnt").textContent = `${list.length} / ${D.structs.length}`;
      $("#stlist").innerHTML = list.map(o => `<button data-i="${o.i}" class="${o.i === stSel ? "on" : ""}">${esc(o.s.cls)}<small>${o.s.fields.length} 字段 · ${esc(fileBase(o.s.loc))}:${esc(lineNo(o.s.loc))}</small></button>`).join("") || `<div class="empty">没有匹配</div>`;
    };
    const paintDetail = () => {
      const s = D.structs[stSel];
      if (!s) { $("#stdetail").innerHTML = `<div class="empty">请在左侧选择一个结构体</div>`; return; }
      $("#stdetail").innerHTML = `
        <div class="st-detail">
          <h4>${esc(s.cls)}</h4>
          <div class="kind">${esc(s.kind)}${s.bases && s.bases.length ? " · 继承/基类：" + esc(s.bases.join(", ")) : ""} · ${refBadge(s.loc)}</div>
          <div class="note">${esc(s.note)}</div>
          <div class="doc">${s.doc ? esc(s.doc) : "<em>（该结构体没有 docstring）</em>"}</div>
          <div class="fieldtable"><div class="tbl-wrap"><table class="tbl stbl"><thead><tr><th style="width:14%">字段</th><th style="width:14%">类型</th><th style="width:22%">默认值</th><th>源码说明</th><th style="width:17%">行号</th></tr></thead><tbody>
            ${s.fields.map(fl => { const d = fl.default == null ? "" : String(fl.default); const shortD = d.length > 70 ? d.slice(0, 68) + "…" : d; const m = !fl.doc ? /description=(['"])([\s\S]*?)\1/.exec(d) : null; const docTxt = fl.doc || (m ? m[2] : ""); return `<tr><td class="mono">${esc(fl.name)}</td><td class="mono">${esc(fl.type || "")}</td><td class="mono"${d.length > 70 ? ` title="${esc(d)}"` : ""}>${esc(shortD)}</td><td class="doc">${esc(docTxt)}</td><td>${fl.loc ? refBadgeShort(fl.loc) : ""}</td></tr>`; }).join("")}
          </tbody></table></div></div>
        </div>`;
    };
    $("#stlist").addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; stSel = Number(b.dataset.i); paintList(); paintDetail(); });
    $("#stq").addEventListener("input", e => { stQ = e.target.value; const list = structList(); if (list.length && !list.some(o => o.i === stSel)) { stSel = list[0].i; paintDetail(); } paintList(); });
    paintList(); paintDetail();
  }
  function shortPath(loc) { return String(loc || "").split("/").slice(-2).join("/"); }
  function fileBase(loc) { const p = String(loc || "").split(":")[0]; return p.split("/").slice(-1)[0]; }
  function lineNo(loc) { const parts = String(loc || "").split(":"); return parts.length > 1 ? parts[parts.length - 1] : ""; }

  /* ---------------- 参数手册 ---------------- */
  let pQ = "", pRepo = "", pGroup = "", pSort = "name", pTrap = false, pOpen = {};
  function renderParams() {
    const groups = Array.from(new Set(D.params.map(p => p.group))).sort();
    $("#pP").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">12</span><span class="pill">PARAMETER MANUAL</span></div>
      <h2>参数手册：${D.params.length} 个参数 · 默认值由源码扫描，${D.meta.paramAnnotated} 个附人工讲解</h2></div>
      <div class="lead-box"><div class="k">筛选标准（为什么是这些参数）</div><p>本课不追求把每个参数都讲一遍，而是按三个标准筛出值得讲的：<b>影响大</b>（改语义/资源边界）、<b>常调</b>（上线常改）、<b>易误解</b>（名字或直觉会误导）。全部 ${D.params.length} 个参数仍在此处完整列出并可检索，未写人工讲解的标注“自动扫描”。</p></div>
      <div class="cards">${D.criteria.map(c => `<div class="card"><div style="font-size:13.4px;font-weight:650">${esc(c.k)}</div><div class="d">${c.d}</div><div class="d" style="color:var(--ink-3);font-family:var(--mono);font-size:11px">${esc(c.scale)}</div></div>`).join("")}</div>
      <div class="toolbar">
        <input type="search" id="pq" placeholder="搜索参数名 / 说明 / 默认值…">
        <select id="prepo"><option value="">全部仓库</option><option value="oh">OpenHands SDK</option><option value="swe">SWE-agent</option><option value="aider">Aider</option></select>
        <select id="pgroup"><option value="">全部分组</option>${groups.map(g => `<option value="${esc(g)}">${esc(g)}</option>`).join("")}</select>
        <select id="psort">
          <option value="name">按名称排序</option><option value="default">按默认值排序</option>
          <option value="I">按影响 I（大→小）</option><option value="F">按常调 F（大→小）</option>
          <option value="trap">易误解优先</option><option value="note">有人工讲解优先</option>
        </select>
        <label style="font-size:12px;color:var(--ink-2);display:flex;align-items:center;gap:4px"><input type="checkbox" id="ptrap">只看易误解</label>
      </div>
      <div class="pfilter-stats" id="pstats"></div>
      <div id="ptable"></div>
      ${pagerHTML("pP")}`;
    const paint = () => {
      let list = D.params.slice();
      const q = pQ.trim().toLowerCase();
      if (pRepo) list = list.filter(p => p.repo === pRepo);
      if (pGroup) list = list.filter(p => p.group === pGroup);
      if (pTrap) list = list.filter(p => p.T);
      if (q) list = list.filter(p => (p.n + " " + p.note + " " + p.d).toLowerCase().indexOf(q) >= 0);
      const cmp = {
        name: (a, b) => a.n.localeCompare(b.n),
        default: (a, b) => String(a.d).localeCompare(String(b.d)),
        I: (a, b) => (b.I - a.I) || a.n.localeCompare(b.n),
        F: (a, b) => (b.F - a.F) || a.n.localeCompare(b.n),
        trap: (a, b) => (Number(b.T) - Number(a.T)) || (b.I - a.I) || a.n.localeCompare(b.n),
        note: (a, b) => (Number(a.auto) - Number(b.auto)) || a.n.localeCompare(b.n)
      }[pSort] || ((a, b) => a.n.localeCompare(b.n));
      list.sort(cmp);
      $("#pstats").innerHTML = `<span class="st">显示 <b>${list.length}</b> / ${D.params.length}</span><span class="st">附人工讲解 <b>${D.params.filter(p => !p.auto).length}</b></span><span class="st">易误解 <b>${D.params.filter(p => p.T).length}</b></span><span class="st">影响大（I=3）<b>${D.params.filter(p => p.I === 3).length}</b></span>`;
      if (!list.length) { $("#ptable").innerHTML = `<div class="empty">没有符合条件的参数</div>`; return; }
      let rows = `<div class="tbl-wrap"><table class="tbl" style="min-width:640px"><thead><tr><th style="width:34%">参数</th><th style="width:22%">默认值</th><th style="width:16%">评分 I / F / T</th><th>定义位置</th></tr></thead><tbody>`;
      list.forEach(p => {
        const sc = p.I || p.F || p.T ? `<span class="sc ${p.I >= 3 ? "hi" : ""}">I${p.I}</span> <span class="sc">F${p.F}</span> <span class="sc ${p.T ? "trap" : ""}">T${p.T ? "!" : "-"}</span>` : `<span class="sc">—</span>`;
        rows += `<tr class="prow" data-n="${esc(p.n)}"><td><div class="mono" style="font-weight:650">${esc(p.n)}</div><div class="small" style="color:var(--ink-3);font-size:11.6px">${REPO[p.repo] || esc(p.repo)} · ${p.auto ? `<span class="auto">自动扫描</span>` : "人工讲解"}</div></td><td class="mono">${esc(p.d)}</td><td class="nw">${sc}</td><td>${refBadge(p.loc)}</td></tr>`;
        rows += `<tr class="detail" data-d="${esc(p.n)}" style="display:${pOpen[p.n] ? "table-row" : "none"}"><td colspan="4"><div><b>说明：</b>${esc(p.note)}</div><div style="margin-top:5px"><span class="lnk">引用模块：</span>${(p.mods || []).map(id => `<a href="#${id}" data-goto="${id}">${esc(id)}</a>`).join(" · ") || "<span style='color:var(--ink-3)'>无</span>"} <span class="lnk" style="margin-left:12px">定义位置：</span>${refBadge(p.loc)}</div></td></tr>`;
      });
      rows += `</tbody></table></div>`;
      $("#ptable").innerHTML = rows;
    };
    $("#ptable").addEventListener("click", e => {
      if (e.target.closest("a.ref") || e.target.closest("a[data-goto]")) return;
      const tr = e.target.closest("tr.prow"); if (!tr) return;
      const n = tr.dataset.n; pOpen[n] = !pOpen[n];
      const d = Array.from($("#ptable").querySelectorAll("tr.detail")).find(el => el.dataset.d === n);
      if (d) d.style.display = pOpen[n] ? "table-row" : "none";
    });
    $("#pq").addEventListener("input", e => { pQ = e.target.value; paint(); });
    $("#prepo").addEventListener("change", e => { pRepo = e.target.value; paint(); });
    $("#pgroup").addEventListener("change", e => { pGroup = e.target.value; paint(); });
    $("#psort").addEventListener("change", e => { pSort = e.target.value; paint(); });
    $("#ptrap").addEventListener("change", e => { pTrap = e.target.checked; paint(); });
    paint();
  }

  /* ---------------- 三框架对照与清单 ---------------- */
  function renderCompare() {
    const fmt = D.formatMatrix, tools = D.ohTools, bundles = D.sweBundles;
    $("#pR").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">13</span><span class="pill">COMPARE &amp; INVENTORY</span></div>
      <h2>三框架对照与清单：${D.compare.length} 个维度对照 · ${fmt.length} 种 Aider 编辑格式 · ${tools.length} 个 OpenHands 工具目录 · ${bundles.length} 个 SWE-agent 工具包</h2></div>
      <div class="lead-box"><div class="k">数据来源</div><p>对照表是人工阅读源码后的归纳（每格提到的符号都能在对应模块的 <code>路径:行号</code> 里找到）；三份清单由 <code>tools/scan.py</code> 直接扫描源码生成：Aider 遍历 <code>aider/coders/*.py</code> 类体里的 <code>edit_format = "…"</code> 赋值，OpenHands 遍历 <code>openhands/tools/*/</code> 目录并收集 <code>definition.py</code> 里继承 <code>ToolDefinition</code> 的类，SWE-agent 解析 <code>tools/*/config.yaml</code> 的 <code>tools:</code> 与 <code>state_command</code>。</p></div>

      <h3 class="sec">① 三框架逐维对照 <span class="hint">同一件事，三家各怎么做</span></h3>
      <div class="cmp-wrap"><table class="cmp">
        <thead><tr><th style="width:14%">维度</th><th class="oh">OpenHands SDK</th><th class="swe">SWE-agent</th><th class="aider">Aider</th></tr></thead>
        <tbody>${D.compare.map(r => `<tr><td class="dim">${esc(r.dim)}</td><td class="oh">${r.oh}</td><td class="swe">${r.swe}</td><td class="aider">${r.aider}</td></tr>`).join("")}</tbody>
      </table></div>

      <div class="toolbar"><input type="search" id="rq" placeholder="在下面三份清单里搜索：格式名 / 类名 / 工具名…" style="flex:1;min-width:200px"><span class="cnt" id="rcnt"></span></div>

      <div class="mx-sec">② Aider 编辑格式矩阵 <small>edit_format → Coder 子类（共 ${fmt.length} 种）</small></div>
      <div class="mx-list" id="fmtList">${fmt.map(x => `<div class="mx-card" data-t="${esc((x.format + " " + x.cls + " " + (x.base || []).join(" ") + " " + x.loc).toLowerCase())}">
        <div class="fmt">${esc(x.format)}<span class="tag">edit_format</span></div>
        <div class="cls">${esc(x.cls)}${x.base && x.base.length ? ` <span style="color:var(--ink-3)">← ${esc(x.base.join(", "))}</span>` : ""}</div>
        <span class="rf">${refBadge(x.loc)}</span>
      </div>`).join("")}</div>

      <div class="mx-sec">③ OpenHands 工具目录 <small>openhands/tools/* 共 ${tools.length} 个目录（文件数与行数为该目录 *.py 统计）</small></div>
      <div class="mx-list" id="toolList">${tools.map(x => `<div class="mx-card" data-t="${esc((x.name + " " + x.toolClasses.map(c => c.cls).join(" ") + " " + x.toolClasses.map(c => c.loc).join(" ")).toLowerCase())}">
        <div class="fmt">${esc(x.name)}<span class="tag">${x.files} 文件 · ${fmt0(x.lines)} 行</span></div>
        <div class="names">${x.toolClasses.length ? x.toolClasses.map(c => esc(c.cls)).join(" · ") : "<span style='color:var(--ink-3)'>（无 ToolDefinition 子类，可能是工具集或辅助模块）</span>"}</div>
        <span class="rf">${x.toolClasses.length ? x.toolClasses.map(c => refBadge(c.loc)).join(" ") : refBadge(x.loc || "")}</span>
      </div>`).join("")}</div>

      <div class="mx-sec">④ SWE-agent 工具包 <small>tools/*/config.yaml 共 ${bundles.length} 个 bundle</small></div>
      <div class="mx-list" id="bunList">${bundles.map(x => `<div class="mx-card" data-t="${esc((x.name + " " + (x.tools || []).join(" ") + " " + (x.stateCommand || "") + " " + x.loc).toLowerCase())}">
        <div class="fmt">${esc(x.name)}${x.stateCommand ? `<span class="tag">state: ${esc(x.stateCommand)}</span>` : ""}</div>
        <div class="names">${(x.tools || []).length ? x.tools.map(t => esc(t)).join(" · ") : "<span style='color:var(--ink-3)'>（只声明 state_command，无工具）</span>"}</div>
        <span class="rf">${refBadge(x.loc)}${x.stateLoc ? " · " + refBadge(x.stateLoc) : ""}</span>
      </div>`).join("")}</div>

      <p class="anim-help">读表提示：Aider 的 <code>architect / ask / context / help</code> 严格说不是“编辑格式”，而是不同工作模式的 Coder 子类，但它们同样靠 <code>edit_format</code> 类属性被 <code>Coder.create()</code> 选中，所以一起列在这里。OpenHands 的工具目录里 <code>utils</code>、<code>preset</code> 等可能没有独立 <code>ToolDefinition</code> 子类，清单按目录实际扫描结果如实显示。</p>
      ${pagerHTML("pR")}`;
    const cards = () => $$("#pR .mx-card");
    const paint = () => {
      const q = ($("#rq").value || "").trim().toLowerCase();
      let n = 0, total = 0;
      cards().forEach(c => {
        total++;
        const show = !q || c.dataset.t.indexOf(q) >= 0;
        c.style.display = show ? "" : "none";
        if (show) n++;
      });
      $("#rcnt").textContent = `${n} / ${total} 张卡片`;
    };
    $("#rq").addEventListener("input", paint);
    paint();
  }
  function fmt0(n) { return Number(n).toLocaleString("en-US"); }

  /* ---------------- 术语表 ---------------- */
  let gQ = "";
  function renderGlossary() {
    $("#pG").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">14</span><span class="pill">GLOSSARY</span></div>
      <h2>术语表：${D.glossary.length} 个中英对照术语</h2></div>
      <div class="lead-box"><div class="k">用法</div><p>正文里第一次出现的术语这里都能查到：英文名 + 中文解释 + 一条源码定位。搜索时按英文名、中文解释、路径均可匹配。</p></div>
      <div class="toolbar"><input type="search" id="gq" placeholder="搜索术语…"><span class="cnt" id="gcnt"></span></div>
      <div class="gloss" id="glist"></div>
      ${pagerHTML("pG")}`;
    const paint = () => {
      const q = gQ.trim().toLowerCase();
      const list = D.glossary.filter(g => !q || (g.t + " " + g.d + " " + g.loc).toLowerCase().indexOf(q) >= 0);
      $("#gcnt").textContent = `${list.length} / ${D.glossary.length}`;
      $("#glist").innerHTML = list.map(g => {
        const parts = String(g.t).split(" / ");
        return `<div class="gcard"><div class="en">${esc(parts[0])}</div>${parts[1] ? `<div class="cn">${esc(parts.slice(1).join(" / "))}</div>` : ""}<div class="x">${esc(g.d)}</div><span class="rf">${refBadge(g.loc)}</span></div>`;
      }).join("") || `<div class="empty">没有匹配的术语</div>`;
    };
    $("#gq").addEventListener("input", e => { gQ = e.target.value; paint(); });
    paint();
  }

  /* ---------------- 自检清单 ---------------- */
  let cS = "";
  function renderChecklist() {
    const counts = {};
    D.checklist.forEach(c => counts[c.s] = (counts[c.s] || 0) + 1);
    $("#pC").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">15</span><span class="pill">SELF-CHECK</span></div>
      <h2>自检清单：${D.checklist.length} 条结论，逐条标注证据强度</h2></div>
      <div class="lead-box"><div class="k">标注约定</div><p><span class="badge b-src">源码支撑</span> 能在源码里指出具体实现；<span class="badge b-cmt">注释说明</span> 依据源码注释/docstring 原话；<span class="badge b-inf">推断</span> 由多处事实推导、非直接实现；<span class="badge b-unk">未确认</span> 在本次扫描的三个仓库内查不到或未核对。每条都给出依据与定位，课程里凡出现结论都会落到这四类之一。</p></div>
      <div class="chips" id="cchips"></div>
      <div class="cklist" id="cklist"></div>
      ${pagerHTML("pC")}`;
    const render = () => {
      const chips = [["", "全部 " + D.checklist.length], ["src", "源码支撑 " + (counts.src || 0)], ["comment", "注释说明 " + (counts.comment || 0)], ["infer", "推断 " + (counts.infer || 0)], ["unknown", "未确认 " + (counts.unknown || 0)]];
      $("#cchips").innerHTML = chips.map(([v, lab]) => `<span class="chip ${cS === v ? "on" : ""}" data-s="${v}">${esc(lab)}</span>`).join("");
      const list = D.checklist.filter(c => !cS || c.s === cS);
      $("#cklist").innerHTML = list.map(c => {
        const b = CHECK[c.s] || ["b-unk", c.s];
        return `<div class="ck st-${esc(c.s)}"><span class="badge ${b[0]}">${esc(b[1])}</span><div class="k">${esc(c.k)}</div><div class="d">${esc(c.d)} ${c.loc ? "· " + refBadge(c.loc) : ""}</div></div>`;
      }).join("") || `<div class="empty">没有匹配的条目</div>`;
    };
    $("#cchips").addEventListener("click", e => { const c = e.target.closest(".chip"); if (!c) return; cS = c.dataset.s; render(); });
    render();
  }

  /* ---------------- 启动 ---------------- */
  function boot() {
    const m = D.meta;
    $("#ver").textContent = `ohsdk ${m.ohsdk_commit} · swe-agent ${m.swe_commit} · aider ${m.aider_commit}`;
    buildNav(); initTheme(); initDrawer();
    renderHome(); renderAnim(); renderModules(); renderStructs(); renderParams(); renderCompare(); renderGlossary(); renderChecklist();
    activate(location.hash ? location.hash.replace(/^#/, "") : "p0");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
