(function () {
  "use strict";

  const data = window.COURSE_DATA;
  const engine = window.VllmImageSelector;
  if (!data || !engine) {
    document.body.innerHTML = "<main style='padding:40px'><h1>课程数据加载失败</h1><p>请先运行 tools/build_data.py，并确认 assets/data.js 与 assets/selector.js 存在。</p></main>";
    return;
  }

  const $ = (selector, root) => (root || document).querySelector(selector);
  const $$ = (selector, root) => Array.from((root || document).querySelectorAll(selector));
  const escapeHTML = (value) => String(value == null ? "" : value).replace(/[&<>'"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" }[char]));
  const valueText = (value) => value == null ? "未在源码中确认" : (typeof value === "object" ? JSON.stringify(value) : String(value));
  const unique = (values) => Array.from(new Set(values)).sort((a, b) => String(a).localeCompare(String(b)));
  const candidateById = (id) => data.candidates.find((item) => item.id === id);
  const state = { input: {}, result: null, selected: null, module: 0, schema: "input", flowMode: "full", flowIndex: 0, flowTimer: null };

  function citationHTML(citation, showKind) {
    const href = citation.url ? `href="${escapeHTML(citation.url)}" target="_blank" rel="noopener noreferrer"` : 'href="#evidence"';
    return `<a class="citation-link" ${href} title="${escapeHTML(citation.excerpt)}">${escapeHTML(citation.ref)}</a>${showKind ? `<span class="citation-kind">${escapeHTML(citation.credibility)}</span>` : ""}`;
  }

  function citationsHTML(citations, showKind) {
    if (!citations || !citations.length) return "";
    return `<div class="citations">${citations.map((item) => citationHTML(item, showKind)).join("")}</div>`;
  }

  function toast(message) {
    const element = $("#toast");
    element.textContent = message;
    element.classList.add("show");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => element.classList.remove("show"), 1800);
  }

  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("vllm-image-theme", theme); } catch (error) { /* storage is optional */ }
  }

  $("#theme-toggle").addEventListener("click", () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
  $("#nav-toggle").addEventListener("click", () => {
    const nav = $("#main-nav");
    const open = nav.classList.toggle("open");
    $("#nav-toggle").setAttribute("aria-expanded", String(open));
  });
  $$("#main-nav a").forEach((link) => link.addEventListener("click", () => $("#main-nav").classList.remove("open")));

  function renderFacts() {
    const items = [
      [data.buildReport.candidateCount, "有证据的精确组合候选"],
      [data.buildReport.citationCount, "自动校验的源码 / 文档引用"],
      [data.buildReport.parameterCount, "默认、宏、示例与约束参数"],
      [data.meta.commits ? Object.keys(data.meta.commits).length : 0, "固定 commit 的源码仓库"]
    ];
    $("#fact-strip").innerHTML = items.map(([value, label]) => `<div class="fact-item"><strong>${escapeHTML(value)}</strong><span>${escapeHTML(label)}</span></div>`).join("");
    const date = new Date(data.meta.generatedAt);
    $("#footer-generated").textContent = `事实构建：${date.toLocaleString("zh-CN", { hour12: false })}`;
  }

  const archMapping = {
    input: { title: "客户现场事实", module: 1, keys: ["purpose", "params"], text: "先问清精确硬件、权重、量化和软件栈，再讨论镜像。" },
    evidence: { title: "固定证据库", module: 2, keys: ["purpose", "files"], text: "网页不维护手抄支持矩阵，所有结构性事实都来自固定源码与快照。" },
    selector: { title: "决策核心", module: 1, keys: ["files", "flow"], text: "它不是搜索引擎，而是带输入校验和拒绝输出能力的规则核心。" },
    candidate: { title: "镜像候选与证据边界", module: 1, keys: ["why", "pitfalls"], text: "输出的是文档候选，不是拉取成功或生产认证。" },
    registry: { title: "OCI 仓库与国内获取路径", module: 3, keys: ["purpose", "params"], text: "前缀改写只解决获取路径，tag 同步与 digest 一致性需要另行核验。" },
    container: { title: "容器用户态", module: 0, keys: ["purpose", "pitfalls"], text: "镜像携带用户态依赖，不应把宿主驱动和固件想当然地打包进去。" },
    plugin: { title: "平台插件分派", module: 4, keys: ["purpose", "flow"], text: "entry point 让树外平台被发现，但不等于模型和算子支持已经建立。" },
    yaml: { title: "AIOS / Kubernetes", module: 6, keys: ["files", "pitfalls"], text: "生成的 YAML 故意保留设备资源名等未知边界，避免伪造现场配置。" },
    host: { title: "宿主机驱动、固件与设备", module: 0, keys: ["purpose", "flow"], text: "先验证宿主机，再让 K8s/device-plugin 把设备暴露给容器。" },
    acceptance: { title: "运行与供应链验收", module: 7, keys: ["purpose", "flow"], text: "manifest、导入、版本、API 与日志分别回答不同问题。" }
  };

  function renderArchitecture(key) {
    const config = archMapping[key] || archMapping.input;
    const module = data.modules[config.module];
    $$(".arch-node").forEach((node) => node.classList.toggle("active", node.dataset.arch === key));
    const blocks = config.keys.map((name) => ({ name, items: module[name] || [] }));
    $("#arch-detail").innerHTML = `<p class="kicker">Clickable architecture</p><h3>${escapeHTML(config.title)}</h3><p>${escapeHTML(config.text)}</p>${blocks.map((block) => `<ul>${block.items.map((item) => `<li>${escapeHTML(item.text)}${citationsHTML(item.citations, true)}</li>`).join("")}</ul>`).join("")}`;
  }
  $$(".arch-node").forEach((node) => {
    node.addEventListener("click", () => renderArchitecture(node.dataset.arch));
    node.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); renderArchitecture(node.dataset.arch); } });
  });

  function fillSelect(element, values, placeholder, labeler) {
    const previous = element.value;
    element.innerHTML = `<option value="">${escapeHTML(placeholder)}</option>` + values.map((value) => `<option value="${escapeHTML(value)}">${escapeHTML(labeler ? labeler(value) : value)}</option>`).join("");
    if (values.includes(previous)) element.value = previous;
    return previous;
  }

  function initSelectorOptions() {
    const vendors = Object.keys(data.vendors);
    fillSelect($("#field-vendor"), vendors, "请选择", (key) => data.vendors[key]);
    fillSelect($("#field-evidence-vendor") || document.createElement("select"), vendors, "全部厂商", (key) => data.vendors[key]);
  }

  function updateHardware(reset) {
    const vendor = $("#field-vendor").value;
    const hardware = unique(data.candidates.filter((item) => !vendor || item.vendor === vendor).map((item) => item.hardware));
    fillSelect($("#field-hardware"), hardware, vendor ? "请选择精确型号" : "请选择厂商", (key) => data.hardwareLabels[key] || key);
    if (reset) $("#field-hardware").value = "";
    updateModels(reset);
  }

  function updateModels(reset) {
    const vendor = $("#field-vendor").value;
    const matching = unique(data.candidates.filter((item) => !vendor || item.vendor === vendor).map((item) => item.modelFamily));
    const others = unique(data.candidates.map((item) => item.modelFamily)).filter((item) => !matching.includes(item));
    fillSelect($("#field-model"), matching.concat(others), "请选择模型精确系列", (key) => `${data.modelLabels[key] || key}${others.includes(key) ? "（当前厂商无直接证据，可用于查差异）" : ""}`);
    if (reset) $("#field-model").value = "";
    updateCheckpoints(reset);
  }

  function updateCheckpoints(reset) {
    const vendor = $("#field-vendor").value;
    const model = $("#field-model").value;
    let scoped = data.candidates.filter((item) => (!vendor || item.vendor === vendor) && (!model || item.modelFamily === model));
    if (!scoped.length) scoped = data.candidates.filter((item) => !vendor || item.vendor === vendor);
    const checkpoints = unique(scoped.map((item) => item.checkpoint));
    fillSelect($("#field-checkpoint"), checkpoints, "请选择精确权重（不要只填家族名）");
    if (reset) $("#field-checkpoint").value = "";
    updateQuantization(reset);
  }

  function updateQuantization(reset) {
    const checkpoint = $("#field-checkpoint").value;
    const values = unique(data.candidates.filter((item) => !checkpoint || item.checkpoint === checkpoint).map((item) => item.quantization));
    fillSelect($("#field-quantization"), values, "请选择量化格式", (value) => value.toUpperCase());
    if (reset) $("#field-quantization").value = "";
  }

  $("#field-vendor").addEventListener("change", () => updateHardware(true));
  $("#field-hardware").addEventListener("change", () => { /* hardware mismatch is intentionally allowed for nearby evidence */ });
  $("#field-model").addEventListener("change", () => updateCheckpoints(true));
  $("#field-checkpoint").addEventListener("change", () => updateQuantization(true));

  function readForm() {
    return {
      vendor: $("#field-vendor").value,
      hardware: $("#field-hardware").value,
      modelFamily: $("#field-model").value,
      checkpoint: $("#field-checkpoint").value,
      quantization: $("#field-quantization").value,
      cpu: $("#field-cpu").value,
      os: $("#field-os").value,
      stack: $("#field-stack").value.trim(),
      stackConfirmed: $("#field-stack-confirmed").checked
    };
  }

  function writeForm(input) {
    $("#field-vendor").value = input.vendor || "";
    updateHardware(false);
    $("#field-hardware").value = input.hardware || "";
    updateModels(false);
    $("#field-model").value = input.modelFamily || "";
    updateCheckpoints(false);
    if (input.checkpoint && !Array.from($("#field-checkpoint").options).some((option) => option.value === input.checkpoint)) {
      $("#field-checkpoint").insertAdjacentHTML("beforeend", `<option value="${escapeHTML(input.checkpoint)}">${escapeHTML(input.checkpoint)}（跨模型反例）</option>`);
    }
    $("#field-checkpoint").value = input.checkpoint || "";
    updateQuantization(false);
    $("#field-quantization").value = input.quantization || "";
    $("#field-cpu").value = input.cpu || "";
    $("#field-os").value = input.os || "";
    $("#field-stack").value = input.stack || "";
    $("#field-stack-confirmed").checked = Boolean(input.stackConfirmed);
  }

  function loadPreset(name) {
    let candidate;
    let override = null;
    if (name === "iluvatar-bf16" || name === "iluvatar-w4a8") {
      const quant = name.endsWith("bf16") ? "bf16" : "w4a8";
      candidate = data.candidates.find((item) => item.vendor === "iluvatar" && item.hardware === "bi150" && item.modelFamily === "qwen3.8-27b" && item.quantization === quant);
    } else if (name === "ascend-qwen4") {
      candidate = data.candidates.find((item) => item.vendor === "ascend" && item.hardware === "ascend-a3" && item.modelFamily === "qwen4-35b-a3b");
    } else if (name === "nvidia-gb10") {
      candidate = data.candidates.find((item) => item.vendor === "nvidia" && item.hardware === "dgx_spark_gb10" && item.modelFamily === "qwen4-35b-a3b");
    } else if (name === "v4-not-v41") {
      candidate = data.candidates.find((item) => item.vendor === "iluvatar" && item.modelFamily === "deepseek-v4-flash");
      override = { modelFamily: "deepseek-v4.1-flash" };
    }
    if (!candidate) return;
    const input = {
      vendor: candidate.vendor, hardware: candidate.hardware, modelFamily: candidate.modelFamily,
      checkpoint: candidate.checkpoint, quantization: candidate.quantization,
      cpu: candidate.cpu === "*" ? (candidate.vendor === "nvidia" && candidate.hardware.startsWith("gb") ? "arm" : "x86_64") : candidate.cpu,
      os: candidate.os === "*" ? "ubuntu" : candidate.os,
      stack: candidate.stack === "*" ? "请替换为现场实际驱动版本" : candidate.stack,
      stackConfirmed: candidate.requiresStackConfirmation
    };
    writeForm(Object.assign(input, override || {}));
    if (name === "nvidia-gb10") $("#field-stack").value = "R595+（视觉路径；请按现场填写实际版本）";
    evaluate();
  }
  $$("[data-preset]").forEach((button) => button.addEventListener("click", () => loadPreset(button.dataset.preset)));

  function mismatchHTML(mismatches) {
    if (!mismatches.length) return "";
    return `<table class="mismatch-table"><thead><tr><th>不匹配字段</th><th>你的输入</th><th>该证据要求</th></tr></thead><tbody>${mismatches.map((item) => `<tr><td>${escapeHTML(item.label)}</td><td>${escapeHTML(item.actual)}</td><td>${escapeHTML(item.expected)}</td></tr>`).join("")}</tbody></table>`;
  }

  function candidateCard(match, index, nearby) {
    const candidate = match.candidate || match;
    const gaps = match.evidenceGaps || candidate.evidenceGaps || [];
    const mismatches = match.mismatches || [];
    return `<article class="match-card ${!nearby && index === 0 ? "best" : ""}">
      <div class="match-top"><div><h4>${nearby ? "相近证据（不推荐）" : `候选 ${index + 1}`} · ${escapeHTML(candidate.vendorLabel)} ${escapeHTML(candidate.hardwareLabel)}</h4><small>${escapeHTML(candidate.modelLabel)} · ${escapeHTML(candidate.checkpoint)}</small></div><span class="evidence-badge ${candidate.experimental ? "experimental" : ""}">${escapeHTML(candidate.evidenceLevel)}</span></div>
      <code class="image-string">${escapeHTML(candidate.image)}</code>
      <div class="match-meta"><span>${escapeHTML(String(candidate.quantization).toUpperCase())}</span><span>CPU ${escapeHTML(candidate.cpu)}</span><span>OS ${escapeHTML(candidate.os)}</span><span>Stack ${escapeHTML(candidate.stack)}</span>${candidate.digestPinned ? "<span>含 digest</span>" : "<span>tag 未固定 digest</span>"}${candidate.vramMinimumGb ? `<span>配方权重预算 ≥ ${escapeHTML(candidate.vramMinimumGb)} GB</span>` : ""}</div>
      ${mismatchHTML(mismatches)}
      ${gaps.length ? `<ul class="gap-list">${gaps.map((gap) => `<li>${escapeHTML(gap)}</li>`).join("")}</ul>` : ""}
      <p class="match-notes">${escapeHTML(candidate.notes || candidate.verification)}</p>
      ${citationsHTML(candidate.citations, true)}
      ${!nearby ? `<div class="match-actions"><button class="button secondary" data-select-candidate="${escapeHTML(candidate.id)}">使用此文档候选</button><button class="text-button" data-copy-image="${escapeHTML(candidate.id)}">复制原始镜像</button></div>` : ""}
    </article>`;
  }

  function evaluate() {
    state.input = readForm();
    state.result = engine.evaluateSelection(state.input, data.candidates);
    state.selected = null;
    $("#deployment-workspace").hidden = true;
    const result = state.result;
    const labels = { incomplete: "信息不足，已拦截", exact: "精确文档候选", conditional: "条件候选：仍有证据边界", multiple: "多个精确候选", "no-match": "无精确匹配，不推荐镜像" };
    let html = `<div class="result-banner ${result.status}"><h3>${labels[result.status]}${result.matches.length ? `<span class="result-count">${result.matches.length}</span>` : ""}</h3><p>${escapeHTML(result.message)}</p>${result.missingLabels ? `<div class="match-meta">${result.missingLabels.map((label) => `<span>缺少：${escapeHTML(label)}</span>`).join("")}</div>` : ""}</div>`;
    if (result.matches.length) html += `<div class="match-list">${result.matches.map((match, index) => candidateCard(match, index, false)).join("")}</div>`;
    if (result.nearby.length) html += `<div class="match-list">${result.nearby.map((match, index) => candidateCard(match, index, true)).join("")}</div>`;
    if (!result.nearby.length && result.status === "no-match") html += "<p class='match-notes'>当前证据库中连可用于解释差异的同厂商/同模型候选也没有。请补充新的官方证据，不要下载 latest 试错。</p>";
    $("#selector-output").innerHTML = html;
  }

  $("#selector-form").addEventListener("submit", (event) => { event.preventDefault(); evaluate(); });
  $("#reset-selector").addEventListener("click", () => {
    $("#selector-form").reset();
    updateHardware(true);
    state.selected = null;
    state.result = null;
    $("#deployment-workspace").hidden = true;
    $("#selector-output").innerHTML = "<div class='empty-state'><div class='empty-radar'><i></i><i></i><span></span></div><h3>等待完整的选型输入</h3><p>这里会输出精确候选、条件候选或不相近推荐的原因，不会默认给一个“最新镜像”。</p></div>";
  });

  function selectCandidate(id) {
    const candidate = candidateById(id);
    if (!candidate) return;
    state.selected = candidate;
    $("#selected-candidate").innerHTML = candidateCard({ candidate, evidenceGaps: candidate.evidenceGaps, mismatches: [] }, 0, false);
    const tail = candidate.checkpoint.split("/").pop();
    $("#yaml-model-path").value = `/models/${tail}`;
    $("#yaml-host-path").value = `/data/models/${tail}`;
    $("#acquisition-mode").value = "original";
    $("#yaml-output-block").hidden = true;
    $("#deployment-workspace").hidden = false;
    renderAcquisition();
    renderAcceptance();
    $("#deployment-workspace").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderAcceptance() {
    if (!state.selected) return;
    const candidate = state.selected;
    const items = [
      `宿主机核对：实际硬件为 ${candidate.hardwareLabel}，软件栈输入为 ${state.input.stack || candidate.stack}；容器不能替代宿主机驱动/固件。`,
      `平台核验：对获取地址执行 docker buildx imagetools inspect &lt;image&gt;，检查 CPU=${state.input.cpu} 与实际 manifest；不要只看 tag。`,
      "供应链核验：记录原始 tag、digest、仓库、拉取时间和内部 Harbor 映射；如使用加速地址，对比上游 digest。",
      `容器内核验：执行 vllm --version，并检查 ${candidate.vendor === "ascend" ? "import vllm, vllm_ascend 及模型教程要求的算子模块" : candidate.vendor === "iluvatar" ? "vLLM、插件和 CoreX 用户态版本" : "vLLM、CUDA 与精确配方依赖"}。`,
      "服务核验：等待 readiness 后调用 curl --fail http://127.0.0.1:8000/v1/models，再发送一条与模型模式相符的真实请求。",
      "日志与资源核验：确认加载的是精确 checkpoint、预期量化与 graph/eager 路径；观察 HBM、主机 RAM、KV、队列与超时，而不是只看进程存在。"
    ];
    $("#acceptance-list").innerHTML = items.map((item) => `<li>${item}</li>`).join("");
  }

  function renderAcquisition() {
    if (!state.selected) return;
    const acquisition = engine.acquisitionFor(state.selected.image, $("#acquisition-mode").value);
    $("#pull-command").textContent = `docker pull ${acquisition.image}`;
    $("#acquisition-warning").textContent = `${acquisition.status}：${acquisition.warning}`;
  }

  $("#acquisition-mode").addEventListener("change", renderAcquisition);
  $("#generate-yaml").addEventListener("click", () => {
    if (!state.selected) return;
    const generated = engine.buildKubernetesYaml(state.input, state.selected, {
      resourceName: $("#yaml-resource").value.trim() || "REPLACE_WITH_AIOS_DEVICE_RESOURCE",
      modelPath: $("#yaml-model-path").value.trim(),
      hostModelPath: $("#yaml-host-path").value.trim(),
      acquisition: $("#acquisition-mode").value
    });
    $("#yaml-output").textContent = generated.yaml;
    $("#yaml-output-block").hidden = false;
    toast("参考 YAML 已生成，请替换显式未知项");
  });
  $("#close-workspace").addEventListener("click", () => { $("#deployment-workspace").hidden = true; });

  document.addEventListener("click", async (event) => {
    const select = event.target.closest("[data-select-candidate]");
    if (select) { selectCandidate(select.dataset.selectCandidate); return; }
    const imageCopy = event.target.closest("[data-copy-image]");
    if (imageCopy) {
      const candidate = candidateById(imageCopy.dataset.copyImage);
      await navigator.clipboard.writeText(candidate.image);
      toast("原始镜像地址已复制");
      return;
    }
    const copy = event.target.closest("[data-copy-target]");
    if (copy) {
      const target = document.getElementById(copy.dataset.copyTarget);
      await navigator.clipboard.writeText(target.textContent);
      toast("已复制到剪贴板");
    }
  });

  const flowSteps = [
    { id: "facts", title: "采集现场事实，而不是先搜镜像", text: "记录厂商、精确硬件、CPU、OS、驱动/SDK 和 AIOS 设备暴露方式。任何未知项都保留为未知。", input: "节点与设备信息", process: "区分宿主机 / 用户态", output: "七维输入初稿", gate: "缺少驱动或精确硬件时停止，不进入镜像推荐。", module: 0 },
    { id: "weights", title: "锁定精确 checkpoint 与量化", text: "从 config.json、权重仓库或客户交付单记录完整模型 ID。BF16、FP8、W4A8、NVFP4 不能只看模型家族。", input: "模型家族", process: "定位权重与量化配置", output: "精确 checkpoint", gate: "DeepSeek-V4-Flash-W4A8 不得改写为 V4.1；Qwen3.8-27B 与 Flash-Next 也不得混用。", module: 1 },
    { id: "evidence", title: "查询固定证据，而非搜索热度", text: "在固定 commit 的 recipe、插件元数据、官方镜像文档和厂商模型页中查候选；保存引用和快照哈希。", input: "七维事实", process: "解析 recipe / docs / HTML", output: "带引用的候选集", gate: "第三方博客不能升级成官方验证；查不到的字段标为未确认。", module: 2 },
    { id: "match", title: "逐字段匹配并保留证据缺口", text: "硬件 verified 与变体 supported 分开；精确匹配所有已建模字段。文档未固定的 CPU/OS/驱动会降级为条件候选。", input: "候选集", process: "compareCandidate", output: "精确 / 条件 / 无匹配", gate: "不做硬件×模型×量化的无条件笛卡尔积。", module: 1 },
    { id: "gate", title: "通过拒绝推荐闸门", text: "信息不足返回 incomplete；没有精确匹配时只展示相近证据及差异，禁止回退 latest。", input: "匹配结果", process: "evaluateSelection", output: "可解释的决策", gate: "无匹配不是选择器的失败，而是避免几十 GB 试错的关键输出。", module: 1 },
    { id: "acquire", title: "生成获取路径并核验供应链", text: "选择原始仓库或文档给出的国内前缀规则，完整保留 tag 后缀和 digest；检查 manifest 与同步状态。", input: "原始镜像候选", process: "OCI 地址变换", output: "拉取与核验命令", gate: "加速地址只是路径，不是独立构建，也不证明目标 tag 已同步。", module: 3 },
    { id: "deploy", title: "生成 AIOS / K8s 参考配置", text: "填入镜像、精确权重和配方参数；device-plugin 资源名、节点标签、内部 Harbor 和认证由现场确认。", input: "候选 + 现场边界", process: "buildKubernetesYaml", output: "显式占位 YAML", gate: "REPLACE_WITH_AIOS_DEVICE_RESOURCE 未替换前不得直接生产 apply。", module: 6 },
    { id: "verify", title: "从导入到真实请求完整验收", text: "依次检查驱动、manifest、digest、插件导入、版本、/v1/models、真实生成、日志与资源指标。", input: "运行中的服务", process: "分层验收", output: "可交付证据包", gate: "文档候选只有完成目标现场验收后，才能升级为该项目已验证组合。", module: 7 }
  ];
  const quickIds = ["facts", "weights", "match", "acquire", "verify"];

  function currentFlowSteps() { return state.flowMode === "quick" ? quickIds.map((id) => flowSteps.find((step) => step.id === id)) : flowSteps; }
  function stopFlow() {
    clearInterval(state.flowTimer);
    state.flowTimer = null;
    $("#flow-play span").textContent = "自动播放";
  }
  function renderFlow() {
    const steps = currentFlowSteps();
    state.flowIndex = Math.min(state.flowIndex, steps.length - 1);
    const step = steps[state.flowIndex];
    $("#flow-progress").style.gridTemplateColumns = `repeat(${steps.length}, 1fr)`;
    $("#flow-progress").innerHTML = steps.map((item, index) => `<button class="${index < state.flowIndex ? "done" : index === state.flowIndex ? "active" : ""}" data-flow-index="${index}" aria-label="跳到第 ${index + 1} 步：${escapeHTML(item.title)}"></button>`).join("");
    const module = data.modules[step.module];
    const citation = (module.purpose[0] || {}).citations || [];
    $("#flow-stage").innerHTML = `<article class="flow-step" key="${escapeHTML(step.id)}"><div class="flow-step-index"><strong>${String(state.flowIndex + 1).padStart(2, "0")}</strong><span>${state.flowMode === "quick" ? "QUICK PATH" : "FULL PATH"} / ${steps.length}</span></div><div class="flow-step-body"><h3>${escapeHTML(step.title)}</h3><p>${escapeHTML(step.text)}</p><div class="io-flow"><div class="io-box"><small>INPUT</small><strong>${escapeHTML(step.input)}</strong></div><div class="io-arrow">→</div><div class="io-box"><small>PROCESS</small><strong>${escapeHTML(step.process)}</strong></div><div class="io-arrow">→</div><div class="io-box"><small>OUTPUT</small><strong>${escapeHTML(step.output)}</strong></div></div><div class="step-gate"><strong>质量闸门：</strong>${escapeHTML(step.gate)}</div>${citationsHTML(citation, true)}</div></article>`;
  }
  function moveFlow(delta) { stopFlow(); const steps = currentFlowSteps(); state.flowIndex = Math.max(0, Math.min(steps.length - 1, state.flowIndex + delta)); renderFlow(); }
  $("#flow-prev").addEventListener("click", () => moveFlow(-1));
  $("#flow-next").addEventListener("click", () => moveFlow(1));
  $("#flow-progress").addEventListener("click", (event) => { const button = event.target.closest("[data-flow-index]"); if (button) { stopFlow(); state.flowIndex = Number(button.dataset.flowIndex); renderFlow(); } });
  $$("[data-flow-mode]").forEach((button) => button.addEventListener("click", () => { stopFlow(); state.flowMode = button.dataset.flowMode; state.flowIndex = 0; $$("[data-flow-mode]").forEach((item) => item.classList.toggle("active", item === button)); renderFlow(); }));
  $("#flow-play").addEventListener("click", () => {
    if (state.flowTimer) { stopFlow(); return; }
    $("#flow-play span").textContent = "暂停播放";
    state.flowTimer = setInterval(() => {
      const steps = currentFlowSteps();
      if (state.flowIndex >= steps.length - 1) { stopFlow(); return; }
      state.flowIndex += 1;
      renderFlow();
    }, Number($("#flow-speed").value));
  });
  $("#flow-speed").addEventListener("change", () => { if (state.flowTimer) { stopFlow(); $("#flow-play").click(); } });

  const sixLabels = { purpose: "作用是什么", files: "关键文件·结构体·函数", params: "关键参数与默认值", flow: "调用链 / 数据流", why: "为什么这样设计", pitfalls: "常见误区" };
  function renderModule(index) {
    state.module = index;
    const module = data.modules[index];
    $$(".module-tab").forEach((button, buttonIndex) => { button.classList.toggle("active", buttonIndex === index); button.setAttribute("aria-selected", String(buttonIndex === index)); });
    $("#module-content").innerHTML = `<div class="module-header"><p class="kicker">${escapeHTML(module.priority)}</p><h3>${escapeHTML(module.title)}</h3><p class="analogy"><strong>生活化类比 →</strong> ${escapeHTML(module.analogy)}</p></div><div class="module-six">${Object.entries(sixLabels).map(([key, label], itemIndex) => `<section class="six-card"><h4><span>${itemIndex + 1}</span>${label}</h4>${(module[key] || []).map((item) => `<p>${escapeHTML(item.text)}</p>${citationsHTML(item.citations, true)}`).join("")}</section>`).join("")}</div>`;
  }
  function initModules() {
    $("#module-tabs").innerHTML = data.modules.map((module, index) => `<button class="module-tab ${index === 0 ? "active" : ""}" role="tab" aria-selected="${index === 0}" data-module-index="${index}"><span>${String(index + 1).padStart(2, "0")}</span><div><strong>${escapeHTML(module.title.replace(/^\d+\s/, ""))}</strong><small>${escapeHTML(module.priority)}</small></div></button>`).join("");
    $("#module-tabs").addEventListener("click", (event) => { const button = event.target.closest("[data-module-index]"); if (button) renderModule(Number(button.dataset.moduleIndex)); });
    renderModule(0);
  }

  function initEvidence() {
    fillSelect($("#evidence-vendor"), Object.keys(data.vendors), "全部厂商", (key) => data.vendors[key]);
    fillSelect($("#evidence-model"), Object.keys(data.modelLabels), "全部模型", (key) => data.modelLabels[key]);
    ["#evidence-search", "#evidence-vendor", "#evidence-model", "#evidence-kind", "#evidence-sort"].forEach((id) => $(id).addEventListener(id === "#evidence-search" ? "input" : "change", renderEvidence));
    renderEvidence();
  }
  function renderEvidence() {
    const query = $("#evidence-search").value.trim().toLowerCase();
    const vendor = $("#evidence-vendor").value;
    const model = $("#evidence-model").value;
    const kind = $("#evidence-kind").value;
    const sort = $("#evidence-sort").value;
    const rows = data.candidates.filter((candidate) => {
      const haystack = [candidate.image, candidate.checkpoint, candidate.hardwareLabel, candidate.modelLabel, candidate.quantization, candidate.stack, candidate.notes, ...candidate.citations.map((item) => item.ref)].join(" ").toLowerCase();
      return (!query || haystack.includes(query)) && (!vendor || candidate.vendor === vendor) && (!model || candidate.modelFamily === model) && (!kind || candidate.matchKind === kind);
    }).sort((a, b) => String(a[sort] || a.id).localeCompare(String(b[sort] || b.id)));
    $("#evidence-summary").textContent = `显示 ${rows.length} / ${data.candidates.length} 条。每行都保留证据等级、来源与未确认边界。`;
    $("#evidence-table tbody").innerHTML = rows.map((candidate) => `<tr><td><strong>${escapeHTML(candidate.vendorLabel)}</strong><small>${escapeHTML(candidate.hardwareLabel)}</small></td><td><strong>${escapeHTML(candidate.modelLabel)}</strong><small>${escapeHTML(candidate.checkpoint)}</small></td><td><div class="table-badges"><span>${escapeHTML(candidate.quantization)}</span><span>${escapeHTML(candidate.cpu)}</span><span>${escapeHTML(candidate.os)}</span></div><small>${escapeHTML(candidate.stack)}</small></td><td><div class="table-image">${escapeHTML(candidate.image)}</div><small>${escapeHTML(candidate.evidenceLevel)}</small></td><td><strong>${candidate.matchKind === "exact" ? "精确文档候选" : "条件候选"}</strong><small>${escapeHTML((candidate.evidenceGaps || []).join("；") || candidate.verification)}</small>${citationsHTML(candidate.citations.slice(0, 2), false)}</td></tr>`).join("") || "<tr><td colspan='5'>没有符合筛选条件的候选。</td></tr>";
  }

  function renderSchema() {
    const type = $("#schema-content");
    if (state.schema === "input") {
      type.innerHTML = `<div class="schema-grid">${data.inputFields.map((field) => `<section class="schema-card"><h3>${escapeHTML(field.name)}</h3><p>${escapeHTML(field.label)} · ${field.required ? "必填" : "可选"}</p><div class="field-row"><code>string</code><span>${escapeHTML(field.why)}</span></div></section>`).join("")}<section class="schema-card"><h3>stackConfirmed</h3><p>软件栈兼容确认 · NVIDIA 等通配证据必填</p><div class="field-row"><code>boolean</code><span>防止把自由填写版本误当成已验证兼容</span></div></section></div>`;
    } else if (state.schema === "candidate") {
      const keys = unique(data.candidates.flatMap((candidate) => Object.keys(candidate)));
      const example = data.candidates[0];
      type.innerHTML = `<div class="schema-grid">${keys.map((key) => { const value = example[key]; const kind = Array.isArray(value) ? "array" : value === null ? "null" : typeof value; const sample = valueText(value); return `<section class="schema-card"><h3>${escapeHTML(key)}</h3><p>从候选记录反射生成 · ${escapeHTML(kind)}</p><div class="field-row"><code>${escapeHTML(sample.slice(0, 80))}</code><span>${sample.length > 80 ? "…" : ""}</span></div></section>`; }).join("")}</div>`;
    } else if (state.schema === "baseline") {
      const repos = Object.entries(data.meta.commits).map(([name, commit]) => `<div class="baseline-item"><div><h3>${escapeHTML(name)}</h3><p>固定 Git commit</p></div><code>${escapeHTML(commit)}</code><a href="#evidence">查看相关候选</a></div>`).join("");
      const snapshots = Object.entries(data.meta.snapshots).map(([name, snapshot]) => `<div class="baseline-item"><div><h3>${escapeHTML(name)}</h3><p>${escapeHTML(snapshot.normalized)} · ${snapshot.lines} 行</p></div><code>SHA-256 ${escapeHTML(snapshot.sha256)}</code><a href="${escapeHTML(snapshot.url)}" target="_blank" rel="noopener noreferrer">官方原页</a></div>`).join("");
      type.innerHTML = `<div class="baseline-list">${repos}${snapshots}</div>`;
    } else {
      const macros = data.parameters.filter((parameter) => parameter.category === "Ascend 文档宏");
      type.innerHTML = `<div class="schema-grid">${macros.map((parameter) => `<section class="schema-card"><h3>${escapeHTML(parameter.name)}</h3><p>固定 MkDocs 配置展开值</p><div class="field-row"><code>${escapeHTML(parameter.default)}</code><span>${escapeHTML(parameter.kind)}</span></div>${citationsHTML(parameter.citations, false)}</section>`).join("")}<section class="schema-card"><h3>buildReport</h3><p>${escapeHTML(data.buildReport.status)} · ${data.buildReport.guards.length} 个防误配闸门</p>${data.buildReport.guards.map((guard) => `<div class="field-row"><code>PASS</code><span>${escapeHTML(guard)}</span></div>`).join("")}</section></div>`;
    }
  }
  $$("[data-schema]").forEach((button) => button.addEventListener("click", () => { state.schema = button.dataset.schema; $$("[data-schema]").forEach((item) => item.classList.toggle("active", item === button)); renderSchema(); }));

  function initParameters() {
    fillSelect($("#parameter-category"), unique(data.parameters.map((item) => item.category)), "全部类别");
    ["#parameter-search", "#parameter-category", "#parameter-impact", "#parameter-sort"].forEach((id) => $(id).addEventListener(id === "#parameter-search" ? "input" : "change", renderParameters));
    renderParameters();
  }
  function renderParameters() {
    const query = $("#parameter-search").value.trim().toLowerCase();
    const category = $("#parameter-category").value;
    const impact = $("#parameter-impact").value;
    const sort = $("#parameter-sort").value;
    const rows = data.parameters.filter((parameter) => {
      const haystack = [parameter.name, parameter.default, parameter.description, parameter.kind].join(" ").toLowerCase();
      return (!query || haystack.includes(query)) && (!category || parameter.category === category) && (!impact || parameter.impact === impact);
    }).sort((a, b) => String(a[sort]).localeCompare(String(b[sort])));
    $("#parameter-summary").textContent = `显示 ${rows.length} / ${data.parameters.length} 条。筛选标准：影响启动与兼容（影响大）、现场经常调整（常调）、默认/示例/宏容易混淆（易误解）。`;
    $("#parameter-table tbody").innerHTML = rows.map((parameter) => `<tr><td><strong>${escapeHTML(parameter.name)}</strong><small>${escapeHTML(parameter.category)}</small></td><td><div class="parameter-default">${escapeHTML(valueText(parameter.default))}</div></td><td><span class="evidence-badge">${escapeHTML(parameter.kind)}</span></td><td>${escapeHTML(parameter.impact)}</td><td>${escapeHTML(parameter.description)}${citationsHTML(parameter.citations, true)}</td></tr>`).join("") || "<tr><td colspan='5'>没有符合筛选条件的参数。</td></tr>";
  }

  function renderGlossary() {
    const query = $("#glossary-search").value.trim().toLowerCase();
    const rows = data.glossary.filter((term) => [term.zh, term.en, term.definition].join(" ").toLowerCase().includes(query));
    $("#glossary-grid").innerHTML = rows.map((term) => `<article class="term-card"><span class="term-zh">${escapeHTML(term.zh)}</span><h3>${escapeHTML(term.en)}</h3><p>${escapeHTML(term.definition)}</p></article>`).join("") || "<p>没有匹配术语。</p>";
  }
  $("#glossary-search").addEventListener("input", renderGlossary);

  function renderAudit() {
    $("#audit-grid").innerHTML = data.selfCheck.map((item) => `<article class="audit-card ${item.status.includes("未确认") || item.status.includes("未在") ? "unconfirmed" : ""}"><span class="audit-status">${escapeHTML(item.status)}</span><p>${escapeHTML(item.claim)}</p>${citationsHTML(item.citations, true)}</article>`).join("");
  }

  renderFacts();
  renderArchitecture("input");
  initSelectorOptions();
  updateHardware(false);
  initModules();
  initEvidence();
  renderSchema();
  initParameters();
  renderGlossary();
  renderAudit();
  renderFlow();
})();
