"use strict";
(() => {
  const D = window.DEEPZERO_DATA;
  if (!D) {
    document.getElementById("main").innerHTML = "<p class='noscript'>课程数据未加载。请先运行 python3 tools/scan.py。</p>";
    return;
  }
  const $ = (id) => document.getElementById(id);
  const $$ = (selector) => Array.from(document.querySelectorAll(selector));
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (ch) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch]));
  const format = (value) => {
    if (value === null || value === undefined) return "None（未设置）";
    if (typeof value === "boolean") return value ? "true" : "false";
    if (typeof value === "object") return JSON.stringify(value, null, 0);
    return String(value);
  };
  const parameters = new Map(D.parameters.map((p) => [p.id, p]));
  const sourceLink = (ref, text = null) => `<a class="source-link" href="${esc(ref.url)}" target="_blank" rel="noopener">${esc(text || ref.loc)} ↗</a>`;
  const evidence = (ref, confidence = "源码支撑") => `<div class="evidence-meta"><span class="confidence" data-level="${esc(confidence)}">${esc(confidence)}</span>${sourceLink(ref)}</div><blockquote class="source-excerpt"><strong>${esc(ref.symbol)}</strong> · ${esc(ref.excerpt)} <a href="${esc(ref.url)}" target="_blank" rel="noopener">原文件 ↗</a></blockquote>${confidence === "注释说明" && ref.commentOriginal ? `<details class="comment-original"><summary>查看源码英文原话</summary><pre>${esc(ref.commentOriginal)}</pre></details>` : ""}`;
  const reducedMotion = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Theme and navigation are local-only; no analytics or backend calls.
  try {
    const saved = localStorage.getItem("deepzero-theme");
    if (saved === "dark" || saved === "light") document.documentElement.dataset.theme = saved;
  } catch (_) { /* private browsing may disallow storage */ }
  $("theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    $("theme-toggle").setAttribute("aria-label", next === "dark" ? "切换浅色模式" : "切换深色模式");
    try { localStorage.setItem("deepzero-theme", next); } catch (_) { /* optional */ }
  });
  $("menu-toggle").addEventListener("click", () => {
    const open = document.querySelector(".main-nav").classList.toggle("open");
    $("menu-toggle").setAttribute("aria-expanded", String(open));
  });
  $$(".main-nav a").forEach((a) => a.addEventListener("click", () => {
    document.querySelector(".main-nav").classList.remove("open");
    $("menu-toggle").setAttribute("aria-expanded", "false");
  }));

  $("commit-link").href = `${D.repo.url}/commit/${D.repo.commit}`;
  $("commit-link").textContent = D.repo.commit.slice(0, 7);
  $("repo-link").href = `${D.repo.url}/tree/${D.repo.commit}`;
  $("stat-params").textContent = D.parameters.length;
  $("stat-fields").textContent = D.structures.reduce((sum, s) => sum + s.fields.length, 0);

  // Architecture nodes double as an accessible map to the nine detailed modules.
  function openModule(index, scroll = true) {
    renderModule(index);
    if (scroll) $("modules").scrollIntoView({behavior: reducedMotion() ? "auto" : "smooth", block: "start"});
  }
  $$(".arch-node").forEach((node) => {
    const activate = () => openModule(Number(node.dataset.module));
    node.addEventListener("click", activate);
    node.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); activate(); }
    });
  });
  $$('[data-open-module]').forEach((button) => button.addEventListener("click", () => openModule(Number(button.dataset.openModule))));

  // Main pipeline player.
  let path = "fast";
  let stepIndex = 0;
  let playing = false;
  let timer = null;
  const steps = () => D.steps[path];
  function stopPlayback() {
    if (timer !== null) window.clearInterval(timer);
    timer = null;
    playing = false;
    $("step-play").textContent = "▶ 自动播放";
    $("step-play").setAttribute("aria-pressed", "false");
  }
  function renderStep() {
    const list = steps();
    const step = list[stepIndex];
    $("step-rail").innerHTML = list.map((s, i) => `<button class="step-dot ${i === stepIndex ? "active" : i < stepIndex ? "done" : ""}" data-step="${i}" role="tab" aria-selected="${i === stepIndex}" aria-label="第 ${i + 1} 步：${esc(s.title)}" tabindex="${i === stepIndex ? "0" : "-1"}" type="button">${String(i + 1).padStart(2, "0")}</button>`).join("");
    $$('[data-step]').forEach((button) => {
      button.addEventListener("click", () => { stopPlayback(); stepIndex = Number(button.dataset.step); renderStep(); });
      button.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
        event.preventDefault(); stopPlayback();
        if (event.key === "Home") stepIndex = 0;
        else if (event.key === "End") stepIndex = list.length - 1;
        else stepIndex = Math.max(0, Math.min(list.length - 1, stepIndex + (event.key === "ArrowRight" ? 1 : -1)));
        renderStep(); $(`step-rail`).querySelector(`[data-step="${stepIndex}"]`).focus();
      });
    });
    $("step-detail").innerHTML = `<span class="step-kicker">${path === "fast" ? "MENTAL MODEL" : "FULL PIPELINE"} · STEP ${String(step.number).padStart(2, "0")} / ${String(list.length).padStart(2, "0")}</span><h3 class="step-title">${esc(step.title)}</h3><p class="step-process">${esc(step.process)}</p><div class="step-io"><div class="io-card"><small>INPUT / 输入</small><span>${esc(step.input)}</span></div><div class="io-card"><small>PROCESS / 处理</small><span>${esc(step.process)}</span></div><div class="io-card"><small>OUTPUT / 输出</small><span>${esc(step.output)}</span></div></div><div class="step-bottom"><p class="step-note"><strong>读到这里要注意：</strong>${esc(step.note)}</p>${sourceLink(step.ref)}</div>${evidence(step.ref)}`;
    $("step-prev").disabled = stepIndex === 0;
    $("step-next").disabled = stepIndex === list.length - 1;
  }
  function switchPath(next) {
    stopPlayback(); path = next; stepIndex = 0;
    $("path-fast").classList.toggle("active", path === "fast");
    $("path-full").classList.toggle("active", path === "full");
    $("path-fast").setAttribute("aria-pressed", String(path === "fast"));
    $("path-full").setAttribute("aria-pressed", String(path === "full"));
    renderStep();
  }
  $("path-fast").addEventListener("click", () => switchPath("fast"));
  $("path-full").addEventListener("click", () => switchPath("full"));
  $("step-prev").addEventListener("click", () => { stopPlayback(); stepIndex = Math.max(0, stepIndex - 1); renderStep(); });
  $("step-next").addEventListener("click", () => { stopPlayback(); stepIndex = Math.min(steps().length - 1, stepIndex + 1); renderStep(); });
  $("step-play").addEventListener("click", () => {
    if (playing) { stopPlayback(); return; }
    if (stepIndex === steps().length - 1) stepIndex = 0;
    playing = true;
    $("step-play").textContent = "Ⅱ 暂停播放";
    $("step-play").setAttribute("aria-pressed", "true");
    renderStep();
    timer = window.setInterval(() => {
      if (document.hidden) { stopPlayback(); return; }
      stepIndex = (stepIndex + 1) % steps().length;
      renderStep();
    }, 3200);
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stopPlayback(); });

  // Nine modules: analogy → definition → six questions with evidence.
  let activeModule = 0;
  function renderModule(index) {
    activeModule = index;
    const module = D.modules[index];
    $("module-nav").innerHTML = D.modules.map((m, i) => `<button class="module-tab ${i === index ? "active" : ""}" data-module-tab="${i}" type="button" aria-pressed="${i === index}"><span>MODULE ${String(m.number).padStart(2, "0")}</span>${esc(m.title)}</button>`).join("");
    $$('[data-module-tab]').forEach((button) => button.addEventListener("click", () => renderModule(Number(button.dataset.moduleTab))));
    $("module-detail").innerHTML = `<div class="module-heading"><span class="module-number">${String(module.number).padStart(2, "0")}</span><div><h3>${esc(module.title)}</h3><p>${esc(module.short)}</p></div></div><div class="three-step"><div class="analogy-card"><small>01 / 生活化类比</small><p>${esc(module.analogy)}</p></div><div class="definition-card"><small>02 / 技术定义</small><p>${esc(module.definition)}</p></div></div>${module.sections.map((sec) => `<section class="module-section"><h4>${esc(sec.title)}</h4>${sec.items.map((entry) => `<div class="evidence-item"><p>${esc(entry.text)}</p><div class="evidence-meta"><span class="confidence" data-level="${esc(entry.confidence)}">${esc(entry.confidence)}</span>${entry.refs.map((r) => sourceLink(r)).join("")}${entry.parameters.map((key) => `<button class="text-button parameter-jump" data-parameter="${esc(key)}" type="button">参数：${esc(parameters.get(key).name)} ↗</button>`).join("")}</div>${entry.refs.map((r) => evidence(r, entry.confidence)).join("")}</div>`).join("")}</section>`).join("")}`;
    $$(".parameter-jump").forEach((button) => button.addEventListener("click", () => {
      const p = parameters.get(button.dataset.parameter);
      $("parameter-filter").value = ""; $("parameter-search").value = p.name;
      renderParameters(); $("parameters").scrollIntoView({behavior: reducedMotion() ? "auto" : "smooth"});
    }));
  }

  // Actual YAML stage configuration, preserving environment references.
  let activeStage = 0;
  function renderStage(index) {
    activeStage = index;
    const stage = D.pipeline.stages[index];
    const raw = D.pipeline.stagesRaw[index];
    $("stage-nav").innerHTML = D.pipeline.stages.map((s, i) => `<button type="button" class="stage-tab ${i === index ? "active" : ""}" data-stage="${i}" aria-pressed="${i === index}">${String(i + 1).padStart(2, "0")} / ${esc(s.name)}</button>`).join("");
    $$('[data-stage]').forEach((button) => button.addEventListener("click", () => renderStage(Number(button.dataset.stage))));
    const yamlRef = {file: D.pipeline.path, line: stage.line, loc: `${D.pipeline.path}:${stage.line}`, url: `${D.repo.url}/blob/${D.repo.commit}/${D.pipeline.path}#L${stage.line}`};
    $("stage-detail").innerHTML = `<span class="kicker">STAGE ${String(index + 1).padStart(2, "0")} / YAML</span><h3>${esc(stage.name)}</h3><p class="config-note">处理器：<code>${esc(stage.processor)}</code>。以下 JSON 是 Ruby 标准库解析 YAML 后的值，保留原始 ${"${VAR}"} 表达式；默认缺省项不会凭空补进来。</p><pre class="config-code"><code>${esc(JSON.stringify(raw, null, 2))}</code></pre>${sourceLink(yamlRef)}`;
  }
  $("conditional-list").innerHTML = D.conditionals.map((c) => `<article class="conditional-card"><h4>${esc(c.name)}</h4><p>${esc(c.expansion)}</p>${c.refs.map((r) => sourceLink(r)).join("<br>")}</article>`).join("");

  // Dataclass browser. Every field was emitted from an AST AnnAssign/Assign node.
  let activeStructure = 0;
  function renderStructure(index) {
    activeStructure = index;
    const structure = D.structures[index];
    $("structure-nav").innerHTML = D.structures.map((s, i) => `<button type="button" class="structure-tab ${i === index ? "active" : ""}" data-structure="${i}" aria-pressed="${i === index}">${esc(s.name)} <small>${s.fields.length}</small></button>`).join("");
    $$('[data-structure]').forEach((button) => button.addEventListener("click", () => renderStructure(Number(button.dataset.structure))));
    $("structure-detail").innerHTML = `<span class="kicker">DATA CLASS / AST GENERATED</span><h3>${esc(structure.name)}</h3><p class="config-note">${esc(structure.description)}</p><div class="table-scroll"><table class="field-table"><thead><tr><th>字段</th><th>标注类型</th><th>声明默认</th><th>源码</th></tr></thead><tbody>${structure.fields.map((f) => `<tr><td>${esc(f.name)}</td><td><code>${esc(f.type)}</code></td><td class="value-cell">${esc(format(f.default))}</td><td>${sourceLink(f, `${f.line}`)}</td></tr>`).join("")}</tbody></table></div><p class="config-note">字段行号来自类体直接赋值。方法不混入字段表；懒加载等动态行为请回到模块证据。</p>${sourceLink(structure.ref)}`;
  }
  $("structure-count").textContent = `${D.structures.length} 个结构 · ${D.structures.reduce((sum, s) => sum + s.fields.length, 0)} 个字段`;

  // Parameter handbook: search, filter and sort operate together.
  function renderParameters() {
    const query = $("parameter-search").value.trim().toLowerCase();
    const criterion = $("parameter-filter").value;
    const sort = $("parameter-sort").value;
    const list = D.parameters.filter((p) => {
      const text = [p.name, p.group, p.note, p.layer, p.ref.file, p.ref.loc, format(p.declared), format(p.effective)].join(" ").toLowerCase();
      return (!query || text.includes(query)) && (!criterion || p.criterion === criterion);
    });
    list.sort((a, b) => {
      if (sort === "name") return a.name.localeCompare(b.name);
      if (sort === "default") return format(a.declared).localeCompare(format(b.declared));
      if (sort === "criterion") return a.criterion.localeCompare(b.criterion) || a.name.localeCompare(b.name);
      if (sort === "group") return a.group.localeCompare(b.group) || a.name.localeCompare(b.name);
      return a.ref.file.localeCompare(b.ref.file) || a.ref.line - b.ref.line;
    });
    $("parameter-body").innerHTML = list.length ? list.map((p) => `<tr><td><span class="param-name">${esc(p.name)}</span><span class="subline">${esc(p.group)}</span></td><td class="value-cell">${esc(format(p.declared))}<span class="subline">${esc(p.layer)}</span></td><td class="value-cell">${esc(p.effective === null ? "未覆盖 / 见声明值" : format(p.effective))}${p.effectiveNote ? `<span class="subline">${esc(p.effectiveNote)}</span>` : ""}${p.computed ? `<span class="subline">= ${p.computed.characters.toLocaleString()} 字符，不是 token</span>` : ""}</td><td><span class="criterion" data-criterion="${esc(p.criterion)}">${esc(p.criterion)}</span></td><td>${esc(p.note)}</td><td>${sourceLink(p.ref, String(p.ref.line))}${p.effectiveRef ? `<br>${sourceLink(p.effectiveRef, "加载器")}` : ""}</td></tr>`).join("") : '<tr><td colspan="6">没有匹配的参数。请清空搜索或切换筛选标准。</td></tr>';
    $("parameter-count").textContent = `显示 ${list.length} / ${D.parameters.length} 项 · 当前排序：${$("parameter-sort").selectedOptions[0].textContent} · “未覆盖”不等于运行时没有任何回退。`;
  }
  ["parameter-search", "parameter-filter", "parameter-sort"].forEach((id) => $(id).addEventListener(id === "parameter-search" ? "input" : "change", renderParameters));

  // Full Click appendix; options lacking a positional argument are listed too.
  $("cli-count").textContent = D.cliOptions.length;
  $("cli-body").innerHTML = D.cliOptions.map((o) => `<tr><td><code>deepzero ${esc(o.command)}</code></td><td><code>${esc(o.declarations.join(" / "))}</code></td><td class="value-cell">${esc(format(o.default))}${o.multiple ? '<span class="subline">multiple</span>' : ""}</td><td>${esc(o.help)}</td><td>${sourceLink(o.ref, String(o.ref.line))}</td></tr>`).join("");
  const commands = ["main（命令组，含 --version）", "run <target>（必填）", "report", "status", "validate <pipeline_ref>", "runs", "list-processors", "init <name>", "interactive", "serve"];
  $("command-list").innerHTML = commands.map((c) => `<code>${esc(c)}</code>`).join("");

  // Safe, deterministic formula labs.
  function renderBudget() {
    const value = Number($("budget-value").value);
    const chars = value * 4;
    $("budget-value-out").textContent = value.toLocaleString();
    $("budget-result").innerHTML = `<small>源码换算结果</small><strong>${chars.toLocaleString()} 字符</strong><span>不是 ${chars.toLocaleString()} tokens，也不是扩容后的模型窗口。</span>`;
    $("budget-bar-fill").style.width = `${Math.max(2, value / 1000000 * 100)}%`;
  }
  $("budget-value").addEventListener("input", renderBudget);
  $("budget-source").href = parameters.get("llm-budget").ref.url;
  function renderWorkers() {
    const cpu = Number($("cpu-value").value);
    const ram = Number($("ram-value").value);
    const global = Number($("worker-value").value);
    const byRam = Math.max(1, Math.floor(ram / 4));
    const ghidra = Math.max(1, Math.min(cpu, byRam, 16));
    const final = Math.min(ghidra, global);
    $("cpu-value-out").textContent = cpu;
    $("ram-value-out").textContent = ram;
    $("worker-value-out").textContent = global;
    $("worker-result").innerHTML = `<small>内存估算允许 ${byRam} · Ghidra 自动上限 ${ghidra}</small><strong>最终 ${final} 个工作线程</strong><span>min(${cpu}, ${byRam}, 16, ${global}) = ${final}。未测量真实 JVM 内存。</span>`;
  }
  ["cpu-value", "ram-value", "worker-value"].forEach((id) => $(id).addEventListener("input", renderWorkers));
  $("worker-source").href = D.anchors.ghidra_workers.ref.url;

  // Glossary and claim-level audit.
  function renderGlossary() {
    const query = $("glossary-search").value.trim().toLowerCase();
    const list = D.glossary.filter((g) => [g.term, g.english, g.description].join(" ").toLowerCase().includes(query));
    $("glossary-list").innerHTML = list.length ? list.map((g) => `<article class="glossary-item"><h3>${esc(g.term)}</h3><small>${esc(g.english)}</small><p>${esc(g.description)}</p></article>`).join("") : '<p class="config-note">没有匹配术语。试试 IOCTL、Map、Digest 或 Token。</p>';
  }
  $("glossary-search").addEventListener("input", renderGlossary);
  let auditFilter = "";
  function renderAudit() {
    const list = D.audit.filter((a) => !auditFilter || a.confidence === auditFilter);
    $("audit-list").innerHTML = list.map((a) => `<article class="audit-item"><span class="confidence" data-level="${esc(a.confidence)}">${esc(a.confidence)}</span><h3>${esc(a.claim)}</h3><p>${esc(a.detail)}</p>${a.refs.map((r) => evidence(r, a.confidence)).join("")}</article>`).join("");
    $("audit-count").textContent = `${list.length} / ${D.audit.length} 条`;
  }
  $$("#audit-filters button").forEach((button) => button.addEventListener("click", () => {
    auditFilter = button.dataset.filter;
    $$("#audit-filters button").forEach((b) => b.classList.toggle("active", b === button));
    renderAudit();
  }));

  function renderTestReport() {
    const t = D.testRun;
    const statusClass = t.status === "passed" ? "passed" : t.status === "failed" ? "failed" : "pending";
    const label = {passed: "运行验证 / PASS", failed: "运行验证 / 有失败", pending: "运行中 / 未确认"}[t.status] || "未确认";
    $("test-report").innerHTML = `<h3>本机验证记录 <span class="test-status" data-status="${statusClass}">${esc(label)}</span></h3><p>${esc(t.detail)}</p>${t.scope ? `<p><strong>范围：</strong>${esc(t.scope)}</p>` : ""}${t.failures && t.failures.length ? `<ul>${t.failures.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}${t.failureNotes && t.failureNotes.length ? `<ul>${t.failureNotes.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}${t.command ? `<pre><code>${esc(t.command)}</code></pre>` : ""}<p>本报告不执行驱动、不加载内核代码、不调用模型。真实 Ghidra/JDK 集成、真实驱动分诊效果与漏洞验证仍保持未确认。</p>`;
  }
  $("negative-evidence").innerHTML = Object.entries(D.negativeEvidence).map(([key, n]) => `<article class="negative-card"><strong>${esc(key)}</strong><p>${esc(n.method)}</p><p>${esc(n.conclusion)}</p><p>范围：${esc(n.scope)}</p></article>`).join("");

  // No network requests are needed by this page.
  renderStep();
  renderModule(0);
  renderStage(0);
  renderStructure(0);
  renderParameters();
  renderBudget();
  renderWorkers();
  renderGlossary();
  renderAudit();
  renderTestReport();
})();
