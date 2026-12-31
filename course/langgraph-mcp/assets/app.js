/* LangGraph × MCP · Agent 编排协议源码课 · 数据驱动渲染与交互 */
(function () {
  const D = window.LANGGRAPH_MCP;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const NOTE_LABEL = { src: "源码明确", comment: "注释原话", infer: "推断", warn: "未确认 / 注意" };
  const CHECK = { src: ["b-src", "源码支撑"], comment: ["b-cmt", "注释说明"], infer: ["b-inf", "推断"], unknown: ["b-unk", "未确认"] };
  const REPO = { lg: "LangGraph", mcp: "MCP SDK", adapters: "MCP Adapters" };
  const MODE_LABEL = { "": "全部场景", stream: "stream 流式", interrupt: "interrupt 断点", stdio: "stdio 传输", http: "HTTP 传输", bridge: "adapters 桥接" };

  /* ---------------- 引用徽标 / 复制 ---------------- */
  function refBadge(loc) {
    if (!loc) return "";
    const i = loc.lastIndexOf(":"), line = i > 0 ? loc.slice(i + 1) : "";
    const p = i > 0 ? loc.slice(0, i) : loc, short = p.split("/").slice(-2).join("/");
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制）">${esc(short)}${line ? ":" + esc(line) : ""}</a>`;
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
    { id: "pA", idx: "01", nav: "主流程动画（17 + 19 步）", group: null },
    { id: "m1", idx: "02", nav: "整体架构与运行模型", group: "九个模块" },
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
    { id: "pR", idx: "13", nav: "MCP 方法矩阵", group: null },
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
    document.title = t + " · LangGraph × MCP 源码课";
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
    const saved = localStorage.getItem("lgmcp-theme");
    if (saved === "dark" || (!saved && window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches)) root.dataset.theme = "dark";
    const paint = () => { btn.textContent = root.dataset.theme === "dark" ? "◐ 浅色" : "◐ 深色"; };
    paint();
    btn.onclick = () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("lgmcp-theme", root.dataset.theme); paint();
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
      `<text x="${x + 12}" y="${y + 20}">${esc(title)}</text>` +
      `<text class="sub" x="${x + 12}" y="${y + 36}">${esc(sub)}</text></g>`;
    const zone = (x, y, w, h, lab) =>
      `<rect class="zone" x="${x}" y="${y}" width="${w}" height="${h}" rx="12"/>` +
      `<text class="zone-label" x="${x + 12}" y="${y + 17}">${esc(lab)}</text>`;
    let s = `<svg class="arch" viewBox="0 0 920 556" role="img" aria-label="LangGraph 与 MCP 全景架构图">`;
    s += `<defs><marker id="ah" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="var(--ink-3)"/></marker></defs>`;
    // 区域 1：LangGraph 运行时
    s += zone(8, 8, 444, 250, "① 你的 Python 进程 · LangGraph 运行时");
    s += node(24, 42, 190, 46, "StateGraph 声明", "add_node / add_edge / 通道", "m1");
    s += node(246, 42, 190, 46, "compile() → 编译后的图", "CompiledStateGraph（Pregel 子类）", "m1");
    s += node(24, 112, 190, 46, "Pregel.stream 循环", "while loop.tick(): runner.tick()", "m2");
    s += node(246, 112, 190, 46, "PregelLoop.tick / after_tick", "计划 → 归并写入 → 存档", "m2");
    s += node(24, 184, 190, 46, "Channels 通道", "LastValue / reducer / Delta", "m5");
    s += node(246, 184, 190, 46, "PregelRunner + Executor", "线程池 / asyncio + Semaphore", "m5");
    s += `<path class="arrow" d="M214 65 H244" marker-end="url(#ah)"/><path class="arrow" d="M214 135 H244" marker-end="url(#ah)"/><path class="arrow" d="M214 207 H244" marker-end="url(#ah)"/>`;
    s += `<path class="arrow" d="M119 88 V110" marker-end="url(#ah)"/><path class="arrow" d="M341 158 V182" marker-end="url(#ah)"/>`;
    // 区域 2：桥与 MCP 客户端
    s += zone(468, 8, 444, 250, "② 桥与 MCP 客户端（同一进程或另一个进程）");
    s += node(484, 42, 190, 46, "ToolNode（预置节点）", "执行 tool_calls，并发 gather", "m2");
    s += node(702, 42, 196, 46, "langchain-mcp-adapters", "load_mcp_tools / convert", "m2");
    s += node(484, 112, 190, 46, "ClientSession", "initialize / discover / call_tool", "m4");
    s += node(702, 112, 196, 46, "JSONRPCDispatcher", "自增 id / pending / _spawn", "m4");
    s += node(484, 184, 414, 46, "transport：stdio 管道 ｜ Streamable HTTP", "POST /mcp · SSE 或 JSON · mcp-session-id", "m4");
    s += `<path class="arrow" d="M674 65 H700" marker-end="url(#ah)"/><path class="arrow" d="M579 88 V110" marker-end="url(#ah)"/><path class="arrow" d="M800 88 V110" marker-end="url(#ah)"/>`;
    s += `<path class="arrow" d="M800 158 V182" marker-end="url(#ah)"/><path class="arrow" d="M579 158 V182" marker-end="url(#ah)"/>`;
    // 区域 3：MCP 服务端
    s += zone(8, 274, 904, 128, "③ MCP 服务端（子进程 stdin/stdout，或被 HTTP 暴露的进程）");
    s += node(24, 306, 190, 46, "Server / MCPServer", "run(transport=...) / @tool", "m8");
    s += node(238, 306, 204, 46, "server JSONRPCDispatcher", "_dispatch → 方法表 → handler", "m4");
    s += node(466, 306, 196, 46, "JSON-RPC 方法表", "四张注册表 · 130 条注册", "pR");
    s += node(686, 306, 210, 46, "tools handler", "返回 CallToolResult / 或 isError", "m8");
    s += `<path class="arrow" d="M214 329 H236" marker-end="url(#ah)"/><path class="arrow" d="M442 329 H464" marker-end="url(#ah)"/><path class="arrow" d="M662 329 H684" marker-end="url(#ah)"/>`;
    s += `<path class="arrow" d="M579 232 V272" marker-end="url(#ah)"/>`;
    // 区域 4：持久化与观测
    s += zone(8, 418, 904, 128, "④ 持久化、流式输出与运维入口");
    s += node(24, 450, 200, 46, "Checkpointer", "thread_id → checkpoint / writes", "m3");
    s += node(248, 450, 204, 46, "step · checkpoint 版本", "metadata.source / step / parents", "m3");
    s += node(476, 450, 196, 46, "stream_mode / Studio", "values / updates / debug / messages", "m6");
    s += node(696, 450, 200, 46, "langgraph CLI / mcp CLI", "dev · validate · build · run", "m8");
    s += `<path class="arrow" d="M119 230 V448" marker-end="url(#ah)" stroke-dasharray="4 4"/>`;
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
    return `<footer>本课基于本地 clone 源码扫描生成：LangGraph <code>${esc(m.langgraph_commit)}</code>（${esc(m.langgraph_date)}）、MCP Python SDK <code>${esc(m.mcp_commit)}</code>（${esc(m.mcp_date)}）、langchain-mcp-adapters <code>${esc(m.adapters_commit)}</code>（${esc(m.adapters_date)}）。` +
      `所有结构化事实（符号行号、参数默认值、结构体字段、方法矩阵）由 <code>tools/scan.py</code> 与 <code>tools/build_data.py</code> 从源码解析并校验，未手抄。结论标签：源码明确 / 注释原话 / 推断 / 未确认。</footer>`;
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
        <div class="kicker">交互式源码课 · Agent 编排 · 协议 · 执行引擎</div>
        <h1>LangGraph × MCP：Agent 编排协议源码课</h1>
        <p>面向“会 C/C++、操作系统、网络、安全，但没碰过这两个项目”的读者：先用生活化类比建立心智模型，再落到 <code>路径:行号</code> 的源码证据。上半场是 LangGraph（图执行引擎：superstep 循环、通道、interrupt、checkpoint），下半场是 MCP（JSON-RPC 协议栈：握手、双时代、stdio / Streamable HTTP），中间由 langchain-mcp-adapters 把工具接进 <code>ToolNode</code>。</p>
        <div class="badges">
          <span class="pill">langgraph ${esc(m.langgraph_commit)} · ${esc(m.langgraph_date)}</span>
          <span class="pill">modelcontextprotocol/python-sdk ${esc(m.mcp_commit)} · ${esc(m.mcp_date)}</span>
          <span class="pill">langchain-mcp-adapters ${esc(m.adapters_commit)} · ${esc(m.adapters_date)}</span>
        </div>
      </div>

      <div class="lead-box"><div class="k">怎么读</div>
        <p>推荐顺序：① 先看<b>全景架构图</b>（点节点跳转）→ ② 看<b>主流程动画</b>（LangGraph 17 步 / MCP 19 步，可切“主线 / 快速”与场景）→ ③ 按 <code>m1 → m9</code> 九个模块读细节，每模块固定讲“作用 / 关键文件·结构体·函数 / 关键参数与默认值 / 调用链·数据流 / 设计动机 / 常见误区”六件事 → ④ 用<b>数据结构浏览器</b>与<b>参数手册</b>当字典查 → ⑤ 最后看<b>自检清单</b>，逐条标明哪些结论是源码明确、哪些是推断、哪些未确认。</p></div>

      <div class="reading-steps">
        <div class="rs"><div class="no">STEP 1</div><b>建立地图</b><span>三块边界：LangGraph 运行时（你的进程内）、MCP 客户端/桥、MCP 服务端（子进程或远程）。</span></div>
        <div class="rs"><div class="no">STEP 2</div><b>跑一遍主流程</b><span>一次 <code>invoke</code> 的 superstep 循环；一次 <code>tools/call</code> 的 JSON-RPC 往返。</span></div>
        <div class="rs"><div class="no">STEP 3</div><b>按模块深挖</b><span>每个结论都带 <code>路径:行号</code>，点引用可复制；标注“源码 / 注释 / 推断 / 未确认”。</span></div>
        <div class="rs"><div class="no">STEP 4</div><b>查表与自检</b><span>参数手册、结构体浏览器、MCP 方法矩阵、术语表，以及 28 条自检清单。</span></div>
      </div>

      <h3 class="sec">全景架构图 <span class="hint">节点可点击，跳到对应模块</span></h3>
      <div class="arch-wrap">${archSVG()}</div>
      <div class="arch-note"><b>读图提示：</b>区域①是 LangGraph 的全部执行逻辑（没有独立服务端进程）；区域②的 <code>ToolNode</code> 可以调用任何 LangChain Tool，只有 MCP 工具才会走 adapters → ClientSession → transport；区域③的服务端既可以是被 stdio 拉起的子进程，也可以是 HTTP 服务；区域④的 Checkpointer 让“中断/恢复/时间旅行”成为可能。</div>

      <h3 class="sec">九个模块 <span class="hint">点击卡片进入</span></h3>
      <div class="cards">${cards}</div>

      <h3 class="sec">本课数据基线 <span class="hint">脚本扫描，非手抄</span></h3>
      <div class="baseline"><div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>仓库</th><th>commit</th><th>日期</th><th>被扫描文件数</th><th>被扫描行数</th></tr></thead>
        <tbody>
          <tr><td><code>~/git/langgraph</code></td><td class="mono">${esc(m.langgraph_commit)}</td><td>${esc(m.langgraph_date)}</td><td class="mono">${m.lgFiles} (langgraph) + ${m.ckFiles} (checkpoint) + ${m.pbFiles} (prebuilt)</td><td class="mono">${fmt(m.lgLines + m.ckLines + m.pbLines)}</td></tr>
          <tr><td><code>~/git/modelcontextprotocol-python-sdk</code></td><td class="mono">${esc(m.mcp_commit)}</td><td>${esc(m.mcp_date)}</td><td class="mono">${m.mcpFiles} + ${m.typFiles} (mcp-types)</td><td class="mono">${fmt(m.mcpLines + m.typLines)}</td></tr>
          <tr><td><code>~/git/langchain-mcp-adapters</code></td><td class="mono">${esc(m.adapters_commit)}</td><td>${esc(m.adapters_date)}</td><td class="mono">${m.adFiles}</td><td class="mono">${fmt(m.adLines)}</td></tr>
        </tbody></table></div></div>
      <div class="cards">
        <div class="card"><div class="n">${fmt(m.symbolCount)}</div><div class="l">已定位符号（类 / 函数）</div><div class="d">保存在 <code>data/facts.json</code>，页面里的引用由它二次校验。</div></div>
        <div class="card"><div class="n">${m.paramCount}</div><div class="l">扫描到的参数默认值</div><div class="d">其中 ${m.paramAnnotated} 个附有人工讲解，其余标注“自动扫描”。</div></div>
        <div class="card"><div class="n">${m.structCount}</div><div class="l">结构体（${m.structFieldCount} 个字段）</div><div class="d">字段名 / 类型 / 默认值 / 说明均取自 AST 解析。</div></div>
        <div class="card"><div class="n">${m.methodDistinct}<span style="font-size:13px;color:var(--ink-3);font-weight:400"> 个方法</span></div><div class="l">MCP 不同方法名（${m.methodRows} 条版本注册）</div><div class="d">来自 <code>methods.py</code> 四张表，按 (method, version) 注册，详见方法矩阵页。</div></div>
      </div>
      <div class="lead-box"><div class="k">范围与边界</div><p>本课只覆盖上述三个仓库在对应 commit 的实现；<code>langgraph-api</code>（Agent Server）、LangSmith 控制面、具体 checkpointer 后端（sqlite/postgres）的实现没有逐行核对，涉及处均标注“未在源码中确认”。参考课程模板沿用「生活化类比 → 技术定义 → 落到源码」的顺序。</p></div>
      ${pagerHTML("p0")}`;
  }

  /* ---------------- 主流程动画 ---------------- */
  const anim = { track: "lg", path: "full", mode: "", i: 0, playing: false, timer: null, speed: "slow" };
  function animSrc() { return anim.track === "lg" ? D.steps : D.mcpSteps; }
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
  function animModes() { return anim.track === "lg" ? ["", "stream", "interrupt"] : ["", "stdio", "http", "bridge"]; }

  function renderAnim() {
    $("#pA").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">01</span><span class="pill">MAIN FLOW ANIMATION</span></div>
      <h2>主流程分步动画：LangGraph 的 17 步 superstep 循环 与 MCP 的 19 步 JSON-RPC 旅程</h2></div>
      <div class="lead-box"><div class="k">怎么看这个动画</div>
        <p>每条轨道都有“完整步骤”。<b>主线</b>只保留 <code>base=true</code> 的通用步骤；<b>快速</b>只保留标了快路径的步骤（源码里 <code>PregelRunner.tick</code> 的快路径分支与省不掉的关键步）。<b>场景</b>按钮会保留主线步骤 + 该场景专属步骤（如 <code>stdio</code> 的拉起子进程、<code>interrupt</code> 的暂停与恢复）。下面每张卡片的“输入 → 处理 → 输出”与 <code>路径:行号</code> 都是本节的核心；点击引用可复制。</p></div>
      <div class="anim">
        <div class="anim-head">
          <div class="t">轨道：<b id="animTrackTxt"></b></div>
          <div class="seg" id="segTrack"><button data-track="lg">LangGraph 17 步</button><button data-track="mcp">MCP 19 步</button></div>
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
      <p class="anim-help">说明：动画的“快速/慢速”只改变自动播放的间隔（700ms / 2400ms），不改变步骤内容；“快速路径”是筛选，显示源码中确实存在快路径条件的步骤。左侧 <code>(n)</code> 是过滤后的显示序号，卡片里的“第 N 步”标注来自原始编号。</p>
      ${pagerHTML("pA")}`;

    $("#segTrack").addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      stopPlay(); anim.track = b.dataset.track; anim.mode = ""; anim.i = 0; paintAnim();
    });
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
    const src = animSrc();
    // 轨道/路径/速度按钮态
    $$("#segTrack button").forEach(b => b.classList.toggle("on", b.dataset.track === anim.track));
    $$("#segPath button").forEach(b => b.classList.toggle("on", b.dataset.path === anim.path));
    $$("#segSpeed button").forEach(b => b.classList.toggle("on", b.dataset.speed === anim.speed));
    $("#animTrackTxt").textContent = anim.track === "lg" ? `LangGraph · 共 ${D.steps.length} 步` : `MCP · 共 ${D.mcpSteps.length} 步`;
    // 场景按钮重建
    const modes = animModes();
    $("#segMode").innerHTML = modes.map(x => `<button data-mode="${x}" class="${x === anim.mode ? "on" : ""}">${esc(MODE_LABEL[x] || x)}</button>`).join("");
    $("#animModeTxt").textContent = MODE_LABEL[anim.mode] || "全部场景";
    // phases
    const phases = [];
    list.forEach(x => { if (phases.indexOf(x.phase) < 0) phases.push(x.phase); });
    $("#animPhases").innerHTML = phases.map(p => `<span class="phase ${s && s.phase === p ? "on" : ""}">${esc(p)}</span>`).join("");
    // dots
    $("#dots").innerHTML = list.map((x, i) => `<span class="dot ${x.fast ? "fast" : ""} ${i === anim.i ? "cur" : (i < anim.i ? "done" : "")}" data-i="${i}" title="${esc(x.title)}">${i + 1}</span>`).join("");
    const pct = list.length > 1 ? (anim.i / (list.length - 1)) * 100 : 0;
    $("#railFill").style.width = pct + "%";
    // card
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
        <div class="flow-list">${m.flow.map((st, i) => flowItem(st, i, m.id === "m1" || m.id === "m2" ? "lg" : "")).join("")}</div>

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
          <div class="fieldtable"><div class="tbl-wrap"><table class="tbl" style="min-width:780px;table-layout:fixed"><thead><tr><th style="width:16%">字段</th><th style="width:16%">类型</th><th style="width:15%">默认值</th><th>源码说明</th><th style="width:15%">行号</th></tr></thead><tbody>
            ${s.fields.map(fl => `<tr><td class="mono" style="word-break:break-all">${esc(fl.name)}</td><td class="mono" style="word-break:break-word">${esc(fl.type || "")}</td><td class="mono" style="word-break:break-all">${esc(fl.default == null ? "" : fl.default)}</td><td class="doc">${esc(fl.doc || "")}</td><td>${fl.loc ? refBadge(fl.loc) : ""}</td></tr>`).join("")}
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
        <select id="prepo"><option value="">全部仓库</option><option value="lg">LangGraph</option><option value="mcp">MCP SDK</option><option value="adapters">MCP Adapters</option></select>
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

  /* ---------------- MCP 方法矩阵 ---------------- */
  const MAP_LABEL = { CLIENT_REQUESTS: "客户端 → 服务端 · request（expect response）", CLIENT_NOTIFICATIONS: "客户端 → 服务端 · notification（无响应）", SERVER_REQUESTS: "服务端 → 客户端 · request", SERVER_NOTIFICATIONS: "服务端 → 客户端 · notification" };
  let rQ = "", rMap = "";
  function renderMethods() {
    const maps = D.methods.maps, proto = D.protocol;
    const versions = proto.known.slice();
    const all = [];
    Object.keys(maps).forEach(name => maps[name].rows.forEach(r => all.push(Object.assign({ map: name }, r))));
    const methods = Array.from(new Set(all.map(r => r.method))).sort();
    $("#pR").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">13</span><span class="pill">MCP METHOD MATRIX</span></div>
      <h2>MCP 方法矩阵：${methods.length} 个方法 · ${all.length} 条 (method, version) 注册 · ${versions.length} 个协议版本</h2></div>
      <div class="lead-box"><div class="k">数据来源</div><p>行与列来自 <code>src/mcp-types/mcp_types/methods.py</code> 的四张注册表（由脚本解析，不是手写）：<code>CLIENT_REQUESTS</code>（${maps.CLIENT_REQUESTS.rows.length} 条）、<code>CLIENT_NOTIFICATIONS</code>（${maps.CLIENT_NOTIFICATIONS.rows.length} 条）、<code>SERVER_REQUESTS</code>（${maps.SERVER_REQUESTS.rows.length} 条）、<code>SERVER_NOTIFICATIONS</code>（${maps.SERVER_NOTIFICATIONS.rows.length} 条）。已知版本：<code>${esc(versions.join(" / "))}</code>，其中握手时代 <code>${esc(proto.handshake.join(", "))}</code>，现代时代 <code>${esc(proto.modern.join(", "))}</code>。最新握手版本 <code>${esc(proto.latest_handshake)}</code>，最早支持 <code>${esc(proto.oldest)}</code>。</p></div>
      <div class="toolbar">
        <input type="search" id="rq" placeholder="搜索方法名（如 tools/call、initialize）…">
        <select id="rmap"><option value="">全部四张表</option>${Object.keys(maps).map(k => `<option value="${k}">${k}</option>`).join("")}</select>
        <span class="cnt" id="rcnt"></span>
      </div>
      <div class="matrix-wrap"><table class="mx" id="mxtable"></table></div>
      <p class="anim-help">表中每个单元格表示“该方法在某协议版本下被注册”，内容为请求/通知类型名（如 <code>v2025.CallToolRequest</code>）。同一方法在多个版本下重复出现是正常设计：不同版本的参数 schema 可能不同，注册表按 (method, version) 精确匹配。</p>
      ${pagerHTML("pR")}`;
    const paint = () => {
      const q = rQ.trim().toLowerCase();
      const rows = all.filter(r => (!rMap || r.map === rMap) && (!q || r.method.toLowerCase().indexOf(q) >= 0));
      const ms = Array.from(new Set(rows.map(r => r.method))).sort();
      $("#rcnt").textContent = `${ms.length} 个方法 / ${rows.length} 条注册`;
      let html = `<thead><tr><th style="min-width:150px">方法</th><th style="min-width:120px">归属</th>${versions.map(v => `<th>${esc(v)}</th>`).join("")}</tr></thead><tbody>`;
      ms.forEach(m => {
        const rs = rows.filter(r => r.method === m);
        const kinds = Array.from(new Set(rs.map(r => r.map)));
        html += `<tr><td class="m">${esc(m)}</td><td class="v">${kinds.map(k => `<span title="${esc(MAP_LABEL[k] || k)}">${esc(k)}</span>`).join("")}</td>`;
        versions.forEach(v => {
          const cell = rs.filter(r => r.version === v);
          if (!cell.length) { html += `<td class="v empty">—</td>`; return; }
          html += `<td class="v">${cell.map(c => `<span class="${v === proto.latest_handshake || v === proto.latest ? "h" : ""}" title="${esc(c.type)} · ${esc(c.map)}">${esc(shortType(c.type))}</span>`).join("")}</td>`;
        });
        html += `</tr>`;
      });
      html += `</tbody>`;
      $("#mxtable").innerHTML = html;
      if (!ms.length) $("#mxtable").innerHTML = `<tbody><tr><td><div class="empty">没有匹配的方法</div></td></tr></tbody>`;
    };
    $("#rq").addEventListener("input", e => { rQ = e.target.value; paint(); });
    $("#rmap").addEventListener("change", e => { rMap = e.target.value; paint(); });
    paint();
  }
  function shortType(t) { return String(t || "").replace(/^v\d{4}\./, ""); }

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
      <div class="lead-box"><div class="k">标注约定</div><p><span class="badge b-src">源码支撑</span> 能在源码里指出具体实现；<span class="badge b-cmt">注释说明</span> 依据源码注释/docstring 原话；<span class="badge b-inf">推断</span> 由多处事实推导、非直接实现；<span class="badge b-unk">未确认</span> 在本次扫描的三个仓库内查不到。每条都给出依据与定位，课程里凡出现结论都会落到这四类之一。</p></div>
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
    $("#ver").textContent = `langgraph ${m.langgraph_commit} · mcp ${m.mcp_commit} · adapters ${m.adapters_commit}`;
    buildNav(); initTheme(); initDrawer();
    renderHome(); renderAnim(); renderModules(); renderStructs(); renderParams(); renderMethods(); renderGlossary(); renderChecklist();
    // 首页「本课数据基线」里的补充数字依赖 meta，已由 renderHome 写入
    activate(location.hash ? location.hash.replace(/^#/, "") : "p0");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
