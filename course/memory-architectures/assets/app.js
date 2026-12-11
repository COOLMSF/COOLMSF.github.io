(function () {
  "use strict";
  const D = window.MEMORY_COURSE;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const ROUTES = [
    {id:"knnlm", name:"kNN-LM", zh:"外部检索记忆", color:"#367b70", type:"显式 · 可定位记录", read:"FAISS 近邻 → 目标概率", write:"离线保存 key/value"},
    {id:"ttt", name:"TTT", zh:"小模型作为状态", color:"#6d6597", type:"隐式 · 梯度更新", read:"用小模型函数求值", write:"自监督内层梯度"},
    {id:"titans", name:"Titans", zh:"带遗忘的神经记忆", color:"#a36d3b", type:"隐式 · 社区实现", read:"functional_call", write:"surprise / 动量 / 衰减"},
    {id:"mamba", name:"Mamba", zh:"压缩的 SSM 状态", color:"#397495", type:"隐式 · 固定形状", read:"C 对状态读出", write:"deltaA × 旧状态 + 输入"},
    {id:"rwkv", name:"RWKV-7", zh:"矩阵循环状态", color:"#a35955", type:"隐式 · 矩阵状态", read:"S @ r", write:"衰减 + 删除 + 外积写入"},
    {id:"engram", name:"Engram", zh:"边界对照", color:"#85834d", type:"显式 · 静态哈希嵌入", read:"N-gram 查表 + 门控", write:"训练嵌入；非对话数据库"}
  ];
  const SECTIONS = [
    {id:"p0",n:"00",title:"全景地图",group:"开始"},
    {id:"m1",n:"01",title:"整体架构",group:"九模块源码导读"},
    {id:"m2",n:"02",title:"主流程与分步动画"},
    {id:"m3",n:"03",title:"持久化与配置"},
    {id:"m4",n:"04",title:"接口与协议边界"},
    {id:"m5",n:"05",title:"底层执行引擎"},
    {id:"m6",n:"06",title:"高性能路径"},
    {id:"m7",n:"07",title:"资源与生命周期"},
    {id:"m8",n:"08",title:"CLI 与运维入口"},
    {id:"m9",n:"09",title:"构建测试与调试"},
    {id:"p10",n:"10",title:"数据结构浏览器",group:"可检索工具"},
    {id:"p11",n:"11",title:"参数手册"},
    {id:"p12",n:"12",title:"术语表"},
    {id:"p13",n:"13",title:"源码基线与自检"}
  ];
  let flowRoute = "knnlm", flowMode = "main", flowIndex = 0, timer = null;
  let structIndex = 0, paramSort = "project", sortAsc = true, paramPage = 1;
  const pageSize = 18;
  function route(id) { return ROUTES.find(x => x.id === id); }
  function routeButtons(selector = "") {
    return ROUTES.slice(0, 5).map(r => `<button class="btn ${selector && flowRoute === r.id ? "active" : ""}" data-route="${r.id}" style="--route:${r.color}">${r.name}</button>`).join("");
  }
  function refButton(r) {
    if (!r) return "";
    return `<button class="ref" data-ref="${esc(r.url)}" data-code="${esc(r.code || "")}" data-loc="${esc(r.loc)}" title="查看固定提交：${esc(r.loc)}">${esc(r.loc)}</button>`;
  }
  function refList(refs) { return `<div class="refs">${refs.map(refButton).join("")}</div>`; }
  function hero(eyebrow, title, desc) { return `<div class="hero"><div class="eyebrow">${eyebrow}</div><h2>${title}</h2><p>${desc}</p><div class="meta"><span class="pill">6 个源码仓库</span><span class="pill">参数 <b>${D.meta.paramCount}</b></span><span class="pill">状态字段 <b>${D.meta.structureCount}</b></span><span class="pill">自检 <b>${D.meta.checkCount}</b></span></div></div>`; }
  function pager(id) {
    const i = SECTIONS.findIndex(x => x.id === id), before = SECTIONS[i - 1], after = SECTIONS[i + 1];
    return `<nav class="pager">${before ? `<a href="#${before.id}">← ${before.n} ${before.title}</a>` : "<span></span>"}${after ? `<a href="#${after.id}">${after.n} ${after.title} →</a>` : "<span></span>"}</nav>`;
  }
  function showSource(url, code, loc) {
    $("#sourceBody").innerHTML = `<p class="muted">这个引用由扫描脚本定位，并在装配时核对原行文本。链接指向仓库的固定 commit，不随 main 漂移。</p><div class="code">${esc(code)}</div><p><a href="${esc(url)}" target="_blank" rel="noopener">在 GitHub 打开 ${esc(loc)} ↗</a></p><button class="btn" id="copyRef">复制路径与行号</button>`;
    $("#copyRef").onclick = () => { navigator.clipboard?.writeText(loc); toast("已复制 " + loc); };
    $("#sourceDialog").showModal();
  }
  let toastTimer;
  function toast(text) { const el = $("#toast"); el.textContent = text; el.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("on"), 1800); }

  function memoryMap() {
    return `<svg viewBox="0 0 820 590" role="img" aria-label="五种记忆路线可点击全景图">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" class="map-arrow"/></marker></defs>
      <text x="35" y="32" class="map-label">INPUT / CONTEXT</text><rect x="35" y="47" width="190" height="58" rx="9" fill="var(--soft)" stroke="var(--line)"/><text x="52" y="72" font-size="13" fill="var(--ink)">token / hidden states</text><text x="52" y="90" class="map-desc">一段上下文，不是服务请求</text>
      <path d="M225 76H285V140" class="map-line" marker-end="url(#arr)"/>
      <text x="325" y="37" class="map-label">选择记忆的载体，而不是背名字</text>
      ${ROUTES.slice(0,5).map((r,i)=>`<g class="map-node" data-route="${r.id}" tabindex="0" role="button" aria-label="播放 ${r.name} 主流程" transform="translate(${i%2===0?40:430},${140+Math.floor(i/2)*130})">
        <rect width="350" height="99" rx="12"/><circle cx="24" cy="26" r="6" fill="${r.color}"/><text x="42" y="31" font-size="16" font-weight="600">${r.name}</text><text x="20" y="56" font-size="12">${r.zh}</text><text x="20" y="79" class="map-desc">${r.read}</text></g>`).join("")}
      <path d="M390 190H430M390 320H430M215 239V270M605 239V270M215 369V400" class="map-line"/>
      <g class="map-node" data-route="engram" tabindex="0" role="button" aria-label="跳到 Engram 边界对照" transform="translate(430,400)"><rect width="350" height="99" rx="12" stroke-dasharray="5 3"/><circle cx="24" cy="26" r="6" fill="#85834d"/><text x="42" y="31" font-size="16" font-weight="600">Engram · 边界对照</text><text x="20" y="56" font-size="12">N-gram 哈希嵌入 + 上下文门控</text><text x="20" y="79" class="map-desc">条件记忆 ≠ MoE 条件计算</text></g>
      <rect x="40" y="530" width="740" height="35" rx="8" fill="var(--accent2)"/><text x="60" y="553" font-size="12" fill="var(--accent)">共同点：把历史编码为某种状态　·　差异：状态在哪里、怎么写、怎么读、是否落盘</text>
    </svg>`;
  }
  function renderHome() {
    $("#p0").innerHTML = `${hero("SOURCE COURSE / MEMORY ARCHITECTURES", "记忆不是一块 KV Cache。<br>它有五种不同的物理形态。", "面向会 C 和 Linux 命令行、但不熟悉记忆模型的读者。从生活化类比进入，再把“记忆”落实到源码里的张量、索引、梯度与循环。这里不比较跑分，只比较真实的读写机制。")}
      <h3 class="sec">先看全景 <span class="sub">点击路线节点 → 进入该路线的六步动画</span></h3>
      <div class="map-wrap">${memoryMap()}</div><div class="legend">${ROUTES.map(r=>`<span style="--c:${r.color}">${r.name} / ${r.zh}</span>`).join("")}</div>
      <h3 class="sec">一张坐标，先把术语摆正</h3>
      <div class="table-wrap"><table class="tbl"><thead><tr><th>路线</th><th>记忆放在哪里</th><th>写入方式</th><th>读取方式</th></tr></thead><tbody>${ROUTES.map(r=>`<tr><td><b>${r.name}</b><br><span class="small muted">${r.type}</span></td><td>${r.zh}</td><td>${r.write}</td><td>${r.read}</td></tr>`).join("")}</tbody></table></div>
      <div class="note infer"><span class="note-tag">推断 / 分类依据</span>显式与隐式的区别在于是否可定位到一条记忆记录；没有 KV Cache 不等于没有状态；神经记忆也不等于跨请求持久化。下文的源码链接用于核对具体实现，分类本身是本课的心智模型。</div>
      <h3 class="sec">五个仓库，五种读法</h3><div class="cards">${ROUTES.slice(0,5).map((r,i)=>`<article class="card route-card" data-route="${r.id}"><span class="route-no">0${i+1} / MEMORY ROUTE</span><div class="dot" style="--route:${r.color}"></div><h3>${r.name} · ${r.zh}</h3><p>${r.write}<br>${r.read}</p><span class="tag" style="--route:${r.color}">打开主流程 →</span></article>`).join("")}<article class="card route-card" data-engram="1"><span class="route-no">BOUNDARY / LOOKUP</span><div class="dot" style="--route:#85834d"></div><h3>Engram · 条件记忆</h3><p>查静态嵌入，不是查询用户历史。<br>看它与 MoE 的边界。</p><span class="tag" style="--route:#85834d">阅读接口与边界 →</span></article></div>
      <div class="callout"><h3>先记住一件事：把“状态”和“记忆”同时拆开看</h3><p>你可以在<a href="#p10">状态浏览器</a>里逐项查看张量形状，在<a href="#p11">参数手册</a>里核对默认值，再到<a href="#p13">自检清单</a>里检查哪些是源码事实、哪些只是解释或尚未确认。所有结构性事实由 <code>tools/scan.py</code> 从本地源码生成。</p></div>${pager("p0")}`;
    $$('[data-route]', $("#p0")).forEach(el => { const fn=()=>openFlow(el.dataset.route); el.addEventListener("click",fn); el.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();fn();}}); });
    $('[data-engram]', $("#p0")).onclick=()=>{location.hash="m4";};
  }
  function findParam(key) {
    const dot = key.indexOf("."), project=key.slice(0,dot), name=key.slice(dot+1);
    return D.params.find(x=>x.project===project&&x.name===name);
  }
  function renderModule(m) {
    const params = m.params.map(findParam).filter(Boolean);
    $("#"+m.id).innerHTML = `${hero(m.tag, m.title, m.purpose)}<div class="analogy"><span class="label">01 / 生活化类比</span>${m.analogy}</div><div class="definition"><span class="label">02 / 技术定义</span>${m.definition}</div>
      <h3 class="sec">关键文件 · 函数 · 结构体</h3>${refList(m.files)}
      <h3 class="sec">关键参数与默认值 <span class="sub">AST 提取</span></h3><div class="table-wrap"><table class="tbl"><thead><tr><th>参数</th><th>默认值</th><th>分类</th><th>源码</th></tr></thead><tbody>${params.map(p=>`<tr><td><code>${esc(p.name)}</code><br><span class="small muted">${esc(p.desc)}</span></td><td><code>${esc(p.default)}</code></td><td><span class="badge">${esc(p.category)}</span></td><td><a class="ref" href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.loc)}</a></td></tr>`).join("")}</tbody></table></div>
      <h3 class="sec">调用链 / 数据流</h3><div class="prose">${m.flow.map(x=>`<p>→ ${x}</p>`).join("")}</div>
      <h3 class="sec">为什么这样设计？</h3><div class="prose">${m.why}</div><div class="note infer"><span class="note-tag">阅读提示</span>机制的解释与动机不等于实测性能。本课没有运行 GPU benchmark，不根据默认值或文件名承诺速度。</div>
      <h3 class="sec">常见误区</h3><div class="cards">${m.pitfalls.map((x,i)=>`<div class="card"><span class="eyebrow">MISREADING 0${i+1}</span><p>${x}</p></div>`).join("")}</div>
      <div class="callout"><h3>本节的“六件事”已经齐全</h3><p>作用见标题下的导言；类比、定义、文件、参数、数据流、设计动机和误区分别对应上面的区块。参数与字段属于扫描事实，解释性文字则按推断处理。</p></div>${pager(m.id)}`;
  }
  function openFlow(id) { stopFlow(); flowRoute=id; flowIndex=0; flowMode="main"; location.hash="m2"; renderFlow(); }
  function renderFlow() {
    if (flowRoute === "engram") { stopFlow(); location.hash = "m4"; return; }
    const r=route(flowRoute), f=D.flows[flowRoute][flowMode];
    $("#flowControls").innerHTML=`${routeButtons(true)}<span class="result-count">选择一条路线</span>`;
    $("#flowModes").innerHTML=`<button class="btn ${flowMode==="main"?"active":""}" data-mode="main">主流程 · 6 步</button><button class="btn ${flowMode==="alternate"?"active":""}" data-mode="alternate">实际分支 / 替代路径 · 2 步</button><span class="result-count">当前：${r.zh}</span>`;
    $("#flowStepTabs").innerHTML=f.map((x,i)=>`<button class="step-tab ${i===flowIndex?"active":""} ${i<flowIndex?"done":""}" data-step="${i}"><span>${String(i+1).padStart(2,"0")}</span>${x[0]}</button>`).join("");
    drawFlowStep();
    $$('[data-route]',$("#flowControls")).forEach(b=>b.onclick=()=>{stopFlow();flowRoute=b.dataset.route;flowIndex=0;renderFlow();});
    $$('[data-mode]',$("#flowModes")).forEach(b=>b.onclick=()=>{stopFlow();flowMode=b.dataset.mode;flowIndex=0;renderFlow();});
    $$('[data-step]',$("#flowStepTabs")).forEach(b=>b.onclick=()=>{stopFlow();flowIndex=Number(b.dataset.step);renderFlow();});
  }
  function drawFlowStep() {
    const f=D.flows[flowRoute][flowMode], s=f[flowIndex], r=route(flowRoute);
    $("#flowPlayer").innerHTML=`<div class="player-top"><span class="eyebrow" style="margin:0;color:${r.color}">${r.name} / ${flowMode==="main"?"READ & WRITE":"ACTUAL BRANCH"}</span><span class="player-count">STEP ${flowIndex+1} / ${f.length}</span></div><div class="track"><span class="flow-token ${flowIndex===0?"active":""}">输入</span><i></i><span class="flow-token active">${s[0]}</span><i></i><span class="flow-token ${flowIndex===f.length-1?"active":""}">输出 / 下一状态</span></div><h3>${s[0]}</h3><p>${s[1]}</p><div class="code">${esc(s[2].code)}</div><div style="margin-top:12px">${refButton(s[2])}</div><div class="controls"><button class="btn" id="prevStep" ${flowIndex===0?"disabled":""}>← 上一步</button><button class="btn primary" id="playFlow">自动播放</button><button class="btn" id="nextStep" ${flowIndex===f.length-1?"disabled":""}>下一步 →</button><button class="btn" id="resetFlow">回到开头</button></div><div class="progress"><i style="width:${(flowIndex+1)/f.length*100}%"></i></div>`;
    $("#prevStep").onclick=()=>{if(flowIndex>0){flowIndex--;renderFlow();}};
    $("#nextStep").onclick=()=>{if(flowIndex<f.length-1){flowIndex++;renderFlow();}};
    $("#playFlow").onclick=toggleFlow; $("#resetFlow").onclick=()=>{stopFlow();flowIndex=0;renderFlow();};
  }
  function stopFlow() { if(timer){clearInterval(timer);timer=null;} const b=$("#playFlow");if(b)b.textContent="自动播放"; }
  function toggleFlow() {
    if(timer){stopFlow();return;} const f=D.flows[flowRoute][flowMode];
    if(flowIndex===f.length-1)flowIndex=0;
    timer=setInterval(()=>{flowIndex=(flowIndex+1)%f.length;renderFlow();},2300);
    $("#playFlow").textContent="暂停播放";
  }
  function initFlow() {
    $("#m2").innerHTML=`${hero("MAIN FLOW / 6 STEPS", "一次读写，沿着源码走六步。", "切换五条路线，观察状态在哪里被创建、更新和读取。动画中的每一步都指向固定提交的语句；替代路径不是“更快保证”，而是源码中真实存在的条件分支。")}
      <div class="analogy"><span class="label">如何使用动画</span>上一步 / 下一步 / 自动播放可控制节奏；切路线会回到第一步。先读主流程，再看替代路径。需要推导时，点击路径徽标查看原行和 GitHub 固定提交。</div>
      <div class="toolbar" id="flowControls"></div><div class="toolbar" id="flowModes"></div><div class="steps" id="flowStepTabs"></div><div class="player" id="flowPlayer" aria-live="polite"></div>
      <h3 class="sec">六个容易混淆的“快”</h3><div class="cards"><div class="card"><h3>kNN-LM</h3><p>离线建索引与在线融合分开；memmap 也不等于全量 RAM。</p></div><div class="card"><h3>TTT</h3><p>dual / primal 是计算形式与缓存对齐条件；教学代码不等于优化内核。</p></div><div class="card"><h3>Titans</h3><p>AssocScan / FlexAttention 有开关、设备与依赖条件。</p></div><div class="card"><h3>Mamba</h3><p>整段 fast path 和 decode step 是不同分支，各自检查扩展。</p></div><div class="card"><h3>RWKV</h3><p>GPT-mode 与 RNN-mode、CUDA 扩展与参考循环不可混为一谈。</p></div><div class="card"><h3>本课不做的事</h3><p>未运行 GPU 性能测试；不把“快路径”翻译成未测得的性能倍率。</p></div></div>${pager("m2")}`;
    renderFlow();
  }
  const FIELD_FILES={engram:"engram_demo_v1.py"};
  function renderStruct() {
    const s=D.structures[structIndex], repo=D.repos.find(x=>x.id===s.project);
    $("#structList").innerHTML=D.structures.map((x,i)=>`<button class="struct-choice ${i===structIndex?"active":""}" data-struct="${i}">${esc(x.id)}</button>`).join("");
    $("#structDetail").innerHTML=`<h3>${esc(s.id)}</h3><p class="muted">${esc(s.kind)}。字段名与表达式由 AST 或 namedtuple 定义提取。</p><div class="table-wrap"><table class="tbl"><thead><tr><th>字段</th><th>表达式 / 类型</th><th>意义</th><th>固定源码</th></tr></thead><tbody>${s.fields.map(f=>{const file=f.file||FIELD_FILES[s.project];const url=`${repo.url}/blob/${repo.commit}/${file}#L${f.line}`;return `<tr><td><code>${esc(f.name)}</code></td><td class="field-shape">${esc(f.value||f.default||f.type||"namedtuple 字段")}</td><td>${esc(f.desc)}</td><td><a class="ref" href="${esc(url)}" target="_blank" rel="noopener">${esc(file)}:${f.line}</a></td></tr>`;}).join("")}</tbody></table></div>`;
    $$('[data-struct]').forEach(b=>b.onclick=()=>{structIndex=Number(b.dataset.struct);renderStruct();});
  }
  function initStructs() {
    $("#p10").innerHTML=`${hero("STATE BROWSER", "把“记忆”展开成 33 个真实字段。", "模型叫什么并不重要，重要的是张量到底如何布局。选择左侧结构，查看字段、形状表达式与逐字段源码链接。33 个字段全部由 AST 扫描生成，不手抄。")}
      <div class="callout"><h3>读形状的顺序</h3><p>B = batch，L = 序列长度，H = 头数，N = 每头维度。先找是否带 L，再看层数与头数。不带 L 不证明没有状态，也不证明可以跨请求共享。</p></div><div class="struct-layout"><div class="struct-list" id="structList"></div><div id="structDetail"></div></div>${pager("p10")}`;
    renderStruct();
  }
  function filteredParams() {
    const q=$("#paramQuery").value.trim().toLowerCase(), proj=$("#paramProject").value, cat=$("#paramCategory").value;
    const result=D.params.filter(p=>(!proj||p.project===proj)&&(!cat||p.category===cat)&&(!q||`${p.name} ${p.group} ${p.desc} ${p.default}`.toLowerCase().includes(q)));
    result.sort((a,b)=>{let av=a[paramSort],bv=b[paramSort];if(paramSort==="default"){av=parseFloat(av);bv=parseFloat(bv);if(!Number.isFinite(av)||!Number.isFinite(bv)){av=a.default;bv=b.default;}}return (av<bv?-1:av>bv?1:0)*(sortAsc?1:-1);});
    return result;
  }
  function drawParams() {
    const rows=filteredParams(), pages=Math.max(1,Math.ceil(rows.length/pageSize));paramPage=Math.min(paramPage,pages);
    const show=rows.slice((paramPage-1)*pageSize,paramPage*pageSize);
    $("#paramRows").innerHTML=show.length?show.map(p=>`<tr><td><code>${esc(p.name)}</code><br><span class="small muted">${esc(p.project)} / ${esc(p.group)}</span></td><td><code>${esc(p.default)}</code></td><td><span class="badge">${esc(p.category)}</span></td><td>${esc(p.desc)}</td><td><a class="ref" href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.loc)} ↗</a></td></tr>`).join(""):`<tr><td colspan="5" class="empty">没有匹配项。试试 mini_batch_size、d_state、λ 对应的 lmbda。</td></tr>`;
    $("#paramCount").textContent=`${rows.length} 项 · 第 ${paramPage} / ${pages} 页`;
    $("#prevParams").disabled=paramPage===1;$("#nextParams").disabled=paramPage===pages;
  }
  function initParams() {
    $("#p11").innerHTML=`${hero("PARAMETER HANDBOOK", "40 个重点参数，142 项完整事实。", "参数筛选遵循三条标准：影响状态形状或主流程的「影响大」；检索与计算经常需要调整的「常调」；默认值、命名或路径容易误读的「易误解」。其余保留在全量参数中，不虚构调参建议。")}
      <div class="toolbar"><input class="input" id="paramQuery" type="search" placeholder="搜索名称、说明或默认值…" aria-label="搜索参数"><select class="select" id="paramProject" aria-label="按项目筛选"><option value="">全部项目</option>${ROUTES.map(r=>`<option value="${r.id}">${r.name}</option>`).join("")}</select><select class="select" id="paramCategory" aria-label="按分类筛选"><option value="">全部分类</option><option>影响大</option><option>常调</option><option>易误解</option><option>全量参数</option></select><select class="select" id="paramSort" aria-label="排序字段"><option value="project">按项目</option><option value="name">按名称</option><option value="default">按默认值</option><option value="category">按分类</option></select><button class="btn" id="sortDir">升序</button></div>
      <div class="result-count" id="paramCount"></div><div class="table-wrap"><table class="tbl"><thead><tr><th>参数 / 所属构造器</th><th>源码默认值</th><th>筛选分类</th><th>作用</th><th>固定提交</th></tr></thead><tbody id="paramRows"></tbody></table></div><div class="controls"><button class="btn" id="prevParams">上一页</button><button class="btn" id="nextParams">下一页</button><span class="small muted">默认值保留 AST 表达式；必填、None、auto 等不擅自求值。</span></div>${pager("p11")}`;
    ["paramQuery","paramProject","paramCategory","paramSort"].forEach(id=>$("#"+id).addEventListener(id==="paramQuery"?"input":"change",()=>{paramPage=1;paramSort=$("#paramSort").value;drawParams();}));
    $("#sortDir").onclick=()=>{sortAsc=!sortAsc;$("#sortDir").textContent=sortAsc?"升序":"降序";drawParams();};
    $("#prevParams").onclick=()=>{paramPage--;drawParams();};$("#nextParams").onclick=()=>{paramPage++;drawParams();};drawParams();
  }
  function initGlossary() {
    $("#p12").innerHTML=`${hero("GLOSSARY / EN ↔ ZH", "26 个术语，不再混用。", "术语首次出现提供中英对照；这里同时说明它能解释什么、不能推出什么。搜索中英文均可。")}
      <div class="toolbar"><input class="input" id="glossaryQuery" type="search" placeholder="搜索：显式记忆、SSM、scan、conditional…" aria-label="搜索术语"></div><div id="glossaryList" class="grid-2"></div>${pager("p12")}`;
    const draw=()=>{const q=$("#glossaryQuery").value.toLowerCase();const rows=D.glossary.filter(g=>`${g.en} ${g.zh} ${g.desc}`.toLowerCase().includes(q));$("#glossaryList").innerHTML=rows.length?rows.map(g=>`<article class="card"><span class="eyebrow">${esc(g.en)}</span><h3>${esc(g.zh)}</h3><p>${esc(g.desc)}</p><div class="note"><b>不要混淆：</b>${esc(g.tip)}</div></article>`).join(""):`<div class="empty">没有匹配术语。</div>`;};
    $("#glossaryQuery").oninput=draw;draw();
  }
  function initAudit() {
    const labels={src:"源码明确",comment:"注释说明",infer:"推断",unknown:"未确认"};
    $("#p13").innerHTML=`${hero("PROVENANCE & SELF-CHECK", "每个结论，都交代证据等级。", "源码明确 = 能定位到固定提交中的实现；注释说明 = README/注释的原话；推断 = 本课解释；未确认 = 不在核心代码中虚构功能。点击路径可检查具体锚点。")}
      <h3 class="sec">六个固定源码基线</h3><div class="repo-list">${D.repos.map(r=>`<div class="repo"><strong>${esc(r.id)}</strong><div><p>${esc(r.status)} · 提交日期 ${esc(r.date)}</p><code>${esc(r.commit)}</code></div><a href="${esc(r.url)}/tree/${esc(r.commit)}" target="_blank" rel="noopener">源码 ↗</a></div>`).join("")}</div>
      <h3 class="sec">来源身份必须先说清</h3><div class="note comment"><b>Titans：</b>本课使用 lucidrains 的社区实现，不冒充作者官方代码；高阶动量等扩展不归因于原论文。</div><div class="note comment"><b>Engram：</b>DeepSeek 官方 demo 省略或 mock 了 Attention/MoE，仅用于条件记忆边界，不据此描述完整生产模型。</div><div class="note comment"><b>TTT：</b>官方 PyTorch 实现用于教学，不声称训练已优化；JAX 训练与推理 kernels 是独立仓库。</div>
      <h3 class="sec">可信度清单 <span class="sub">${D.meta.checkCount} 条</span></h3><div class="toolbar"><input class="input" id="checkQuery" type="search" placeholder="筛选自检项…" aria-label="筛选自检项"><select class="select" id="checkKind"><option value="">全部可信度</option><option value="src">源码明确</option><option value="comment">注释说明</option><option value="infer">推断</option><option value="unknown">未确认</option></select></div><div id="checkList"></div>
      <h3 class="sec">实际验证与边界</h3><div class="table-wrap"><table class="tbl"><thead><tr><th>检查</th><th>覆盖内容</th><th>含义</th></tr></thead><tbody><tr><td>AST / 文本扫描</td><td>142 项参数、33 个字段、78 个锚点</td><td>结构性事实可复算，不是人工行号。</td></tr><tr><td>装配期引用校验</td><td>源码原行与锚文本一致性</td><td>引用漂移时构建失败。</td></tr><tr><td>页面检查</td><td>JS 语法、静态资源、移动端布局、Hexo 构建</td><td>证明网页与发布结构可用。</td></tr><tr><td>未做</td><td>GPU benchmark、完整训练、模型精度验证</td><td>不承诺倍率、精度或生产可用性。</td></tr></tbody></table></div>${pager("p13")}`;
    const draw=()=>{const q=$("#checkQuery").value.toLowerCase(),kind=$("#checkKind").value;const rows=D.checks.filter(c=>(!kind||c.kind===kind)&&(!q||`${c.claim} ${c.basis}`.toLowerCase().includes(q)));$("#checkList").innerHTML=rows.map(c=>`<div class="check-row"><span class="badge ${c.kind}">${labels[c.kind]}</span><div><p><b>${esc(c.claim)}</b></p><p class="small">${esc(c.basis)}</p>${refButton(c.ref)}</div></div>`).join("")||`<div class="empty">没有匹配的自检项。</div>`;};
    $("#checkQuery").oninput=draw;$("#checkKind").onchange=draw;draw();
  }
  function buildNav() {
    $("#nav").innerHTML=SECTIONS.map(s=>`${s.group?`<div class="nav-label">${s.group}</div>`:""}<a href="#${s.id}" data-id="${s.id}"><span class="num">${s.n}</span>${s.title}</a>`).join("");
  }
  function activate() {
    const id=SECTIONS.some(s=>s.id===location.hash.slice(1))?location.hash.slice(1):"p0";
    $$(".page").forEach(p=>p.classList.toggle("active",p.id===id));$$("#nav a").forEach(a=>a.classList.toggle("active",a.dataset.id===id));
    $("#crumb").textContent=SECTIONS.find(s=>s.id===id).title;if(id!=="m2")stopFlow();closeMenu();window.scrollTo(0,0);
    document.title=`${SECTIONS.find(s=>s.id===id).title} · 记忆架构对照`;
  }
  function closeMenu(){$("#sidebar").classList.remove("open");$("#scrim").classList.remove("on");$("#menuBtn").setAttribute("aria-expanded","false");}
  function initTheme() {
    const qp=new URLSearchParams(location.search).get("theme"),saved=qp||localStorage.getItem("memory-theme");
    document.documentElement.dataset.theme=qp||saved||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");
    const update=()=>{$("#themeBtn").textContent=document.documentElement.dataset.theme==="dark"?"浅色":"深色";};update();
    $("#themeBtn").onclick=()=>{document.documentElement.dataset.theme=document.documentElement.dataset.theme==="dark"?"light":"dark";localStorage.setItem("memory-theme",document.documentElement.dataset.theme);update();};
  }
  document.addEventListener("click",e=>{const b=e.target.closest("button.ref");if(b)showSource(b.dataset.ref,b.dataset.code,b.dataset.loc);});
  $("#closeDialog").onclick=()=>$("#sourceDialog").close();$("#sourceDialog").addEventListener("click",e=>{if(e.target===$("#sourceDialog"))$("#sourceDialog").close();});
  $("#menuBtn").onclick=()=>{$("#sidebar").classList.toggle("open");$("#scrim").classList.toggle("on");$("#menuBtn").setAttribute("aria-expanded",$("#sidebar").classList.contains("open"));};$("#scrim").onclick=closeMenu;
  document.addEventListener("keydown",e=>{if(e.key==="Escape"){stopFlow();closeMenu();}});
  renderHome();D.modules.forEach(renderModule);initFlow();initStructs();initParams();initGlossary();initAudit();buildNav();initTheme();window.addEventListener("hashchange",activate);activate();
})();
