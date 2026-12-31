/* Agent 记忆与上下文工程 · 交互式源码课 · 数据驱动渲染与交互 */
(function () {
  const D = window.AGENT_MEMORY;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const NOTE_LABEL = { src: "源码明确", comment: "注释原话", infer: "推断", warn: "未确认 / 注意" };
  const CHECK = { src: ["b-src", "源码支撑"], comment: ["b-cmt", "注释说明"], infer: ["b-inf", "推断"], unknown: ["b-unk", "未确认"] };
  const REPO = { letta: "Letta", mem0: "mem0", graphiti: "Graphiti" };
  const MODE_LABEL = { "": "全部场景", letta: "Letta", mem0: "mem0", graphiti: "Graphiti", compact: "压缩 / 摘要" };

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
  function lineBadge(loc) {
    if (!loc) return "";
    const line = lineNo(loc);
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制）">L${esc(line)}</a>`;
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
    { id: "pA", idx: "01", nav: "主流程动画（24 步）", group: null },
    { id: "m1", idx: "02", nav: "整体架构与进程模型", group: "九个模块" },
    { id: "m2", idx: "03", nav: "主流程 · 篇幅加倍", group: null },
    { id: "m3", idx: "04", nav: "持久化与存储层", group: null },
    { id: "m4", idx: "05", nav: "对外协议栈", group: null },
    { id: "m5", idx: "06", nav: "底层执行引擎", group: "深入机制" },
    { id: "m6", idx: "07", nav: "高性能路径与加速", group: null },
    { id: "m7", idx: "08", nav: "资源控制", group: null },
    { id: "m8", idx: "09", nav: "CLI 与运维入口", group: null },
    { id: "m9", idx: "10", nav: "构建、测试与调试", group: null },
    { id: "pS", idx: "11", nav: "数据结构浏览器", group: "工具页" },
    { id: "pP", idx: "12", nav: "参数手册", group: null },
    { id: "pR", idx: "13", nav: "三系统对照与工具清单", group: null },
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
    document.title = t + " · Agent 记忆与上下文工程源码课";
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
    const saved = localStorage.getItem("agent-memory-theme");
    if (saved === "dark" || (!saved && window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches)) root.dataset.theme = "dark";
    const paint = () => { btn.textContent = root.dataset.theme === "dark" ? "◐ 浅色" : "◐ 深色"; };
    paint();
    btn.onclick = () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("agent-memory-theme", root.dataset.theme); paint();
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
    let s = `<svg class="arch" viewBox="0 0 920 640" role="img" aria-label="Letta、mem0、Graphiti 三套 Agent 记忆系统全景架构图">`;
    // 区域 1：Letta
    s += zone(8, 8, 296, 306, "① Letta（有状态服务端 + Agent 运行时）");
    s += node(20, 40, 132, 46, "LettaAgent._step", "LLM ↔ 工具循环", "m2");
    s += node(164, 40, 132, 46, "ContextWindow", "token 体检", "m7");
    s += node(20, 96, 132, 46, "Memory.compile", "块 → 系统提示", "m5");
    s += node(164, 96, 132, 46, "Block 核心记忆", "limit 100000 字符", "m3");
    s += node(20, 152, 132, 46, "Archival memory", "PassageManager 向量", "m3");
    s += node(164, 152, 132, 46, "Summarizer", "buffer 60 / min 15", "m5");
    s += node(20, 208, 132, 46, "REST /v1/agents", "FastAPI :8283", "m4");
    s += node(164, 208, 132, 46, "chat/completions", "OpenAI 兼容", "m4");
    s += node(20, 264, 132, 46, "letta server CLI", "Typer 默认起服务", "m8");
    s += node(164, 264, 132, 46, "工具执行层", "core_memory_* 等", "m2");
    // 区域 2：mem0
    s += zone(312, 8, 296, 306, "② mem0（可嵌入记忆库 + 可选服务端）");
    s += node(324, 40, 132, 46, "Memory 门面", "add·search·update", "m1");
    s += node(468, 40, 132, 46, "MemoryConfig", "vector/llm/embed", "m3");
    s += node(324, 96, 132, 46, "add Phase 0–8", "抽取→去重→入库", "m2");
    s += node(468, 96, 132, 46, "检索闸门", "top_k 20 · thr 0.1", "m7");
    s += node(324, 152, 132, 46, "vector_store", "Qdrant 默认·26 家", "m3");
    s += node(468, 152, 132, 46, "history.db", "SQLite 流水与消息", "m3");
    s += node(324, 208, 132, 46, "BM25 + 实体加权", "score_and_rank", "m6");
    s += node(468, 208, 132, 46, "Entity store", "实体链接 · 0.95", "m5");
    s += node(324, 264, 132, 46, "server/main.py", "FastAPI /memories", "m4");
    s += node(468, 264, 132, 46, "mem0 CLI", "Typer · 平台 API", "m8");
    // 区域 3：Graphiti
    s += zone(616, 8, 296, 306, "③ Graphiti（时序知识图谱）");
    s += node(628, 40, 132, 46, "add_episode", "抽取→消解→落图", "m2");
    s += node(772, 40, 132, 46, "Graphiti.search", "四 scope + RRF", "m2");
    s += node(628, 96, 132, 46, "extract_nodes", "LLM 抽实体与边", "m2");
    s += node(772, 96, 132, 46, "时序消解", "valid/invalid_at", "m5");
    s += node(628, 152, 132, 46, "ConcurrentIngestor", "按 group 串行", "m6");
    s += node(772, 152, 132, 46, "semaphore_gather", "max_coroutines 20", "m7");
    s += node(628, 208, 132, 46, "SearchConfig", "limit 10 · 2× 候选", "m7");
    s += node(772, 208, 132, 46, "MCP Server", "13 个工具", "m4");
    s += node(628, 264, 132, 46, "graph_service", "参考实现 :8000", "m4");
    s += node(772, 264, 132, 46, "build_communities", "社区摘要", "m6");
    // 区域 4：存储
    s += zone(8, 324, 904, 146, "④ 存储层（状态落到哪：关系库 / 向量库 / 图库 / 账本）");
    s += node(20, 354, 200, 46, "PostgreSQL / SQLite", "Letta ORM 表", "m3");
    s += node(236, 354, 200, 46, "Qdrant / 26 向量库", "mem0 vector_store", "m3");
    s += node(452, 354, 200, 46, "Neo4j / FalkorDB", "Graphiti 图驱动", "m3");
    s += node(668, 354, 220, 46, "向量 + 全文 / BM25 索引", "两套检索索引", "m3");
    s += node(20, 410, 200, 46, "blocks / messages", "块 · 消息 · 档案", "m3");
    s += node(236, 410, 200, 46, "history.db + messages", "SQLite 账本", "m3");
    s += node(452, 410, 200, 46, "节点 · 边 · Episode", "时序图模型", "m3");
    s += node(668, 410, 220, 46, "GraphDriver 抽象", "Neo4j / FalkorDB / …", "m3");
    // 区域 5：协议 / 运维
    s += zone(8, 482, 904, 150, "⑤ 协议 · 运维入口 · 工程守卫");
    s += node(20, 512, 200, 46, "REST /v1/agents", "FastAPI 路由", "m4");
    s += node(236, 512, 200, 46, "chat/completions", "OpenAI 兼容", "m4");
    s += node(452, 512, 200, 46, "MCP（Graphiti）", "stdio / http", "m4");
    s += node(668, 512, 220, 46, "server / MCP 运维入口", "letta / mem0 / graphiti", "m8");
    s += node(20, 570, 200, 46, "make bootstrap / pytest", "一键起服务与测试", "m9");
    s += node(236, 570, 200, 46, "health / status", "健康检查接口", "m8");
    s += node(452, 570, 200, 46, "结构体 / 参数手册", "38 结构体 · 68 参数", "pP");
    s += node(668, 570, 220, 46, "可信度自检", "源码 / 注释 / 推断", "pC");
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
    return `<footer>本课基于本地 clone 源码扫描生成：Letta <code>${esc(m.letta_commit)}</code>（${esc(m.letta_ref)}，${esc(m.letta_date)}）、mem0 <code>${esc(m.mem0_commit)}</code>（${esc(m.mem0_ref)}，${esc(m.mem0_date)}）、Graphiti <code>${esc(m.graphiti_commit)}</code>（${esc(m.graphiti_ref)}，${esc(m.graphiti_date)}）。` +
      `所有结构化事实（符号行号、参数默认值、结构体字段、Letta 工具函数、mem0 方法、Graphiti MCP 工具）由 <code>tools/scan.py</code> 与 <code>tools/build_data.py</code> 从源码解析并校验，未手抄。结论标签：源码明确 / 注释原话 / 推断 / 未确认。</footer>`;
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
        <div class="kicker">交互式源码课 · Agent 记忆与上下文工程 · 三系统对照</div>
        <h1>Agent 记忆与上下文工程：Letta × mem0 × Graphiti 源码课</h1>
        <p>面向“会 C/C++、操作系统、网络、安全，但没系统看过 Agent 记忆源码”的读者：先把三套系统放在一张图上建立心智模型，再落到 <code>路径:行号</code> 的源码证据。Letta 把记忆做成有状态服务端——上下文窗口怎么编译、怎么压缩、Block 与归档记忆怎么存都在服务端进程里；mem0 把记忆做成可嵌入的库——从对话里抽事实、向量 + BM25 + 实体加权检索；Graphiti 把记忆做成时序知识图谱——实体、事实边、valid_at / invalid_at 与社区摘要。</p>
        <div class="badges">
          <span class="pill">letta-ai/letta ${esc(m.letta_commit)} · ${esc(m.letta_date)} · ${esc(m.letta_ref)}</span>
          <span class="pill">mem0ai/mem0 ${esc(m.mem0_commit)} · ${esc(m.mem0_date)} · ${esc(m.mem0_ref)}</span>
          <span class="pill">getzep/graphiti ${esc(m.graphiti_commit)} · ${esc(m.graphiti_date)} · ${esc(m.graphiti_ref)}</span>
        </div>
      </div>

      <div class="lead-box"><div class="k">怎么读</div>
        <p>推荐顺序：① 先看<b>全景架构图</b>（点节点跳转）→ ② 看<b>主流程动画</b>（三系统 24 步，可切“完整 / 主线 / 快速”与场景：Letta / mem0 / Graphiti / 压缩摘要）→ ③ 按 <code>m1 → m9</code> 九个模块读细节，每模块固定讲“作用 / 关键文件·结构体·函数 / 关键参数与默认值 / 调用链·数据流 / 设计动机 / 常见误区”六件事 → ④ 用<b>数据结构浏览器</b>、<b>参数手册</b>、<b>三系统对照与工具清单</b>当字典查 → ⑤ 最后看<b>自检清单</b>，逐条标明哪些结论是源码明确、哪些是注释原话、哪些是推断、哪些未确认。</p></div>

      <div class="reading-steps">
        <div class="rs"><div class="no">STEP 1</div><b>建立地图</b><span>三条边界：Letta 是有状态服务端运行时，mem0 是可嵌入记忆库加可选服务端，Graphiti 是异步时序知识图谱加 MCP Server。</span></div>
        <div class="rs"><div class="no">STEP 2</div><b>跑一遍主流程</b><span>一轮记忆：Letta 的 step 循环（重建 memory → LLM → 工具 → 落库 → 压缩）；mem0 的 add Phase 0–8；Graphiti 的 add_episode（抽实体 → 消解 → 抽边并判时序 → 落图）。</span></div>
        <div class="rs"><div class="no">STEP 3</div><b>按模块深挖</b><span>每个结论都带 <code>路径:行号</code>，点引用可复制；标注“源码 / 注释 / 推断 / 未确认”。</span></div>
        <div class="rs"><div class="no">STEP 4</div><b>查表与自检</b><span>参数手册（${m.paramTotal} 个）、结构体浏览器（${m.structTotal} 个 / ${m.structFieldCount} 字段）、三份工具清单、术语表（${m.glossaryTotal} 条），以及 ${m.checklistTotal} 条自检清单。</span></div>
      </div>

      <h3 class="sec">全景架构图 <span class="hint">节点可点击，跳到对应模块</span></h3>
      <div class="arch-wrap">${archSVG()}</div>
      <div class="arch-note"><b>读图提示：</b>区域①②③是三套系统各自的<b>运行主体</b>——Letta 的 Agent 循环跑在服务端进程里（FastAPI + asyncio，请求驱动），mem0 默认只是调用方进程里的一个 <code>Memory</code> 对象（另带一个薄 FastAPI 封装），Graphiti 是异步库 + MCP Server + 参考 FastAPI 服务。区域④是它们各自把状态落到哪：Letta 关系库 + 向量检索，mem0 外部向量库 + SQLite 账本，Graphiti 图数据库 + 全文/向量索引。区域⑤是对外协议、运维入口与工程守卫。注意三者不是同一层竞品：Letta 最重且有状态，mem0 最薄可嵌入，Graphiti 把“事实的时间性”当一等公民。</div>

      <h3 class="sec">九个模块 <span class="hint">点击卡片进入</span></h3>
      <div class="cards">${cards}</div>

      <h3 class="sec">本课数据基线 <span class="hint">脚本扫描，非手抄</span></h3>
      <div class="baseline"><div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>仓库</th><th>版本 / 引用</th><th>commit</th><th>日期</th><th>被扫描文件数</th><th>被扫描行数</th></tr></thead>
        <tbody>
          <tr><td><code>~/git/letta</code></td><td>${esc(m.letta_ref)}</td><td class="mono">${esc(m.letta_commit)}</td><td>${esc(m.letta_date)}</td><td class="mono">${m.lettaFiles}</td><td class="mono">${fmt(m.lettaLines)}</td></tr>
          <tr><td><code>~/git/mem0</code></td><td>${esc(m.mem0_ref)}</td><td class="mono">${esc(m.mem0_commit)}</td><td>${esc(m.mem0_date)}</td><td class="mono">${m.mem0Files}</td><td class="mono">${fmt(m.mem0Lines)}</td></tr>
          <tr><td><code>~/git/graphiti</code></td><td>${esc(m.graphiti_ref)}</td><td class="mono">${esc(m.graphiti_commit)}</td><td>${esc(m.graphiti_date)}</td><td class="mono">${m.graphitiFiles}</td><td class="mono">${fmt(m.graphitiLines)}</td></tr>
        </tbody></table></div></div>
      <div class="cards">
        <div class="card"><div class="n">${fmt(m.symbolCount)}</div><div class="l">已定位符号（类 / 函数）</div><div class="d">保存在 <code>data/facts.json</code>，页面里的引用由它二次校验。</div></div>
        <div class="card"><div class="n">${m.paramCount}</div><div class="l">扫描到的参数默认值</div><div class="d">其中 ${m.paramAnnotated} 个附有人工讲解，${m.paramRated} 个有人工评分（I / F / T）。</div></div>
        <div class="card"><div class="n">${m.structCount}</div><div class="l">结构体（${m.structFieldCount} 个字段）</div><div class="d">字段名 / 类型 / 默认值 / 说明均取自 AST 解析。</div></div>
        <div class="card"><div class="n">${m.lettaToolCount} + ${m.mem0OpCount} + ${m.mcpToolCount}</div><div class="l">Letta 工具函数 / mem0 Memory 方法 / Graphiti MCP 工具</div><div class="d">全部由脚本扫描，详见「三系统对照与工具清单」页。</div></div>
      </div>
      <div class="lead-box"><div class="k">范围与边界</div><p>本课只覆盖上述三个仓库在对应 commit 的实现：Letta 以 <code>letta/</code> 包为主（tag 0.16.8）；mem0 以 Python 包 <code>mem0/</code> 为主，<code>server/</code> 与 <code>cli/</code> 只在协议与运维模块提及，本版本已不含 <code>mem0/graphs</code>（图记忆不在本课范围）；Graphiti 以 <code>graphiti_core/</code> 为主，<code>mcp_server/</code> 与 <code>server/graph_service</code> 作为协议层示例。参考课程模板沿用「生活化类比 → 技术定义 → 落到源码」的顺序。</p></div>
      ${pagerHTML("p0")}
      ${footerHTML()}`;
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
  function animModes() { return ["", "letta", "mem0", "graphiti", "compact"]; }

  function renderAnim() {
    $("#pA").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">01</span><span class="pill">MAIN FLOW ANIMATION</span></div>
      <h2>主流程分步动画：三系统合并的 ${D.steps.length} 步，从请求进入到落库 / 落图 / 压缩</h2></div>
      <div class="lead-box"><div class="k">怎么看这个动画</div>
        <p>这条轨道把 Letta（步骤 1–7 一次 step、23–24 一次压缩）、mem0（8–15 一次 add）、Graphiti（16–22 一次 add_episode 及图谱摘要）拼在一起。<b>完整</b>显示全部；<b>主线</b>只保留 <code>base=true</code> 的通用步骤；<b>快速</b>只保留源码里确实存在快路径说明的步骤（如 Letta 的批量落库 + 重建上下文、mem0 的 <code>infer=False</code> 直写与批量 embedding、Graphiti 的 <code>add_triplet</code> 绕过 LLM）。<b>场景</b>按钮按系统筛选，<code>压缩 / 摘要</code> 只额外展示 Letta 的摘要压缩与 Graphiti 的 saga / 社区摘要。每张卡片的“输入 → 处理 → 输出”与 <code>路径:行号</code> 都是核心；点击引用可复制。</p></div>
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
      <p class="anim-help">说明：动画的“快速 / 慢速”只改变自动播放的间隔（700ms / 2400ms），不改变步骤内容；“快速路径”是筛选，只显示源码中确实存在快路径条件的步骤。场景筛选下，标了 <code>base=true</code> 的主干步骤会保留——这是为了让你对照“同一步在三家分别由谁做”；卡片底部会写明该步骤属于哪些系统（场景）与原始编号，据此区分它落在哪条调用链上。键盘 ← / → 也可以翻步（仅动画页生效）。</p>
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
    $("#animTrackTxt").textContent = `三系统合并 · 共 ${D.steps.length} 步`;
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
        <div class="why">${s.why}</div>
        ${s.fastNote ? `<div class="fl">⚡ 快路径说明：${s.fastNote}</div>` : ""}
        <div class="fl">源码位置：${refBadge(s.loc)} · 原始编号 #${s.n} · 主干步骤：${s.base ? "是" : "否"} ${s.modes.length ? "· 场景：" + s.modes.map(m => esc(MODE_LABEL[m] || m)).join(" / ") : ""}</div>`;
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

        <h3 class="sec">③ 关键参数与默认值 <span class="hint">默认值来自 tools/scan.py 的 AST / 正则扫描</span></h3>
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
    return D.structs.map((s, i) => ({ s, i })).filter(o => !q || o.s.cls.toLowerCase().indexOf(q) >= 0 || (o.s.doc || "").toLowerCase().indexOf(q) >= 0 || o.s.fields.some(f => f.name.toLowerCase().indexOf(q) >= 0) || (o.s.key || "").toLowerCase().indexOf(q) >= 0);
  }
  function renderStructs() {
    $("#pS").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">11</span><span class="pill">DATA STRUCTURES</span></div>
      <h2>数据结构浏览器：${D.structs.length} 个关键结构体 / 数据类 · ${D.meta.structFieldCount} 个字段</h2></div>
      <div class="lead-box"><div class="k">这里是什么</div><p>全部条目来自 <code>tools/scan.py</code> 的 AST 解析（类名、继承、字段名、类型、默认值、字段行号、docstring 原话），没有手抄。左侧选中一个结构体，右侧看字段表；搜索框按类名、字段名、docstring 或路径过滤（例如输入 <code>letta/</code> 只看 Letta）。</p></div>
      <div class="toolbar"><input type="search" id="stq" placeholder="搜索类名 / 字段名 / docstring / 路径…" style="flex:1;min-width:180px"><span class="cnt" id="stcnt"></span></div>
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
          <div class="fieldtable"><div class="tbl-wrap"><table class="tbl stbl"><thead><tr><th style="width:30%">字段</th><th style="width:9%">类型</th><th style="width:22%">默认值</th><th>源码说明</th><th style="width:8%">行</th></tr></thead><tbody>
            ${s.fields.map(fl => { const d = fl.default == null ? "" : String(fl.default); const shortD = d.length > 70 ? d.slice(0, 68) + "…" : d; const m = !fl.doc ? /description=(['"])([\s\S]*?)\1/.exec(d) : null; const docTxt = fl.doc || (m ? m[2] : ""); return `<tr><td class="mono">${esc(fl.name)}</td><td class="mono">${esc(fl.type || "")}</td><td class="mono"${d.length > 70 ? ` title="${esc(d)}"` : ""}>${esc(shortD)}</td><td class="doc">${esc(docTxt)}</td><td>${lineBadge(fl.loc)}</td></tr>`; }).join("")}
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
      <div class="lead-box"><div class="k">筛选标准（为什么是这些参数）</div><p>本课不追求把每个参数都讲一遍，而是按三个标准筛出值得讲的：<b>影响大</b>（改语义 / 资源边界）、<b>常调</b>（上线常改）、<b>易误解</b>（名字或文档与真实语义不一致、或常被当成另一个参数）。全部 ${D.params.length} 个参数仍在此处完整列出并可检索，未写人工讲解的标注“自动扫描”。</p></div>
      <div class="cards">${D.criteria.map(c => `<div class="card"><div style="font-size:13.4px;font-weight:650">${esc(c.k)}</div><div class="d">${c.d}</div><div class="d" style="color:var(--ink-3);font-family:var(--mono);font-size:11px">${esc(c.scale)}</div></div>`).join("")}</div>
      <div class="toolbar">
        <input type="search" id="pq" placeholder="搜索参数名 / 说明 / 默认值…">
        <select id="prepo"><option value="">全部系统</option><option value="letta">Letta</option><option value="mem0">mem0</option><option value="graphiti">Graphiti</option></select>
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

  /* ---------------- 三系统对照与工具清单 ---------------- */
  function trimDoc(s, n) {
    const t = String(s || "").replace(/\s+/g, " ").trim();
    return t.length > n ? t.slice(0, n - 1) + "…" : t;
  }
  function renderCompare() {
    const tools = D.lettaTools, ops = D.mem0Ops, mcps = D.mcpTools;
    $("#pR").innerHTML = `
      <div class="mod-head"><div class="tagline"><span class="pill num">13</span><span class="pill">COMPARE &amp; INVENTORY</span></div>
      <h2>三系统对照与工具清单：${D.compare.length} 个维度对照 · ${tools.length} 个 Letta 工具函数 · ${ops.length} 个 mem0 Memory 方法 · ${mcps.length} 个 Graphiti MCP 工具</h2></div>
      <div class="lead-box"><div class="k">数据来源</div><p>对照表是人工阅读源码后的归纳（每格提到的符号都能在对应模块的 <code>路径:行号</code> 里找到）；三份清单由 <code>tools/scan.py</code> 直接扫描源码生成：Letta 遍历 <code>letta/functions/function_sets/base.py</code> 的顶层函数（即 Agent 通过工具调用能触达的记忆 / 会话工具），mem0 收集 <code>Memory</code> 类的公开非 property 方法，Graphiti 收集 <code>@mcp.tool()</code> 装饰的 13 个 MCP 工具函数。</p></div>

      <h3 class="sec">① 三系统逐维对照 <span class="hint">同一件事，三家各怎么做</span></h3>
      <div class="cmp-wrap"><table class="cmp">
        <thead><tr><th style="width:14%">维度</th><th class="letta">Letta</th><th class="mem0">mem0</th><th class="graphiti">Graphiti</th></tr></thead>
        <tbody>${D.compare.map(r => `<tr><td class="dim">${esc(r.dim)}</td><td class="letta">${r.letta}</td><td class="mem0">${r.mem0}</td><td class="graphiti">${r.graphiti}</td></tr>`).join("")}</tbody>
      </table></div>

      <div class="toolbar"><input type="search" id="rq" placeholder="在下面三份清单里搜索：工具名 / 方法名 / 签名 / 说明…" style="flex:1;min-width:200px"><span class="cnt" id="rcnt"></span></div>

      <div class="mx-sec">② Letta 记忆 / 会话工具函数 <small>letta/functions/function_sets/base.py 顶层函数（共 ${tools.length} 个）</small></div>
      <div class="mx-list" id="toolList">${tools.map(x => `<div class="mx-card" data-t="${esc((x.name + " " + x.cls + " " + (x.sig || "") + " " + (x.doc || "") + " " + x.loc).toLowerCase())}">
        <div class="fmt">${esc(x.name)}<span class="tag">${esc(x.cls)}</span></div>
        <div class="names">${esc(trimDoc(x.doc, 130)) || "<span style='color:var(--ink-3)'>（无 docstring）</span>"}</div>
        <div class="cls">${esc(trimDoc(x.sig, 90))}</div>
        <span class="rf">${refBadge(x.loc)}</span>
      </div>`).join("")}</div>

      <div class="mx-sec">③ mem0 Memory 公开方法 <small>mem0/memory/main.py 的 Memory 类（共 ${ops.length} 个）</small></div>
      <div class="mx-list" id="opList">${ops.map(x => `<div class="mx-card" data-t="${esc((x.name + " " + x.cls + " " + (x.sig || "") + " " + (x.doc || "") + " " + x.loc).toLowerCase())}">
        <div class="fmt">${esc(x.name)}<span class="tag">${esc(x.cls)}</span></div>
        <div class="names">${esc(trimDoc(x.doc, 130)) || "<span style='color:var(--ink-3)'>（无 docstring）</span>"}</div>
        <div class="cls">${esc(trimDoc(x.sig, 210))}</div>
        <span class="rf">${refBadge(x.loc)}</span>
      </div>`).join("")}</div>

      <div class="mx-sec">④ Graphiti MCP 工具 <small>mcp_server/src/graphiti_mcp_server.py 的 @mcp.tool()（共 ${mcps.length} 个）</small></div>
      <div class="mx-list" id="mcpList">${mcps.map(x => `<div class="mx-card" data-t="${esc((x.name + " " + (x.sig || "") + " " + (x.doc || "") + " " + x.loc).toLowerCase())}">
        <div class="fmt">${esc(x.name)}<span class="tag">mcp.tool</span></div>
        <div class="names">${esc(trimDoc(x.doc, 130)) || "<span style='color:var(--ink-3)'>（无 docstring）</span>"}</div>
        <div class="cls">${esc(trimDoc(x.sig, 150))}</div>
        <span class="rf">${refBadge(x.loc)}</span>
      </div>`).join("")}</div>

      <p class="anim-help">读表提示：Letta 的工具清单是 <code>base.py</code> 里声明的 13 个顶层函数，其中 <code>memory</code> 是带 <code>command</code> 子命令的统一入口（<code>core_memory_*</code> 等是分开声明的旧式工具，仍在清单里）；mem0 的 <code>Memory</code> 方法清单只列类里直接定义的方法（不含 <code>AsyncMemory</code> 的镜像方法，也不含私有方法）；Graphiti 的 MCP 工具清单只列 <code>@mcp.tool()</code> 装饰的公开工具，内部辅助函数（如 <code>health_check</code>、<code>initialize_server</code>）不在其中。清单按源码实际扫描结果如实显示，签名过长处已截断，完整签名可在对应源文件行号处查看。</p>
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
      <div class="lead-box"><div class="k">标注约定</div><p><span class="badge b-src">源码支撑</span> 能在源码里指出具体实现；<span class="badge b-cmt">注释说明</span> 依据源码注释 / docstring 原话；<span class="badge b-inf">推断</span> 由多处事实推导、非直接实现；<span class="badge b-unk">未确认</span> 在本次扫描的三个仓库内查不到或未核对。每条都给出依据与定位，课程里凡出现结论都会落到这四类之一。</p></div>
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
    $("#ver").textContent = `letta ${m.letta_commit} · mem0 ${m.mem0_commit} · graphiti ${m.graphiti_commit}`;
    buildNav(); initTheme(); initDrawer();
    renderHome(); renderAnim(); renderModules(); renderStructs(); renderParams(); renderCompare(); renderGlossary(); renderChecklist();
    activate(location.hash ? location.hash.replace(/^#/, "") : "p0");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
