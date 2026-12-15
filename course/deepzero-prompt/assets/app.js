/* DeepZero 二期 · 交互逻辑 */
(function () {
  "use strict";

  /* 主题切换 */
  const themeBtn = document.getElementById("theme-toggle");
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("dz2-theme") || "light";
  root.setAttribute("data-theme", savedTheme);
  themeBtn.addEventListener("click", () => {
    const cur = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", cur);
    localStorage.setItem("dz2-theme", cur);
  });

  /* 菜单切换（移动端） */
  const menuBtn = document.getElementById("menu-toggle");
  const nav = document.querySelector(".main-nav");
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
  }

  /* 架构图节点点击 */
  document.querySelectorAll("#arch-svg .node").forEach((n) => {
    n.style.cursor = "pointer";
    n.addEventListener("click", () => {
      const target = n.getAttribute("data-target");
      const el = document.getElementById(target);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  /* 主流程 7 步 */
  const steps = [
    {
      title: "1 · process() 入口",
      body: "GenericLLM.process() 被引擎调用。先检查 output_file 是否存在 + 缓存是否有效，命中则直接返回。",
      src: "stages/llm.py:152-168",
    },
    {
      title: "2 · 扫描样本目录",
      body: "_build_template_vars() 用 rglob 遍历 sample_dir，按扩展名分派：.json 走 json.loads，45 个白名单文本走 read_text，其余静默忽略。",
      src: "stages/llm.py:274-306",
    },
    {
      title: "3 · 字符预算截断",
      body: "每个文件按 max_context_tokens * 4 字符截断；JSON 超预算整体跳过；文本超预算加截断标记。",
      src: "stages/llm.py:270,284-303",
    },
    {
      title: "4 · Jinja 渲染",
      body: "_render_prompt() 用 StrictUndefined 渲染 assessment.j2，任何未定义变量直接抛 UndefinedError，不会静默渲染空值。",
      src: "stages/llm.py:224-237",
    },
    {
      title: "5 · 调 backend.raw_complete()",
      body: "LLMProvider.complete() 进入重试循环：限流 ×2 退避、可重试错误 2^attempt 退避、上下文溢出/auth 直接抛。",
      src: "engine/llm.py:47-86",
    },
    {
      title: "6 · claude CLI argv 拼装",
      body: "ClaudeCodeBackend.build_argv() 拼出 --disallowed-tools=Bash,Edit,... --strict-mcp-config，在 argv 层就禁掉所有可写工具。",
      src: "backends/claude_code.py:84-103",
    },
    {
      title: "7 · 抽取分类 + 原子写盘",
      body: "re.search 在前 200 字符找 [VULNERABLE]/[SAFE]，然后 tmp.write_text + atomic_replace，保证 assessment.md 要么完整要么不存在。",
      src: "stages/llm.py:193-210,186-188",
    },
  ];

  let cur = 0;
  let playing = false;
  let timer = null;
  const stage = document.getElementById("journey-stage");
  const indicator = document.getElementById("step-indicator");

  function render(i) {
    const s = steps[i];
    stage.innerHTML =
      '<div class="step-card">' +
      '<div class="step-num mono">STEP ' + (i + 1) + "/" + steps.length + "</div>" +
      "<h3>" + s.title + "</h3>" +
      "<p>" + s.body + "</p>" +
      '<p class="mono src-ref">📍 ' + s.src + "</p>" +
      "</div>";
    indicator.textContent = (i + 1) + " / " + steps.length;
  }

  function next() { cur = (cur + 1) % steps.length; render(cur); }
  function prev() { cur = (cur - 1 + steps.length) % steps.length; render(cur); }

  document.getElementById("next-step").addEventListener("click", () => { stop(); next(); });
  document.getElementById("prev-step").addEventListener("click", () => { stop(); prev(); });
  const playBtn = document.getElementById("play-step");
  function stop() {
    playing = false;
    if (timer) clearInterval(timer);
    timer = null;
    playBtn.textContent = "▶ 自动播放";
  }
  playBtn.addEventListener("click", () => {
    if (playing) { stop(); return; }
    playing = true;
    playBtn.textContent = "⏸ 暂停";
    timer = setInterval(next, 2200);
  });

  render(0);

  /* 参数表 */
  const params = [
    { name: "max_context_tokens", def: "900000", cat: "易误解", loc: "stages/llm.py:270", desc: "不是 token，是 *4 当字符预算" },
    { name: "classify_window", def: "200", cat: "影响大", loc: "stages/llm.py:201", desc: "只在前 N 字符找判定" },
    { name: "classify_by", def: '""', cat: "影响大", loc: "pipeline.yaml:115", desc: "正则；本流水线用 \\[VULNERABLE\\]|\\[SAFE\\]" },
    { name: "max_retries", def: "3", cat: "常调", loc: "engine/llm.py:32", desc: "限流和瞬时错误的重试上限" },
    { name: "backoff.initial", def: "2.0 秒", cat: "常调", loc: "engine/llm.py:33", desc: "限流起始退避" },
    { name: "backoff.max", def: "60.0 秒", cat: "常调", loc: "engine/llm.py:34", desc: "退避上限" },
    { name: "backoff.decay", def: "0.7", cat: "常调", loc: "engine/llm.py:35", desc: "成功后衰减速率" },
    { name: "text_extensions", def: "45 项", cat: "影响大", loc: "stages/llm.py:25-72", desc: "决定哪些文件被喂给模型" },
    { name: "output_file", def: "assessment.md", cat: "常调", loc: "stages/llm.py:159", desc: "LLM 输出落盘文件名" },
    { name: "disallowed_tools", def: "11 个", cat: "影响大", loc: "claude_code.py:31-43", desc: "claude-code 反注入工具黑名单" },
    { name: "max_turns", def: "1", cat: "常调", loc: "claude_code.py:57", desc: "claude-code 单轮对话上限" },
    { name: "parallel", def: "4", cat: "常调", loc: "pipeline.yaml:110", desc: "assess stage 并发 worker 数" },
    { name: "on_failure", def: "skip", cat: "常调", loc: "pipeline.yaml:111", desc: "单样本失败是否中断流水线" },
  ];

  const tbody = document.querySelector("#param-table tbody");
  function renderParams(list) {
    tbody.innerHTML = list
      .map(
        (p) =>
          "<tr><td class='mono'>" + p.name + "</td><td class='mono'>" + p.def +
          "</td><td><span class='tag'>" + p.cat + "</span></td>" +
          "<td class='mono small'>" + p.loc + "</td><td>" + p.desc + "</td></tr>"
      )
      .join("");
  }
  renderParams(params);

  /* 搜索 */
  const searchInput = document.getElementById("param-search");
  searchInput.addEventListener("input", () => {
    const q = searchInput.value.trim().toLowerCase();
    const filtered = params.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.def.toLowerCase().includes(q) ||
        p.cat.toLowerCase().includes(q) ||
        p.desc.toLowerCase().includes(q) ||
        p.loc.toLowerCase().includes(q)
    );
    renderParams(filtered);
  });

  /* 表头排序 */
  document.querySelectorAll("#param-table th").forEach((th) => {
    th.style.cursor = "pointer";
    th.addEventListener("click", () => {
      const k = th.dataset.k;
      const dir = th.dataset.dir === "asc" ? "desc" : "asc";
      document.querySelectorAll("#param-table th").forEach((o) => delete o.dataset.dir);
      th.dataset.dir = dir;
      const sorted = [...params].sort((a, b) => {
        const va = a[k], vb = b[k];
        return dir === "asc" ? va.localeCompare(vb) : vb.localeCompare(va);
      });
      renderParams(sorted);
    });
  });
})();
