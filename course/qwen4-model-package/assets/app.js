(() => {
  "use strict";

  const facts = window.QWEN4_FACTS;
  const flow = window.QWEN4_FLOW;
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const escapeHTML = (value) => String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");

  if (!facts || !flow) {
    document.body.insertAdjacentHTML("afterbegin", '<div class="note warning">事实数据未生成。请先运行 tools/build_data.py。</div>');
    return;
  }

  const citationHTML = (keys) => (Array.isArray(keys) ? keys : [keys])
    .filter(Boolean)
    .map((key) => `<span class="citation" data-cite="${escapeHTML(key)}"></span>`)
    .join("");

  function hydrateCitations(root = document) {
    $$(".citation[data-cite]", root).forEach((span) => {
      if (span.dataset.hydrated === "true") return;
      const key = span.dataset.cite;
      const cite = facts.citations[key];
      if (!cite) {
        span.innerHTML = `<span class="badge unknown">缺少引用 ${escapeHTML(key)}</span>`;
        span.dataset.hydrated = "true";
        return;
      }
      const link = document.createElement("a");
      link.href = cite.url;
      link.target = "_blank";
      link.rel = "noreferrer";
      link.textContent = cite.loc;
      link.title = `${cite.kind}\n${cite.quote}\n固定修订: ${cite.commit}`;
      span.replaceChildren(link);
      span.dataset.hydrated = "true";
    });
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes)) return "—";
    if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(3)} GB`;
    if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(2)} MB`;
    if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`;
    return `${bytes} B`;
  }

  function valueChips(obj) {
    return `<div class="value-chips">${Object.entries(obj)
      .map(([key, value]) => `<span class="value-chip">${escapeHTML(key)}=${escapeHTML(value)}</span>`)
      .join("")}</div>`;
  }

  function initTheme() {
    const root = document.documentElement;
    let saved = null;
    try { saved = localStorage.getItem("qwen4-course-theme"); } catch (_) { /* storage may be disabled */ }
    const initial = saved || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    root.dataset.theme = initial;
    const button = $("#theme-toggle");
    const updateLabel = () => button.setAttribute("aria-label", root.dataset.theme === "dark" ? "切换浅色模式" : "切换深色模式");
    updateLabel();
    button.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem("qwen4-course-theme", root.dataset.theme); } catch (_) { /* no-op */ }
      updateLabel();
    });
  }

  function initSummary() {
    $$('[data-stat]').forEach((element) => {
      const key = element.dataset.stat;
      if (Object.hasOwn(facts.summary, key)) element.textContent = facts.summary[key].toLocaleString("zh-CN");
    });
    $("#selection-criteria").textContent = facts.meta.selection_criteria;
    $("#generation-current").innerHTML = valueChips(facts.config_browser["generation_config.json"]);
    $("#generation-non-thinking").innerHTML = valueChips(facts.recommendations.non_thinking);
    const categoryCounts = {};
    facts.files.forEach((file) => { categoryCounts[file.category] = (categoryCounts[file.category] || 0) + 1; });
    $("#file-stats").innerHTML = [
      ["文件总数", facts.summary.file_count],
      ["物理权重", `${facts.summary.weight_file_count} 片`],
      ["索引张量", facts.summary.tensor_count.toLocaleString("zh-CN")],
      ["物理权重字节", `${facts.summary.physical_weight_gb} GB`],
      ["index total_size", `${facts.summary.index_total_gb} GB`],
      ["混合层", `${facts.summary.linear_layers} GDN + ${facts.summary.qsa_layers} QSA`],
    ].map(([label, value]) => `<span class="file-stat">${label}<strong>${value}</strong></span>`).join("");
  }

  function initNavigation() {
    const links = $$(".course-nav a");
    links.forEach((link) => link.addEventListener("click", () => {
      links.forEach((item) => item.classList.toggle("active", item === link));
    }));
    const sections = links.map((link) => $(link.getAttribute("href"))).filter(Boolean);
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver((entries) => {
        const visible = entries.filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (!visible) return;
        links.forEach((link) => link.classList.toggle("active", link.getAttribute("href") === `#${visible.target.id}`));
      }, { rootMargin: "-20% 0px -65% 0px", threshold: [0, .1, .3] });
      sections.forEach((section) => observer.observe(section));
    }
    $$(".arch-node[data-href]").forEach((node) => {
      node.setAttribute("tabindex", "0");
      node.setAttribute("role", "link");
      const go = () => $(node.dataset.href)?.scrollIntoView({ behavior: "smooth", block: "start" });
      node.addEventListener("click", go);
      node.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); go(); }
      });
    });
  }

  function initFlow() {
    let path = "online";
    let steps = flow.filter((step) => step.online);
    let index = 0;
    let timer = null;
    const list = $("#flow-step-list");
    const detail = $("#flow-detail");
    const play = $("#flow-play");

    const stop = () => {
      if (timer) window.clearInterval(timer);
      timer = null;
      play.textContent = "自动播放";
    };

    function renderList() {
      list.innerHTML = steps.map((step, i) => `<li class="${i === index ? "active" : ""}">
        <button type="button" data-step="${i}" ${i === index ? 'aria-current="step"' : ""}>
          <span class="step-index">${String(i + 1).padStart(2, "0")}</span>
          <span><span class="step-title">${escapeHTML(step.title)}</span><span class="step-actor">${escapeHTML(step.actor)}</span></span>
        </button></li>`).join("");
      $$("button[data-step]", list).forEach((button) => button.addEventListener("click", () => {
        stop(); index = Number(button.dataset.step); render();
      }));
      $("#flow-progress-bar").style.width = `${((index + 1) / steps.length) * 100}%`;
    }

    function renderDetail() {
      const step = steps[index];
      detail.innerHTML = `<span class="detail-number">STEP ${String(index + 1).padStart(2, "0")} / ${String(steps.length).padStart(2, "0")}</span>
        <h3>${escapeHTML(step.title)}</h3>
        <p class="detail-lead">${escapeHTML(step.actor)}</p>
        <div class="io-grid">
          <div class="io-card"><strong>输入</strong><span>${escapeHTML(step.input)}</span></div>
          <div class="io-card"><strong>处理</strong><span>${escapeHTML(step.process)}</span></div>
          <div class="io-card"><strong>输出</strong><span>${escapeHTML(step.output)}</span></div>
        </div>
        <p>${escapeHTML(step.detail)}</p>
        <div class="detail-source">源码与模型证据 ${citationHTML(step.cite)}</div>`;
      hydrateCitations(detail);
      $("#flow-prev").disabled = index === 0;
      $("#flow-next").disabled = index === steps.length - 1;
    }

    function render() { renderList(); renderDetail(); }
    const next = () => {
      if (index >= steps.length - 1) { stop(); return; }
      index += 1; render();
    };
    play.addEventListener("click", () => {
      if (timer) { stop(); return; }
      if (index === steps.length - 1) { index = 0; render(); }
      play.textContent = "暂停";
      timer = window.setInterval(next, Number($("#flow-speed").value));
    });
    $("#flow-prev").addEventListener("click", () => { stop(); index = Math.max(0, index - 1); render(); });
    $("#flow-next").addEventListener("click", () => { stop(); next(); });
    $("#flow-speed").addEventListener("change", () => {
      if (!timer) return;
      window.clearInterval(timer);
      timer = window.setInterval(next, Number($("#flow-speed").value));
    });
    $$('[data-flow-path]').forEach((button) => button.addEventListener("click", () => {
      stop();
      path = button.dataset.flowPath;
      steps = flow.filter((step) => step[path]);
      index = 0;
      $$('[data-flow-path]').forEach((item) => item.classList.toggle("active", item === button));
      render();
    }));
    render();
  }

  function initFiles() {
    const search = $("#file-search");
    const category = $("#file-category");
    const rows = $("#file-rows");
    const detail = $("#file-detail");
    let selected = "config.json";
    const categories = [...new Set(facts.files.map((file) => file.category))].sort((a, b) => a.localeCompare(b, "zh-CN"));
    category.innerHTML = '<option value="">全部分类</option>' + categories.map((item) => `<option>${escapeHTML(item)}</option>`).join("");

    function showDetail(path) {
      const file = facts.files.find((item) => item.path === path);
      if (!file) return;
      selected = path;
      detail.innerHTML = `<h3>${escapeHTML(file.path)}</h3>
        <span class="param-flag">${escapeHTML(file.category)}</span>
        <dl>
          <dt>作用是什么</dt><dd>${escapeHTML(file.purpose)}</dd>
          <dt>谁读取 / 哪个流程消费</dt><dd>${escapeHTML(file.reader)}</dd>
          <dt>常见误区与安全边界</dt><dd>${escapeHTML(file.risk)}</dd>
          <dt>大小 / LFS</dt><dd>${formatBytes(file.size)} · ${file.is_lfs ? "LFS" : "普通文件"}</dd>
          <dt>文件级 revision</dt><dd class="hash">${escapeHTML(file.revision || "未返回")}</dd>
          <dt>SHA-256</dt><dd class="hash">${escapeHTML(file.sha256 || "未返回")}</dd>
        </dl>
        <div>证据 ${citationHTML([file.cite, "model_files_api"])}</div>`;
      hydrateCitations(detail);
      renderRows();
    }

    function renderRows() {
      const query = search.value.trim().toLowerCase();
      const filtered = facts.files.filter((file) => {
        const matchesText = !query || `${file.path} ${file.category} ${file.purpose}`.toLowerCase().includes(query);
        return matchesText && (!category.value || file.category === category.value);
      });
      $("#file-count").textContent = `${filtered.length} / ${facts.files.length} 个文件`;
      rows.innerHTML = filtered.map((file) => `<tr data-file="${escapeHTML(file.path)}" class="${file.path === selected ? "active" : ""}">
        <td>${escapeHTML(file.path)}</td><td>${escapeHTML(file.category)}</td><td>${formatBytes(file.size)}</td><td>${file.is_lfs ? "LFS" : "—"}</td></tr>`).join("");
      $$("tr[data-file]", rows).forEach((row) => row.addEventListener("click", () => showDetail(row.dataset.file)));
    }
    search.addEventListener("input", renderRows);
    category.addEventListener("change", renderRows);
    showDetail(selected);
  }

  function jsonNode(key, value) {
    const keyHTML = key === null ? "" : `<span class="json-key">${escapeHTML(key)}</span>: `;
    if (Array.isArray(value)) {
      return `<details><summary>${keyHTML}Array[${value.length}]</summary>${value.map((item, i) => jsonNode(String(i), item)).join("")}</details>`;
    }
    if (value && typeof value === "object") {
      return `<details><summary>${keyHTML}Object{${Object.keys(value).length}}</summary>${Object.entries(value).map(([k, v]) => jsonNode(k, v)).join("")}</details>`;
    }
    const type = value === null ? "null" : typeof value === "string" ? "string" : typeof value === "number" ? "number" : "bool";
    const display = type === "string" ? `"${escapeHTML(value)}"` : escapeHTML(value);
    return `<div class="json-value">${keyHTML}<span class="json-${type}">${display}</span></div>`;
  }

  function initConfigBrowser() {
    const tabs = $("#config-tabs");
    const tree = $("#json-tree");
    const names = Object.keys(facts.config_browser);
    tabs.innerHTML = names.map((name, i) => `<button type="button" role="tab" data-config="${escapeHTML(name)}" class="${i === 0 ? "active" : ""}">${escapeHTML(name)}</button>`).join("");
    const show = (name) => {
      $$("button[data-config]", tabs).forEach((button) => {
        const active = button.dataset.config === name;
        button.classList.toggle("active", active);
        button.setAttribute("aria-selected", String(active));
      });
      tree.innerHTML = jsonNode(name, facts.config_browser[name]);
      const rootDetails = $("details", tree);
      if (rootDetails) rootDetails.open = true;
    };
    $$("button[data-config]", tabs).forEach((button) => button.addEventListener("click", () => show(button.dataset.config)));
    show(names[0]);
  }

  function initWeightsAndLayers() {
    $("#tensor-sample-rows").innerHTML = facts.tensor_samples.map((item) => `<tr><td>${escapeHTML(item.group)}</td><td>${escapeHTML(item.tensor)}</td><td><code>${escapeHTML(item.shard)}</code></td></tr>`).join("");
    const grid = $("#layer-grid");
    const detail = $("#layer-detail");
    grid.innerHTML = facts.layers.map((layer) => `<button type="button" class="layer-cell ${layer.effective === "indexed_attention" ? "qsa" : "gdn"} ${layer.ple ? "ple" : ""}" data-layer="${layer.layer}" aria-label="第 ${layer.layer} 层 ${layer.effective}${layer.ple ? "，含 PLE" : ""}">L${layer.layer}</button>`).join("");
    const showLayer = (number) => {
      const layer = facts.layers[number - 1];
      $$("button[data-layer]", grid).forEach((button) => button.classList.toggle("active", Number(button.dataset.layer) === number));
      detail.innerHTML = `<strong>Decoder Layer ${layer.layer}</strong> · 原始 JSON: <code>${layer.raw}</code> · 实际执行: <code>${layer.effective}</code>${layer.ple ? " · 此层额外创建 PLE（权重前缀 layers.1.ple）" : ""}。${layer.effective === "linear_attention" ? "走 GDN + recurrent/chunked delta rule。" : "走 QSA indexer + 稀疏注意力。"} ${citationHTML(layer.effective === "linear_attention" ? ["qwen_decoder", "gdn"] : ["full_attention_norm", "qsa_mask"])}`;
      hydrateCitations(detail);
    };
    $$("button[data-layer]", grid).forEach((button) => button.addEventListener("click", () => showLayer(Number(button.dataset.layer))));
    showLayer(2);

    const updateQSA = () => {
      const budget = Number($("#qsa-budget").value);
      const ratio = Number($("#qsa-ratio").value);
      const output = $("#qsa-result");
      if (!Number.isFinite(budget) || !Number.isFinite(ratio) || budget <= 0 || ratio <= 0 || budget % ratio !== 0) {
        output.textContent = "预算必须能被压缩比整除";
        return;
      }
      output.textContent = `${budget / ratio} blocks · ${budget} tokens`;
    };
    $("#qsa-budget").addEventListener("input", updateQSA);
    $("#qsa-ratio").addEventListener("input", updateQSA);
    updateQSA();
  }

  function initParams() {
    const search = $("#param-search");
    const scope = $("#param-scope");
    const flag = $("#param-flag");
    const sort = $("#param-sort");
    const rows = $("#param-rows");
    const scopes = [...new Set(facts.parameters.map((param) => param.scope))];
    scope.innerHTML = '<option value="">全部范围</option>' + scopes.map((item) => `<option>${escapeHTML(item)}</option>`).join("");

    function render() {
      const query = search.value.trim().toLowerCase();
      const filtered = facts.parameters.filter((param) => {
        const matchesText = !query || `${param.name} ${param.why} ${param.mistake}`.toLowerCase().includes(query);
        const matchesScope = !scope.value || param.scope === scope.value;
        const matchesFlag = !flag.value || param.flags.includes(flag.value);
        return matchesText && matchesScope && matchesFlag;
      }).sort((a, b) => {
        if (sort.value === "scope") return a.scope.localeCompare(b.scope, "zh-CN") || a.name.localeCompare(b.name);
        if (sort.value === "flags") return a.flags.join(",").localeCompare(b.flags.join(","), "zh-CN") || a.name.localeCompare(b.name);
        return a.name.localeCompare(b.name);
      });
      rows.innerHTML = filtered.map((param) => `<tr>
        <td><span class="param-name">${escapeHTML(param.name)}</span><span class="param-scope">${escapeHTML(param.scope)}</span></td>
        <td>${escapeHTML(param.library_default)}</td><td>${escapeHTML(param.actual)}</td>
        <td>${param.flags.map((item) => `<span class="param-flag">${escapeHTML(item)}</span>`).join("")}</td>
        <td>${escapeHTML(param.why)}<span class="param-mistake">${escapeHTML(param.mistake)}</span></td>
        <td><a href="${escapeHTML(param.url)}" target="_blank" rel="noreferrer"><code>${escapeHTML(param.loc)}</code></a></td>
      </tr>`).join("");
      $("#param-count").textContent = `${filtered.length} / ${facts.parameters.length} 个参数；默认值和实际值均由生成器提取。`;
    }
    [search, scope, flag, sort].forEach((control) => control.addEventListener(control === search ? "input" : "change", render));
    render();
  }

  function initManifest() {
    $("#baseline-list").innerHTML = Object.entries(facts.meta.baselines).map(([name, item]) => `<div class="baseline-item"><strong>${escapeHTML(name)} · ${escapeHTML(item.version)}</strong><code>${escapeHTML(item.commit)}</code></div>`).join("") + `<div class="baseline-item"><strong>模型快照</strong><code>${escapeHTML(facts.meta.model_revision)}</code></div>`;
    $("#source-manifest-rows").innerHTML = facts.source_manifest.map((item) => `<tr><td>${escapeHTML(item.repo)}<br>${escapeHTML(item.commit)}</td><td>${escapeHTML(item.path)}</td><td><a href="${escapeHTML(item.retrieved_from)}" target="_blank" rel="noreferrer">固定版本读取 ↗</a></td></tr>`).join("");
    $("#unconfirmed-list").innerHTML = facts.unconfirmed.map((item) => `<li>${escapeHTML(item)}</li>`).join("");
  }

  function initSelfCheck() {
    $("#run-ui-check").addEventListener("click", () => {
      const checks = [];
      const add = (name, ok, detail) => checks.push({ name, ok: Boolean(ok), detail });
      add("物理分片数量一致", facts.summary.weight_file_count === facts.files.filter((file) => file.path.startsWith("model-") && file.path.endsWith(".safetensors")).length, `${facts.summary.weight_file_count} 个物理分片`);
      const physicalSum = facts.files.filter((file) => file.path.startsWith("model-") && file.path.endsWith(".safetensors")).reduce((sum, file) => sum + file.size, 0);
      add("物理字节数由文件清单重算", physicalSum === facts.summary.physical_weight_bytes, `${physicalSum.toLocaleString("zh-CN")} bytes`);
      const shardTensorSum = Object.values(facts.shard_counts).reduce((sum, value) => sum + value, 0);
      add("weight_map 张量计数与分片计数总和一致", shardTensorSum === facts.summary.tensor_count, `${shardTensorSum.toLocaleString("zh-CN")} 个逻辑张量`);
      add("N-gram 逻辑 shard 与配置一致", facts.summary.ngram_logical_shards === facts.config_browser["config.json"].text_config.split_ngram_parts, `${facts.summary.ngram_logical_shards} 个逻辑 shard，不等于物理文件数`);
      add("层数与 num_hidden_layers 一致", facts.layers.length === facts.config_browser["config.json"].text_config.num_hidden_layers, `${facts.layers.length} 层`);
      add("full_attention 已规范化", facts.layers.every((layer) => layer.raw !== "full_attention" || layer.effective === "indexed_attention"), `${facts.summary.qsa_layers} 个 QSA 层`);
      const missingCitations = $$('[data-cite]').map((element) => element.dataset.cite).filter((key) => !facts.citations[key]);
      add("页面静态与动态引用均可解析", missingCitations.length === 0, missingCitations.length ? missingCitations.join(", ") : `${$$('[data-cite]').length} 个引用位置`);
      const flowKeys = flow.flatMap((step) => step.cite);
      add("动画每一步都有源码/模型证据", flowKeys.every((key) => facts.citations[key]), `${flow.length} 个步骤定义`);
      add("所有文件条目带证据", facts.files.every((file) => facts.citations[file.cite]), `${facts.files.length} 个文件`);
      add("源码基线均为完整 commit", facts.source_manifest.every((item) => /^[0-9a-f]{40}$/.test(item.commit)), `${facts.source_manifest.length} 份源码`);
      add("未确认项没有被隐藏", facts.unconfirmed.length >= 4, `${facts.unconfirmed.length} 条边界声明`);
      const passed = checks.filter((check) => check.ok).length;
      $("#ui-check-result").innerHTML = `<div class="note ${passed === checks.length ? "" : "warning"}"><strong>${passed} / ${checks.length} 项通过</strong><ul class="check-list">${checks.map((check) => `<li><span class="badge ${check.ok ? "source" : "unknown"}">${check.ok ? "通过" : "失败"}</span> ${escapeHTML(check.name)} — ${escapeHTML(check.detail)}</li>`).join("")}</ul></div>`;
    });
  }

  initTheme();
  initSummary();
  initNavigation();
  initFlow();
  initFiles();
  initConfigBrowser();
  initWeightsAndLayers();
  initParams();
  initManifest();
  initSelfCheck();
  hydrateCitations();
})();
