/* ============================================================
   NCCL 全景源码课 · 渲染与交互
   数据全部来自 assets/data.js（由 tools/build_data.py 生成，
   行号由 tools/refs.py 在构建期从源码解析，未手写）
   ============================================================ */
(function () {
  const D = window.NCCL;
  if (!D) return;

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------------- 引用徽标 ---------------- */
  function refBadge(loc) {
    if (!loc) return "";
    const i = loc.lastIndexOf(":");
    const line = i > 0 ? loc.slice(i + 1) : "";
    const p = i > 0 ? loc.slice(0, i) : loc;
    const seg = p.split("/");
    const short = seg.slice(-2).join("/");
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制路径）">${esc(short)}${line ? ":" + esc(line) : ""}</a>`;
  }

  document.addEventListener("click", (e) => {
    const a = e.target.closest("a.ref");
    if (!a) return;
    const t = a.getAttribute("data-full");
    if (navigator.clipboard) navigator.clipboard.writeText(t);
    toast("已复制：" + t);
  });

  let toastTimer;
  function toast(msg) {
    let el = $("#toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "toast";
      el.style.cssText =
        "position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:var(--ink);color:var(--bg);" +
        "padding:8px 14px;border-radius:9px;font-size:12.5px;z-index:99;opacity:0;transition:.2s;pointer-events:none;max-width:90vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.style.opacity = "1";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (el.style.opacity = "0"), 1600);
  }

  /* ---------------- 通用块渲染 ---------------- */
  const NOTE_LABEL = { src: "源码明确", comment: "注释原话", infer: "推断", warn: "注意", unk: "未确认" };

  function block(b) {
    switch (b.t) {
      case "p": return `<p>${b.x}</p>`;
      case "h": return `<h4 class="mini">${b.x}</h4>`;
      case "ul": return `<ul>${b.x.map((i) => `<li>${i}</li>`).join("")}</ul>`;
      case "note": return `<div class="note ${b.kind}"><span class="tag">${NOTE_LABEL[b.kind] || b.kind}</span>${b.x}</div>`;
      case "code": return `<pre><code>${esc(b.x)}</code></pre>`;
      case "tbl": {
        const head = `<tr>${b.head.map((h) => `<th>${h}</th>`).join("")}</tr>`;
        const rows = b.rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
        return `<div class="tbl-wrap"><table class="tbl"><thead>${head}</thead><tbody>${rows}</tbody></table></div>`;
      }
      default: return "";
    }
  }

  /* ---------------- 侧栏与路由 ---------------- */
  const SECTIONS = [
    { id: "p0", idx: "00", nav: "全景与读法", group: "开始" },
    ...D.modules.map((m, i) => ({
      id: m.id, idx: String(i + 1).padStart(2, "0"), nav: m.nav || m.title,
      group: i === 0 ? "按优先级读源码" : null,
    })),
    { id: "p11", idx: "11", nav: "数据结构浏览器", group: "工具" },
    { id: "p12", idx: "12", nav: "参数手册", group: null },
    { id: "p13", idx: "13", nav: "术语表", group: null },
    { id: "p14", idx: "14", nav: "自检清单", group: null },
  ];

  function buildNav() {
    $("#nav").innerHTML = SECTIONS.map((s) => {
      const g = s.group ? `<div class="nav-group">${s.group}</div>` : "";
      return `${g}<a href="#${s.id}" data-id="${s.id}"><span class="idx">${s.idx}</span>${esc(s.nav)}</a>`;
    }).join("");
  }

  function activate(id) {
    if (!SECTIONS.some((s) => s.id === id)) id = "p0";
    $$("section.page").forEach((p) => p.classList.toggle("active", p.id === id));
    $$("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.id === id));
    const s = SECTIONS.find((x) => x.id === id);
    $("#crumb").innerHTML = `<b>${esc(s.nav)}</b>`;
    window.scrollTo(0, 0);
    requestAnimationFrame(() => window.scrollTo(0, 0));
    if (id === "m2") anim.reset();
    closeDrawer();
  }

  function fillPager(el, id) {
    const i = SECTIONS.findIndex((x) => x.id === id);
    const prev = SECTIONS[i - 1], next = SECTIONS[i + 1];
    el.innerHTML =
      (prev ? `<a href="#${prev.id}">← ${prev.idx} ${esc(prev.nav)}</a>` : "<span></span>") +
      (next ? `<a href="#${next.id}">${next.idx} ${esc(next.nav)} →</a>` : "<span></span>");
  }

  /* ---------------- 主题 ---------------- */
  function initTheme() {
    const qp = new URLSearchParams(location.search).get("theme");
    if (qp === "dark" || qp === "light") document.documentElement.dataset.theme = qp;
    const saved = qp || localStorage.getItem("nccl-theme");
    const dark = qp ? qp === "dark" : saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    updateThemeBtn();
    $("#themeBtn").onclick = () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("nccl-theme", next);
      updateThemeBtn();
    };
  }
  function updateThemeBtn() {
    const d = document.documentElement.dataset.theme === "dark";
    $("#themeBtn").textContent = d ? "◑ 浅色" : "◐ 深色";
  }

  /* ---------------- 抽屉 ---------------- */
  function closeDrawer() {
    $("#sidebar").classList.remove("open");
    $("#scrim").classList.remove("on");
  }
  function initDrawer() {
    $("#menuBtn").onclick = () => {
      $("#sidebar").classList.toggle("open");
      $("#scrim").classList.toggle("on");
    };
    $("#scrim").onclick = closeDrawer;
  }

  /* ---------------- 首页 ---------------- */
  function renderHome() {
    const m = D.meta;
    const fmt = (n) => n.toLocaleString("en-US");
    $("#p0").innerHTML = `
    <div class="hero">
      <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
        NCCL · 集合通信 · 源码导读 · ${esc(m.version)}
      </div>
      <h2>一次 AllReduce，<br>是怎么从一行 API 跑到 GPU 环上的？</h2>
      <p>这份报告面向「会 C/C++、操作系统、网络与 CUDA 基础，但没接触过 NCCL」的读者。不要求你改源码，只要求读完能在大脑里放一张图：调用 <code>ncclAllReduce</code> 之后，CPU 上谁把它翻译成什么、GPU 上哪个 kernel 在跑、数据在环上怎么换了 n 圈、网络和 NVSwitch 从哪里插进来。</p>
      <div class="meta-row">
        <span class="pill">release <b>${esc(m.version)}</b></span>
        <span class="pill">commit <b>${esc(m.head)}</b></span>
        <span class="pill"><b>${fmt(m.srcFiles)}</b> 个源文件 / <b>${fmt(m.srcLines)}</b> 行</span>
        <span class="pill"><b>${m.paramTotal}</b> 个参数定义</span>
        <span class="pill"><b>${m.stepCount}</b> 步主流程动画</span>
      </div>
    </div>

    <h3 class="sec">全景图 <span class="sub">点击任意方块，跳到讲它的那一节</span></h3>
    <div class="arch-wrap">${archSVG()}</div>
    <p class="arch-tip">绿色箭头 = 一次调用的主路径（API 入队 → 计划 → 启动 → kernel）；虚线 = 初始化、调优与 proxy 的辅助路径。</p>
    <p class="scroll-hint">← 图可左右滑动 →</p>

    <div class="cards">
      <div class="card"><div class="n">${m.moduleCount}</div><div class="l">模块章节</div><div class="d">按「架构 → 主流程 → 存储 → 协议栈 → 执行引擎 → 高性能 → 资源控制 → 运维 → 构建」排序。</div></div>
      <div class="card"><div class="n">${m.stepCount}<span style="font-size:13px;color:var(--ink-3)"> + ${m.fastStepCount} 快路径</span></div><div class="l">主流程步数</div><div class="d">可单步 / 自动播放；支持在「完整路径」与「小消息快路径」之间切换。</div></div>
      <div class="card"><div class="n">${m.paramCurated}</div><div class="l">策展参数</div><div class="d">从 ${m.paramTotal} 个定义里按「影响大 / 常调 / 易误解」选出；全量 ${m.allParamRows} 行可搜索。</div></div>
      <div class="card"><div class="n">${m.anchorCount}</div><div class="l">源码锚点</div><div class="d">行号由脚本按符号解析，内容里的每个引用都经过同一套解析器。</div></div>
    </div>

    <h3 class="sec">三种可信度，全文都标了</h3>
    <div class="legend">
      <span><span class="badge b-src">源码明确</span> 代码里能直接读到的行为</span>
      <span><span class="badge b-cmt">注释原话</span> 作者写在注释里的意图</span>
      <span><span class="badge b-inf">推断</span> 由结构推出，源码未明说</span>
      <span><span class="badge b-unk">未确认</span> 没找到，不编</span>
    </div>
    <div class="prose">
      <p>每条结论后面跟一个绿色小徽标，形如 <code>init.cc:1219</code>。点一下复制完整路径。行号不是手抄的：<code>tools/refs.py</code> 维护 ${m.anchorCount} 个符号锚点，<code>tools/build_data.py</code> 装配时逐个在源码里定位，找不到锚点直接构建失败。</p>
      <p><b>关于「宏和条件编译」</b>：NCCL 的设备代码高度依赖模板与宏。比如 <code>DEFINE_ncclDevKernel(...)</code> 会把「集合 × 规约 × 类型 × 算法 × 协议」展开成一个具体 kernel 符号；<code>NCCL_PARAM(BuffSize, "BUFFSIZE", -2)</code> 展开为静态缓存 + 读取函数，返回 <code>int64_t</code>；<code>#if CUDART_VERSION &gt;= 11080</code> 决定是否走 <code>cuLaunchKernelEx</code> 与 cluster 属性。07 节会逐个说明它们实际展开成什么。</p>
    </div>

    <h3 class="sec">数字里看这份代码</h3>
    <div class="mini-stat">
      <span>源码文件 <b>${fmt(m.srcFiles)}</b></span>
      <span>源码行 <b>${fmt(m.srcLines)}</b></span>
      <span>NCCL_PARAM <b>${m.paramMacro}</b></span>
      <span>DEFINE_NCCL_PARAM <b>${m.paramDefine}</b></span>
      <span>文档 env 小节 <b>${m.docHeadings}</b></span>
      <span>文档有但非参数宏 <b>${m.docOnly}</b></span>
      <span>代码直接读取 env <b>${m.envRefs}</b></span>
      <span>结构体 <b>${m.structCount}</b> / 字段 <b>${m.fieldCount}</b></span>
    </div>
    <div class="prose">
      <p>这几个数字本身就是结论：<b>参数系统有两代</b>（${m.paramMacro} 个老式宏 + ${m.paramDefine} 个新式注册项）；文档里 ${m.docHeadings} 个环境变量小节中，有 ${m.docOnly} 个<b>不是</b>由参数宏定义，而是被 <code>ncclGetEnv</code> 直接读取（如 <code>NCCL_ALGO</code>、<code>NCCL_IB_HCA</code>、<code>NCCL_SOCKET_IFNAME</code>）。所以「查参数」不能只看一种宏。</p>
    </div>

    <h3 class="sec">建议的读法</h3>
    <div class="prose">
      <ul>
        <li><b>第一遍（30 分钟）</b>：看完这页的图，走一遍 02 节的 18 步动画（再点一下「快路径」看 9 步版）。不要停、不要点引用，先建立「建群一次 / 调用每次 / 数据在 kernel 与 proxy 里」的时间感。</li>
        <li><b>第二遍（按需）</b>：报错或挂起 → 02+03+09；性能不对 → 04+07+08；只想理解代码结构 → 01+05+06；搞环境和排障 → 03+10。</li>
        <li><b>第三遍（动手时）</b>：打开 12 节参数手册，按「易误解」筛一遍。NCCL 的坑一半在参数语义：<code>-2</code> 是「自动」、环境变量能盖掉 <code>ncclConfig_t</code>、<code>NCCL_NET_GDR_LEVEL</code> 不是开关、<code>NCCL_ALGO</code> 不是参数宏。</li>
      </ul>
    </div>
    <div class="pager" id="pager"></div>
    <div class="footer">数据来源：本地仓库 <code>${esc(m.repo)}</code>，HEAD <code>${esc(m.head)}</code>（${esc(m.date)}）。生成脚本见 <code>course/nccl/tools/</code>：<code>scan.py</code>、<code>scan_structs.py</code>、<code>refs.py</code>、<code>build_data.py</code>。</div>
    `;
    fillPager($("#pager"), "p0");
  }

  /* ---------------- 全景架构图 ---------------- */
  function archSVG() {
    const n = (x, y, w, h, label, sub, mod) => `
      <g class="node" data-m="${mod}" data-name="${esc(label)}">
        <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="9"/>
        <text x="${x + w / 2}" y="${y + (sub ? h / 2 - 3 : h / 2 + 4)}" text-anchor="middle">${label}</text>
        ${sub ? `<text class="sub" x="${x + w / 2}" y="${y + h / 2 + 14}" text-anchor="middle">${sub}</text>` : ""}
      </g>`;
    return `
    <svg class="arch" viewBox="0 0 920 660" role="img" aria-label="NCCL 全景架构图">
      <defs>
        <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/>
        </marker>
        <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/>
        </marker>
      </defs>

      <rect class="zone" x="20" y="22" width="880" height="122" rx="14"/>
      <text class="zone-label" x="36" y="42">CPU · 你的进程（每个 rank 一份）· 控制面</text>
      <rect class="zone" x="20" y="166" width="880" height="118" rx="14"/>
      <text class="zone-label" x="36" y="186">CPU · 后台线程（按需创建，没有常驻 daemon）</text>
      <rect class="zone" x="20" y="306" width="880" height="142" rx="14"/>
      <text class="zone-label" x="36" y="326">GPU · 数据面（唯一在设备上跑的代码）</text>
      <rect class="zone" x="20" y="470" width="880" height="164" rx="14"/>
      <text class="zone-label" x="36" y="490">贯穿层 · 配置 / 连接 / 捷径 / 观测</text>

      ${n(40, 54, 176, 66, "ncclAllReduce 等 API", "collectives.cc · init.cc", "m5")}
      ${n(252, 54, 186, 66, "入队与计划", "group.cc · enqueue/*", "m5")}
      ${n(474, 54, 176, 66, "启动 kernel", "ncclLaunchKernel", "m7")}
      ${n(686, 54, 192, 66, "调优与拓扑", "graph/* · tuning/*", "m4")}

      ${n(40, 200, 180, 62, "bootstrap root", "初始化期换地址（一次性）", "m3")}
      ${n(252, 200, 180, 62, "proxy service 线程", "对端控制消息 · 轮询", "m6")}
      ${n(474, 200, 180, 62, "proxy progress 线程", "NIC / CE / NVLS 搬运", "m6")}
      ${n(686, 200, 192, 62, "异步 job / IB 线程", "非阻塞组、网卡事件", "m1")}

      ${n(40, 338, 232, 74, "ncclKernelMain", "1 block = 1 channel", "m7")}
      ${n(318, 338, 230, 74, "FIFO 环形缓冲区", "NCCL_STEPS=8 槽 · head/tail/flag", "m7")}
      ${n(596, 338, 268, 74, "Primitives / runRing", "LL · LL128 · SIMPLE", "m7")}

      ${n(40, 504, 182, 66, "参数系统", "NCCL_PARAM · 注册表 · .conf", "m3")}
      ${n(248, 504, 182, 66, "传输与连接", "P2P · SHM · NET · CollNet", "m6")}
      ${n(456, 504, 196, 66, "高性能路径", "NVLS · SHARP · symk · CE", "m8")}
      ${n(676, 504, 192, 66, "资源控制与观测", "channel/CTA/buffer · RAS", "m9")}

      <path class="arrow hot" d="M216 87 H248" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M438 87 H470" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M480 120 V 150 H 30 V 375 H 36" marker-end="url(#ahg)"/>
      <text class="alabel" x="42" y="160">cuLaunchKernelEx(grid = nChannels)</text>
      <path class="arrow hot" d="M272 375 H314" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M548 375 H592" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M564 262 V 300 H 440 V 334" marker-end="url(#ahg)"/>
      <text class="alabel" x="452" y="296">proxyProgress（仅 NET/CE/NVLS）</text>
      <path class="arrow" d="M220 231 H248" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <path class="arrow" d="M780 120 V 150 H 345 V 124" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <text class="alabel" x="600" y="146">algo/proto/通道数</text>
      <path class="arrow" d="M130 504 V 472" marker-end="url(#ah)" stroke-dasharray="4 3"/>
    </svg>`;
  }

  function initArch() {
    document.addEventListener("click", (e) => {
      const g = e.target.closest(".arch .node");
      if (!g) return;
      $$(".arch .node").forEach((x) => x.classList.remove("sel"));
      g.classList.add("sel");
      const m = g.dataset.m;
      if (m) location.hash = "#" + m;
    });
    const homeCrumb = $("#crumb").innerHTML;
    document.addEventListener("mouseover", (e) => {
      const g = e.target.closest && e.target.closest(".arch .node");
      if (!g) return;
      const s = SECTIONS.find((x) => x.id === g.dataset.m);
      if (s) $("#crumb").innerHTML = `<b>${esc(g.dataset.name)}</b> · 见 ${s.idx} ${esc(s.nav)}`;
    });
    document.addEventListener("mouseout", (e) => {
      if (!(e.target.closest && e.target.closest(".arch"))) return;
      $("#crumb").innerHTML = homeCrumb;
    });
  }

  /* ---------------- 模块页 ---------------- */
  function renderModules() {
    D.modules.forEach((m) => {
      const host = document.getElementById(m.id);
      if (!host) return;
      host.innerHTML = `
      <div class="hero">
        <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
          ${m.id.toUpperCase()} · ${esc(m.tag)}
        </div>
        <h2>${m.title}</h2>
        <p>${m.lead}</p>
      </div>

      <div class="analogy"><div class="k">生活化类比</div><p>${m.analogy}</p></div>
      <div class="lead-box"><div class="k">技术定义</div><p>${m.def}</p></div>

      <h3 class="sec">作用是什么 <span class="sub">why it exists</span></h3>
      <div class="prose">${m.purpose.map(block).join("")}</div>

      ${m.id === "m2" ? flowAnimHTML() : ""}
      ${m.svg ? svgFor(m.svg) : ""}

      <h3 class="sec">关键文件、结构体与函数 <span class="sub">where to read</span></h3>
      <ul class="files">
        ${m.files.map((f) => `<li>${refBadge(f.loc)}<span class="w">${f.what}</span></li>`).join("")}
      </ul>

      <h3 class="sec">关键参数与默认值 <span class="sub">what to tune</span></h3>
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>参数</th><th>默认值</th><th>为什么重要</th><th>位置</th></tr></thead>
        <tbody>${m.params.map((p) =>
          `<tr><td><code>${esc(p.name)}</code></td><td><code style="color:var(--ok)">${esc(p.default)}</code></td><td>${p.note}</td><td>${refBadge(p.loc)}</td></tr>`
        ).join("")}</tbody>
      </table></div>

      <h3 class="sec">调用链 / 数据流 <span class="sub">in → process → out</span></h3>
      <div class="prose"><ul>${m.flow.map((f, i) => `<li><b>${i + 1}.</b> ${f}</li>`).join("")}</ul></div>

      <h3 class="sec">为什么这样设计 <span class="sub">motivation</span></h3>
      <div class="prose">${m.why.map(block).join("")}</div>

      <h3 class="sec">常见误区 <span class="sub">common traps</span></h3>
      <div class="pit">
        ${m.pitfalls.map((p) => `<div class="row">
          <div class="wrong"><span class="lab">误区</span>${p.wrong}</div>
          <div class="right"><span class="lab">实际</span>${p.right}${p.loc ? "<br>" + refBadge(p.loc) : ""}</div>
        </div>`).join("")}
      </div>
      <div class="pager" id="pager-${m.id}"></div>
      `;
      fillPager($("#pager-" + m.id), m.id);
    });
  }

  /* ---------------- 模块内 SVG 图 ---------------- */
  function lifelines(actors, y1, y2, step, x0) {
    return actors.map((a, i) => {
      const x = x0 + i * step;
      return `<text class="actor" x="${x}" y="22" text-anchor="middle">${a}</text>
              <line x1="${x}" y1="32" x2="${x}" y2="${y2}" stroke-dasharray="3 3"/>`;
    }).join("");
  }

  function svgFor(kind) {
    if (kind === "init") {
      const actors = ["rank r", "bootstrap", "root(rank0)", "topo/tuning", "proxy/NIC", "GPU"];
      const xs = actors.map((_, i) => 70 + i * 150);
      const row = (y, from, to, label, hot = true) => {
        const x1 = xs[from], x2 = xs[to];
        const dir = x2 >= x1 ? 1 : -1;
        return `<path class="${hot ? "hot" : ""}" d="M${x1} ${y} H${x2 - dir * 4}" marker-end="url(#${hot ? "ahg" : "ah"})"/>
                <text x="${Math.min(x1, x2) + 6}" y="${y - 5}">${label}</text>`;
      };
      return `
      <h3 class="sec">初始化时序图 <span class="sub">建群阶段（一次）</span></h3>
      <div class="seq"><svg viewBox="0 0 900 372">
        <defs>
          <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/></marker>
          <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        </defs>
        ${lifelines(actors, 32, 356, 150, 70)}
        ${row(58, 0, 1, "1 ncclGetUniqueId → bootstrapGetUniqueId")}
        ${row(86, 1, 2, "2 bootstrapCreateRoot（root 线程监听）")}
        ${row(114, 0, 1, "3 bootstrapInit：报到 + extInfo")}
        ${row(142, 2, 0, "4 ringAllInfo：全体地址表", false)}
        ${row(170, 0, 1, "5 bootstrapAllGather(peerInfo)")}
        ${row(200, 0, 3, "6 ncclTopoGetSystem → ComputePaths → 图搜索", false)}
        ${row(230, 0, 3, "7 AllGather3 + tuning 上下文", false)}
        ${row(260, 0, 4, "8 ncclTransportP2pSetup（交换 256B connect）")}
        ${row(288, 4, 3, "9 P2P/SHM/NET connect（500ms 控制消息）", false)}
        ${row(316, 0, 5, "10 devCommSetup：把 devComm 拷到 GPU")}
      </svg></div>
      <p class="path-hint">对应 02 节动画第 1–12 步与 03 节流程。图中 bootstrap 与 root 的交互是「报到 + 广播」两轮的简化画法。</p>`;
    }
    if (kind === "proxy") {
      const actors = ["GPU kernel", "FIFO(发送侧)", "proxy progress", "网卡/NIC", "对端 GPU FIFO"];
      const xs = actors.map((_, i) => 70 + i * 175);
      return `
      <h3 class="sec">NET 路径时序图 <span class="sub">proxy 线程把 FIFO 翻译成网络</span></h3>
      <div class="seq"><svg viewBox="0 0 880 300">
        <defs>
          <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/></marker>
          <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        </defs>
        ${lifelines(actors, 32, 286, 175, 70)}
        <path class="hot" d="M70 62 H170" marker-end="url(#ahg)"/><text x="76" y="56">directSend：写数据 + flag，推进 head</text>
        <path class="hot" d="M245 94 H268" marker-end="url(#ahg)"/><text x="252" y="88">progress 轮询发现 tail 落后</text>
        <path class="hot" d="M445 126 H598" marker-end="url(#ahg)"/><text x="452" y="120">isend(chunkSize)</text>
        <path class="hot" d="M620 160 H795" marker-end="url(#ahg)"/><text x="626" y="154">RDMA 写对端 FIFO</text>
        <path class="hot" d="M795 196 H620" marker-end="url(#ahg)"/><text x="632" y="190">完成/标志回执</text>
        <path class="hot" d="M445 230 H268" marker-end="url(#ahg)"/><text x="270" y="224">tail 前移，槽位回收</text>
      </svg></div>
      <p class="path-hint">P2P/SHM 路径没有中间的 proxy 两列：kernel 直接读写映射后的对端 FIFO。网络方向相反时，recv 侧 proxy 预先投 irecv。</p>`;
    }
    if (kind === "ring") {
      return `
      <h3 class="sec">Ring AllReduce 数据流图 <span class="sub">n=4 时每个 chunk 走的两段路</span></h3>
      <svg class="arch" viewBox="0 0 860 290" style="min-width:520px">
        <defs>
          <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/></marker>
          <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        </defs>
        <text x="20" y="24" fill="var(--ink-2)" font-size="12">四个 GPU 各持 1/4 数据；箭头方向 = next（顺时针）。每一拍：收上一家的块 → 与本地规约 → 发给下一家。</text>
        ${[[120, 90, "GPU0"], [340, 90, "GPU1"], [340, 210, "GPU2"], [120, 210, "GPU3"]].map(([x, y, l]) =>
          `<g class="node"><rect x="${x - 48}" y="${y - 24}" width="96" height="48" rx="10"/><text x="${x}" y="${y + 4}" text-anchor="middle">${l}</text></g>`).join("")}
        <path class="arrow hot" d="M170 84 H288" marker-end="url(#ahg)"/>
        <path class="arrow hot" d="M340 118 V 182" marker-end="url(#ahg)"/>
        <path class="arrow hot" d="M290 210 H172" marker-end="url(#ahg)"/>
        <path class="arrow hot" d="M120 182 V 118" marker-end="url(#ahg)"/>
        <text x="420" y="80" fill="var(--ink-2)" font-size="12">阶段 A（n-1 拍）：reduce-scatter</text>
        <text x="420" y="100" fill="var(--ink-3)" font-size="11.5">directSend → 循环 directRecvReduceDirectSend →</text>
        <text x="420" y="118" fill="var(--ink-3)" font-size="11.5">directRecvReduceCopyDirectSend(postOp=true)</text>
        <text x="420" y="150" fill="var(--ink-2)" font-size="12">阶段 B（n-1 拍）：all-gather</text>
        <text x="420" y="170" fill="var(--ink-3)" font-size="11.5">循环 directRecvCopyDirectSend →</text>
        <text x="420" y="188" fill="var(--ink-3)" font-size="11.5">directRecv（收本地最终块）</text>
        <text x="420" y="222" fill="var(--ink-3)" font-size="11.5">每个原语内部：waitPeer 轮询 flag，</text>
        <text x="420" y="240" fill="var(--ink-3)" font-size="11.5">写入/读取 FIFO 的 8 个槽。</text>
      </svg>`;
    }
    if (kind === "flow") {
      return `
      <h3 class="sec">阶段总览 <span class="sub">18 步 = 建群 12 步 + 调用 6 步</span></h3>
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>阶段</th><th>步号</th><th>谁在动</th><th>产物</th></tr></thead>
        <tbody>
          <tr><td>建群</td><td>1–4</td><td>rank0 / bootstrap / init job</td><td>ncclComm 壳（已拷入 128 字节 uniqueId）</td></tr>
          <tr><td>报到</td><td>5–6</td><td>bootstrap 线程</td><td>peerInfo[]（全员身份）</td></tr>
          <tr><td>拓扑</td><td>7–9</td><td>init 线程 + 调优代价模型</td><td>topo、graphs[]、tuningContext</td></tr>
          <tr><td>连接</td><td>10–12</td><td>init 线程 + proxy 线程 + GPU 内存</td><td>channels[]、devComm</td></tr>
          <tr><td>入队</td><td>13</td><td>用户线程</td><td>ncclTaskColl</td></tr>
          <tr><td>计划</td><td>14–15</td><td>用户线程（group 结束）</td><td>ncclKernelPlan + work + proxyOp</td></tr>
          <tr><td>启动</td><td>16</td><td>用户线程 → GPU</td><td>grid=(nChannels,1,1) kernel</td></tr>
          <tr><td>执行</td><td>17</td><td>GPU blocks</td><td>环上数据搬运与规约</td></tr>
          <tr><td>收尾</td><td>18</td><td>stream 顺序 + proxy</td><td>结果 + 可复用的资源</td></tr>
        </tbody>
      </table></div>`;
    }
    return "";
  }

  /* ---------------- 主流程动画 ---------------- */
  function flowAnimHTML() {
    return `
    <h3 class="sec">分步动画 <span class="sub">完整路径 ${D.meta.stepCount} 步 · 小消息快路径 ${D.meta.fastStepCount} 步</span></h3>
    <div class="anim" id="anim">
      <div class="anim-head">
        <div class="t">第 <b id="aCur">1</b> / <b id="aTot">${D.meta.stepCount}</b> 步 · <span id="aPhase">建群</span></div>
        <div class="seg" id="aPath">
          <button data-path="normal" class="on">完整路径（大消息/多机）</button>
          <button data-path="fast">快路径（小消息 LL）</button>
        </div>
        <div class="seg" id="aSpeed">
          <button data-speed="slow" class="on">慢</button>
          <button data-speed="fast">快</button>
        </div>
      </div>
      <div class="track">
        <div class="rail"></div>
        <div class="rail-fill" id="aFill" style="width:0%"></div>
        <div class="dots" id="aDots"></div>
      </div>
      <div class="phase-row" id="aPhases"></div>
      <div class="step-card" id="aCard"></div>
      <div class="anim-foot">
        <button class="btn" id="aPrev">← 上一步</button>
        <button class="btn primary" id="aPlay">▶ 自动播放</button>
        <button class="btn" id="aNext">下一步 →</button>
        <span class="sp"></span>
        <button class="btn" id="aReset">重置</button>
      </div>
      <p style="font-size:12px;color:var(--ink-3);margin:8px 0 0">「完整路径」：建群 12 步 + 每次调用 6 步，适合从零建立心智模型。「快路径」：假设 communicator 已建好，只看小消息、LL 协议、无网络时一次调用的 9 步。两套步号都从 1 开始。</p>
    </div>`;
  }

  const anim = {
    i: 0, timer: null, playing: false, path: "normal", speed: "slow",
    get list() { return this.path === "fast" ? D.fastSteps : D.steps; },
    reset() { this.stop(); this.i = 0; this.render(); },
    stop() { this.playing = false; clearInterval(this.timer); this.timer = null; const b = $("#aPlay"); if (b) b.textContent = "▶ 自动播放"; },
    render() {
      const dots = $("#aDots");
      if (!dots) return;
      const all = this.list;
      if (this.i > all.length - 1) this.i = all.length - 1;
      dots.innerHTML = all.map((s, idx) =>
        `<div class="dot ${s.fast ? "fast" : ""}" data-i="${idx}" title="${esc(s.title)}">${s.n}</div>`).join("");
      const phases = [...new Set(all.map((s) => s.phase))];
      const s = all[this.i];
      $("#aTot").textContent = all.length;
      $("#aPhases").innerHTML = phases.map((p) => `<span class="phase ${s && s.phase === p ? "on" : ""}">${esc(p)}</span>`).join("");
      $("#aCard").innerHTML = `
        <div class="h">
          <span class="no">${s.n}</span>
          <span class="actor">${esc(s.actor)}</span>
          ${s.fast ? `<span class="fast-tag">关键步</span>` : ""}
          <h5>${esc(s.title)}</h5>
        </div>
        <div class="io">${esc(s.io)}</div>
        <div class="why">${s.why}</div>
        ${s.fastNote ? `<div class="note infer" style="margin:10px 0 0"><span class="tag">要点</span>${s.fastNote}</div>` : ""}
        <div class="fl">源码：${refBadge(s.loc)}</div>`;
      $$("#aDots .dot").forEach((d, idx) => {
        d.classList.toggle("cur", idx === this.i);
        d.classList.toggle("done", idx < this.i);
      });
      $("#aCur").textContent = s.n;
      $("#aPhase").textContent = s.phase;
      $("#aFill").style.width = all.length > 1 ? ((this.i) / (all.length - 1)) * 100 + "%" : "0%";
      $("#aPrev").disabled = this.i === 0;
      $("#aNext").disabled = this.i >= all.length - 1;
    },
    next() { if (this.i < this.list.length - 1) { this.i++; this.render(); } else this.stop(); },
    prev() { if (this.i > 0) { this.i--; this.render(); } },
    play() {
      if (this.playing) { this.stop(); return; }
      this.playing = true;
      $("#aPlay").textContent = "⏸ 暂停";
      const tick = () => { this.next(); if (this.i >= this.list.length - 1) this.stop(); };
      this.timer = setInterval(tick, this.speed === "fast" ? 900 : 2600);
    },
  };

  function initAnim() {
    const q = new URLSearchParams(location.search);
    if (q.get("path") === "fast") anim.path = "fast";
    document.addEventListener("click", (e) => {
      const t = e.target;
      if (t.id === "aNext") anim.next();
      else if (t.id === "aPrev") anim.prev();
      else if (t.id === "aPlay") anim.play();
      else if (t.id === "aReset") { anim.stop(); anim.i = 0; anim.render(); }
      else if (t.closest && t.closest("#aPath button")) {
        $$("#aPath button").forEach((b) => b.classList.toggle("on", b === t));
        anim.path = t.dataset.path;
        anim.stop(); anim.i = 0; anim.render();
      } else if (t.closest && t.closest("#aSpeed button")) {
        $$("#aSpeed button").forEach((b) => b.classList.toggle("on", b === t));
        anim.speed = t.dataset.speed;
        if (anim.playing) { anim.stop(); anim.play(); }
      } else if (t.classList && t.classList.contains("dot")) {
        anim.i = +t.dataset.i;
        anim.render();
      }
    });
    if (q.get("path") === "fast") {
      $$("#aPath button").forEach((b) => b.classList.toggle("on", b.dataset.path === "fast"));
    }
  }

  /* ---------------- 数据结构浏览器 ---------------- */
  const st = { sel: 0, q: "" };
  function renderStructs() {
    const host = $("#p11");
    host.innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">DATA STRUCTURES</div>
      <h2>${D.structs.length} 个结构体，${D.meta.fieldCount} 个字段，装下整个 communicator</h2>
      <p>只列与「任务怎么变成工作」「连接怎么被描述」直接相关的结构体。字段名、类型、行号由 <code>tools/scan_structs.py</code> 从源码解析，不是手抄；点行号复制路径。</p>
    </div>
    <div class="split">
      <div class="tlist" id="sList"></div>
      <div>
        <div class="toolbar"><input type="search" id="sQ" placeholder="在字段名与类型里搜索，例如 channel / devPeers / kernelFn"></div>
        <div id="sBody"></div>
      </div>
    </div>`;
    const list = $("#sList");
    list.innerHTML = D.structs.map((s, i) =>
      `<button data-i="${i}" class="${i === 0 ? "on" : ""}">${esc(s.type)}<small>${s.fields.length} fields</small></button>`).join("");
    list.onclick = (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      st.sel = +b.dataset.i;
      $$("#sList button").forEach((x) => x.classList.toggle("on", x === b));
      drawStruct();
    };
    $("#sQ").oninput = (e) => { st.q = e.target.value.trim().toLowerCase(); drawStruct(); };
    drawStruct();
  }

  function drawStruct() {
    const s = D.structs[st.sel];
    const q = st.q;
    const rows = s.fields.filter((f) => !q || f.name.toLowerCase().includes(q) || f.type.toLowerCase().includes(q));
    const base = s.loc.split(":")[0];
    $("#sBody").innerHTML = `
      <div class="pcard">
        <div class="top"><span class="nm">struct ${esc(s.type)}</span><span class="cp">${refBadge(s.loc)}</span></div>
        <div class="x">${s.note}</div>
        ${s.hl && s.hl.length ? `<div class="hl-fields">${s.hl.map((h) => `<code>${esc(h)}</code>`).join("")}</div>` : ""}
      </div>
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>字段</th><th>类型</th><th>行号</th></tr></thead>
        <tbody>${rows.map((f) =>
          `<tr><td><code>${esc(f.name)}</code></td><td style="font-family:var(--mono);font-size:11.8px">${esc(f.type)}</td><td>${refBadge(base + ":" + f.line)}</td></tr>`
        ).join("") || `<tr><td colspan="3"><div class="empty">没有匹配的字段</div></td></tr>`}</tbody>
      </table></div>
      <p style="font-size:12.4px;color:var(--ink-3)">共 ${s.fields.length} 个字段，按源码顺序。高亮标签为阅读该结构体时最值得先看的字段。</p>`;
  }

  /* ---------------- 参数手册 ---------------- */
  const ps = { q: "", c: "all", trap: false, sort: "impact" };
  function renderParams() {
    const comps = D.cats;
    $("#p12").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">PARAMETERS</div>
      <h2>${D.params.length} 个值得看的参数，和 ${D.allParams.length} 行能查的清单</h2>
      <p>上方是策展表：按「影响大 / 常调 / 易误解」打分。下方是全量清单：脚本从源码与文档里抓出的全部 NCCL_* 键（含参数宏、文档项、代码直接读取项），带默认值与位置。</p>
    </div>

    <h3 class="sec">筛选标准 <span class="sub">为什么是这些，不是全部</span></h3>
    <div class="tbl-wrap"><table class="tbl">
      <thead><tr><th>标准</th><th>含义</th></tr></thead>
      <tbody>${D.criteria.map((c) => `<tr><td>${c.k}</td><td>${c.x}</td></tr>`).join("")}</tbody>
    </table></div>

    <div class="toolbar">
      <input type="search" id="pQ" placeholder="搜索参数名、说明或类别，例如 BUFFSIZE / NVLS / IB / 缓冲">
      <select id="pC"><option value="all">全部类别</option>${comps.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select>
      <select id="pS">
        <option value="impact">按影响大排序</option>
        <option value="freq">按常调排序</option>
        <option value="name">按名称排序</option>
      </select>
      <span class="cnt" id="pCnt"></span>
    </div>
    <div class="chips">
      <span class="chip" id="pTrap">只看易误解（${D.params.filter((p) => p.T).length}）</span>
    </div>
    <div id="pBody"></div>

    <h3 class="sec">全部 NCCL_* 键 <span class="sub">${D.allParams.length} 行 · 脚本生成 · 可搜索</span></h3>
    <p style="font-size:12.6px;color:var(--ink-3);margin-top:0">来源三类：<b>参数宏</b>（<code>NCCL_PARAM</code> / <code>DEFINE_NCCL_PARAM</code>，${D.meta.paramTotal} 个）、<b>文档项</b>（文档有但非参数宏，${D.meta.docOnly} 个）、<b>代码引用/代码直接读取</b>（源码里以字面量出现的键）。</p>
    <div class="toolbar">
      <input type="search" id="apQ" placeholder="搜索全部键，例如 ALGO / conf / IB_ / MNNVL / socket">
      <select id="apC">
        <option value="all">全部来源</option>
        <option value="参数宏">参数宏</option>
        <option value="文档项 / ncclGetEnv">文档项 / ncclGetEnv</option>
        <option value="代码引用">代码引用</option>
      </select>
      <span class="cnt" id="apCnt"></span>
    </div>
    <div id="apBody"></div>`;

    $("#pQ").oninput = (e) => { ps.q = e.target.value.trim().toLowerCase(); drawParams(); };
    $("#pC").onchange = (e) => { ps.c = e.target.value; drawParams(); };
    $("#pS").onchange = (e) => { ps.sort = e.target.value; drawParams(); };
    $("#pTrap").onclick = () => {
      ps.trap = !ps.trap;
      $("#pTrap").classList.toggle("on", ps.trap);
      drawParams();
    };
    $("#apQ").oninput = () => drawAll();
    $("#apC").onchange = () => drawAll();
    drawParams(); drawAll();
  }

  function drawParams() {
    let list = D.params.filter((p) => {
      if (ps.c !== "all" && p.c !== ps.c) return false;
      if (ps.trap && !p.T) return false;
      if (ps.q && !(p.n + p.x + p.c + p.d).toLowerCase().includes(ps.q)) return false;
      return true;
    });
    list = list.slice().sort((a, b) =>
      ps.sort === "name" ? a.n.localeCompare(b.n) : b[ps.sort === "impact" ? "I" : "F"] - a[ps.sort === "impact" ? "I" : "F"] || a.n.localeCompare(b.n));
    $("#pCnt").textContent = `${list.length} / ${D.params.length}`;
    $("#pBody").innerHTML = list.map((p) => `<div class="pcard">
        <div class="top">
          <span class="nm">${esc(p.n)}</span>
          <span class="dv">${esc(p.d)}</span>
          <span class="cp">${esc(p.c)}</span>
        </div>
        <div class="x">${p.x}</div>
        <div class="scores">
          <span class="sc ${p.I === 3 ? "hi" : ""}">影响 ${p.I}/3</span>
          <span class="sc">常调 ${p.F}/3</span>
          ${p.T ? `<span class="sc trap">易误解</span>` : ""}
          <span class="sp" style="flex:1"></span>
          ${refBadge(p.loc)}
        </div>
      </div>`).join("") || `<div class="empty">没有符合条件的参数</div>`;
  }

  function drawAll() {
    const q = $("#apQ").value.trim().toLowerCase();
    const c = $("#apC").value;
    const list = D.allParams.filter((p) => {
      if (c !== "all" && p.c !== c) return false;
      if (q && !(p.n + " " + p.d + " " + p.c + " " + (p.sum || "")).toLowerCase().includes(q)) return false;
      return true;
    });
    $("#apCnt").textContent = `${list.length} / ${D.allParams.length}`;
    const rows = list.map((p) => `<tr>
      <td><code>${esc(p.n)}</code></td>
      <td style="font-family:var(--mono);font-size:11.6px;color:var(--ok)">${esc(p.d)}</td>
      <td style="font-size:11.6px;color:var(--ink-3)">${esc(p.kind)}${p.documented ? ' · <span style="color:var(--accent-ink)">文档有</span>' : ""}</td>
      <td>${refBadge(p.loc)}</td></tr>`).join("");
    $("#apBody").innerHTML = `<div class="tbl-wrap"><table class="tbl">
      <thead><tr><th>键</th><th>默认值 / 表达式</th><th>来源</th><th>位置（定义或首次引用）</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="4"><div class="empty">没有匹配</div></td></tr>`}</tbody></table></div>`;
  }

  /* ---------------- 术语表 ---------------- */
  function renderGlossary() {
    $("#p13").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">GLOSSARY</div>
      <h2>术语表：${D.glossary.length} 个词，先把词对上再谈机制</h2>
      <p>统一「英文 → 中文 → 一句话解释」。正文首次出现的术语都在这里，特别注意 <b>channel</b>（NCCL 内部的并行单位）与 <b>CUDA stream</b>、<b>protocol</b>（LL/LL128/SIMPLE）与 <b>transport</b>（P2P/SHM/NET/CollNet）两组容易混的概念。</p>
    </div>
    <div class="toolbar"><input type="search" id="glQ" placeholder="搜索术语，例如 channel / FIFO / LL / proxy"></div>
    <div class="gloss" id="glBody"></div>`;
    const draw = () => {
      const q = $("#glQ").value.trim().toLowerCase();
      const list = D.glossary.filter((g) => !q || (g.en + g.cn + g.x).toLowerCase().includes(q));
      $("#glBody").innerHTML = list.map((g) =>
        `<div class="gcard"><div class="en">${esc(g.en)}</div><div class="cn">${esc(g.cn)}</div><div class="x">${g.x}</div></div>`
      ).join("") || `<div class="empty">没有匹配的术语</div>`;
    };
    $("#glQ").oninput = draw;
    draw();
  }

  /* ---------------- 自检清单 ---------------- */
  function renderChecklist() {
    const cls = { 源码支撑: "b-src", 注释说明: "b-cmt", 推断: "b-inf", 未确认: "b-unk" };
    const count = (k) => D.checklist.filter((i) => i.c === k).length;
    const m = D.meta;
    $("#p14").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">SELF CHECK</div>
      <h2>自检清单：${D.checklist.length} 条结论，逐条标可信度</h2>
      <p>全部「结论级」说法都在下面，可逐条去核。标「未确认」的就是没找到证据的，请不要当事实用；标「推断」的是结构合理但源码未明说。</p>
    </div>
    <div class="cards">
      <div class="card"><div class="n" style="color:var(--ok)">${count("源码支撑")}</div><div class="l">源码支撑</div><div class="d">能指到具体代码行为</div></div>
      <div class="card"><div class="n" style="color:var(--accent)">${count("注释说明")}</div><div class="l">注释说明</div><div class="d">作者写在注释里的意图</div></div>
      <div class="card"><div class="n" style="color:var(--infer)">${count("推断")}</div><div class="l">推断</div><div class="d">结构合理但源码未明说</div></div>
      <div class="card"><div class="n" style="color:var(--warn)">${count("未确认")}</div><div class="l">未确认</div><div class="d">没找到，不编</div></div>
    </div>
    <div class="toolbar"><input type="search" id="ckQ" placeholder="搜索结论或说明，例如 conf / setenv / 128"></div>
    <div id="ckBody"></div>
    <h3 class="sec">这份报告是怎么生成的</h3>
    <div class="prose">
      <ul>
        <li><code>tools/scan.py</code>：扫 <code>src/</code> 下 .c/.cc/.h/.cu/.cuh 文件，解析 <code>NCCL_PARAM</code> 与 <code>DEFINE_NCCL_PARAM</code> 的定义、默认值、标志位与文档覆盖，生成 <code>data/params.raw.json</code>；解析 <code>docs/userguide/source/env.rst</code> 的 ${m.docHeadings} 个 NCCL_* 小节，并收集源码中所有 <code>"NCCL_*"</code> 字面量引用，生成 <code>data/env_docs.json</code>、<code>data/env_refs.json</code>。</li>
        <li><code>tools/scan_structs.py</code>：解析 ${m.structCount} 个核心结构体的 ${m.fieldCount} 个字段（名字/类型/行号），生成 <code>data/structs.raw.json</code>。</li>
        <li><code>tools/refs.py</code>：${m.anchorCount} 个符号锚点，把正文里的 <code>{@符号}</code> 解析为 <code>文件:行号</code>；锚点找不到构建失败。</li>
        <li><code>tools/build_data.py</code>：把人工讲解（<code>content_*.py</code>）与脚本事实装配为 <code>assets/data.js</code> 与 <code>data/facts.json</code>，所有 loc 都经同一解析器。</li>
      </ul>
      <p><b>页面里的行号是构建时从源码读出来的。</b>你 clone 的版本不同行号会漂移，但符号名与文件路径仍然有效；重新运行 <code>python3 tools/build_data.py</code> 即可刷新。</p>
    </div>`;
    const draw = () => {
      const q = $("#ckQ").value.trim().toLowerCase();
      const list = D.checklist.filter((i) => !q || (i.i + i.n + i.loc + i.c).toLowerCase().includes(q));
      $("#ckBody").innerHTML = `<div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>结论</th><th>可信度</th><th>依据</th><th>说明</th></tr></thead>
        <tbody>${list.map((i) => `<tr>
          <td>${i.i}</td>
          <td><span class="badge ${cls[i.c] || "b-unk"}">${esc(i.c)}</span></td>
          <td style="font-family:var(--mono);font-size:11.6px">${esc(i.loc)}</td>
          <td>${i.n}</td></tr>`).join("") || `<tr><td colspan="4"><div class="empty">没有匹配</div></td></tr>`}</tbody>
      </table></div>`;
    };
    $("#ckQ").oninput = draw;
    draw();
  }

  /* ---------------- 启动 ---------------- */
  function boot() {
    buildNav();
    initTheme();
    initDrawer();
    renderHome();
    renderModules();
    renderStructs();
    renderParams();
    renderGlossary();
    renderChecklist();
    initAnim();
    initArch();
    anim.render();
    window.addEventListener("hashchange", () => activate(location.hash.slice(1) || "p0"));
    activate(location.hash.slice(1) || "p0");
  }

  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", boot) : boot();
})();
