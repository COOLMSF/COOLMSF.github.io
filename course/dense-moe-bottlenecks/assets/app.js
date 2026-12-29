/* Dense vs MoE 全景课：原生 JavaScript，无网络/后端依赖。 */
(function () {
  "use strict";
  const D = window.DENSE_MOE_COURSE;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const PROJECT = {vllm: "vLLM", nvidia: "NVIDIA 官方文档"};
  const SECTIONS = [
    {id:"p0",idx:"00",nav:"全景与核心纠偏",group:"从这里开始"},
    ...D.modules.map((m,i)=>({id:m.id,idx:String(i+1).padStart(2,"0"),nav:m.nav,group:i===0?"九模块源码课":null})),
    {id:"p10",idx:"10",nav:"Batch × 路由倾斜实验",group:"交互实验台"},
    {id:"p11",idx:"11",nav:"FLOPs 与权重读取估算"},
    {id:"p12",idx:"12",nav:"显存与 KV 容量计算器"},
    {id:"p13",idx:"13",nav:"瓶颈诊断树"},
    {id:"p14",idx:"14",nav:"数据结构浏览器",group:"随身工具"},
    {id:"p15",idx:"15",nav:"参数手册"},
    {id:"p16",idx:"16",nav:"中英术语表"},
    {id:"p17",idx:"17",nav:"源码基线与可信度自检"}
  ];
  const state = {
    model:"moe", flow:"full", step:0, playing:false,
    routeSeed:7, structure:0,
    paramQuery:"", paramCategory:"all", paramSelection:"all", paramSort:"curated",
    termQuery:"", checkFilter:"all", diagnosis:"low"
  };
  let timer = null;

  function ref(r) {
    if (!r) return "";
    const official = r.project === "nvidia";
    return `<a class="ref ${official?"official":""}" href="${esc(r.url)}" target="_blank" rel="noopener" title="${esc(r.text || r.loc)}">${official?"官方 · ":""}${esc(r.loc)}</a>`;
  }
  function refs(list) {
    if (!list || !list.length) return "";
    return `<div class="files"><span class="files-label">固定提交 / 官方来源 · 点击查看</span>${list.map(ref).join("")}</div>`;
  }
  function officialRef(doc, quote) {
    const row = D.meta.official.find(x=>x.id===doc);
    return {project:"nvidia", loc:row.section, url:row.url, text:row.quotes[quote]};
  }
  function badgeClass(c) {
    if (c === "源码支撑" || c === "源码明确实现") return "b-src";
    if (c === "注释说明") return "b-comment";
    if (c === "官方文档") return "b-doc";
    if (c === "推断") return "b-infer";
    return "b-unknown";
  }
  function badge(c) { return `<span class="badge ${badgeClass(c)}">${esc(c)}</span>`; }
  function pager(id) {
    const i = SECTIONS.findIndex(x=>x.id===id), prev=SECTIONS[i-1], next=SECTIONS[i+1];
    return `<nav class="pager" aria-label="上一节和下一节">${prev?`<a href="#${prev.id}">← ${prev.idx} ${esc(prev.nav)}</a>`:"<span></span>"}${next?`<a href="#${next.id}">${next.idx} ${esc(next.nav)} →</a>`:"<span></span>"}</nav>`;
  }
  function numField(id,label,value,min,max,step=1,note="") {
    return `<label class="field" for="${id}">${label}<input type="number" id="${id}" value="${value}" min="${min}" max="${max}" step="${step}">${note?`<small>${esc(note)}</small>`:""}</label>`;
  }
  function formatNum(n, digits=2) {
    if (!Number.isFinite(n)) return "—";
    const a=Math.abs(n);
    if (a>=1e12) return (n/1e12).toFixed(digits)+" T";
    if (a>=1e9) return (n/1e9).toFixed(digits)+" G";
    if (a>=1e6) return (n/1e6).toFixed(digits)+" M";
    if (a>=1e3) return (n/1e3).toFixed(digits)+" K";
    return n.toFixed(a<10?digits:0);
  }
  function gib(bytes) { return bytes / (1024 ** 3); }
  function positiveInt(id,min,max) {
    const el=$("#"+id), n=Number(el.value);
    if (!Number.isSafeInteger(n)||n<min||n>max) throw new Error(`${id} 请输入 ${min}–${max} 的整数`);
    return n;
  }
  function positiveNumber(id,min,max) {
    const n=Number($("#"+id).value);
    if (!Number.isFinite(n)||n<min||n>max) throw new Error(`${id} 请输入 ${min}–${max} 的数值`);
    return n;
  }

  function buildShell() {
    $("#nav").innerHTML = SECTIONS.map(s=>`${s.group?`<div class="nav-group">${s.group}</div>`:""}<a href="#${s.id}" data-route="${s.id}"><span class="idx">${s.idx}</span>${esc(s.nav)}</a>`).join("");
    $("#pages").innerHTML = SECTIONS.map(s=>`<section class="page" id="${s.id}" aria-labelledby="title-${s.id}"></section>`).join("");
    $("#p0").innerHTML = home();
    D.modules.forEach(renderModule);
    $("#p10").innerHTML = routingLabPage();
    $("#p11").innerHTML = flopsLabPage();
    $("#p12").innerHTML = memoryLabPage();
    $("#p13").innerHTML = diagnosisPage();
    $("#p14").innerHTML = structuresPage();
    $("#p15").innerHTML = paramsPage();
    $("#p16").innerHTML = glossaryPage();
    $("#p17").innerHTML = checksPage();
    bindTools();
    renderArch();
    renderPlayer();
    updateRouting();
    updateFlops();
    updateMemory();
    renderDiagnosis();
    renderStructure();
    renderParams();
    renderTerms();
    renderChecks();
  }

  function home() {
    return `<div class="hero"><span class="eyebrow">LLM INFERENCE · DENSE VS MOE · EVIDENCE FIRST</span><h2 id="title-p0">GPU 没到 100%，<br><em>瓶颈到底在哪里？</em></h2><p class="intro">Dense 与 MoE 可能显示同一个利用率数字，却在浪费完全不同的资源：矩阵规模、权重读取、Kernel 空隙、集合通信、专家倾斜或 KV 容量。先建立双路径心智模型，再回到固定 vLLM 源码和 NVIDIA 官方指标定义。</p><div class="hero-actions"><a class="btn primary" href="#m2">开始双路径主流程 →</a><a class="btn" href="#p10">打开路由倾斜实验</a><a class="btn" href="#p17">先看证据边界</a></div><div class="meta-row"><span class="pill">18 个教学步骤 · 按分支显示</span><span class="pill">9 个模块 · 每节六项拆解</span><span class="pill">28 个参数 · AST 提取</span><span class="pill">官方指标定义 · 不冒充实测</span></div></div>
    <div class="lead"><b>核心纠偏：</b>“GPU 利用率没到 100%，所以两者都不是 compute-bound”是过强推断。低于 100% 不能排除局部计算受限；达到 100% 也不能证明 Tensor Core、SM 或 FLOPs 已打满。${refs([officialRef("nvml_util","gpu"),officialRef("dcgm_profiling","bound_caveat")])}</div>
    <h3 class="sec">可点击全景架构 <small>切换分支，虚化的路径不参与当前讲解</small></h3>
    <div class="segmented" aria-label="选择模型路径"><button class="btn dense" data-model="dense">Dense：统一 FFN</button><button class="btn moe" data-model="moe">MoE：稀疏专家</button></div>
    <div class="arch-wrap" id="archHost"></div><p class="arch-note">架构图表示职责与数据流，不表示所有部署都有固定数量的进程、线程、GPU 或通信调用。点击节点进入对应模块。</p>
    <div class="cards"><div class="stat"><strong>${D.meta.anchorCount}</strong><b>源码锚点</b><span>正则与 AST 扫描，链接固定到 commit。</span></div><div class="stat"><strong>${D.structures.length} / ${D.meta.fieldCount}</strong><b>结构 / 字段</b><span>字段位置和声明表达式自动生成。</span></div><div class="stat"><strong>${D.glossary.length}</strong><b>中英术语</b><span>从 GPU-Util 到 EPLB，一站式查词。</span></div><div class="stat"><strong>${D.checks.length}</strong><b>可信度自检</b><span>官方、源码、注释、推断、未确认分开。</span></div></div>
    <h3 class="sec">原始论述中，哪些对，哪些需要加边界？</h3><div class="verdict-grid"><article class="verdict good"><h3>可以保留的判断</h3><p><b>同一个利用率数字，瓶颈可以不同。</b>Dense 可能受矩阵规模、权重带宽或 TP 通信影响；MoE 还可能有路由、Padding、Dispatch/Combine 与专家倾斜。</p><p><b>MoE 的总参数与激活参数要分账。</b>稀疏激活不自动等于权重显存同比例减少；KV 可用量需结合完整画像。</p><p><b>小 Batch 与负载不均值得单独实验。</b>它们改变专家矩阵工作量与最忙 Rank，不能只看全局平均。</p></article><article class="verdict bad"><h3>必须修正的绝对化</h3><p><b>不是：</b>GPU-Util &lt;100% ⇒ 不是 compute-bound。</p><p><b>不是：</b>所有 MoE 都执行两次 All-to-All。后端可能是 AG/RS、DeepEP、NVLink、passthrough 等。</p><p><b>不是：</b>MoE 在未跑满时必然比 Dense 差，或总参数更大就必然质量更高。质量与端到端性能都需要独立评测。</p></article></div>
    <h3 class="sec">建议学习顺序</h3><div class="prose"><ol><li><b>先走 02 主流程：</b>分别选择 Dense 和 MoE，观察共同前端在哪里分岔。</li><li><b>再做三个实验：</b>10 看 Padding/最忙 Rank，11 看 FLOPs/权重读取，12 看 KV 容量。</li><li><b>最后形成诊断习惯：</b>13 选择症状，08 建立指标矩阵，17 核对哪些是实测、哪些只是推断。</li></ol><p>本页没有运行真实 GPU Benchmark。实验中的路由、负载和容量是教学模型，用来理解变量关系；不要拿它们作为生产配置推荐值。</p></div>${pager("p0")}<div class="footer">主证据：vLLM <code>f07ca06331e194be6b7ef56504f38a0f258535ee</code>；指标定义：NVIDIA NVML 与 DCGM 官方文档。生成工具：<code>course/dense-moe-bottlenecks/tools/</code>。</div>`;
  }

  function archSVG() {
    const dim = p => state.model !== p ? " dim" : "";
    const node=(x,y,w,h,a,b,route,cls="")=>`<g class="node${cls}" data-target="${route}" tabindex="0" role="link" aria-label="${a}，进入${route}"><rect class="box" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/><text x="${x+w/2}" y="${y+22}" text-anchor="middle">${a}</text><text class="small" x="${x+w/2}" y="${y+39}" text-anchor="middle">${b}</text></g>`;
    const line=(x1,y1,x2,y2,cls="")=>`<line class="line ${cls}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`;
    return `<svg class="arch" viewBox="0 0 940 510" xmlns="http://www.w3.org/2000/svg" aria-label="Dense 与 MoE 推理瓶颈全景图"><defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7" fill="none" stroke="var(--accent)"/></marker><marker id="arrow-gray" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7" fill="none" stroke="var(--faint)"/></marker></defs>
      <rect class="lane" x="12" y="12" width="916" height="94" rx="10"/><text class="lane-label" x="25" y="32">共享服务层 · 请求画像与工作量</text>
      ${node(25,45,130,48,"① HTTP / SSE","请求与流式输出","m4")}${node(185,45,145,48,"② Scheduler","Token / 序列预算","m7")}${node(360,45,150,48,"③ Attention + KV","历史上下文与容量","m3")}${node(540,45,120,48,"④ FFN 分岔","Dense 或 MoE","m2")}${line(155,69,185,69)}${line(330,69,360,69)}${line(510,69,540,69)}
      <g class="dense${dim("dense")}"><rect class="lane" x="12" y="126" width="916" height="105" rx="10"/><text class="lane-label" x="25" y="147">Dense 分支 · 同一组权重</text>${node(75,160,165,53,"Gate / Up GEMM","整批 Token 共用权重","m5"," dense")}${node(300,160,150,53,"Activation","可能与量化融合","m5"," dense")}${node(510,160,150,53,"Down GEMM","恢复 hidden size","m5"," dense")}${line(600,93,600,118)}${line(600,118,157,118,"dense-line")}${line(157,118,157,160,"dense-line")}${line(240,186,300,186,"dense-line")}${line(450,186,510,186,"dense-line")}</g>
      <g class="moe${dim("moe")}"><rect class="lane" x="12" y="249" width="916" height="146" rx="10"/><text class="lane-label" x="25" y="270">MoE 分支 · Token → Top-K → 专家工作块</text>${node(25,287,115,52,"Router","专家 Logits","m5"," moe")}${node(158,287,110,52,"Top-K","T × K 路由项","m5"," moe")}${node(286,287,125,52,"Dispatch","后端依配置","m6"," moe")}${node(429,287,125,52,"Permute + Pad","按专家块对齐","m5"," moe")}${node(572,287,145,52,"Grouped GEMM","expert_ids 选权重","m5"," moe")}${node(735,287,120,52,"Combine","加权 / 归约","m2"," moe")}${line(660,93,660,239,"moe-line")}${line(660,239,82,239,"moe-line")}${line(82,239,82,287,"moe-line")}${line(140,313,158,313,"moe-line")}${line(268,313,286,313,"moe-line")}${line(411,313,429,313,"moe-line")}${line(554,313,572,313,"moe-line")}${line(717,313,735,313,"moe-line")}${node(330,349,250,34,"最忙 Rank / 集合通信等待","平均值可能掩盖热点","m6"," moe")}</g>
      <rect class="lane" x="12" y="414" width="916" height="82" rx="10"/><text class="lane-label" x="25" y="435">观测与诊断 · 服务、设备、Kernel / 通信三种粒度</text>${node(60,446,170,37,"TTFT / ITL / Queue","服务指标","m8"," observe")}${node(280,446,170,37,"SM / Tensor / DRAM","硬件计数器","m8"," observe")}${node(500,446,170,37,"Profiler / Trace","Kernel 与空隙","m9"," observe")}${node(720,446,150,37,"显存 / KV 画像","容量与并发","m3"," observe")}<path class="dash" d="M795 339 L795 425"/><path class="dash" d="M585 213 L585 425"/></svg>`;
  }
  function renderArch() {
    const host=$("#archHost");
    if (host) host.innerHTML=archSVG();
    $$("[data-model]").forEach(b=>{
      const active=b.dataset.model===state.model;
      b.classList.toggle("active",active);
      b.setAttribute("aria-pressed",String(active));
    });
  }

  function renderModule(m) {
    const extra = m.id==="m2"?`<div id="journeyPlayer"></div><div class="dual-rails"><div class="rail dense"><b>Dense 观察重点</b>整批矩阵形状、统一权重读取、投影后端与 TP 通信。小 Batch 不等于必然 memory-bound。</div><div class="rail moe"><b>MoE 观察重点</b>每专家 Token 数、Padding、激活专家并集、Dispatch/Combine、最忙 Rank 与 Workspace。</div></div>`:
      m.id==="m3"?moduleMemoryExtra():
      m.id==="m5"?moduleKernelExtra():
      m.id==="m8"?metricMatrix():
      m.id==="m9"?debugExtra():"";
    const params=m.params.map(name=>{const p=D.parameters.find(x=>x.name===name);return p?`<a class="param-chip" href="#p15" data-param-jump="${esc(name)}">${esc(name)} = ${esc(p.default)}</a>`:"";}).join("");
    $("#"+m.id).innerHTML=`<div class="hero"><span class="eyebrow">MODULE ${m.id.slice(1)} / 09</span><h2 id="title-${m.id}">${esc(m.title)}</h2><p class="intro">${esc(m.definition)}</p></div><div class="analogy"><span class="label">生活化类比</span><p>${esc(m.analogy)}</p></div><div class="claim-list">${m.claims.map(c=>`<article class="claim"><div class="claim-head">${badge(c.confidence)}<span>${esc(c.text)}</span></div>${refs(c.refs)}</article>`).join("")}</div>${extra}<h3 class="sec">关键文件、结构体与函数</h3><div class="code">${m.files.map(r=>esc(r.loc)).join("\n")}</div>${refs(m.files)}<h3 class="sec">关键参数与扫描声明值 <small>点击可跳参数手册</small></h3><div class="param-chips">${params}</div><h3 class="sec">调用链 / 数据流</h3><div class="flow-note">${esc(m.flow)}</div><h3 class="sec">为什么这样设计</h3><div class="prose"><p>${esc(m.why)}</p></div>${refs(m.whyRefs)}<div class="pitfall"><b>常见误区：</b>${esc(m.pitfall)}</div>${refs(m.pitfallRefs)}${pager(m.id)}`;
  }
  function moduleMemoryExtra() {
    return `<div class="math-flow"><span class="math-node"><b>Requested memory</b><span>实例显存预算</span></span><span class="math-arrow">−</span><span class="math-node"><b>Non-KV profile</b><span>权重 / 激活 / 其他</span></span><span class="math-arrow">−</span><span class="math-node"><b>Graph estimate</b><span>按配置估计</span></span><span class="math-arrow">=</span><span class="math-node"><b>Available KV</b><span>再换算块与请求容量</span></span></div><div class="lead">打开 <a href="#p12">12 号显存实验台</a>，可分别改变每 GPU 权重、其他非 KV 占用、Graph、KV 形状和平均上下文。计算结果只是简化预算，不包含所有分配器和模型特性。</div>`;
  }
  function moduleKernelExtra() {
    return `<div class="math-flow"><span class="math-node"><b>T Tokens</b><span>原始 Batch</span></span><span class="math-arrow">→</span><span class="math-node"><b>T × K Routes</b><span>Token-Expert 项</span></span><span class="math-arrow">→</span><span class="math-node"><b>Count[e]</b><span>每专家工作量</span></span><span class="math-arrow">→</span><span class="math-node"><b>ceil(Count/B) × B</b><span>块对齐与 Padding</span></span><span class="math-arrow">→</span><span class="math-node"><b>expert_ids</b><span>选择专家矩阵</span></span></div><div class="lead">打开 <a href="#p10">10 号路由实验</a>，观察 Batch、Top-K、专家数、Block Size 与路由偏斜如何改变激活专家并集、Padding 和最忙 Rank。</div>`;
  }
  function metricMatrix() {
    const cards=[
      ["NVML GPU-Util","采样期是否有 Kernel 执行的时间比例。","不能证明 SM 占用、Tensor 吞吐或 FLOPs 达成率。"],
      ["DCGM SM Activity","至少一个 Warp 活跃的 SM 时间比例。","等待内存的 Warp 也算 active；不等于高效计算。"],
      ["Tensor / DRAM Activity","分别观察 Tensor pipe 与设备内存活动。","单个高值仍不能独立证明 compute/memory-bound。"],
      ["TTFT / ITL / Queue","定位首 Token、后续 Token 与排队。","不能直接指出某个 GPU Kernel 的根因。"],
      ["Torch / Nsight Trace","观察 Kernel、集合通信和主机提交时间线。","采集窗口与开销需要控制，不能代表所有 workload。"],
      ["FLOPs / Bytes 解析模型","比较模型结构下的理论工作量。","不能代替真实路由、Cache、硬件效率与通信测量。"]
    ];
    return `<h3 class="sec">一张指标能回答什么，不能回答什么</h3><div class="metric-matrix">${cards.map(c=>`<article class="metric-card"><h4>${c[0]}</h4><p class="can">能：${c[1]}</p><p class="cannot">不能：${c[2]}</p></article>`).join("")}</div>${refs([officialRef("nvml_util","gpu"),officialRef("dcgm_profiling","active_caveat"),officialRef("dcgm_profiling","bound_caveat")])}`;
  }
  function debugExtra() {
    return D.conditionals.map(c=>`<h3 class="sec">条件与宏的实际边界</h3><div class="code">if TYPE_CHECKING:\n    pass\n\n# 运行时：TYPE_CHECKING 通常为 False\n# 这是 Python typing 条件，不是 C 预处理宏；硬件/后端分支不作静态展开。</div><p class="prose"><b>${esc(c.macro)}：${c.enabled?"启用":"未启用"}。</b>${esc(c.basis)}</p>${refs(c.refs)}`).join("")+`<h3 class="sec">本地复现扫描</h3><div class="code">python3 ~/git/hexo/source/course/dense-moe-bottlenecks/tools/scan.py\npython3 ~/git/hexo/source/course/dense-moe-bottlenecks/tools/build_data.py\npython3 ~/git/hexo/source/course/dense-moe-bottlenecks/tools/check_course.py</div><p class="arch-note">扫描会拒绝已变化的提交、缺失锚点、字段与官方引文。静态检查不等于 GPU 运行时测试。</p>`;
  }

  function visibleSteps() {
    return D.steps.filter(s=>(s.path==="both"||s.path===state.model)&&(state.flow==="full"||s.quick));
  }
  function setModel(model) {
    if (model===state.model) return;
    const current=visibleSteps()[state.step];
    state.model=model;
    const steps=visibleSteps();
    const idx=steps.findIndex(s=>current&&s.id===current.id);
    state.step=idx>=0?idx:0;
    pause();
    renderArch();
    renderPlayer();
  }
  function renderPlayer() {
    const host=$("#journeyPlayer"); if(!host)return;
    const steps=visibleSteps();
    if(state.step>=steps.length)state.step=steps.length-1;
    const s=steps[state.step];
    host.innerHTML=`<div class="player" aria-label="Dense 与 MoE 主流程交互播放器"><div class="player-top"><span class="player-title">主流程 · ${state.model==="dense"?"Dense":"MoE"} · ${state.flow==="full"?"完整":"快速"}</span><button class="btn dense ${state.model==="dense"?"active":""}" data-model="dense">Dense</button><button class="btn moe ${state.model==="moe"?"active":""}" data-model="moe">MoE</button><button class="btn ${state.flow==="full"?"active":""}" data-flow="full">完整路径</button><button class="btn ${state.flow==="quick"?"active":""}" data-flow="quick">快速路径</button></div><div class="step-tabs" aria-label="选择步骤">${steps.map((x,i)=>`<button class="step-tab ${x.path} ${i===state.step?"current":i<state.step?"done":""}" data-step-index="${i}" aria-label="第 ${x.id+1} 步 ${esc(x.title)}" ${i===state.step?'aria-current="step"':""}>${String(x.id+1).padStart(2,"0")}</button>`).join("")}</div><div class="step-body" aria-live="polite"><span class="step-kicker">${String(state.step+1).padStart(2,"0")} / ${String(steps.length).padStart(2,"0")} · ${esc(s.phase)} · ${esc(s.path==="both"?"共享路径":s.path.toUpperCase())}</span><h4>${esc(s.title)}</h4><div class="step-actor">角色：${esc(s.actor)}</div><div class="io-grid"><div class="io"><b>输入 INPUT</b>${esc(s.input)}</div><div class="io process"><b>处理 PROCESS</b>${esc(s.process)}</div><div class="io"><b>输出 OUTPUT</b>${esc(s.output)}</div></div><div class="analogy"><span class="label">生活类比</span><p>${esc(s.analogy)}</p></div><p class="step-explain">${badge(s.confidence)} <b>观察点：</b>${esc(s.metric||"把输入、处理、输出连起来，再点证据看对应实现。")}</p>${refs(s.refs)}</div><div class="timeline-track"><div class="timeline-fill" style="width:${(state.step+1)/steps.length*100}%"></div></div><div class="player-bottom"><button class="btn" data-player="prev" ${state.step===0?"disabled":""}>← 上一步</button><button class="btn primary" data-player="play">${state.playing?"暂停":"自动播放"}</button><button class="btn" data-player="next">${state.step===steps.length-1?"重新播放":"下一步 →"}</button><span class="status">${state.playing?"每 2.4 秒前进一步 · 概念动画，不是耗时测量":state.step===steps.length-1?"当前路径走完：可切换另一模型对照":"点击步骤编号可跳转；左右方向键也可切换"}</span></div></div>`;
  }
  function playerAction(action) {
    const steps=visibleSteps();
    if(action==="play") {
      if(state.playing){pause();renderPlayer();return;}
      if(state.step===steps.length-1)state.step=0;
      state.playing=true;renderPlayer();
      timer=setInterval(()=>{if(state.step>=visibleSteps().length-1){pause();renderPlayer();}else{state.step++;renderPlayer();}},2400);
      return;
    }
    pause();
    if(action==="prev")state.step=Math.max(0,state.step-1);
    if(action==="next")state.step=state.step===steps.length-1?0:state.step+1;
    renderPlayer();
  }
  function pause(){state.playing=false;clearInterval(timer);timer=null;}

  function routingLabPage() {
    return `<div class="hero"><span class="eyebrow">LAB 01 · DETERMINISTIC TEACHING SIMULATION</span><h2 id="title-p10">Batch × Top-K × 专家倾斜</h2><p class="intro">固定随机种子生成可复现的 Top-K 路由，按每个专家向上对齐到 Block Size。观察“总路由项相同，激活专家并集、Padding 和最忙 Rank 却不同”。这不是 vLLM GPU 执行器。</p></div><div class="lead"><b>教学模型：</b>均匀分布与 Zipf 型偏斜混合；专家按连续区间放入 EP Rank。没有模拟 EPLB 冗余副本、网络时延、Kernel 效率、Cache 或真实 Router Logits。${refs([D.checks[13].refs[0],D.checks[18].refs[0]])}</div><div class="lab"><div class="lab-grid">${numField("rtTokens","Batch Token 数 T",16,1,512)}${numField("rtExperts","逻辑专家数 N",8,2,64)}${numField("rtTopK","每 Token Top-K",2,1,8)}${numField("rtBlock","Block Size",4,1,128)}${numField("rtRanks","EP Rank 数",2,1,16)}<label class="field range" for="rtSkew">路由偏斜 <span id="rtSkewValue">0.35</span><input type="range" id="rtSkew" value="0.35" min="0" max="1" step="0.05"><small>0 = 均匀；1 = 强 Zipf 偏斜</small></label></div><div class="lab-actions"><button class="btn" data-route-preset="small">小 Batch 对照</button><button class="btn" data-route-preset="balanced">较大且均匀</button><button class="btn" data-route-preset="skewed">大 Batch 强偏斜</button><button class="btn" id="routeReseed">换一组可复现路由</button></div><div id="routeError" class="disclaimer" role="alert"></div><div id="routeResults" aria-live="polite"></div></div><div class="prose"><p><b>怎么读：</b>蓝色是真实路由项，橙色是为块对齐增加的 Padding。Rank 最大/平均负载只是按 Token 数的教学指标；EPLB 源码进一步提醒应按层观察最忙 Rank，而不是把所有层先平均。</p></div>${refs([D.checks[13].refs[0],D.checks[24].refs[0],D.checks[18].refs[0]])}${pager("p10")}`;
  }
  function seededRandom(seed) {
    let a=seed>>>0;
    return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
  }
  function routeModel(t,n,k,block,ranks,skew,seed) {
    const rng=seededRandom(seed), counts=Array(n).fill(0);
    const zipf=Array.from({length:n},(_,i)=>1/((i+1)**2));
    const zsum=zipf.reduce((a,b)=>a+b,0);
    const probs=zipf.map(z=>(1-skew)/n+skew*z/zsum);
    for(let token=0;token<t;token++) {
      const candidates=Array.from({length:n},(_,e)=>({e,key:Math.log(Math.max(rng(),1e-12))/probs[e]}));
      candidates.sort((a,b)=>b.key-a.key);
      for(let j=0;j<k;j++)counts[candidates[j].e]++;
    }
    const padded=counts.map(c=>c?Math.ceil(c/block)*block:0);
    const rankOf=e=>Math.min(ranks-1,Math.floor(e*ranks/n));
    const rankReal=Array(ranks).fill(0),rankPadded=Array(ranks).fill(0);
    counts.forEach((c,e)=>{rankReal[rankOf(e)]+=c;rankPadded[rankOf(e)]+=padded[e];});
    const total=t*k,totalPad=padded.reduce((a,b)=>a+b,0),active=counts.filter(c=>c>0).length;
    return {counts,padded,rankReal,rankPadded,total,totalPad,active,maxRank:Math.max(...rankReal),meanRank:total/ranks};
  }
  function updateRouting() {
    const host=$("#routeResults");if(!host)return;
    try {
      const t=positiveInt("rtTokens",1,512),n=positiveInt("rtExperts",2,64),k=positiveInt("rtTopK",1,8),block=positiveInt("rtBlock",1,128),ranks=positiveInt("rtRanks",1,16),skew=positiveNumber("rtSkew",0,1);
      if(k>n)throw new Error("Top-K 不能大于专家数；请降低 K 或增加专家");
      $("#rtSkewValue").textContent=skew.toFixed(2);
      const m=routeModel(t,n,k,block,ranks,skew,state.routeSeed+t*101+n*17+k*13+block*7+ranks);
      const padPct=(m.totalPad-m.total)/m.totalPad*100,imb=m.meanRank?m.maxRank/m.meanRank:0;
      $("#routeError").textContent="";
      host.innerHTML=`<div class="result-grid"><div class="result"><span>真实路由项 T × K</span><strong>${m.total}</strong><small>原始 Token ${t}，Top-${k}</small></div><div class="result"><span>激活专家并集</span><strong>${m.active} / ${n}</strong><small>Batch 内至少收到 1 项的专家</small></div><div class="result ${padPct>35?"warn":""}"><span>块对齐后 / Padding</span><strong>${m.totalPad} · ${padPct.toFixed(1)}%</strong><small>每专家 ceil(count / ${block}) × ${block}</small></div><div class="result ${imb>1.75?"warn":""}"><span>最忙 Rank / 平均</span><strong>${imb.toFixed(2)}×</strong><small>${m.maxRank} / ${m.meanRank.toFixed(1)} 路由项</small></div></div><div class="chart-scroll">${routingChart(m,n,block)}</div><div class="expert-table">${m.rankReal.map((v,i)=>`<div class="expert-cell ${v===m.maxRank&&m.maxRank>0?"hot":""}"><b>Rank ${i}</b>真实 ${v}<br>对齐 ${m.rankPadded[i]}</div>`).join("")}</div><div class="formula">seed = ${state.routeSeed+t*101+n*17+k*13+block*7+ranks} · 同样输入得到同样路由；改随机种子只改变样本，不改变公式。</div><div class="disclaimer">教学推断：这些数值说明工作分配和 Padding 如何变化，不等于 Kernel 时间、通信时间或吞吐变化。真实模型请捕获 Top-K，真实性能请 Profiling。</div>`;
    } catch(err) {
      $("#routeError").textContent=err.message;
      host.innerHTML="";
    }
  }
  function routingChart(m,n,block) {
    const w=Math.max(560,n*25+65),h=235,base=190,max=Math.max(1,...m.padded),slot=(w-55)/n,bw=Math.min(18,slot-3);
    const bars=m.counts.map((c,e)=>{
      const x=45+e*slot,realH=c/max*145,padH=m.padded[e]/max*145;
      return `<rect class="bar" x="${x}" y="${base-realH}" width="${bw}" height="${realH}" rx="2"><title>专家 ${e}：真实 ${c}，对齐 ${m.padded[e]}</title></rect><rect class="bar padding" x="${x}" y="${base-padH}" width="${bw}" height="${Math.max(0,padH-realH)}" rx="2"><title>Padding ${m.padded[e]-c}</title></rect>${n<=16||e%2===0?`<text x="${x+bw/2}" y="207" text-anchor="middle">E${e}</text>`:""}`;
    }).join("");
    return `<svg class="bar-chart" viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg" aria-label="每个专家的真实路由项和块对齐 Padding"><line class="axis" x1="40" y1="${base}" x2="${w-10}" y2="${base}"/><text x="12" y="18">Block ${block}</text><text x="12" y="34">蓝=真实</text><text x="12" y="50">橙=Padding</text>${bars}</svg>`;
  }
  function applyRoutePreset(name) {
    const presets={small:{rtTokens:4,rtExperts:16,rtTopK:2,rtBlock:16,rtRanks:4,rtSkew:.35},balanced:{rtTokens:256,rtExperts:16,rtTopK:2,rtBlock:16,rtRanks:4,rtSkew:0},skewed:{rtTokens:256,rtExperts:16,rtTopK:2,rtBlock:16,rtRanks:4,rtSkew:.95}};
    Object.entries(presets[name]).forEach(([id,v])=>{$("#"+id).value=v;});
    updateRouting();
  }

  function flopsLabPage() {
    return `<div class="hero"><span class="eyebrow">LAB 02 · ANALYTIC MODEL, NOT BENCHMARK</span><h2 id="title-p11">省了多少 FLOPs，<br>又可能读多少专家权重？</h2><p class="intro">公式直接对应 vLLM <code>v1/metrics/perf.py</code> 的 Dense/Routed FFN 估算。这里只比较 FFN 权重读取的简化模型，不计算 Attention、KV、Router、通信、Cache、Workspace 或实际 DRAM 总量。</p></div><div class="lab"><div class="lab-grid">${numField("fpD","Hidden size D",4096,1,32768)}${numField("fpDI","Dense intermediate DI",14336,1,131072)}${numField("fpMI","MoE intermediate MI",1408,1,131072)}${numField("fpT","Token 数 T",32,1,65536)}${numField("fpN","专家总数 N",64,1,1024)}${numField("fpK","Top-K",2,1,64)}${numField("fpL","对比层数 L",32,1,256)}${numField("fpWB","权重字节 / 元素",2,.25,8,.25)}</div><div id="flopsError" class="disclaimer" role="alert"></div><div id="flopsResults" aria-live="polite"></div></div><div class="formula">Dense FLOPs = 2 × D × 3 × DI × T × L\nRouted FLOPs = 2 × D × 3 × MI × (T × K) × L\nActivated experts = min(T × K, N)\nRouted weight bytes = 3 × D × MI × Activated experts × WeightBytes × L</div><div class="disclaimer">关键边界：源码在权重读取估算旁明确写着 “Assume perfect load balancing for now”。本实验因此只解释 Batch 内激活专家并集为什么重要，不能在强偏斜时冒充精确权重流量。未包含 Shared Expert、TP/PP/EP 除法和激活读写。</div>${refs([D.checks[22].refs[0],D.checks[23].refs[0],D.checks[24].refs[0],D.checks[25].refs[0]])}${pager("p11")}`;
  }
  function updateFlops() {
    const host=$("#flopsResults");if(!host)return;
    try {
      const d=positiveInt("fpD",1,32768),di=positiveInt("fpDI",1,131072),mi=positiveInt("fpMI",1,131072),t=positiveInt("fpT",1,65536),n=positiveInt("fpN",1,1024),k=positiveInt("fpK",1,64),l=positiveInt("fpL",1,256),wb=positiveNumber("fpWB",.25,8);
      if(k>n)throw new Error("Top-K 不能大于专家总数");
      const denseF=2*d*3*di*t*l,moeF=2*d*3*mi*t*k*l,active=Math.min(t*k,n),denseW=3*d*di*wb*l,moeW=3*d*mi*active*wb*l;
      $("#flopsError").textContent="";
      host.innerHTML=`<div class="compare-wrap"><table class="compare-table"><thead><tr><th>解析量</th><th>Dense FFN</th><th>MoE Routed FFN</th><th>MoE / Dense</th></tr></thead><tbody><tr><td>FFN FLOPs</td><td class="num">${formatNum(denseF)}</td><td class="num">${formatNum(moeF)}</td><td class="num">${(moeF/denseF).toFixed(3)}×</td></tr><tr><td>简化权重读取</td><td class="num">${formatNum(denseW)} B</td><td class="num">${formatNum(moeW)} B</td><td class="num">${(moeW/denseW).toFixed(3)}×</td></tr><tr><td>FLOPs / 权重字节<br><small>不是完整算术强度</small></td><td class="num">${(denseF/denseW).toFixed(2)}</td><td class="num">${(moeF/moeW).toFixed(2)}</td><td>只作同边界对照</td></tr></tbody></table></div><div class="result-grid"><div class="result"><span>MoE 路由项</span><strong>${t*k}</strong><small>T ${t} × K ${k}</small></div><div class="result"><span>估算激活专家</span><strong>${active} / ${n}</strong><small>min(T×K, N)，完美均衡模型</small></div><div class="result"><span>少算 / 多算</span><strong>${((1-moeF/denseF)*100).toFixed(1)}%</strong><small>负值表示此输入下 MoE FLOPs 更多</small></div><div class="result"><span>权重读取变化</span><strong>${((moeW/denseW-1)*100).toFixed(1)}%</strong><small>不是权重驻留显存变化</small></div></div><div class="disclaimer">不要把两个比值直接转成延迟或吞吐：还缺硬件峰值、实际路由、Cache 命中、Kernel 形状、通信与同步。若要真实比较，固定输入与版本后采集服务和 Profiler 指标。</div>`;
    } catch(err) {$("#flopsError").textContent=err.message;host.innerHTML="";}
  }

  function memoryLabPage() {
    return `<div class="hero"><span class="eyebrow">LAB 03 · SIMPLIFIED MEMORY BUDGET</span><h2 id="title-p12">权重占得多，<br>KV 还能容纳多少请求？</h2><p class="intro">按单个 GPU 做简化预算：先确定实例请求额度，再减去权重、其他非 KV 占用与 Graph 估计，最后用标准 MHA/GQA 的 K/V 元素公式估算每请求容量。不是 vLLM dummy profile 的替代品。</p></div><div class="lab"><div class="lab-grid">${numField("memGpu","GPU 总显存 GiB",80,1,2048)}${numField("memUtil","请求预算比例",.92,.01,1,.01)}${numField("memParams","此 GPU 权重参数 B",30,.001,10000,.001,"已按并行/分片摊到此 GPU")}${numField("memWB","权重字节 / 参数",2,.25,8,.25)}${numField("memOther","其他非 KV GiB",4,0,1024,.1,"激活 / Workspace / Buffer 等")}${numField("memGraph","CUDA Graph GiB",2,0,512,.1)}${numField("memLayers","KV 层数 L",32,1,512)}${numField("memHeads","KV 头数 H",8,1,256)}${numField("memDim","每头维度 D",128,1,1024)}${numField("memBytes","KV 字节 / 元素",2,.25,8,.25)}${numField("memTokens","平均 Token / 请求",4096,1,1048576)}</div><div id="memoryError" class="disclaimer" role="alert"></div><div id="memoryResults" aria-live="polite"></div></div><div class="formula">AvailableKV ≈ GPU × Util − Weight − OtherNonKV − Graph\nPerRequestKV = 2 × L × H × D × KVBytes × Tokens\nCapacity ≈ floor(AvailableKV / PerRequestKV)</div><div class="disclaimer">只适用于课程设定的标准 MHA/GQA 连续 K/V 元素模型。MLA、混合状态、滑窗、KV 量化 Scale、分页元数据、块对齐、TP 复制/分片、分配器和其他缓存需另算；“并发容量”也不等于 Scheduler 实际 admission。</div>${refs([D.checks[27].refs[0],D.checks[28].refs[0],D.checks[28].refs[1]])}${pager("p12")}`;
  }
  function updateMemory() {
    const host=$("#memoryResults");if(!host)return;
    try {
      const gpu=positiveNumber("memGpu",1,2048),util=positiveNumber("memUtil",.01,1),params=positiveNumber("memParams",.001,10000),wb=positiveNumber("memWB",.25,8),other=positiveNumber("memOther",0,1024),graph=positiveNumber("memGraph",0,512),l=positiveInt("memLayers",1,512),h=positiveInt("memHeads",1,256),d=positiveInt("memDim",1,1024),kb=positiveNumber("memBytes",.25,8),tokens=positiveInt("memTokens",1,1048576);
      const weights=gib(params*1e9*wb),requested=gpu*util,kv=requested-weights-other-graph,per=gib(2*l*h*d*kb*tokens),cap=kv>0?Math.floor(kv/per):0;
      $("#memoryError").textContent=kv<0?"当前输入的权重与非 KV 占用已超过请求预算：KV 为负，模型无法按此简化预算启动。":"";
      const values=[weights,other+graph,Math.max(0,kv),Math.max(0,gpu-weights-other-graph-Math.max(0,kv))],names=["weights","other","kv","free"];
      const stack=values.map((v,i)=>`<span class="${names[i]}" style="width:${Math.min(100,Math.max(0,v/gpu*100))}%" title="${names[i]} ${v.toFixed(2)} GiB"></span>`).join("");
      host.innerHTML=`<div class="result-grid"><div class="result"><span>此 GPU 权重</span><strong>${weights.toFixed(2)} GiB</strong><small>${params} B × ${wb} B / 参数</small></div><div class="result"><span>实例请求额度</span><strong>${requested.toFixed(2)} GiB</strong><small>${gpu} GiB × ${util}</small></div><div class="result ${kv<0?"warn":""}"><span>估算可用 KV</span><strong>${kv.toFixed(2)} GiB</strong><small>请求额度 − 权重 − 其他 − Graph</small></div><div class="result ${cap===0?"warn":""}"><span>理论平均请求容量</span><strong>${cap}</strong><small>每请求 ${per.toFixed(3)} GiB；不含调度限制</small></div></div><div class="memory-stack">${stack}</div><div class="memory-legend"><span><i style="background:var(--accent)"></i>权重</span><span><i style="background:var(--amber)"></i>其他 + Graph</span><span><i style="background:var(--teal)"></i>可用 KV</span><span><i style="background:var(--soft2)"></i>预算外 / 未用</span></div><div class="formula">权重 ${weights.toFixed(3)} + 其他 ${other.toFixed(3)} + Graph ${graph.toFixed(3)} + KV ${Math.max(0,kv).toFixed(3)} GiB；K 与 V 两份，每请求 ${tokens.toLocaleString()} Token。</div><div class="disclaimer">这个容量是理论平均值。实际并发还受请求长度分布、max_num_seqs、Token 预算、抢占、KV 块粒度、前缀共享与模型并行影响。</div>`;
    } catch(err) {$("#memoryError").textContent=err.message;host.innerHTML="";}
  }

  const DIAGNOSES = {
    low:{title:"GPU-Util 不高，但吞吐也低",subtitle:"先拆小工作量、主机空隙、带宽与通信，不先判“不是计算瓶颈”。",questions:["当前是 Prefill 还是 Decode？Batch Token 数、序列数和输出长度是多少？","NVML 之外，SM/Tensor/DRAM Activity 与每 Rank 时间线分别怎样？","是否存在 CPU 提交空隙、很多短 Kernel、集合通信等待或个别 Rank 热点？"],dense:"比较 GEMM 形状、权重读取、Kernel 间隙和具体 TP 后端；不要先假设一定 memory-bound。",moe:"再检查每专家 Token 数、Padding、激活专家并集、Dispatch/Combine 与最忙 Rank。",refs:[officialRef("dcgm_profiling","bound_caveat")]},
    ttft:{title:"第一个 Token 很慢",subtitle:"TTFT 不只是模型 Prefill，还可能包含接入、排队与发送。",questions:["Queue、Prefill、E2E Histogram 哪一段变长？","Prompt 是否更长、是否命中前缀缓存、是否被 Chunk 调度？","首个 Kernel 前是否存在主机/队列空隙？"],dense:"看整批 Prefill GEMM、Attention 与调度预算。",moe:"还要看 Prefill 大 Batch 下路由分布和通信是否形成长尾。",refs:[D.checks[32].refs[0],D.checks[32].refs[2]]},
    itl:{title:"开始输出后越来越慢",subtitle:"后续 Token 间隔要关联 KV、Decode、权重读取和持续通信。",questions:["ITL/TPOT 与 Decode Histogram 是否同步变化？","上下文增长是否带来 KV 读取和容量压力？","Kernel/通信时间线是否出现稳定重复开销？"],dense:"重点看 Decode 小矩阵、权重与 KV 读取，以及 TP 集合通信。",moe:"小 Decode Batch 还可能让专家更碎；逐层看专家负载和后端通信。",refs:[D.checks[32].refs[1],D.checks[33].refs[0]]},
    ranks:{title:"平均利用率正常，部分 Rank 很热",subtitle:"平均值可能掩盖单层最忙 Rank；按 Rank 和层拆时间线。",questions:["每层各专家 Token 数与各 Rank 负载是多少？","最忙 Rank 的最大/平均负载比是否随路由偏斜上升？","EPLB 的复制/迁移成本是否小于均衡收益？"],dense:"若没有专家路由，应检查其他并行分片、请求分配与通信拓扑，不套用 EPLB。",moe:"捕获 Top-K，检查物理专家映射、冗余专家和每层最忙 Rank。",refs:[D.checks[18].refs[0],D.checks[19].refs[0]]},
    memory:{title:"显存不足或并发容量偏低",subtitle:"把权重、非 KV、Graph 和 KV 分账，不能只看激活参数。",questions:["此 GPU 实际权重分片、非 KV 画像和 Graph 占用是多少？","KV 使用率、每请求 Token 数、块大小和 dtype 是什么？","显式 kv_cache_memory_bytes 是否绕过了自动 sizing？"],dense:"比较权重与 KV 容量，检查上下文和调度上限。",moe:"再纳入总专家权重、冗余副本、Workspace 与通信 Buffer。",refs:[D.checks[28].refs[0],D.checks[29].refs[0]]},
    kernel:{title:"Kernel 很多，但每个都很短",subtitle:"可能是小工作量、启动/提交开销或依赖链无法隐藏。",questions:["Profiler 中 Kernel 数量、持续时间、调用次数和空隙分别是多少？","host submission gaps 是否占显著比例？","能否通过更大工作量、图回放或融合改变，而不是只提高监控百分比？"],dense:"查看小 GEMM、逐元素算子和具体线性后端。",moe:"再检查 Router、排序、Permute、多个通信与专家 Kernel 的组合。",refs:[D.checks[33].refs[0],D.checks[34].refs[0]]}
  };
  function diagnosisPage() {
    return `<div class="hero"><span class="eyebrow">DIAGNOSIS TREE · HYPOTHESES, NOT VERDICTS</span><h2 id="title-p13">从症状出发，<br>收集能推翻假设的证据</h2><p class="intro">选择最接近的现象。诊断树给出下一轮观测顺序，不在没有测量时替你宣布根因。</p></div><div class="diagnosis-options">${Object.entries(DIAGNOSES).map(([id,d])=>`<button class="diagnosis-card" data-diag="${id}"><b>${esc(d.title)}</b><span>${esc(d.subtitle)}</span></button>`).join("")}</div><div id="diagnosisResult" aria-live="polite"></div><h3 class="sec">最终交付物应该长这样</h3><div class="prose"><ol><li>固定模型、权重、引擎 commit、硬件、并行拓扑、输入/输出长度与并发。</li><li>同时保存服务 TTFT/ITL/Queue/吞吐、每 Rank 设备指标和 Profiler 时间线。</li><li>一次只改一个变量：Batch、Top-K 不可随意改模型时则固定，路由偏斜、后端、EPLB 或预算。</li><li>结论写成“在这组条件下，证据支持/不支持某假设”，而不是永久定律。</li></ol></div>${pager("p13")}`;
  }
  function renderDiagnosis() {
    const host=$("#diagnosisResult");if(!host)return;
    const d=DIAGNOSES[state.diagnosis];
    $$("[data-diag]").forEach(b=>b.classList.toggle("active",b.dataset.diag===state.diagnosis));
    host.innerHTML=`<article class="diagnosis-result"><h3>${esc(d.title)}</h3><p>${esc(d.subtitle)}</p><ol>${d.questions.map(q=>`<li>${esc(q)}</li>`).join("")}</ol><div class="dual-rails"><div class="rail dense"><b>Dense 下一步</b>${esc(d.dense)}</div><div class="rail moe"><b>MoE 下一步</b>${esc(d.moe)}</div></div>${refs(d.refs)}</article>`;
  }

  function structuresPage() {
    return `<div class="tool-head"><h2 class="sec" id="title-p14">数据结构浏览器 <small>字段位置来自 AST / 源码扫描</small></h2><span class="result-count">${D.structures.length} 个结构 · ${D.meta.fieldCount} 个字段</span></div><p class="tool-intro">ExpertTokensMetadata 描述专家工作量，FusedMoEParallelConfig 描述内层并行布局，ExecutionContext/PerfStats 是解析模型输入输出，EplbModelState 保存映射、窗口和迁移状态。初始化表达式不一定是最终运行值。</p><div class="structure-tabs">${D.structures.map((s,i)=>`<button class="btn ${i===0?"active":""}" data-structure="${i}">${esc(s.name)}</button>`).join("")}</div><div id="structureDetail"></div>${pager("p14")}`;
  }
  function renderStructure() {
    const host=$("#structureDetail");if(!host)return;
    const s=D.structures[state.structure];
    host.innerHTML=`<div class="structure-info"><b>${esc(s.name)}</b>：${esc(s.description)}<br>${ref(s)}</div><div class="compare-wrap"><table class="compare-table"><thead><tr><th>字段</th><th>类型</th><th>声明 / 初始化表达式</th><th>源码位置</th></tr></thead><tbody>${s.fields.map(f=>`<tr><td class="field-name">${esc(f.name)}</td><td>${esc(f.type)}</td><td class="default-value">${esc(f.default)}</td><td>${ref(f)}</td></tr>`).join("")}</tbody></table></div>`;
    $$("[data-structure]").forEach(b=>b.classList.toggle("active",Number(b.dataset.structure)===state.structure));
  }

  function paramsPage() {
    return `<div class="tool-head"><h2 class="sec" id="title-p15">参数手册 <small>声明值 → 推导值 → 运行值</small></h2><span class="result-count" id="paramCount"></span></div><p class="tool-intro">筛选标准：<b>影响大</b>会改变并行、显存、调度或均衡主路径；<b>常调</b>是容量规划与观测时常见入口；<b>易误解</b>是名称相同但语义/默认值/口径容易误读。一个参数只标一个主筛选理由。表中默认值全部由 AST 提取。</p><div class="toolbar"><input class="search" id="paramSearch" type="search" placeholder="搜索字段、含义、默认值或误区" aria-label="搜索参数"><select class="filter-select" id="paramCategory" aria-label="按类别筛选"><option value="all">全部类别</option>${[...new Set(D.parameters.map(p=>p.category))].map(x=>`<option>${x}</option>`).join("")}</select><select class="filter-select" id="paramSelection" aria-label="按筛选标准过滤"><option value="all">全部筛选标准</option><option>影响大</option><option>常调</option><option>易误解</option></select><select class="filter-select" id="paramSort" aria-label="参数排序"><option value="curated">按课程顺序</option><option value="name">按字段名</option><option value="category">按类别</option><option value="selection">按筛选标准</option><option value="default">按声明值</option></select></div><div class="compare-wrap"><table class="compare-table"><thead><tr><th>字段 / 所属类</th><th>类别 / 筛选</th><th>扫描声明值</th><th>作用与注意事项</th><th>源码</th></tr></thead><tbody id="paramRows"></tbody></table></div><h3 class="sec">类常量：也不能跳过运行时推导</h3><div class="compare-wrap"><table class="compare-table"><thead><tr><th>常量</th><th>扫描值</th><th>解释</th><th>源码</th></tr></thead><tbody>${D.constants.map(c=>`<tr><td class="field-name">${esc(c.name)}</td><td class="default-value">${esc(c.default)}</td><td>${esc(c.note)}</td><td>${ref(c)}</td></tr>`).join("")}</tbody></table></div>${pager("p15")}`;
  }
  function renderParams() {
    const host=$("#paramRows");if(!host)return;
    let rows=D.parameters.filter(p=>(state.paramCategory==="all"||p.category===state.paramCategory)&&(state.paramSelection==="all"||p.selection===state.paramSelection)&&`${p.name} ${p.meaning} ${p.default} ${p.note} ${p.doc}`.toLowerCase().includes(state.paramQuery.toLowerCase()));
    if(state.paramSort!=="curated")rows=[...rows].sort((a,b)=>String(a[state.paramSort]).localeCompare(String(b[state.paramSort])));
    host.innerHTML=rows.map(p=>`<tr><td><span class="field-name">${esc(p.name)}</span><div class="param-doc">vLLM · ${esc(p.class)}</div></td><td>${esc(p.category)}<div class="param-doc">${esc(p.selection)}</div></td><td><code>${esc(p.default)}</code></td><td class="param-note"><b>${esc(p.meaning)}</b><br>${esc(p.note)}${p.doc?`<div class="param-doc">源码注释：${esc(p.doc.split("\n")[0])}</div>`:""}</td><td>${ref(p)}</td></tr>`).join("")||`<tr><td colspan="5">没有匹配字段。试试 EP、KV、Profiler 或 Batch。</td></tr>`;
    $("#paramCount").textContent=`${rows.length} / ${D.parameters.length} 个字段`;
  }

  function glossaryPage() {
    return `<div class="tool-head"><h2 class="sec" id="title-p16">中英术语表 <small>先统一词，再讨论瓶颈</small></h2><span class="result-count" id="termCount"></span></div><p class="tool-intro">定义服务于本课的 Dense/MoE 推理语境。具体实现仍需回到目标模型、引擎版本、硬件和并行配置。</p><div class="toolbar"><input class="search" id="termSearch" type="search" placeholder="搜索 MoE、Permute、带宽、EPLB……" aria-label="搜索术语"></div><div class="glossary-grid" id="termGrid"></div>${pager("p16")}`;
  }
  function renderTerms() {
    const rows=D.glossary.filter(t=>`${t.en} ${t.zh} ${t.text}`.toLowerCase().includes(state.termQuery.toLowerCase()));
    $("#termGrid").innerHTML=rows.map(t=>`<article class="term"><h4>${esc(t.en)}<span>${esc(t.zh)}</span></h4><p>${esc(t.text)}</p></article>`).join("")||`<p>没有匹配术语。</p>`;
    $("#termCount").textContent=`${rows.length} / ${D.glossary.length} 个术语`;
  }

  function checksPage() {
    const repos=Object.entries(D.meta.repos).map(([k,r])=>`<article class="repo-card"><b>${esc(PROJECT[k])}</b><p>本地：<code>${esc(r.folder)}</code> · 提交日期 ${esc(r.date)}</p><a href="${r.url}/tree/${r.commit}" target="_blank" rel="noopener"><code>${r.commit}</code></a><p>证明 Dense/MoE 模型路径、专家执行、通信后端、EPLB、显存画像、参数推导、服务指标与 Profiling 入口；不代表所有引擎和所有版本。</p></article>`).join("");
    const official=D.meta.official.map(o=>`<article class="repo-card"><b>${esc(o.title)}</b><p>${esc(o.section)}</p><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.url)}</a>${Object.entries(o.quotes).map(([k,q])=>`<div class="official-quote"><b>${esc(k)}</b>“${esc(q)}”</div>`).join("")}</article>`).join("");
    return `<div class="hero"><span class="eyebrow">SOURCE BASELINE & EVIDENCE BOUNDARY</span><h2 id="title-p17">每条结论，<br>都要知道自己凭什么</h2><p class="intro">源码支撑 = 直接代码行为；注释说明 = 作者写下的意图或约束；官方文档 = 指标定义；推断 = 由机制联系得到的教学判断；未确认 = 本课没有验证，不补一个貌似精确的答案。</p></div><h3 class="sec">固定源码基线</h3>${repos}<h3 class="sec">NVIDIA 一手指标定义 <small>扫描器在线提取并核对引文</small></h3>${official}<h3 class="sec">逐条自检 <small>共 ${D.checks.length} 条，含不确定性</small></h3><div class="toolbar"><select class="filter-select" id="checkFilter" aria-label="按可信度筛选"><option value="all">全部可信度</option><option>源码支撑</option><option>注释说明</option><option>官方文档</option><option>推断</option><option>未确认</option></select><span class="result-count" id="checkCount"></span></div><div id="checkList"></div><div class="summary-box"><h3>学完应能回答</h3><ol><li>为什么 GPU-Util 低于或达到 100% 都不能单独判断 compute-bound？</li><li>为什么小 Batch 下 Dense 与 MoE 的矩阵工作分配不同？</li><li>为什么“MoE 都执行两次 All-to-All”是错误推广？</li><li>为什么平均利用率会掩盖最忙 Rank 与专家倾斜？</li><li>为什么 FLOPs、权重读取、权重驻留和 KV 容量是四本不同的账？</li><li>为什么课程计算器的数字不能冒充真实 GPU Benchmark？</li></ol></div>${pager("p17")}<div class="footer">扫描与静态检查：<code>tools/scan.py</code>、<code>tools/build_data.py</code>、<code>tools/check_course.py</code>。未对特定模型、硬件和数据集执行性能测试。</div>`;
  }
  function renderChecks() {
    const host=$("#checkList");if(!host)return;
    const rows=D.checks.filter(c=>state.checkFilter==="all"||c.confidence===state.checkFilter);
    host.innerHTML=rows.map(c=>`<article class="check-item"><div class="claim-head">${badge(c.confidence)}<b>${esc(c.claim)}</b></div>${c.refs.length?refs(c.refs):"<div class=\"arch-note\">明确未验证的经验数字或硬件结论；没有编造源码位置。</div>"}</article>`).join("");
    $("#checkCount").textContent=`${rows.length} / ${D.checks.length} 条`;
  }

  function bindTools() {
    document.addEventListener("click",e=>{
      const target=e.target.closest("[data-target]");if(target){location.hash=target.dataset.target;return;}
      const model=e.target.closest("[data-model]");if(model){setModel(model.dataset.model);return;}
      const flow=e.target.closest("[data-flow]");if(flow){const current=visibleSteps()[state.step];state.flow=flow.dataset.flow;const idx=visibleSteps().findIndex(s=>current&&s.id===current.id);state.step=idx>=0?idx:0;pause();renderPlayer();return;}
      const tab=e.target.closest("[data-step-index]");if(tab){pause();state.step=Number(tab.dataset.stepIndex);renderPlayer();return;}
      const action=e.target.closest("[data-player]");if(action){playerAction(action.dataset.player);return;}
      const preset=e.target.closest("[data-route-preset]");if(preset){applyRoutePreset(preset.dataset.routePreset);return;}
      if(e.target.closest("#routeReseed")){state.routeSeed++;updateRouting();return;}
      const diag=e.target.closest("[data-diag]");if(diag){state.diagnosis=diag.dataset.diag;renderDiagnosis();return;}
      const structure=e.target.closest("[data-structure]");if(structure){state.structure=Number(structure.dataset.structure);renderStructure();return;}
      const jump=e.target.closest("[data-param-jump]");if(jump){state.paramQuery=jump.dataset.paramJump;state.paramCategory="all";state.paramSelection="all";setTimeout(()=>{$("#paramSearch").value=state.paramQuery;renderParams();},0);}
    });
    document.addEventListener("keydown",e=>{
      const node=e.target.closest("[data-target]");if(node&&(e.key==="Enter"||e.key===" ")){e.preventDefault();location.hash=node.dataset.target;return;}
      if(location.hash==="#m2"&&!e.target.closest("input,select,textarea,button,a")){if(e.key==="ArrowRight")playerAction("next");if(e.key==="ArrowLeft")playerAction("prev");}
    });
    document.addEventListener("input",e=>{
      if(e.target.id.startsWith("rt"))updateRouting();
      if(e.target.id.startsWith("fp"))updateFlops();
      if(e.target.id.startsWith("mem"))updateMemory();
      if(e.target.id==="paramSearch"){state.paramQuery=e.target.value;renderParams();}
      if(e.target.id==="termSearch"){state.termQuery=e.target.value;renderTerms();}
    });
    document.addEventListener("change",e=>{
      if(e.target.id==="paramCategory")state.paramCategory=e.target.value;
      if(e.target.id==="paramSelection")state.paramSelection=e.target.value;
      if(e.target.id==="paramSort")state.paramSort=e.target.value;
      if(["paramCategory","paramSelection","paramSort"].includes(e.target.id))renderParams();
      if(e.target.id==="checkFilter"){state.checkFilter=e.target.value;renderChecks();}
    });
  }

  function initTheme() {
    let saved=null;try{saved=localStorage.getItem("dense-moe-theme");}catch(_){}
    const dark=saved?saved==="dark":window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme=dark?"dark":"light";updateTheme();
    $("#themeBtn").onclick=()=>{const next=document.documentElement.dataset.theme==="dark"?"light":"dark";document.documentElement.dataset.theme=next;try{localStorage.setItem("dense-moe-theme",next);}catch(_){}updateTheme();};
  }
  function updateTheme() {$("#themeBtn").textContent=document.documentElement.dataset.theme==="dark"?"◑ 浅色":"◐ 深色";}
  function closeDrawer() {$("#sidebar").classList.remove("open");$("#scrim").classList.remove("on");$("#menuBtn").setAttribute("aria-expanded","false");}
  function activate() {
    let id=location.hash.slice(1)||"p0";if(!SECTIONS.some(s=>s.id===id))id="p0";
    pause();
    $$(".page").forEach(p=>p.classList.toggle("active",p.id===id));
    $$("#nav a").forEach(a=>a.classList.toggle("active",a.dataset.route===id));
    const s=SECTIONS.find(x=>x.id===id);
    $("#crumb").innerHTML=`<b>${esc(s.nav)}</b> · Dense vs MoE 全景课`;
    document.title=`${s.nav} · Dense vs MoE 全景课`;
    window.scrollTo(0,0);closeDrawer();
    if(id==="m2")renderPlayer();
  }
  function init() {
    buildShell();initTheme();
    $("#menuBtn").onclick=()=>{const open=$("#sidebar").classList.toggle("open");$("#scrim").classList.toggle("on",open);$("#menuBtn").setAttribute("aria-expanded",String(open));};
    $("#scrim").onclick=closeDrawer;
    window.addEventListener("hashchange",activate);activate();
  }
  init();
})();
