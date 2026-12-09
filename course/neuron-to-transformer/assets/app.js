/* ============================================================
   从神经元到 Transformer · 渲染与交互
   数据全部来自 assets/data.js（tools/build_data.py 生成，
   行号经 refs.py 构建期校验，演示数值经 verify_demos.py 运行验证）
   ============================================================ */
(function () {
  const D = window.N2T;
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
    return `<a class="ref" href="javascript:void(0)" data-full="${esc(loc)}" title="${esc(loc)}（点击复制路径）">${esc(p)}${line ? ":" + esc(line) : ""}</a>`;
  }
  function refBadges(loc) {
    if (!loc) return "";
    return String(loc).split(" · ").map(refBadge).join(" ");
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
  const NOTE_LABEL = { src: "源码明确", comment: "注释原话", infer: "推断", warn: "注意" };
  function block(b) {
    switch (b.t) {
      case "p": return `<p>${b.x}</p>`;
      case "h": return `<h4 class="mini">${b.x}</h4>`;
      case "ul": return `<ul>${b.x.map((i) => `<li>${i}</li>`).join("")}</ul>`;
      case "note": return `<div class="note ${b.kind}"><span class="tag">${NOTE_LABEL[b.kind] || b.kind}</span>${b.x}</div>`;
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
    { id: "m1", idx: "01", nav: "演进主线：三次偷懒", group: "主线" },
    { id: "m2", idx: "02", nav: "主流程：14 步动画", group: null },
    { id: "m3", idx: "03", nav: "引擎：Value 账本", group: "逐模块" },
    { id: "m4", idx: "04", nav: "神经元与 MLP", group: null },
    { id: "m5", idx: "05", nav: "CNN：手写卷积", group: null },
    { id: "m6", idx: "06", nav: "衔接 Transformer", group: null },
    { id: "m7", idx: "07", nav: "训练与运维入口", group: null },
    { id: "p8", idx: "08", nav: "数据结构浏览器", group: "工具" },
    { id: "p9", idx: "09", nav: "参数手册", group: null },
    { id: "p10", idx: "10", nav: "CNN 层形状表", group: null },
    { id: "p11", idx: "11", nav: "术语表", group: null },
    { id: "p12", idx: "12", nav: "自检清单", group: null },
  ];

  function buildNav() {
    $("#nav").innerHTML = SECTIONS.map((s) => {
      const g = s.group ? `<div class="nav-group">${s.group}</div>` : "";
      return `${g}<a href="#${s.id}" data-id="${s.id}"><span class="idx">${s.idx}</span>${s.nav}</a>`;
    }).join("");
  }

  function activate(id) {
    if (!SECTIONS.some((s) => s.id === id)) id = "p0";
    $$("section.page").forEach((p) => p.classList.toggle("active", p.id === id));
    $$("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.id === id));
    const s = SECTIONS.find((x) => x.id === id);
    $("#crumb").innerHTML = `<b>${s.nav}</b>`;
    window.scrollTo(0, 0);
    requestAnimationFrame(() => window.scrollTo(0, 0));
    if (id === "m2") anim.reset();
    closeDrawer();
    const pager = $("#pager");
    if (pager && id === "p0") fillPager(pager, id);
  }

  function fillPager(el, id) {
    if (!el) return;
    const i = SECTIONS.findIndex((x) => x.id === id);
    const prev = SECTIONS[i - 1], next = SECTIONS[i + 1];
    el.innerHTML =
      (prev ? `<a href="#${prev.id}">← ${prev.idx} ${prev.nav}</a>` : "<span></span>") +
      (next ? `<a href="#${next.id}">${next.idx} ${next.nav} →</a>` : "<span></span>");
  }

  /* ---------------- 主题 ---------------- */
  function initTheme() {
    const qp = new URLSearchParams(location.search).get("theme");
    if (qp === "dark" || qp === "light") document.documentElement.dataset.theme = qp;
    const saved = qp || localStorage.getItem("n2t-theme");
    const dark = qp ? qp === "dark" : saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    updateThemeBtn();
    $("#themeBtn").onclick = () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("n2t-theme", next);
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
    $("#p0").innerHTML = `
    <div class="hero">
      <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
        micrograd × cnn-explainer × nanoGPT · 概念演进 + 源码对照
      </div>
      <h2>从神经元到 Transformer：<br>一部 70 年的「偷懒史」</h2>
      <p>这份报告面向「会 C 和 Linux 命令行，但没接触过<b>反向传播、卷积、注意力机制、张量运算</b>」的读者。神经网络 70 年的演进不是越来越玄，而是三次针对瓶颈的架构偷懒：神经元解决「怎么算」，反向传播解决「怎么学」，CNN 用权重共享解决「图像参数太多」，Transformer 用动态连接解决「远距离依赖够不着」。我们用三个能在你笔记本上跑的小仓库把这条路走一遍：<b>micrograd 94 行</b>看懂学习的全部数学，<b>cnn-explainer 486 行手写 JS</b> 看懂卷积的每一格，最后借 <b>nanoGPT</b> 衔接 Transformer——站内已有它的 330 行完整源码课，本课只补它前面缺的那段路。</p>
      <div class="meta-row">
        <span class="pill">micrograd <b>${esc(m.mgCommit)}</b> · ${esc(m.mgDate)}</span>
        <span class="pill">cnn-explainer <b>${esc(m.ceCommit)}</b> · ${esc(m.ceDate)}</span>
        <span class="pill">nanoGPT <b>${esc(m.ngCommit)}</b> · ${esc(m.ngDate)}</span>
        <span class="pill">主流程 <b>${m.stepCount}</b> 步 · 参数 <b>${m.paramCount}</b> · 术语 <b>${m.glossaryCount}</b> · 自检 <b>${m.checkCount}</b></span>
      </div>
    </div>

    <h3 class="sec">演进全景图 <span class="sub">点击任意方块，跳到讲它的那一节</span></h3>
    <div class="arch-wrap">${archSVG()}</div>
    <p class="arch-tip">横向主线 = 70 年演进（年份为历史常识）；纵向 = 每一代的核心零件与源码落点。蓝色箭头 = 零件继承关系：点积、非线性、梯度下降从来没换过，换的只是<b>连接方式</b>。</p>
    <p class="scroll-hint">← 图可左右滑动 →</p>

    <div class="cards">
      <div class="card"><div class="n">${m.mgEngineLines}+${m.mgNnLines}</div><div class="l">行读懂「学习」</div><div class="d">micrograd engine.py + nn.py：链式法则 + 拓扑排序，全部数学。</div></div>
      <div class="card"><div class="n">${m.nn10Params.toLocaleString()}</div><div class="l">参数的 CNN</div><div class="d">cnn-explainer tiny-vgg：对比 GPT-2 的 1.24 亿，小 4 个数量级。</div></div>
      <div class="card"><div class="n">${m.stepCount}</div><div class="l">步主流程动画</div><div class="d">训练闭环 + 识别单程 + Transformer 衔接，可切前向关键路径。</div></div>
      <div class="card"><div class="n">3</div><div class="l">个交互实验台</div><div class="d">梯度账本、卷积滑窗、注意力缩放——数值全部脚本运行验证。</div></div>
    </div>

    <h3 class="sec">先建立心智模型：一家公司的组织变革</h3>
    <div class="prose">
      <ul>
        <li><b>神经元是一名员工</b>：收几份输入、按重要性加权汇总、加个底分、表个态（ReLU 只说好消息）。micrograd 里它是一行 <code>sum(wi*xi)+b</code>。</li>
        <li><b>MLP 是层级汇报制</b>：初赛→复赛→决赛，每人只跟下一层说话。全连接、参数多，但能学任意分界。</li>
        <li><b>CNN 是巡逻小组</b>：拿同一张检查清单（3×3 核）扫全图，在哪都用同一套参数（权重共享），省几个数量级的人力。</li>
        <li><b>Transformer 是全员大会</b>：每人喊「我想找什么」（Query），大家亮名牌（Key），匹配度现场算，谁相关就多听谁的（Value 加权）。连接权重不再是训练完就固定的，而是每次前向现算。</li>
        <li><b>学习机制从来没变</b>：放音乐→听哪里刺耳→顺着线反查责任→拧旋钮。前向→损失→反向→SGD，1958 年到 2026 年都是这四步。</li>
      </ul>
    </div>

    <h3 class="sec">三种可信度，全文都标了</h3>
    <div class="legend">
      <span><span class="badge b-src">源码明确</span> 代码里能直接读到的行为</span>
      <span><span class="badge b-cmt">注释原话</span> 作者写在注释里的意图</span>
      <span><span class="badge b-inf">推断</span> 由代码结构推出，但源码没有明说</span>
      <span><span class="badge b-unk">未确认</span> 没在源码里找到，不编</span>
    </div>
    <div class="prose">
      <p>每条结论后面跟着蓝色小徽标，形如 <code>engine.py:54</code>，点一下复制完整路径。行号不是手抄的：<code>tools/scan.py</code> 用 AST/正则解析三个仓库生成 <code>facts.json</code>，<code>tools/refs.py</code> 装配时逐条读真实文件核对，对不上直接构建失败。交互演示的数值（梯度、卷积结果、参数量）由 <code>tools/verify_demos.py</code> 实际运行源码或等价复刻验证。</p>
      <p><b>和站内课程的关系</b>：本课是 <a href="/course/nanogpt/index.html">nanoGPT 源码课</a> 的前传——那门课默认你已接受 attention 这个概念，本课补上「它从哪来」。读完本课再读 nanoGPT 课，然后 vLLM / llama.cpp / SGLang 引擎课，顺序最顺。</p>
    </div>

    <h3 class="sec">建议的读法</h3>
    <div class="prose">
      <ul>
        <li><b>第一遍（30 分钟）</b>：看完这页的图，走一遍 02 节 14 步动画（先完整路径再前向路径），玩一下 03 节梯度账本和 05 节卷积滑窗。先建立「数据怎么流、责任怎么摊」的空间感。</li>
        <li><b>第二遍（按需）</b>：想懂学习数学 → 03 Value 账本；想懂 CNN 为什么省参数 → 05；想懂 attention 到底新在哪 → 06 衔接节；想自己跑 → 07 运维入口。</li>
        <li><b>第三遍（动手时）</b>：09 节参数手册按「易误解」筛一遍。这套代码的坑一半在默认值：padding 是 TODO、池化只支持 2、最后一层无 ReLU、grad 累加不清零就翻倍、TinyVGG 类与实际训练模型不一致。</li>
      </ul>
    </div>
    <div class="pager" id="pager"></div>
    <div class="footer">数据来源：本地仓库 <code>~/git/micrograd</code>（${esc(m.mgCommit)}）、<code>~/git/cnn-explainer</code>（${esc(m.ceCommit)}）、<code>~/git/nanoGPT</code>（${esc(m.ngCommit)}），均浅克隆。生成脚本见 <code>course/neuron-to-transformer/tools/</code>：scan.py（解析）→ verify_demos.py（数值验证）→ refs.py（引用校验）→ build_data.py（装配）。</div>
    `;
  }

  /* ---------------- 演进全景图 ---------------- */
  function archSVG() {
    const n = (x, y, w, h, label, sub, mod) => `
      <g class="node" data-m="${mod}" data-name="${esc(label)}">
        <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="9"/>
        <text x="${x + w / 2}" y="${y + (sub ? h / 2 - 2 : h / 2 + 5)}" text-anchor="middle">${label}</text>
        ${sub ? `<text class="sub" x="${x + w / 2}" y="${y + h / 2 + 14}" text-anchor="middle">${sub}</text>` : ""}
      </g>`;
    return `
    <svg class="arch" viewBox="0 0 920 620" role="img" aria-label="神经元到 Transformer 演进全景图">
      <defs>
        <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/>
        </marker>
        <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/>
        </marker>
      </defs>

      <rect class="zone" x="20" y="26" width="880" height="120" rx="14"/>
      <text class="zone-label" x="36" y="46">演进主线 · 年份为历史常识（非源码结论）</text>
      ${n(40, 62, 180, 60, "1958 感知机", "单层 · 线性分类", "m1")}
      ${n(260, 62, 180, 60, "1986 反向传播", "多层能学了", "m1")}
      ${n(480, 62, 180, 60, "1998 LeNet/CNN", "权重共享省参数", "m1")}
      ${n(700, 62, 180, 60, "2017 Transformer", "动态连接权重", "m1")}
      <path class="arrow hot" d="M220 92 H 254" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M440 92 H 474" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M660 92 H 694" marker-end="url(#ahg)"/>

      <rect class="zone" x="20" y="170" width="280" height="330" rx="14"/>
      <text class="zone-label" x="36" y="190">micrograd · 94+60 行</text>
      ${n(40, 206, 240, 46, "Neuron", "sum(wi·xi)+b → ReLU", "m4")}
      ${n(40, 266, 240, 46, "Layer / MLP", "并排 → 串联 · 337 参数", "m4")}
      ${n(40, 326, 240, 46, "Value 账本", "data+grad+_prev+_backward", "m3")}
      ${n(40, 386, 240, 46, "backward()", "拓扑排序+链式法则", "m3")}
      ${n(40, 446, 240, 40, "SGD 更新", "p.data -= lr·p.grad", "m2")}
      <path class="arrow hot" d="M160 252 V 260" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M160 312 V 320" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M160 372 V 380" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M160 432 V 440" marker-end="url(#ahg)"/>

      <rect class="zone" x="320" y="170" width="280" height="330" rx="14"/>
      <text class="zone-label" x="336" y="190">cnn-explainer · 手写 486 行 JS</text>
      ${n(340, 206, 240, 46, "像素 → 64×64×3", "canvas 解码 ÷255", "m5")}
      ${n(340, 266, 240, 46, "singleConv 3×3", "滑窗点积 · 权重共享", "m5")}
      ${n(340, 326, 240, 46, "ReLU + MaxPool", "掰弯 + 2×2 缩半", "m5")}
      ${n(340, 386, 240, 46, "[conv×2-pool]×3", "64→4 · 10 通道", "m5")}
      ${n(340, 446, 240, 40, "flatten → softmax", "160 → 10 类 · 6,440 参数", "m5")}
      <path class="arrow hot" d="M460 252 V 260" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M460 312 V 320" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M460 372 V 380" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M460 432 V 440" marker-end="url(#ahg)"/>

      <rect class="zone" x="620" y="170" width="280" height="330" rx="14"/>
      <text class="zone-label" x="636" y="190">nanoGPT · model.py 330 行</text>
      ${n(640, 206, 240, 46, "wte + wpe 嵌入", "token → (B,T,768)", "m6")}
      ${n(640, 266, 240, 46, "QKV 一次投影", "768→2304 · 拆 12 头", "m6")}
      ${n(640, 326, 240, 46, "QKᵀ/√64 → softmax", "掩码 · 权重现场算", "m6")}
      ${n(640, 386, 240, 46, "Block ×12", "Attn+MLP+残差+LN", "m6")}
      ${n(640, 446, 240, 40, "lm_head → 采样", "50304 打分 · 接龙", "m6")}
      <path class="arrow hot" d="M760 252 V 260" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M760 312 V 320" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M760 372 V 380" marker-end="url(#ahg)"/>
      <path class="arrow hot" d="M760 432 V 440" marker-end="url(#ahg)"/>

      <rect class="zone" x="20" y="524" width="880" height="76" rx="14"/>
      <text class="zone-label" x="36" y="544">不变的零件 · 三代共用</text>
      ${n(40, 556, 200, 34, "点积（乘加）", "", "m3")}
      ${n(270, 556, 200, 34, "非线性 ReLU/GELU", "", "m4")}
      ${n(500, 556, 180, 34, "链式法则训练", "", "m3")}
      ${n(710, 556, 170, 34, "softmax 归一", "", "m6")}

      <path class="arrow" d="M130 122 C 130 150, 130 170, 130 200" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <path class="arrow" d="M350 122 C 350 150, 420 170, 450 200" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <path class="arrow" d="M790 122 C 790 150, 770 170, 765 200" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <path class="arrow" d="M280 350 H 334" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <text class="alabel" x="284" y="342">训练同一套</text>
      <path class="arrow" d="M580 350 H 634" marker-end="url(#ah)" stroke-dasharray="4 3"/>
      <text class="alabel" x="584" y="342">点积升级</text>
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
    $$(".arch .node").forEach((g) => {
      g.addEventListener("mouseenter", () => {
        const s = SECTIONS.find((x) => x.id === g.dataset.m);
        if (s) $("#crumb").innerHTML = `<b>${g.dataset.name}</b> · 见 ${s.idx} ${s.nav}`;
      });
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
          ${m.id.toUpperCase()} · ${m.tag}
        </div>
        <h2>${m.title}</h2>
        <p>${m.lead}</p>
      </div>

      <div class="analogy"><div class="k">生活化类比</div><p>${m.analogy}</p></div>
      <div class="lead-box"><div class="k">技术定义</div><p>${m.defn}</p></div>

      <h3 class="sec">作用是什么 <span class="sub">why it exists</span></h3>
      <div class="prose">${m.purpose.map(block).join("")}</div>

      ${m.id === "m2" ? flowAnimHTML() + seqSVG() : ""}
      ${m.id === "m3" ? gradLabHTML() : ""}
      ${m.id === "m5" ? convLabHTML() : ""}
      ${m.id === "m6" ? attnLabHTML() : ""}

      <h3 class="sec">关键文件与函数 <span class="sub">where to read</span></h3>
      <ul class="files">
        ${m.files.map((f) => `<li>${refBadge(f.loc)}<span class="w">${f.what}</span></li>`).join("")}
      </ul>

      ${m.params.length ? `
      <h3 class="sec">关键参数与默认值 <span class="sub">what to tune</span></h3>
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>参数</th><th>默认值</th><th>为什么重要</th><th>来源</th></tr></thead>
        <tbody>${m.params.map((p) =>
          `<tr><td><code>${esc(p.name)}</code></td><td><code style="color:var(--ok)">${esc(p.default)}</code></td><td>${p.note}</td><td>${refBadges(p.loc)}</td></tr>`
        ).join("")}</tbody>
      </table></div>` : ""}

      <h3 class="sec">调用链 / 数据流 <span class="sub">in → process → out</span></h3>
      <div class="prose"><ul>${m.flow.map((f, i) => `<li><b>${i + 1}.</b> ${f}</li>`).join("")}</ul></div>

      <h3 class="sec">为什么这样设计 <span class="sub">motivation</span></h3>
      <div class="prose">${m.why.map(block).join("")}</div>

      <h3 class="sec">常见误区 <span class="sub">common traps</span></h3>
      <div class="pit">
        ${m.pitfalls.map((p) => `<div class="row">
          <div class="wrong"><span class="lab">误区</span>${p.wrong}</div>
          <div class="right"><span class="lab">实际</span>${p.right}${p.loc ? "<br>" + refBadges(p.loc) : ""}</div>
        </div>`).join("")}
      </div>
      <div class="pager" id="pager-${m.id}"></div>
      `;
    });
    D.modules.forEach((m) => fillPager($("#pager-" + m.id), m.id));
  }

  /* ---------------- 主流程时序图 ---------------- */
  function seqSVG() {
    return `
    <h3 class="sec">时序图 <span class="sub">训练一步：demo.ipynb 与 micrograd 的接力（重复 100 次）</span></h3>
    <div class="seq"><svg viewBox="0 0 860 280">
      ${["demo 循环", "MLP 前向", "Value 记账", "loss()", "backward()", "SGD 更新"].map((a, i) => {
        const x = 70 + i * 145;
        return `<text class="actor" x="${x}" y="20" text-anchor="middle">${a}</text>
                <line x1="${x}" y1="30" x2="${x}" y2="260" stroke-dasharray="3 3"/>`;
      }).join("")}
      <path class="hot" d="M70 55 H215" marker-end="url(#ahg)"/><text x="80" y="49">1 model(inputs)：337 参数逐层点积</text>
      <path class="hot" d="M215 85 H360" marker-end="url(#ahg)"/><text x="221" y="79">2 每个 +/* 生 Value 节点挂闭包</text>
      <path class="hot" d="M360 115 H505" marker-end="url(#ahg)"/><text x="366" y="109">3 max-margin + L2 → total_loss</text>
      <path class="hot" d="M70 145 H505" marker-end="url(#ahg)"/><text x="200" y="139">4 zero_grad() 清 337 个旧账</text>
      <path class="hot" d="M505 175 H360" marker-end="url(#ahg)"/><text x="366" y="169">5 grad=1 → 拓扑逆序摊责任</text>
      <path class="hot" d="M360 205 H795" marker-end="url(#ahg)"/><text x="420" y="199">6 p.data -= lr·p.grad（lr 1.0→0.1）</text>
      <path class="hot" d="M795 235 H70" marker-end="url(#ahg)"/><text x="300" y="229">k++ → 下一轮（100 步后 acc 50%→100%）</text>
    </svg></div>`;
  }

  /* ---------------- 14 步动画 ---------------- */
  function flowAnimHTML() {
    return `
    <h3 class="sec">分步动画 <span class="sub">${D.meta.stepCount} steps · 可单步 / 自动 / 切训练·前向路径</span></h3>
    <div class="anim" id="anim">
      <div class="anim-head">
        <div class="t">第 <b id="aCur">1</b> / ${D.meta.stepCount} 步 · <span id="aPhase">神经元</span></div>
        <div class="seg" id="aPath">
          <button data-path="normal" class="on">训练完整路径</button>
          <button data-path="fast">前向关键路径</button>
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
      <p style="font-size:12px;color:var(--ink-3);margin:8px 0 0">「前向关键路径」= 只看推理时真正发生的计算（虚线圆点），跳过训练专属的第 3-6 步（记账/损失/反向/更新）。第 1-6 步在 micrograd（标量），第 7-11 步在 cnn-explainer（矩阵），第 12-14 步在 nanoGPT（张量）——同一套数学，三种粒度。</p>
    </div>`;
  }

  const anim = {
    i: 0, timer: null, playing: false, path: "normal", speed: "slow",
    get steps() { return D.steps; },
    get list() { return this.path === "fast" ? this.steps.filter((s) => s.fast) : this.steps; },
    reset() { this.stop(); this.i = 0; this.render(); },
    stop() { this.playing = false; clearInterval(this.timer); this.timer = null; const b = $("#aPlay"); if (b) b.textContent = "▶ 自动播放"; },
    render() {
      const dots = $("#aDots");
      if (!dots) return;
      const all = this.steps;
      dots.innerHTML = all.map((s) => {
        const dim = this.path === "fast" && !s.fast;
        return `<div class="dot ${s.fast ? "fast" : ""} ${dim ? "skip" : ""}" data-i="${s.n - 1}" title="${esc(s.title)}">${s.n}</div>`;
      }).join("");
      const phases = [...new Set(all.map((s) => s.phase))];
      const cur = this.list[Math.min(this.i, this.list.length - 1)];
      $("#aPhases").innerHTML = phases.map((p) => `<span class="phase ${cur && cur.phase === p ? "on" : ""}">${p}</span>`).join("");
      const s = cur;
      $("#aCard").innerHTML = `
        <div class="h">
          <span class="no">${s.n}</span>
          <span class="actor">${esc(s.actor)}</span>
          ${s.fast ? `<span class="fast-tag">关键步</span>` : ""}
          <h5>${s.title}</h5>
        </div>
        <div class="io">${esc(s.io)}</div>
        <div class="why">${s.why}</div>
        <div class="fl">源码：${refBadges(s.loc)}</div>`;
      $$("#aDots .dot").forEach((d) => {
        const idx = +d.dataset.i;
        const curIdx = s.n - 1;
        d.classList.toggle("cur", idx === curIdx);
        d.classList.toggle("done", idx < curIdx);
      });
      $("#aCur").textContent = s.n;
      $("#aPhase").textContent = s.phase;
      $("#aFill").style.width = ((s.n - 1) / (all.length - 1)) * 100 + "%";
      $("#aPrev").disabled = this.i === 0;
      $("#aNext").disabled = this.i >= this.list.length - 1;
    },
    next() { if (this.i < this.list.length - 1) { this.i++; this.render(); } else this.stop(); },
    prev() { if (this.i > 0) { this.i--; this.render(); } },
    play() {
      if (this.playing) { this.stop(); return; }
      this.playing = true;
      $("#aPlay").textContent = "⏸ 暂停";
      const tick = () => { this.next(); if (this.i >= this.list.length - 1) this.stop(); };
      this.timer = setInterval(tick, this.speed === "fast" ? 900 : 2200);
    },
  };

  function initAnim() {
    const sp = parseInt(new URLSearchParams(location.search).get("step") || "0", 10);
    if (sp > 0 && sp <= D.steps.length) anim.i = sp - 1;
    document.addEventListener("click", (e) => {
      const t = e.target;
      if (t.id === "aNext") anim.next();
      else if (t.id === "aPrev") anim.prev();
      else if (t.id === "aPlay") anim.play();
      else if (t.id === "aReset") { anim.stop(); anim.i = 0; anim.render(); }
      else if (t.closest("#aPath button")) {
        $$("#aPath button").forEach((b) => b.classList.toggle("on", b === t));
        anim.path = t.dataset.path;
        anim.stop(); anim.i = 0; anim.render();
      } else if (t.closest("#aSpeed button")) {
        $$("#aSpeed button").forEach((b) => b.classList.toggle("on", b === t));
        anim.speed = t.dataset.speed;
        if (anim.playing) { anim.stop(); anim.play(); }
      } else if (t.classList.contains("dot")) {
        const n = +t.dataset.i;
        const pos = anim.list.findIndex((x) => x.n - 1 === n);
        if (pos >= 0) { anim.i = pos; anim.render(); }
      }
    });
  }

  /* ---------------- 实验台 1：梯度账本（m3） ---------------- */
  function gradLabHTML() {
    const v = D.verify.simple_expr;
    return `
    <h3 class="sec">实验台：梯度账本 <span class="sub">v = relu(x·y + z) · 数值来自 verify_demos.py 实际运行 micrograd</span></h3>
    <div class="lab" id="gradLab">
      <div class="lab-controls">
        <label>x <input type="number" id="glX" value="${v.inputs.x}" step="0.5"></label>
        <label>y <input type="number" id="glY" value="${v.inputs.y}" step="0.5"></label>
        <label>z <input type="number" id="glZ" value="${v.inputs.z}" step="0.5"></label>
        <button class="btn primary" id="glRun">前向 + 反向</button>
        <button class="btn" id="glReset">重置示例</button>
      </div>
      <div class="lab-grid">
        <svg id="glSvg" viewBox="0 0 560 240" class="lab-svg"></svg>
        <div class="lab-side" id="glSide"></div>
      </div>
      <p class="lab-note">点「前向 + 反向」看两步：先前向算数值（蓝），再反向摊梯度（橙）。注意 x·y 节点：x 拿 y·out.grad，y 拿 x·out.grad——<b>交换乘数</b>。改输入再跑，观察 ReLU 门（u≤0 时梯度全 0）。默认示例与源码运行结果一致：x.grad=${v.grads.x}, y.grad=${v.grads.y}, z.grad=${v.grads.z}。</p>
    </div>`;
  }

  function gradLabInit() {
    const host = $("#gradLab");
    if (!host) return;
    const v0 = D.verify.simple_expr;
    // 纯 JS 复刻 micrograd 的 +/* /relu 规则（与 engine.py 一致，演示用）
    function compute(x, y, z) {
      const t = x * y, u = t + z, vv = Math.max(0, u);
      const gv = 1, gu = vv > 0 ? gv : 0, gt = gu, gz = gu;
      const gx = y * gt, gy = x * gt;
      return { t, u, v: vv, grads: { v: gv, u: gu, t: gt, z: gz, x: gx, y: gy } };
    }
    let phase = 0; // 0=未跑 1=前向 2=反向
    let cur = null;
    function draw() {
      const x = +$("#glX").value, y = +$("#glY").value, z = +$("#glZ").value;
      cur = compute(x, y, z);
      const fwd = phase >= 1, bwd = phase >= 2;
      const node = (cx, cy, label, val, grad, hot) => `
        <g>
          <rect x="${cx - 52}" y="${cy - 26}" width="104" height="52" rx="9"
            fill="${hot ? "var(--accent-soft)" : "var(--panel)"}" stroke="${hot ? "var(--accent)" : "var(--line-2)"}" stroke-width="1.4"/>
          <text x="${cx}" y="${cy - 8}" text-anchor="middle" fill="var(--ink)" font-size="12" font-weight="600">${label}</text>
          <text x="${cx}" y="${cy + 8}" text-anchor="middle" fill="var(--ink-2)" font-size="11" font-family="var(--mono)">${fwd ? "data=" + val : "data=?"}</text>
          <text x="${cx}" y="${cy + 21}" text-anchor="middle" fill="${bwd ? "var(--warn)" : "var(--ink-3)"}" font-size="10" font-family="var(--mono)">${bwd ? "grad=" + grad : "grad=0"}</text>
        </g>`;
      const arrow = (x1, y1, x2, y2, hot, rev) => `
        <path d="M${x1} ${y1} L${x2} ${y2}" stroke="${hot ? (rev ? "var(--warn)" : "var(--accent)") : "var(--line-2)"}"
          stroke-width="${hot ? 2 : 1.2}" fill="none" marker-end="url(#${rev ? "ahw" : "ahg"})" ${hot ? "" : 'stroke-dasharray="3 3"'}/>`;
      $("#glSvg").innerHTML = `
        <defs>
          <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
          <marker id="ahw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        </defs>
        ${node(70, 50, "x", x, cur.grads.x, bwd)}
        ${node(70, 150, "y", y, cur.grads.y, bwd)}
        ${node(230, 100, "t = x·y", cur.t, cur.grads.t, bwd)}
        ${node(70, 220, "z", z, cur.grads.z, bwd)}
        ${node(390, 140, "u = t+z", cur.u, cur.grads.u, bwd)}
        ${node(510, 80, "v = relu(u)", cur.v, cur.grads.v, bwd)}
        ${arrow(122, 60, 178, 90, fwd)}
        ${arrow(122, 140, 178, 112, fwd)}
        ${arrow(282, 108, 338, 132, fwd)}
        ${arrow(122, 212, 338, 152, fwd)}
        ${arrow(442, 128, 478, 96, fwd)}
        ${bwd ? arrow(478, 104, 442, 140, true, true) : ""}
        ${bwd ? arrow(338, 148, 282, 116, true, true) : ""}
        ${bwd ? arrow(338, 160, 122, 220, true, true) : ""}
        ${bwd ? arrow(178, 104, 122, 66, true, true) : ""}
        ${bwd ? arrow(178, 118, 122, 148, true, true) : ""}`;
      $("#glSide").innerHTML = `
        <div class="pcard"><div class="top"><span class="nm">${phase === 0 ? "待运行" : phase === 1 ? "前向完成" : "反向完成"}</span></div>
        <div class="x">${phase === 0 ? "输入三个数，点「前向 + 反向」。前向：每个运算生一个 Value 节点（data 填好，grad=0）。反向：v.grad=1 起步，逆拓扑序摊责任。" :
          phase === 1 ? `前向：t=${cur.t}, u=${cur.u}, v=${cur.v}。所有 grad 还是 0——账本记好了但还没查账。再点一次按钮执行反向。` :
          `反向：v.grad=1 → u 拿 ${cur.grads.u}（ReLU 门：u=${cur.u}${cur.u > 0 ? ">0 放行" : "≤0 拦截"}）→ t 拿 ${cur.grads.t}、z 拿 ${cur.grads.z} → x 拿 y·grad=${cur.grads.x}、y 拿 x·grad=${cur.grads.y}。`}</div>
        <div class="scores"><span class="sc">规则：加法原样分发</span><span class="sc">乘法交换乘数</span><span class="sc">ReLU 0/1 门</span></div></div>`;
    }
    $("#glRun").onclick = () => { phase = phase >= 2 ? 1 : phase + 1; draw(); };
    $("#glReset").onclick = () => {
      $("#glX").value = v0.inputs.x; $("#glY").value = v0.inputs.y; $("#glZ").value = v0.inputs.z;
      phase = 0; draw();
    };
    ["glX", "glY", "glZ"].forEach((id) => $("#" + id).addEventListener("input", () => { phase = 0; draw(); }));
    draw();
  }

  /* ---------------- 实验台 2：卷积滑窗（m5） ---------------- */
  function convLabHTML() {
    const v = D.verify.conv_demo;
    return `
    <h3 class="sec">实验台：卷积滑窗 <span class="sub">4×4 输入 × 3×3 竖直边缘核 · 数值由 verify_demos.py 等价复刻验证</span></h3>
    <div class="lab" id="convLab">
      <div class="lab-controls">
        <button class="btn" id="cvPrev">← 上一格</button>
        <button class="btn primary" id="cvPlay">▶ 自动滑动</button>
        <button class="btn" id="cvNext">下一格 →</button>
        <button class="btn" id="cvReset">重置</button>
        <span class="lab-cnt" id="cvCnt"></span>
      </div>
      <div class="lab-grid">
        <svg id="cvSvg" viewBox="0 0 560 250" class="lab-svg"></svg>
        <div class="lab-side" id="cvSide"></div>
      </div>
      <p class="lab-note">窗口每停一格做 9 元素点积（对应 cnn.js singleConv 的 matrixSlice + matrixDot）。右侧实时显示点积算式。滑完 4 格后可看 ReLU（负数归 0）与 2×2 池化（取最大）的结果——和源码运行值一致：conv=[[${v.conv[0]}],[${v.conv[1]}]]，pool=[[${v.pool[0][0]}]]。真实网络的核长这样（nn_10.json conv_1_1 第 1 核 R 通道）：[${D.verify.real_kernel.channel0.map((r) => "[" + r.join(", ") + "]").join(", ")}]。</p>
    </div>`;
  }

  function convLabInit() {
    const host = $("#convLab");
    if (!host) return;
    const v = D.verify.conv_demo;
    const inp = v.input, kern = v.kernel, out = v.conv;
    const step = out.length; // 2
    const total = step * step;
    let pos = 0, timer = null, showPost = false;
    const cell = 44, ox = 20, oy = 30;
    function draw() {
      const r = Math.floor(pos / step), c = pos % step;
      let svg = `<defs></defs>`;
      // 输入网格
      for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
        const inWin = !showPost && i >= r && i < r + 3 && j >= c && j < c + 3;
        svg += `<rect x="${ox + j * cell}" y="${oy + i * cell}" width="${cell - 4}" height="${cell - 4}" rx="6"
          fill="${inWin ? "var(--accent-soft)" : "var(--panel)"}" stroke="${inWin ? "var(--accent)" : "var(--line-2)"}" stroke-width="${inWin ? 2 : 1}"/>
          <text x="${ox + j * cell + (cell - 4) / 2}" y="${oy + i * cell + (cell - 4) / 2 + 4}" text-anchor="middle" font-size="13" fill="var(--ink)" font-family="var(--mono)">${inp[i][j]}</text>`;
      }
      svg += `<text x="${ox + 80}" y="18" text-anchor="middle" font-size="11" fill="var(--ink-3)">输入 4×4</text>`;
      // 核
      const kx = 240, ky = 60;
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
        svg += `<rect x="${kx + j * cell}" y="${ky + i * cell}" width="${cell - 4}" height="${cell - 4}" rx="6" fill="var(--panel-2)" stroke="var(--line-2)"/>
          <text x="${kx + j * cell + (cell - 4) / 2}" y="${ky + i * cell + (cell - 4) / 2 + 4}" text-anchor="middle" font-size="13" fill="${kern[i][j] > 0 ? "var(--bad)" : kern[i][j] < 0 ? "var(--ok)" : "var(--ink-3)"}" font-family="var(--mono)">${kern[i][j]}</text>`;
      }
      svg += `<text x="${kx + 60}" y="48" text-anchor="middle" font-size="11" fill="var(--ink-3)">核 3×3（竖直边缘）</text>`;
      // 输出
      const oxx = 440, oyy = 80;
      for (let i = 0; i < step; i++) for (let j = 0; j < step; j++) {
        const done = showPost || i * step + j < pos || (i === r && j === c);
        const isCur = !showPost && i === r && j === c;
        let val = "";
        if (showPost) val = v.pool[0][0];
        else if (done) val = out[i][j];
        svg += `<rect x="${oxx + j * cell}" y="${oyy + i * cell}" width="${cell - 4}" height="${cell - 4}" rx="6"
          fill="${isCur ? "var(--accent-soft)" : "var(--panel)"}" stroke="${isCur ? "var(--accent)" : "var(--line-2)"}" stroke-width="${isCur ? 2 : 1}"/>
          <text x="${oxx + j * cell + (cell - 4) / 2}" y="${oyy + i * cell + (cell - 4) / 2 + 4}" text-anchor="middle" font-size="13" fill="var(--ink)" font-family="var(--mono)">${val}</text>`;
      }
      svg += `<text x="${oxx + 40}" y="68" text-anchor="middle" font-size="11" fill="var(--ink-3)">${showPost ? "ReLU→池化 1×1" : "输出 2×2"}</text>`;
      $("#cvSvg").innerHTML = svg;
      // 侧栏算式
      if (showPost) {
        $("#cvSide").innerHTML = `<div class="pcard"><div class="top"><span class="nm">后处理完成</span></div>
          <div class="x">conv 结果 [[${out[0]}],[${out[1]}]] → ReLU 负数归 0 → [[${v.relu[0]}],[${v.relu[1]}]] → 2×2 池化取最大 → [[${v.pool[0][0]}]]。图从 4×4 一路缩到 1×1，最显著的响应保留。</div></div>`;
        $("#cvCnt").textContent = "完成";
      } else {
        let terms = [];
        for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++)
          terms.push(`${inp[r + i][c + j]}×${kern[i][j]}`);
        $("#cvSide").innerHTML = `<div class="pcard"><div class="top"><span class="nm">窗口 (${r},${c})</span><span class="dv">dot = ${out[r][c]}</span></div>
          <div class="x" style="font-family:var(--mono);font-size:11.6px">${terms.join(" + ")} = ${out[r][c]}</div>
          <div class="scores"><span class="sc">stride=1</span><span class="sc">无 padding</span><span class="sc">边长 (4-3)/1+1=2</span></div></div>`;
        $("#cvCnt").textContent = `第 ${pos + 1} / ${total} 格`;
      }
      $("#cvPrev").disabled = pos === 0 && !showPost;
      $("#cvNext").disabled = showPost;
    }
    function stop() { clearInterval(timer); timer = null; $("#cvPlay").textContent = "▶ 自动滑动"; }
    $("#cvNext").onclick = () => { if (pos < total - 1) pos++; else showPost = true; draw(); };
    $("#cvPrev").onclick = () => { if (showPost) showPost = false; else if (pos > 0) pos--; draw(); };
    $("#cvReset").onclick = () => { stop(); pos = 0; showPost = false; draw(); };
    $("#cvPlay").onclick = () => {
      if (timer) { stop(); return; }
      $("#cvPlay").textContent = "⏸ 暂停";
      timer = setInterval(() => {
        if (pos < total - 1) pos++;
        else if (!showPost) showPost = true;
        else { stop(); }
        draw();
      }, 1100);
    };
    draw();
  }

  /* ---------------- 实验台 3：注意力缩放（m6） ---------------- */
  function attnLabHTML() {
    const v = D.verify.attn_scale;
    return `
    <h3 class="sec">实验台：为什么除以 √d <span class="sub">${v.dim} 维随机点积 2000 次采样 · verify_demos.py 运行结果</span></h3>
    <div class="lab" id="attnLab">
      <div class="lab-controls">
        <label>维度 d <input type="range" id="atD" min="4" max="256" step="4" value="64"><span id="atDVal" class="lab-cnt">64</span></label>
        <button class="btn primary" id="atRun">重新采样 2000 次</button>
      </div>
      <div class="lab-grid">
        <svg id="atSvg" viewBox="0 0 560 220" class="lab-svg"></svg>
        <div class="lab-side" id="atSide"></div>
      </div>
      <p class="lab-note">两个 d 维标准正态随机向量的点积，方差 ≈ d。d=64 时实测方差 ${v.dot_var}（源码运行），不缩放的话 softmax 输入动辄 ±20，梯度趋近 0。除以 √64 后方差 ${v.scaled_var} ≈ 1。这就是 model.py:67 那个 <code>1.0/math.sqrt(k.size(-1))</code> 的全部动机。拖动滑块看方差随 d 线性增长。</p>
    </div>`;
  }

  function attnLabInit() {
    const host = $("#attnLab");
    if (!host) return;
    function gauss() {
      let u = 0, v = 0;
      while (u === 0) u = Math.random();
      while (v === 0) v = Math.random();
      return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
    }
    function sample(d) {
      const dots = [];
      for (let t = 0; t < 2000; t++) {
        let s = 0;
        for (let i = 0; i < d; i++) s += gauss() * gauss();
        dots.push(s);
      }
      const mean = dots.reduce((a, b) => a + b, 0) / dots.length;
      const varr = dots.reduce((a, b) => a + (b - mean) ** 2, 0) / dots.length;
      return { dots, varr };
    }
    function draw() {
      const d = +$("#atD").value;
      $("#atDVal").textContent = d;
      const { dots, varr } = sample(d);
      // 直方图：原始 vs 缩放
      const bins = 24, lim = 4 * Math.sqrt(d);
      const hist = (vals) => {
        const h = new Array(bins).fill(0);
        vals.forEach((x) => {
          const i = Math.floor(((x + lim) / (2 * lim)) * bins);
          if (i >= 0 && i < bins) h[i]++;
        });
        return h;
      };
      const h1 = hist(dots), h2 = hist(dots.map((x) => x / Math.sqrt(d)));
      const max = Math.max(...h1, ...h2);
      const W = 520, H = 150, bw = W / bins;
      let svg = "";
      for (let i = 0; i < bins; i++) {
        const hgt1 = (h1[i] / max) * H, hgt2 = (h2[i] / max) * H;
        svg += `<rect x="${20 + i * bw}" y="${180 - hgt1}" width="${bw / 2 - 1}" height="${hgt1}" fill="var(--bad)" opacity=".55"/>`;
        svg += `<rect x="${20 + i * bw + bw / 2}" y="${180 - hgt2}" width="${bw / 2 - 1}" height="${hgt2}" fill="var(--ok)" opacity=".75"/>`;
      }
      svg += `<line x1="20" y1="180" x2="540" y2="180" stroke="var(--line-2)"/>
        <text x="20" y="200" font-size="10" fill="var(--ink-3)">-${lim.toFixed(0)}</text>
        <text x="270" y="200" font-size="10" fill="var(--ink-3)" text-anchor="middle">0</text>
        <text x="540" y="200" font-size="10" fill="var(--ink-3)" text-anchor="end">+${lim.toFixed(0)}</text>
        <text x="20" y="16" font-size="11" fill="var(--bad)">■ 原始点积（方差 ${varr.toFixed(1)}）</text>
        <text x="280" y="16" font-size="11" fill="var(--ok)">■ ÷√${d} 后（方差 ${(varr / d).toFixed(2)}）</text>`;
      $("#atSvg").innerHTML = svg;
      $("#atSide").innerHTML = `<div class="pcard"><div class="top"><span class="nm">d = ${d}</span><span class="dv">var ≈ ${varr.toFixed(1)}</span></div>
        <div class="x">理论方差 = d = ${d}，实测 ${varr.toFixed(1)}。缩放后方差 ${(varr / d).toFixed(2)} ≈ 1，与 d 无关——softmax 工作在梯度健康的区间。源码缩放因子 1/√${d} = ${(1 / Math.sqrt(d)).toFixed(4)}。</div>
        <div class="scores"><span class="sc">红：未缩放，随 d 变宽</span><span class="sc">绿：缩放后恒宽</span></div></div>`;
    }
    $("#atRun").onclick = draw;
    $("#atD").oninput = draw;
    draw();
  }

  /* ---------------- 数据结构浏览器 ---------------- */
  const st = { sel: 0, q: "" };
  function renderStructs() {
    const host = $("#p8");
    host.innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">DATA STRUCTURES</div>
      <h2>${D.structs.length} 个核心结构：从 Value 到 GPTConfig</h2>
      <p>三个仓库的「结构体」全部由 AST/正则脚本解析：micrograd 的 8 个类成员、cnn-explainer 的 Node/Link（权重存边上不存点上）、nanoGPT 的 GPTConfig 7 字段。你会 C struct 就看懂了——Python 的 self.x 就是 this->x，闭包就是函数指针加环境。</p>
    </div>
    <div class="split">
      <div class="tlist" id="sList"></div>
      <div>
        <div class="toolbar"><input type="search" id="sQ" placeholder="在成员名与表达式里搜索，例如 grad / _prev / weight / n_head"></div>
        <div id="sBody"></div>
      </div>
    </div>`;
    const list = $("#sList");
    list.innerHTML = D.structs.map((s, i) =>
      `<button data-i="${i}" class="${i === 0 ? "on" : ""}">${s.name}<small>${s.fields.length} 项 · ${s.repo}</small></button>`).join("");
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
    const rows = s.fields.filter((f) => !q || f.name.toLowerCase().includes(q) || String(f.type).toLowerCase().includes(q));
    $("#sBody").innerHTML = `
      <div class="pcard">
        <div class="top"><span class="nm">${esc(s.kind)} ${esc(s.name)}</span><span class="cp">${refBadge(s.loc)}</span></div>
        ${s.note ? `<div class="x">${esc(s.note)}</div>` : ""}
      </div>
      ${s.fields.length ? `<div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>成员</th><th>类型 / 赋值表达式</th><th>注释</th><th>行号</th></tr></thead>
        <tbody>${rows.map((f) =>
          `<tr><td><code>${esc(f.name)}</code></td><td style="font-family:var(--mono);font-size:11.8px">${esc(f.type)}</td><td style="font-size:12.2px;color:var(--ink-2)">${esc(f.comment || "")}</td><td>${refBadge(f.base + ":" + f.line)}</td></tr>`
        ).join("") || `<tr><td colspan="4"><div class="empty">没有匹配的成员</div></td></tr>`}</tbody>
      </table></div>` : `<div class="empty">基类无 __init__ 成员（方法见模块页）</div>`}
      <p style="font-size:12.4px;color:var(--ink-3)">共 ${s.fields.length} 项，按源码顺序。点行号复制路径。</p>`;
  }

  /* ---------------- 参数手册 ---------------- */
  const ps = { q: "", c: "all", trap: false, sort: "impact" };
  function renderParams() {
    const comps = ["all", ...new Set(D.params.map((p) => p.c))];
    $("#p9").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">PARAMETERS</div>
      <h2>${D.params.length} 个值得看的参数</h2>
      <p>按「影响大 / 常调 / 易误解」三个标准策展，横跨三个仓库。默认值全部由脚本从源码 AST/签名解析或 notebook 提取，不手抄。</p>
    </div>

    <h3 class="sec">筛选标准 <span class="sub">为什么是这些，不是全部</span></h3>
    <div class="tbl-wrap"><table class="tbl">
      <thead><tr><th>标准</th><th>含义</th></tr></thead>
      <tbody>${D.criteria.map((c) => `<tr><td>${c.k}</td><td>${c.x}</td></tr>`).join("")}</tbody>
    </table></div>

    <div class="toolbar">
      <input type="search" id="pQ" placeholder="搜索参数名或说明，例如 lr / stride / padding / head">
      <select id="pC"><option value="all">全部仓库</option>${comps.slice(1).map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select>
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
    <div id="pBody"></div>`;

    $("#pQ").oninput = (e) => { ps.q = e.target.value.trim().toLowerCase(); drawParams(); };
    $("#pC").onchange = (e) => { ps.c = e.target.value; drawParams(); };
    $("#pS").onchange = (e) => { ps.sort = e.target.value; drawParams(); };
    $("#pTrap").onclick = () => {
      ps.trap = !ps.trap;
      $("#pTrap").classList.toggle("on", ps.trap);
      drawParams();
    };
    drawParams();
  }

  function drawParams() {
    let list = D.params.filter((p) => {
      if (ps.c !== "all" && p.c !== ps.c) return false;
      if (ps.trap && !p.T) return false;
      if (ps.q && !(p.n + p.x + p.c + p.d).toLowerCase().includes(ps.q)) return false;
      return true;
    });
    list = list.slice().sort((a, b) => ps.sort === "name" ? a.n.localeCompare(b.n) : b[ps.sort === "impact" ? "I" : "F"] - a[ps.sort === "impact" ? "I" : "F"]);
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
          ${refBadges(p.loc)}
        </div>
      </div>`).join("") || `<div class="empty">没有符合条件的参数</div>`;
  }

  /* ---------------- CNN 层形状表 ---------------- */
  function renderLayers() {
    const lp = {};
    D.verify.layer_params.forEach((x) => { lp[x.name] = x.params; });
    $("#p10").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">CNN LAYER TABLE</div>
      <h2>nn_10.json 全 ${D.cnnLayers.length} 层形状表 + 逐层参数量</h2>
      <p>全部由脚本从 <code>public/assets/data/nn_10.json</code> 解析：层名、输入/输出形状、神经元数、核形状、参数量。合计 <b>${D.verify.total_params.toLocaleString()}</b> 参数——注意 docstring 说的 7000 是 cs231n 原版，本仓库 10 通道版实际 6,440，两个数都列出不混淆。</p>
    </div>
    <div class="tbl-wrap"><table class="tbl">
      <thead><tr><th>#</th><th>层名</th><th>输入形状</th><th>输出形状</th><th>神经元</th><th>核形状</th><th>参数量</th></tr></thead>
      <tbody>${D.cnnLayers.map((l) => `<tr>
        <td>${l.index}</td>
        <td><code>${esc(l.name)}</code></td>
        <td style="font-family:var(--mono);font-size:11.6px">${l.input_shape ? "[" + l.input_shape.join(",") + "]" : "—"}</td>
        <td style="font-family:var(--mono);font-size:11.6px">[${l.output_shape.join(",")}]</td>
        <td>${l.num_neurons}</td>
        <td style="font-family:var(--mono);font-size:11.6px">${l.kernel_shape ? "[" + l.kernel_shape.join(",") + "]" : "—"}</td>
        <td style="font-family:var(--mono)">${lp[l.name] !== undefined ? lp[l.name].toLocaleString() : "0"}</td>
      </tr>`).join("")}</tbody>
    </table></div>
    <div class="prose">
      <p><b>形状账本怎么读</b>：每个 3×3 conv 边长 -2（64→62→60），每个 2×2 pool 减半（60→30，26→13，9→4 因为 VALID 奇数裁边：9→8→4）。通道恒 10。flatten 把 4×4×10 拉平成 160，output 全连接 160→10。</p>
      <p><b>核形状 [3,3,3] 的含义</b>：高×宽×输入通道。第一层输入 RGB 3 通道所以是 3×3×3；后面层输入 10 通道所以是 3×3×10。每个核再加 1 个 bias。conv_1_1：10 核 × (27+1) = 280 参数。</p>
    </div>`;
  }

  /* ---------------- 术语表 ---------------- */
  function renderGlossary() {
    $("#p11").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">GLOSSARY</div>
      <h2>术语表：先把词对上，再谈机制</h2>
      <p>统一「英文 → 中文 → 一句话解释」，正文用的都是这套。特别注意：多头是 reshape 不是多模块、padding 在教学版是 TODO、VALID 奇数裁边不补零、grad 是 += 累加、TinyVGG 类与实际训练模型不一致。</p>
    </div>
    <div class="toolbar"><input type="search" id="glQ" placeholder="搜索术语，例如 attention / 卷积 / 梯度 / 池化"></div>
    <div class="gloss" id="glBody"></div>`;
    const draw = () => {
      const q = $("#glQ").value.trim().toLowerCase();
      const list = D.glossary.filter((g) => !q || (g.en + g.cn + g.x).toLowerCase().includes(q));
      $("#glBody").innerHTML = list.map((g) =>
        `<div class="gcard"><div class="en">${esc(g.en)}</div><div class="cn">${esc(g.cn)}</div><div class="x">${esc(g.x)}</div></div>`
      ).join("") || `<div class="empty">没有匹配的术语</div>`;
    };
    $("#glQ").oninput = draw;
    draw();
  }

  /* ---------------- 自检清单 ---------------- */
  function renderChecklist() {
    const cls = { 源码支撑: "b-src", 注释说明: "b-cmt", 推断: "b-inf", 未确认: "b-unk" };
    const count = (k) => D.checklist.filter((i) => i.c === k).length;
    $("#p12").innerHTML = `
    <div class="hero">
      <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">SELF CHECK</div>
      <h2>自检清单：哪条有源码撑，哪条是我推的</h2>
      <p>全部「结论级」说法都在下面，可逐条去核。标「推断」的由代码结构推出但源码未明说；没找到证据的不编。演进年份（1958/1986/1998/2017）是历史常识，单独标注。</p>
    </div>
    <div class="cards">
      <div class="card"><div class="n" style="color:var(--ok)">${count("源码支撑")}</div><div class="l">源码支撑</div><div class="d">能指到具体代码行为</div></div>
      <div class="card"><div class="n" style="color:var(--accent)">${count("注释说明")}</div><div class="l">注释说明</div><div class="d">作者写在注释里的意图（引原话）</div></div>
      <div class="card"><div class="n" style="color:var(--infer)">${count("推断")}</div><div class="l">推断</div><div class="d">结构合理但源码未明说</div></div>
      <div class="card"><div class="n" style="color:var(--warn)">${count("未确认")}</div><div class="l">未确认</div><div class="d">没找到，不编</div></div>
    </div>
    <div class="tbl-wrap"><table class="tbl">
      <thead><tr><th>结论</th><th>可信度</th><th>依据</th><th>说明</th></tr></thead>
      <tbody>${D.checklist.map((i) => `<tr>
          <td>${i.i}</td>
          <td><span class="badge ${cls[i.c] || "b-unk"}">${i.c}</span></td>
          <td style="font-family:var(--mono);font-size:11.6px">${refBadges(i.loc)}</td>
          <td>${i.n}</td></tr>`).join("")}</tbody>
    </table></div>
    <h3 class="sec">这份报告是怎么生成的</h3>
    <div class="prose">
      <ul>
        <li><code>tools/scan.py</code>：AST + 正则解析三个仓库产出 <code>data/facts.json</code>——micrograd 8 个类的成员/方法/默认参数、cnn.js 22 个函数签名、tiny-vgg 40 个全局变量、nn_10.json 17 层形状与权重、GPTConfig 7 字段、全部锚点行号。</li>
        <li><code>tools/verify_demos.py</code>：实际运行 micrograd（README 表达式 g=24.7041/a.grad=138.8338 复现一致）+ 等价复刻卷积/池化 + 统计 6,440 参数 + 2000 次点积采样，产出 <code>data/verify.json</code>。网页交互演示的数值全部来自这里。</li>
        <li><code>tools/refs.py</code> + <code>build_data.py</code>：人工讲解 + 脚本事实装配成 <code>assets/data.js</code>；任一引用对不上（锚点不存在 / 行文本不符 / notebook 行漂移），构建直接失败。</li>
      </ul>
      <p><b>页面里的行号是构建时从源码读出来的。</b>你 clone 的版本不同行号会漂移，但符号名和文件路径仍然有效。基线：micrograd ${esc(D.meta.mgCommit)}、cnn-explainer ${esc(D.meta.ceCommit)}、nanoGPT ${esc(D.meta.ngCommit)}。</p>
    </div>`;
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
    renderLayers();
    renderGlossary();
    renderChecklist();
    gradLabInit();
    convLabInit();
    attnLabInit();
    initAnim();
    initArch();
    anim.render();
    window.addEventListener("hashchange", () => activate(location.hash.slice(1) || "p0"));
    activate(location.hash.slice(1) || "p0");
  }

  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", boot) : boot();
})();
