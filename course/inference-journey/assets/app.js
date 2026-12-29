/* 一次请求的完整旅程：原生 JavaScript，无网络/后端依赖。 */
(function () {
  "use strict";
  const D = window.INFERENCE_COURSE;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const PROJECT = {vllm:"vLLM", llamacpp:"llama.cpp", nanogpt:"nanoGPT"};
  const SECTIONS = [
    {id:"p0",idx:"00",nav:"全景与读法",group:"从这里开始"},
    ...D.modules.map((m,i)=>({id:m.id,idx:String(i+1).padStart(2,"0"),nav:m.nav,group:i===0?"按请求生命周期学习":null})),
    {id:"p10",idx:"10",nav:"数据结构浏览器",group:"随身工具"},
    {id:"p11",idx:"11",nav:"参数手册"},
    {id:"p12",idx:"12",nav:"中英术语表"},
    {id:"p13",idx:"13",nav:"源码基线与自检"}
  ];
  const state = {flow:"full", cache:"cold", step:0, playing:false, budget:8, stop:"eos", structure:0, paramQuery:"", paramProject:"all", paramCategory:"all", paramSort:"curated", termQuery:"", checkFilter:"all"};
  let timer = null;

  function ref(r) {
    if (!r) return "";
    return `<a class="ref" href="${esc(r.url)}" target="_blank" rel="noopener" title="${esc(PROJECT[r.project] + " · " + r.loc)}">${esc(r.loc)}</a>`;
  }
  function refs(list) {
    return `<div class="files"><span class="files-label">固定提交 · 点击查看源码</span>${list.map(ref).join("")}</div>`;
  }
  function pager(id) {
    const i = SECTIONS.findIndex(x=>x.id===id), prev=SECTIONS[i-1], next=SECTIONS[i+1];
    return `<nav class="pager" aria-label="上一节和下一节">${prev?`<a href="#${prev.id}">← ${prev.idx} ${esc(prev.nav)}</a>`:"<span></span>"}${next?`<a href="#${next.id}">${next.idx} ${esc(next.nav)} →</a>`:"<span></span>"}</nav>`;
  }
  function buildShell() {
    $("#nav").innerHTML = SECTIONS.map(s=>`${s.group?`<div class="nav-group">${s.group}</div>`:""}<a href="#${s.id}" data-route="${s.id}"><span class="idx">${s.idx}</span>${esc(s.nav)}</a>`).join("");
    $("#pages").innerHTML = SECTIONS.map(s=>`<section class="page" id="${s.id}" aria-labelledby="title-${s.id}"></section>`).join("");
    D.modules.forEach(m=>renderModule(m));
    $("#p0").innerHTML = home();
    $("#p10").innerHTML = structuresPage();
    $("#p11").innerHTML = paramsPage();
    $("#p12").innerHTML = glossaryPage();
    $("#p13").innerHTML = checksPage();
    bindTools();
    renderPlayer();
    renderStructure();
    renderParams();
    renderTerms();
    renderChecks();
    updateCalc();
  }

  function home() {
    return `<div class="hero"><span class="eyebrow">LLM INFERENCE · FOR CURIOUS BEGINNERS</span><h2 id="title-p0">一句回答，<br>怎样从 Prompt <em>一个字一个字长出来？</em></h2><p class="intro">不把某个框架当全世界。沿着一张真实请求，看懂服务启动、输入分词、Prefill、KV Cache、Decode、流式返回和回收。概念用生活类比解释，实现交给 vLLM、llama.cpp 与 nanoGPT 的固定源码作证。</p><div class="hero-actions"><a class="btn primary" href="#m2">开始 18 步旅程 →</a><button class="btn" id="quickCold">对比冷 / 热 Prefill</button><a class="btn" href="#p13">查看证据边界</a></div><div class="meta-row"><span class="pill">18 步 · 可单步/自动播放</span><span class="pill">9 个通用模块</span><span class="pill">3 份源码 · 固定 commit</span><span class="pill">深浅色 · 移动端 · 无外部库</span></div></div>
    <div class="lead"><b>先记住一句话：</b>Warmup 是开门前的工程准备；Prefill 是理解这次输入；Decode 是结合已有上下文逐个续写 Token。前两者不是同一件事，后两者也不是所有引擎内部必须存在的两个独立类。</div>
    <h3 class="sec">全景地图 <small>点击节点，进入对应模块</small></h3><div class="arch-wrap">${archSVG()}</div><p class="arch-note">蓝线是请求去程，虚线是输出/反馈；橙色是服务启动阶段。图中展示通用职责，不主张所有引擎具有完全相同的进程、函数或数据结构。</p>
    <div class="cards"><div class="stat"><strong>18</strong><b>主流程步骤</b><span>从模型加载到资源回收，可切换快速路径。</span></div><div class="stat"><strong>${D.meta.anchorCount}</strong><b>源码锚点</b><span>正则/AST 扫描；每处链接指向固定提交。</span></div><div class="stat"><strong>${D.parameters.length}</strong><b>策展参数</b><span>声明值、实际语义与常见误区一起读。</span></div><div class="stat"><strong>${D.glossary.length}</strong><b>中英术语</b><span>遇到英文缩写，不必跳出课程另查。</span></div></div>
    <h3 class="sec">最容易混淆的三个概念</h3><div class="boundary"><div class="cold"><h4>Warmup ≠ 为真实 Prompt 做 Prefill</h4><p>llama.cpp 的预热确实用了临时 Token 做前向，但随后清空模型记忆并重置采样器。所以，不能用“预热算过一次”推导出“用户 Prompt 的 KV 已经准备好”。</p><p>${ref(findRef("llamacpp","warmup_clear"))}</p></div><div class="warm"><h4>前缀命中 ≠ 完全不用计算</h4><p>可复用的是输入前缀的 KV，不是现成答案。vLLM 的注释明确说明：即使全部 Token 命中，也要重算最后一个位置来取得 Logits；块对齐还可能扩大重算范围。</p><p>${ref(findRef("vllm","recompute_last"))}</p></div></div>
    <h3 class="sec">建议这样学</h3><div class="prose"><ol><li><b>第一遍，先串起来：</b>进入 02 节，用完整流程单步走一遍。不要纠结 Kernel 名称。</li><li><b>第二遍，看关键分岔：</b>在同一 Prompt 上切换“冷 Prefill / 前缀命中”，观察哪些格子变绿、哪些仍需计算。</li><li><b>第三遍，回到自己的场景：</b>首 Token 慢看 07 节；KV 显存看 03；文字流式显示看 04；想读源码看 09 和 13。</li></ol><p>页面里所有流程数字都是教学假设，不是生产性能实测。所有源码事实均标注版本，跨引擎只迁移概念，不直接搬默认值。</p></div>${pager("p0")}<div class="footer">源码基线：vLLM <code>f07ca06</code> · llama.cpp <code>422534b</code> · nanoGPT <code>3adf61e</code>。生成脚本：<code>course/inference-journey/tools/</code>。本站已有单框架深入课程；本课补上跨引擎的通用生命周期。</div>`;
  }

  function archSVG() {
    const node=(x,y,w,h,a,b,route,cls="")=>`<g class="node" data-target="${route}" tabindex="0" role="link" aria-label="${a}，进入${route}"><rect class="box ${cls}" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/><text x="${x+w/2}" y="${y+22}" text-anchor="middle">${a}</text><text class="small" x="${x+w/2}" y="${y+40}" text-anchor="middle">${b}</text></g>`;
    const line=(x1,y1,x2,y2,dash=false)=>`<line class="${dash?"dash":"line"}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`;
    return `<svg class="arch" viewBox="0 0 900 420" xmlns="http://www.w3.org/2000/svg" aria-label="从服务启动到流式返回与资源回收的请求全景图"><defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7" fill="none" stroke="var(--accent)"/></marker><marker id="arrow-gray" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7" fill="none" stroke="var(--faint)"/></marker></defs>
    <rect class="lane" x="12" y="12" width="240" height="85" rx="9"/><text class="lane-label" x="25" y="31">服务启动 · 尚未接收当前请求</text>
    ${node(25,43,96,47,"加载 / Warmup","临时输入，清理状态","m1","startup")}${node(139,43,96,47,"显存 / Kernel","按引擎配置准备","m6","startup")}${line(121,66,139,66)}
    <rect class="lane" x="12" y="115" width="865" height="198" rx="9"/><text class="lane-label" x="25" y="135">真实请求 · 输入 → 调度 → 模型计算 → 采样</text>
    ${node(25,151,105,55,"① HTTP 接入","JSON / messages","m4")}${node(155,151,105,55,"② 模板与分词","Prompt → Token IDs","m4")}${node(285,151,105,55,"③ 队列与调度","Token 预算","m7")}${node(415,151,105,55,"④ 查前缀缓存","复用已有 KV","m3")}${node(545,151,105,55,"⑤ Prefill","冷 / 热 / 分块","m2")}${node(675,151,105,55,"⑥ 模型与采样","Logits → Token","m5")}
    ${line(130,178,155,178)}${line(260,178,285,178)}${line(390,178,415,178)}${line(520,178,545,178)}${line(650,178,675,178)}
    ${node(415,238,105,55,"KV Block Pool","分配 / 共享 / 释放","m3")}${node(545,238,105,55,"⑦ Decode","新 Token 接回历史","m5")}${node(675,238,105,55,"⑧ 判停","EOS / 长度 / 取消","m7")}${line(727,206,727,238)}
    <path class="line" d="M595 238 L595 219 L728 219 L728 206"/><path class="dash" d="M467 206 L467 238"/><path class="line" d="M650 265 L675 265"/>
    <rect class="lane" x="12" y="331" width="865" height="75" rx="9"/><text class="lane-label" x="25" y="351">返回与回收 · 用户看到文字，引擎释放请求资源</text>
    ${node(200,356,140,42,"增量 Detokenize","Token → 文本片段","m4","return")}${node(410,356,140,42,"SSE 流式返回","逐事件发送","m4","return")}${node(620,356,140,42,"KV 引用回收","可复用 / 待驱逐","m3","return")}
    <path class="dash" d="M700 293 L700 323 L270 323 L270 356"/><path class="dash" d="M340 377 L410 377"/><path class="dash" d="M550 377 L620 377"/></svg>`;
  }

  function renderModule(m) {
    const extra = m.id==="m2"?`<div id="journeyPlayer"></div><div id="cacheScenario"></div><div class="prose"><p><b>怎么读播放器：</b>输入/处理/输出描述概念交接；证据列出对应源码位置。快速路径只是隐藏教学中间步骤，不会提升真实推理速度。缓存切换采用 16 个 Prompt Token、前缀复用 12 个 Token 的教学假设。</p></div>`:
      m.id==="m3"?storageExtra():
      m.id==="m4"?protocolExtra():
      m.id==="m5"?modelExtra():
      m.id==="m6"?speedExtra():
      m.id==="m7"?scheduleExtra():
      m.id==="m8"?opsExtra():
      m.id==="m9"?debugExtra():"";
    $("#"+m.id).innerHTML = `<div class="hero"><span class="eyebrow">MODULE ${m.id.slice(1)} / 09</span><h2 id="title-${m.id}">${esc(m.title)}</h2><p class="intro">${esc(m.definition)}</p></div><div class="analogy"><span class="label">生活化类比</span><p>${esc(m.analogy)}</p></div><div class="key-list">${m.keys.map(k=>`<div class="key">${esc(k)}</div>`).join("")}</div>${extra}<h3 class="sec">设计动机</h3><div class="prose"><p>${esc(m.why)}</p></div><div class="pitfall"><b>常见误区：</b>${esc(m.pitfall)}</div><h3 class="sec">源码证据 <small>不是跨引擎的同构承诺</small></h3>${m.files.map(r=>`<div class="code">${esc(r.text)}\n${esc(PROJECT[r.project])} · ${esc(r.loc)}</div>`).join("")}${refs(m.files)}${pager(m.id)}`;
  }

  function storageExtra() {
    return `<h3 class="sec">一块 KV，生命周期怎么走？</h3><div class="math-flow"><span class="math-node"><b>分配</b><span>从空闲队列取块</span></span><span class="math-arrow">→</span><span class="math-node"><b>写入</b><span>Prefill / Decode 追加 KV</span></span><span class="math-arrow">→</span><span class="math-node"><b>缓存</b><span>块哈希记录可复用前缀</span></span><span class="math-arrow">→</span><span class="math-node"><b>touch</b><span>同前缀命中，引用 +1</span></span><span class="math-arrow">→</span><span class="math-node"><b>free</b><span>引用 −1，零引用入队</span></span></div>
    <h3 class="sec">KV 大小实验 <small>教学公式推导 · 不是显存实测</small></h3><div class="calculator"><div class="calc-grid">${numField("kvLayers","层数 L",32,1,128)}${numField("kvHeads","KV 头数 H",8,1,128)}${numField("kvDim","每头维度 D",128,1,512)}${numField("kvTokens","Token 数 N",4096,1,1048576)}${numField("kvBytes","每元素字节 B",2,1,8)}<label class="field">输入假设说明<select id="kvModel"><option value="0">标准 MHA/GQA 教学模型</option></select></label></div><div class="formula">K 与 V 两份：2 × N × L × H × D × B 字节</div><div class="calc-result">理论 KV 数据量 ≈ <strong id="kvResult">—</strong></div><div class="calc-detail" id="kvDetail"></div><div class="disclaimer">只计算连续存储的 K/V 元素总量。不含模型权重、激活、KV 元数据、对齐/分页余量、CUDA Graph、分配器和其他缓存；MLA、混合状态、量化布局等不可直接套此公式。没有 GPU 实测，也不由这些数字推导速度。</div></div>`;
  }
  function numField(id,label,value,min,max){return `<label class="field">${label}<input type="number" id="${id}" value="${value}" min="${min}" max="${max}" step="1"></label>`;}

  function protocolExtra(){return `<div class="math-flow"><span class="math-node"><b>messages</b><span>用户/助手/系统消息</span></span><span class="math-arrow">→</span><span class="math-node"><b>Chat Template</b><span>角色与特殊标记</span></span><span class="math-arrow">→</span><span class="math-node"><b>Tokenize</b><span>Token ID 序列</span></span><span class="math-arrow">→</span><span class="math-node"><b>模型与引擎</b><span>生成 Token</span></span><span class="math-arrow">→</span><span class="math-node"><b>Detokenize + SSE</b><span>可见文本片段</span></span></div><div class="prose"><p>流式返回不是模型突然换了一种算法，而是输出协议把连续增量逐段交给客户端。停止字符串可能跨 Token，因而需要增量解码器状态，而不是把每个 Token 完全独立翻译。</p></div>`;}
  function modelExtra(){return `<div class="math-flow"><span class="math-node"><b>Token IDs</b><span>整数编号</span></span><span class="math-arrow">→</span><span class="math-node"><b>Embedding</b><span>向量 + 位置</span></span><span class="math-arrow">→</span><span class="math-node"><b>Blocks</b><span>Attention + FFN</span></span><span class="math-arrow">→</span><span class="math-node"><b>LM Head</b><span>最后位置 → Logits</span></span><span class="math-arrow">→</span><span class="math-node"><b>采样</b><span>选一个 Token</span></span></div><div class="lead"><b>边界：</b>nanoGPT 的代码短，适合读懂模型数学；它的 <code>generate()</code> 每轮调用完整 <code>forward</code> 并拼接 Token，没有现代引擎的 KV 缓存循环。因此本课只用它证明数学路径，使用 vLLM 证明调度与 KV 机制。</div>`;}
  function speedExtra(){return `<div class="tbl-wrap"><table class="compare-table"><thead><tr><th>机制</th><th>主要减少/约束什么</th><th>不等于什么</th></tr></thead><tbody><tr><td>Prefix Caching</td><td>可复用前缀的重复模型计算</td><td>答案缓存；后缀与最后位置仍需处理</td></tr><tr><td>Chunked Prefill</td><td>单次长 Prefill 对调度步的占用</td><td>输入 Token 变少；无需再计算</td></tr><tr><td>Continuous Batching</td><td>固定批次等待与空隙</td><td>任意多请求都无资源上限</td></tr><tr><td>Warmup / Graph 准备</td><td>首次执行中的准备开销</td><td>真实 Prompt KV 已准备；任何配置都有图</td></tr></tbody></table></div>`;}
  function scheduleExtra(){return `<div class="tbl-wrap"><table class="compare-table"><thead><tr><th>问题</th><th>先看的阶段</th><th>不要直接下结论</th></tr></thead><tbody><tr><td>第一个字迟迟不出现</td><td>接入、模板、排队、Prefill、采样、发送</td><td>“一定是 Attention 慢”</td></tr><tr><td>出来后越写越慢</td><td>Decode、KV 读取、调度、输出处理</td><td>“Prompt 太长所以每步都全量重算”</td></tr><tr><td>显存不足</td><td>权重、激活、KV 容量、图、其他占用</td><td>“只看一条公式的 KV 总量就够”</td></tr><tr><td>取消后资源没立刻归零</td><td>在途 GPU 步骤、KV 传输、缓存引用</td><td>“一定泄漏”</td></tr></tbody></table></div><p class="arch-note">这张表是定位路径建议（推断），不是某次故障的实测结论。</p>`;}
  function opsExtra(){return `<div class="tbl-wrap"><table class="compare-table"><thead><tr><th>常量</th><th>扫描值</th><th>解释</th><th>引用</th></tr></thead><tbody>${D.constants.map(c=>`<tr><td class="field-name">${esc(c.name)}</td><td class="default-value">${esc(c.default)}</td><td>${esc(c.note)}</td><td>${ref(paramRef(c))}</td></tr>`).join("")}</tbody></table></div><div class="lead">默认值要分三层读：字段声明初值 → 构造/平台解析值 → 运行实际值。本页参数手册显示第一层，并明确何时还需推导；不把一个常量伪装成所有场景的生效结果。</div>`;}
  function debugExtra(){return D.conditionals.map(c=>`<h3 class="sec">条件编译实际展开</h3><div class="code">// #define DEBUG_TIMINGS   ← 被注释\n#ifdef DEBUG_TIMINGS\n  有实际计时的 scoped_timer\n#else\n  空的 scoped_timer          ← 默认这一支\n#endif</div><p class="prose"><b>${esc(c.macro)}：默认未启用。</b>${esc(c.basis)}。这是在当前源码快照上看到的预处理状态，不代表所有下游构建参数。</p>${refs(c.refs)}`).join("")+`<h3 class="sec">本地复现扫描</h3><div class="code">python3 ~/git/hexo/source/course/inference-journey/tools/scan.py\npython3 ~/git/hexo/source/course/inference-journey/tools/build_data.py\npython3 ~/git/hexo/source/course/inference-journey/tools/check_course.py</div><p class="arch-note">扫描会拒绝已变化的提交、缺失的锚点和不完整的结构字段；静态源码检查不等于 GPU 运行时测试。</p>`;}

  function visibleSteps(){return state.flow==="fast"?D.steps.filter(s=>!s.fast):D.steps;}
  function renderPlayer(){
    const host=$("#journeyPlayer"); if(!host)return;
    const steps=visibleSteps();
    if(state.step>=steps.length)state.step=steps.length-1;
    const s=steps[state.step];
    host.innerHTML=`<div class="player" aria-label="请求生命周期交互播放器"><div class="player-top"><span class="player-title">主流程播放器 · ${state.flow==="full"?"完整流程":"快速路径"}</span><button class="btn ${state.flow==="full"?"active":""}" data-flow="full" aria-pressed="${state.flow==="full"}">完整 18 步</button><button class="btn ${state.flow==="fast"?"active":""}" data-flow="fast" aria-pressed="${state.flow==="fast"}">快速 15 步</button></div><div class="step-tabs" aria-label="选择步骤">${steps.map((x,i)=>`<button class="step-tab ${i===state.step?"current":i<state.step?"done":""}" data-step-index="${i}" aria-label="第 ${x.id+1} 步 ${esc(x.title)}" ${i===state.step?'aria-current="step"':""}>${String(x.id+1).padStart(2,"0")}</button>`).join("")}</div><div class="step-body" aria-live="polite"><span class="step-kicker">${String(state.step+1).padStart(2,"0")} / ${String(steps.length).padStart(2,"0")} · ${esc(s.phase)}</span><h4>${esc(s.title)}</h4><div class="step-actor">角色：${esc(s.actor)}</div><div class="io-grid"><div class="io"><b>输入 INPUT</b>${esc(s.input)}</div><div class="io process"><b>处理 PROCESS</b>${esc(s.process)}</div><div class="io"><b>输出 OUTPUT</b>${esc(s.output)}</div></div><div class="analogy"><span class="label">生活类比</span><p>${esc(s.analogy)}</p></div><p class="step-explain"><b>观察点：</b>${esc(s.metric||"把输入、处理、输出连起来，再点证据看对应实现。")}</p>${refs(s.refs)}</div><div class="timeline-track"><div class="timeline-fill" style="width:${(state.step+1)/steps.length*100}%"></div></div><div class="player-bottom"><button class="btn" data-player="prev" ${state.step===0?"disabled":""}>← 上一步</button><button class="btn primary" data-player="play">${state.playing?"暂停":"自动播放"}</button><button class="btn" data-player="next">${state.step===steps.length-1?"重新播放":"下一步 →"}</button><span class="status">${state.playing?"每 2 秒前进一步 · 概念动画，不是耗时测量":state.step===steps.length-1?"旅程完成：模型服务仍在，下一次请求重新开始":"点击步骤编号可跳转；左右方向键也可切换"}</span></div></div>`;
    renderScenario(s);
  }
  function renderScenario(current){
    const host=$("#cacheScenario");if(!host)return;
    const hit=state.cache==="hit", reused=hit?12:0, todo=16-reused;
    const tokens=Array.from({length:16},(_,i)=>`<span class="token ${current.id>=8?(i<reused?"cached":"todo"):""} ${current.id>=8&&i===15?"current":""}" title="教学 Prompt 位置 ${i+1}${i<reused?"：复用 KV":"：需要计算"}">P${i+1}</span>`).join("");
    const outputs=current.id<11?[]:current.id===11?["T₁"]:["T₁","T₂",current.id>=15?"EOS":"…"];
    const chunks=Math.ceil(todo/state.budget);
    host.innerHTML=`<div class="scenario"><div class="scenario-head"><b>同一 Prompt：冷 / 热 Prefill 对照</b><button class="btn ${!hit?"active":""}" data-cache="cold" aria-pressed="${!hit}">冷 Prefill</button><button class="btn ${hit?"active":""}" data-cache="hit" aria-pressed="${hit}">前缀命中</button><label class="field">单步预算 <select id="tokenBudget"><option ${state.budget===4?"selected":""}>4</option><option ${state.budget===8?"selected":""}>8</option><option ${state.budget===16?"selected":""}>16</option></select></label></div><div class="token-row">${tokens}${outputs.map(t=>`<span class="token out">${t}</span>`).join("")}</div><div class="scenario-legend"><span><i class="dot"></i>复用已有 KV</span><span><i class="dot red"></i>仍需 Prefill 计算</span><span><i class="dot blue"></i>输出 Token</span><span>蓝框 = 最后位置</span></div><p class="cache-note"><b>教学假设：</b>16 个 Prompt Token；${hit?`前 12 个 Token 命中，复用 KV。仍需处理 <b>4 个</b>位置；`:"没有可复用前缀，需处理 <b>16 个</b>位置；"}按当前预算 ${state.budget}，理想化切分为 <b>${chunks} 块</b>。</p><p class="cache-note">${hit?"这是块边界恰好对齐的例子。即使逻辑上只需重算最后位置，vLLM 注释也说明块对齐可能使重算扩大到整块；真实命中长度由配置、哈希、块边界与淘汰决定。":"冷 Prefill 是这里为教学设置的零命中情形，并不表示 Warmup 失败。当前步骤在第 8 步之前时，格子先保持中性，尚未开始缓存判定。"}</p><div class="scenario-head"><b>停止路径：</b><button class="btn ${state.stop==="eos"?"active":""}" data-stop="eos">EOS 正常停止</button><button class="btn ${state.stop==="cancel"?"active":""}" data-stop="cancel">用户取消</button><span>${state.stop==="eos"?"记录 stop 结束原因，随后释放请求引用":"连接取消/请求中止，清理队列与请求状态，必要时延后块释放"}</span></div><p class="arch-note">分块数和 Token 颜色是交互演示；不表示实测吞吐、时延或固定块大小。</p></div>`;
  }

  function structuresPage(){return `<div class="tool-head"><h2 class="sec" id="title-p10">数据结构浏览器 <small>字段位置来自 AST / 源码扫描</small></h2><span class="result-count">${D.structures.length} 个结构 · ${D.meta.fieldCount} 个字段</span></div><p class="tool-intro">Request 跟踪“算到哪里”；KVCacheBlock 跟踪“这块谁能用”；EngineCoreRequest 把前端信息带进引擎；GPTConfig 只是 nanoGPT 的教学形状配置。初始化表达式不一定是最终运行值。</p><div class="structure-tabs" id="structureTabs">${D.structures.map((s,i)=>`<button class="btn ${i===0?"active":""}" data-structure="${i}">${esc(PROJECT[s.project])} · ${esc(s.name)}</button>`).join("")}</div><div id="structureDetail"></div>${pager("p10")}`;}
  function renderStructure(){const host=$("#structureDetail");if(!host)return;const s=D.structures[state.structure];host.innerHTML=`<div class="structure-info"><b>${esc(s.name)}</b>：${esc(s.description)}<br>${ref({"project":s.project,"file":s.file,"loc":s.file+":"+s.name,"url":Furl(s.project,s.file,1)})}</div><div class="tbl-wrap"><table class="compare-table"><thead><tr><th>字段</th><th>类型</th><th>声明 / 初始化表达式</th><th>源码位置</th></tr></thead><tbody>${s.fields.map(f=>`<tr><td class="field-name">${esc(f.name)}</td><td>${esc(f.type)}</td><td class="default-value">${esc(f.default)}</td><td>${ref(f)}</td></tr>`).join("")}</tbody></table></div>`;$$("[data-structure]").forEach(b=>b.classList.toggle("active",Number(b.dataset.structure)===state.structure));}

  function paramsPage(){return `<div class="tool-head"><h2 class="sec" id="title-p11">参数手册 <small>先读声明值，再追问推导</small></h2><span class="result-count" id="paramCount"></span></div><p class="tool-intro">21 个影响启动、调度、缓存、采样和停止的字段。跨引擎同名字段的默认值可以不同；表中“声明值”是扫描时看到的字段初值，不承诺等于每种服务、模型、平台的最终生效值。</p><div class="toolbar"><input class="search" id="paramSearch" type="search" placeholder="搜索字段、含义、默认值或注意事项" aria-label="搜索参数"><select class="filter-select" id="paramProject" aria-label="按项目筛选"><option value="all">全部项目</option><option value="vllm">vLLM</option><option value="llamacpp">llama.cpp</option></select><select class="filter-select" id="paramCategory" aria-label="按阶段筛选"><option value="all">全部阶段</option>${[...new Set(D.parameters.map(p=>p.category))].map(x=>`<option>${x}</option>`).join("")}</select><select class="filter-select" id="paramSort" aria-label="参数排序"><option value="curated">按课程顺序</option><option value="name">按字段名</option><option value="category">按阶段</option><option value="default">按声明值</option></select></div><div class="tbl-wrap"><table class="compare-table"><thead><tr><th>字段 / 项目</th><th>阶段</th><th>声明值</th><th>作用与注意事项</th><th>源码</th></tr></thead><tbody id="paramRows"></tbody></table></div>${pager("p11")}`;}
  function renderParams(){const host=$("#paramRows");if(!host)return;let rows=D.parameters.filter(p=>(state.paramProject==="all"||p.project===state.paramProject)&&(state.paramCategory==="all"||p.category===state.paramCategory)&&`${p.name} ${p.meaning} ${p.default} ${p.note}`.toLowerCase().includes(state.paramQuery.toLowerCase()));if(state.paramSort!=="curated")rows=[...rows].sort((a,b)=>String(a[state.paramSort]).localeCompare(String(b[state.paramSort])));host.innerHTML=rows.map(p=>`<tr><td><span class="field-name">${esc(p.name)}</span><div class="param-doc">${esc(PROJECT[p.project])} · ${esc(p.class)}</div></td><td>${esc(p.category)}</td><td><code>${esc(p.default)}</code></td><td class="param-note"><b>${esc(p.meaning)}</b><br>${esc(p.note)}${p.doc?`<div class="param-doc">源码注释：${esc(p.doc)}</div>`:""}</td><td>${ref(p)}</td></tr>`).join("")||`<tr><td colspan="5">没有匹配字段。试试 Token、采样或 Warmup。</td></tr>`;$("#paramCount").textContent=`${rows.length} / ${D.parameters.length} 个字段`;}

  function glossaryPage(){return `<div class="tool-head"><h2 class="sec" id="title-p12">中英术语表 <small>先统一词，再讨论问题</small></h2><span class="result-count" id="termCount"></span></div><p class="tool-intro">这里的定义服务于本课程的通用生命周期。具体引擎可能把相同概念封装在不同函数、进程或配置中。</p><div class="toolbar"><input class="search" id="termSearch" type="search" placeholder="搜索 Warmup、预填充、KV、TTFT……" aria-label="搜索术语"></div><div class="glossary-grid" id="termGrid"></div>${pager("p12")}`;}
  function renderTerms(){const rows=D.glossary.filter(t=>`${t.en} ${t.zh} ${t.text}`.toLowerCase().includes(state.termQuery.toLowerCase()));$("#termGrid").innerHTML=rows.map(t=>`<article class="term"><h4>${esc(t.en)}<span>${esc(t.zh)}</span></h4><p>${esc(t.text)}</p></article>`).join("")||`<p>没有匹配术语。</p>`;$("#termCount").textContent=`${rows.length} / ${D.glossary.length} 个术语`;}

  function checksPage(){const repos=Object.entries(D.meta.repos).map(([k,r])=>`<article class="repo-card"><b>${esc(PROJECT[k])}</b><p>本地：<code>${esc(r.folder)}</code> · 提交日期 ${esc(r.date)}</p><a href="${r.url}/tree/${r.commit}" target="_blank" rel="noopener"><code>${r.commit}</code></a><p>${k==="vllm"?"证明请求接入、调度、KV 复用、采样、输出与回收；不代替所有引擎。":k==="llamacpp"?"证明 Warmup 临时输入、清理复位、参数与条件编译；不代替所有服务启动路径。":"只证明 Embedding、Transformer、Logits 和采样的教学数学路径；不用于证明 KV 分页或流式协议。"}</p></article>`).join("");return `<div class="hero"><span class="eyebrow">SOURCE BASELINE & EVIDENCE</span><h2 id="title-p13">每条结论，都要知道自己凭什么</h2><p class="intro">源码明确 = 可直接读到代码行为；注释说明 = 作者意图或约束写在注释；推断 = 由流程联系得出的教学判断；未确认 = 本课没有验证，不补一个貌似精确的答案。</p></div><h3 class="sec">三份固定基线</h3>${repos}<h3 class="sec">逐条自检 <small>共 ${D.checks.length} 条，含不确定性</small></h3><div class="toolbar"><select class="filter-select" id="checkFilter" aria-label="按可信度筛选"><option value="all">全部可信度</option><option>源码支撑</option><option>注释说明</option><option>推断</option><option>未确认</option></select><span class="result-count" id="checkCount"></span></div><div id="checkList"></div><div class="summary-box"><h3>学完应能回答</h3><ol><li>为什么 Warmup 中的 dummy forward 不等于真实 Prompt 已缓存？</li><li>为什么 Prefix Cache 全部命中也不能省略最后一次 Logits 计算？</li><li>为什么 Chunked Prefill 与 Token 预算有关，却不等于减少输入？</li><li>为什么 TTFT 慢不能只怪 Prefill，Decode 慢也不能只怪网络？</li><li>为什么请求结束后 KV 显存不一定立刻回到“零占用”？</li></ol></div>${pager("p13")}<div class="footer">静态源码与页面交互检查由 <code>tools/check_course.py</code> 执行。未对特定模型、硬件、数据集做性能测试，未声称有生产配置推荐值。</div>`;}
  function renderChecks(){const host=$("#checkList");if(!host)return;const rows=D.checks.filter(c=>state.checkFilter==="all"||c.confidence===state.checkFilter);host.innerHTML=rows.map(c=>`<article class="check-item"><div class="check-claim"><span class="badge ${badgeClass(c.confidence)}">${esc(c.confidence)}</span><b>${esc(c.claim)}</b></div>${c.refs.length?refs(c.refs):"<div class=\"arch-note\">由生成脚本、跨字段对照或明确未测量范围支撑；没有编造源码位置。</div>"}</article>`).join("");$("#checkCount").textContent=`${rows.length} / ${D.checks.length} 条`;}
  function badgeClass(c){return c==="源码支撑"?"b-src":c==="注释说明"?"b-comment":c==="推断"?"b-infer":"b-unknown";}
  function findRef(project,key){if(key==="warmup_clear")return D.steps[3].refs[0];if(key==="recompute_last")return D.steps[8].refs[0];return findInCourse(project,key);}
  function findInCourse(project,key){for(const s of D.steps){const r=s.refs.find(r=>r.project===project&&(r.text.includes(key)||r.loc.includes(key)));if(r)return r;}for(const m of D.modules){const r=m.files.find(r=>r.project===project&&(r.text.includes(key)||r.loc.includes(key)));if(r)return r;}throw new Error(`未找到已扫描引用：${project}/${key}`);}
  function paramRef(c){return {project:c.project,loc:`${c.file}:${c.line}`,url:`${D.meta.repos[c.project].url}/blob/${D.meta.repos[c.project].commit}/${c.file}#L${c.line}`};}
  function Furl(project,file,line){return `${D.meta.repos[project].url}/blob/${D.meta.repos[project].commit}/${file}#L${line}`;}

  function bindTools(){
    document.addEventListener("click",e=>{
      const target=e.target.closest("[data-target]");if(target){location.hash=target.dataset.target;return;}
      const flow=e.target.closest("[data-flow]");if(flow){const current=visibleSteps()[state.step].id;state.flow=flow.dataset.flow;state.step=Math.max(0,visibleSteps().findIndex(s=>s.id===current));pause();renderPlayer();return;}
      const tab=e.target.closest("[data-step-index]");if(tab){pause();state.step=Number(tab.dataset.stepIndex);renderPlayer();return;}
      const action=e.target.closest("[data-player]");if(action){playerAction(action.dataset.player);return;}
      const cache=e.target.closest("[data-cache]");if(cache){state.cache=cache.dataset.cache;renderScenario(visibleSteps()[state.step]);return;}
      const stop=e.target.closest("[data-stop]");if(stop){state.stop=stop.dataset.stop;if(stop.dataset.stop==="cancel"){state.step=visibleSteps().findIndex(s=>s.id===15);pause();renderPlayer();}else renderScenario(visibleSteps()[state.step]);return;}
      const structure=e.target.closest("[data-structure]");if(structure){state.structure=Number(structure.dataset.structure);renderStructure();return;}
      const cold=$("#quickCold");if(cold&&e.target.closest("#quickCold")){state.cache="cold";location.hash="m2";return;}
    });
    document.addEventListener("keydown",e=>{const node=e.target.closest("[data-target]");if(node&&(e.key==="Enter"||e.key===" ")){e.preventDefault();location.hash=node.dataset.target;}});
    document.addEventListener("change",e=>{if(e.target.id==="tokenBudget"){state.budget=Number(e.target.value);renderScenario(visibleSteps()[state.step]);}});
    document.addEventListener("input",e=>{
      if(["kvLayers","kvHeads","kvDim","kvTokens","kvBytes"].includes(e.target.id))updateCalc();
      if(e.target.id==="paramSearch"){state.paramQuery=e.target.value;renderParams();}
      if(e.target.id==="termSearch"){state.termQuery=e.target.value;renderTerms();}
    });
    document.addEventListener("change",e=>{if(e.target.id==="paramProject")state.paramProject=e.target.value;if(e.target.id==="paramCategory")state.paramCategory=e.target.value;if(e.target.id==="paramSort")state.paramSort=e.target.value;if(e.target.id==="checkFilter")state.checkFilter=e.target.value;if(["paramProject","paramCategory","paramSort"].includes(e.target.id))renderParams();if(e.target.id==="checkFilter")renderChecks();});
    document.addEventListener("keydown",e=>{if(location.hash==="#m2"&&!e.target.closest("input,select,textarea,button,a")){if(e.key==="ArrowRight")playerAction("next");if(e.key==="ArrowLeft")playerAction("prev");}});
  }
  function playerAction(action){if(action==="play"){if(state.playing){pause();renderPlayer();return;}if(state.step===visibleSteps().length-1)state.step=0;state.playing=true;renderPlayer();timer=setInterval(()=>{if(state.step>=visibleSteps().length-1){pause();renderPlayer();}else{state.step++;renderPlayer();}},2000);}else{pause();if(action==="prev")state.step=Math.max(0,state.step-1);if(action==="next")state.step=state.step===visibleSteps().length-1?0:state.step+1;renderPlayer();}}
  function pause(){state.playing=false;clearInterval(timer);timer=null;}
  function updateCalc(){const el=$("#kvResult");if(!el)return;const vals=["kvLayers","kvHeads","kvDim","kvTokens","kvBytes"].map(id=>Number($("#"+id).value));const valid=vals.every((v,i)=>Number.isSafeInteger(v)&&v>=Number($("#"+["kvLayers","kvHeads","kvDim","kvTokens","kvBytes"][i]).min)&&v<=Number($("#"+["kvLayers","kvHeads","kvDim","kvTokens","kvBytes"][i]).max));if(!valid){el.textContent="请输入范围内的整数";$("#kvDetail").textContent="避免无意义负数、非整数或超出教学计算器范围的输入。";return;}const [l,h,d,n,b]=vals,bytes=2*n*l*h*d*b;const units=["B","KiB","MiB","GiB","TiB"];let value=bytes,u=0;while(value>=1024&&u<units.length-1){value/=1024;u++;}el.textContent=`${value.toFixed(value>=100?1:2)} ${units[u]}`;$("#kvDetail").textContent=`2 × ${n.toLocaleString()} Token × ${l} 层 × ${h} KV 头 × ${d} 维 × ${b} B = ${bytes.toLocaleString()} B；这是按公式换算的二进制容量。`;}

  function initTheme(){let saved=null;try{saved=localStorage.getItem("inference-journey-theme");}catch(_){}const dark=saved?saved==="dark":window.matchMedia("(prefers-color-scheme: dark)").matches;document.documentElement.dataset.theme=dark?"dark":"light";updateTheme();$("#themeBtn").onclick=()=>{const next=document.documentElement.dataset.theme==="dark"?"light":"dark";document.documentElement.dataset.theme=next;try{localStorage.setItem("inference-journey-theme",next);}catch(_){}updateTheme();};}
  function updateTheme(){$("#themeBtn").textContent=document.documentElement.dataset.theme==="dark"?"◑ 浅色":"◐ 深色";}
  function closeDrawer(){$("#sidebar").classList.remove("open");$("#scrim").classList.remove("on");$("#menuBtn").setAttribute("aria-expanded","false");}
  function activate(){let id=location.hash.slice(1)||"p0";if(!SECTIONS.some(s=>s.id===id))id="p0";pause();if(id==="m2"&&state.playing)state.playing=false;$$(".page").forEach(p=>p.classList.toggle("active",p.id===id));$$("#nav a").forEach(a=>a.classList.toggle("active",a.dataset.route===id));const s=SECTIONS.find(x=>x.id===id);$("#crumb").innerHTML=`<b>${esc(s.nav)}</b> · 一次请求的完整旅程`;document.title=`${s.nav} · 一次请求的完整旅程`;window.scrollTo(0,0);closeDrawer();if(id==="m2")renderPlayer();}
  function init(){buildShell();initTheme();$("#menuBtn").onclick=()=>{const open=$("#sidebar").classList.toggle("open");$("#scrim").classList.toggle("on",open);$("#menuBtn").setAttribute("aria-expanded",String(open));};$("#scrim").onclick=closeDrawer;window.addEventListener("hashchange",activate);activate();}
  init();
})();
