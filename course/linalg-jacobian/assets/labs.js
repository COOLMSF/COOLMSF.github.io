/* 第 0.9 课 · 五个交互实验台（纯原生 JS + SVG，无依赖）
   topo 实验台数值由 build_data.py 注入（scan.py 运行真实 micrograd 源码所得），单一事实源 */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (x, n = 2) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);

  function ctl(id, html) { const el = $("#ctl-" + id); if (el) el.innerHTML = html; }
  function body(id, html) { const el = $("#body-" + id); if (el) el.innerHTML = html; }
  function out(id, html) { const el = $("#out-" + id); if (el) el.innerHTML = html; }

  /* ---------------- 1. 雅可比实验台：2×2 函数的导数矩阵 ---------------- */
  function initJacobian() {
    if (!$("#lab-jacobian")) return;
    let x = 1.5, y = 1.0, eps = 0.4;
    ctl("jacobian", `
      <label>x <input type="range" id="jb-x" min="-2" max="2" step="0.1" value="${x}"><span class="val" id="jb-xv">${x}</span></label>
      <label>y <input type="range" id="jb-y" min="-2" max="2" step="0.1" value="${y}"><span class="val" id="jb-yv">${y}</span></label>
      <label>扰动 ε <input type="range" id="jb-e" min="0.1" max="1" step="0.1" value="${eps}"><span class="val" id="jb-ev">${eps}</span></label>`);
    const S = 52, cx = 140, cy = 165, cx2 = 420;
    const f = (u, v) => [u * v, u + v]; // f:R²→R², J=[[y,x],[1,1]]
    const draw = () => {
      const J = [[y, x], [1, 1]];
      const det = y * 1 - x * 1; // y − x
      const p0 = f(x, y), p1 = f(x + eps, y), p2 = f(x, y + eps);
      const lin1 = [p0[0] + J[0][0] * eps + J[0][1] * 0, p0[1] + J[1][0] * eps];
      const lin2 = [p0[0] + J[0][1] * eps, p0[1] + J[1][1] * eps];
      const P = (p, ox) => `${ox + p[0] * S},${cy - p[1] * S}`;
      const grid = (ox) => [-2, -1, 1, 2, 3].map(i =>
        `<line x1="${ox + i * S}" y1="25" x2="${ox + i * S}" y2="290" stroke="var(--line)" stroke-width="0.6"/>
         <line x1="${ox - 120}" y1="${cy + i * S}" x2="${ox + 130}" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.6"/>`).join("");
      const arrow = (a, b, ox, color, mk, dash) =>
        `<line x1="${ox + a[0] * S}" y1="${cy - a[1] * S}" x2="${ox + b[0] * S}" y2="${cy - b[1] * S}" stroke="${color}" stroke-width="2.2" marker-end="url(#${mk})" ${dash ? 'stroke-dasharray="5 3"' : ""}/>`;
      body("jacobian", `
      <svg viewBox="0 0 580 310">
        <defs>
        <marker id="jba" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        <marker id="jbb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--ok)"/></marker>
        <marker id="jbc" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        </defs>
        ${grid(cx)}${grid(cx2)}
        <text x="${cx}" y="16" text-anchor="middle" font-size="12" fill="var(--ink-3)">输入空间 (x,y)</text>
        <text x="${cx2}" y="16" text-anchor="middle" font-size="12" fill="var(--ink-3)">输出空间 (f₁,f₂)=(xy, x+y)</text>
        <circle cx="${cx + x * S}" cy="${cy - y * S}" r="6" fill="var(--accent)"/>
        <text x="${cx + x * S + 8}" y="${cy - y * S - 8}" font-size="12" fill="var(--accent-ink)">(${fmt(x, 1)}, ${fmt(y, 1)})</text>
        ${arrow([x, y], [x + eps, y], cx, "var(--accent)", "jba", false)}
        ${arrow([x, y], [x, y + eps], cx, "var(--ok)", "jbb", false)}
        <circle cx="${cx2 + p0[0] * S}" cy="${cy - p0[1] * S}" r="6" fill="var(--accent)"/>
        <text x="${cx2 + p0[0] * S + 8}" y="${cy - p0[1] * S - 8}" font-size="12" fill="var(--accent-ink)">f=(${fmt(p0[0], 1)}, ${fmt(p0[1], 1)})</text>
        ${arrow(p0, p1, cx2, "var(--accent)", "jba", false)}
        ${arrow(p0, p2, cx2, "var(--ok)", "jbb", false)}
        ${arrow(p0, lin1, cx2, "var(--warn)", "jbc", true)}
        ${arrow(p0, lin2, cx2, "var(--warn)", "jbc", true)}
        <text x="${cx2 - 115}" y="300" font-size="11.5" fill="var(--ink-3)">实线=真实像（弯曲），橙虚线=J 的线性近似（直）</text>
      </svg>`);
      out("jacobian", `当前雅可比 <b>J = [[${fmt(y, 1)}, ${fmt(x, 1)}], [1, 1]]</b>（第一行 ∂(xy)/∂(x,y)=(y,x)，第二行 ∂(x+y)/∂(x,y)=(1,1)）。
        det J = y − x = <b>${fmt(det)}</b>${Math.abs(det) < 0.05 ? " → 局部压扁，f 在此处不可逆！" : ""}。
        把 ε 调小：橙虚线（线性近似）与实线（真实）越来越贴——这就是「导数=最佳线性近似」。把 x 拖到等于 y 看 det=0。`);
    };
    [["x", v => x = v], ["y", v => y = v], ["e", v => eps = v]].forEach(([k, set]) => {
      $("#jb-" + k).oninput = (e) => { set(+e.target.value); $("#jb-" + k + "v").textContent = (+e.target.value).toFixed(1); draw(); };
    });
    draw();
  }

  /* ---------------- 2. ReLU 梯度实验台：死区可视化 ---------------- */
  function initRelu() {
    if (!$("#lab-relu")) return;
    let x = -1.2, leak = 0.1, showLeaky = true;
    ctl("relu", `
      <label>x <input type="range" id="rl-x" min="-3" max="3" step="0.1" value="${x}"><span class="val" id="rl-xv">${x}</span></label>
      <label>Leaky 斜率 <input type="range" id="rl-k" min="0" max="0.5" step="0.05" value="${leak}"><span class="val" id="rl-kv">${leak}</span></label>
      <button class="btn" id="rl-t">显示/隐藏 LeakyReLU</button>`);
    const S = 42, cx = 280, cy = 170;
    const P = (u, v) => `${cx + u * S},${cy - v * S}`;
    const draw = () => {
      const y = Math.max(0, x), g = x > 0 ? 1 : 0;
      const yl = x > 0 ? x : leak * x, gl = x > 0 ? 1 : leak;
      const curve = (fn, color, w, dash) => {
        let pts = [];
        for (let u = -3; u <= 3.001; u += 0.1) pts.push(P(u, fn(u)));
        return `<polyline points="${pts.join(" ")}" fill="none" stroke="${color}" stroke-width="${w}" ${dash ? 'stroke-dasharray="6 3"' : ""}/>`;
      };
      // 切线段（局部导数可视化）
      const tan = (u0, y0, k) => `<line x1="${cx + (u0 - 1) * S}" y1="${cy - (y0 - k) * S}" x2="${cx + (u0 + 1) * S}" y2="${cy - (y0 + k) * S}" stroke="var(--warn)" stroke-width="2"/>`;
      body("relu", `
      <svg viewBox="0 0 560 320">
        <rect x="${cx - 3 * S}" y="20" width="${3 * S}" height="280" fill="var(--bad-soft)" opacity="0.55"/>
        <text x="${cx - 1.5 * S}" y="40" text-anchor="middle" font-size="12" fill="var(--bad)">死区：ReLU 梯度恒 0</text>
        <line x1="${cx - 3.2 * S}" y1="${cy}" x2="${cx + 3.2 * S}" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="20" x2="${cx}" y2="300" stroke="var(--line-2)"/>
        ${curve(u => Math.max(0, u), "var(--accent)", 2.4, false)}
        ${showLeaky ? curve(u => u > 0 ? u : leak * u, "var(--infer)", 1.6, true) : ""}
        ${tan(x, y, g)}
        <circle cx="${cx + x * S}" cy="${cy - y * S}" r="6" fill="var(--accent)"/>
        <text x="${cx + 3 * S + 6}" y="${cy - 3 * S + 10}" font-size="12" fill="var(--accent)">ReLU</text>
        ${showLeaky ? `<text x="${cx - 3 * S - 4}" y="${cy - leak * 3 * S - 8}" font-size="12" fill="var(--infer)">Leaky</text>` : ""}
        <text x="280" y="312" text-anchor="middle" font-size="12.5" fill="var(--ink-2)">橙线=当前点切线，斜率就是传回去的梯度</text>
      </svg>`);
      out("relu", `x=${fmt(x, 1)} → ReLU 输出 ${fmt(y, 1)}，<b>梯度=${g}</b>${g === 0 ? "（死区：上游梯度乘 0，这条路径「断了」——权重永远得不到更新，即死 ReLU）" : "（原样通过）"}。
        ${showLeaky ? `LeakyReLU 梯度=${fmt(gl, 2)}：负区间保留小斜率，路径不死。` : ""}
        源码 <code>self.grad += (out.data &gt; 0) * out.grad</code>：x=0 处取 0（次梯度约定，推断）。把 x 拖过 0 看切线断崖。`);
    };
    $("#rl-x").oninput = (e) => { x = +e.target.value; $("#rl-xv").textContent = x.toFixed(1); draw(); };
    $("#rl-k").oninput = (e) => { leak = +e.target.value; $("#rl-kv").textContent = leak.toFixed(2); draw(); };
    $("#rl-t").onclick = () => { showLeaky = !showLeaky; draw(); };
    draw();
  }

  /* ---------------- 3. 链式法则实验台：三段汇率连乘 ---------------- */
  function initChain() {
    if (!$("#lab-chain")) return;
    let k1 = 2.0, k2 = -1.5, k3 = 0.5, dir = "backward";
    ctl("chain", `
      <label>∂u/∂x <input type="range" id="ch-1" min="-3" max="3" step="0.1" value="${k1}"><span class="val" id="ch-1v">${k1}</span></label>
      <label>∂v/∂u <input type="range" id="ch-2" min="-3" max="3" step="0.1" value="${k2}"><span class="val" id="ch-2v">${k2}</span></label>
      <label>∂L/∂v <input type="range" id="ch-3" min="-3" max="3" step="0.1" value="${k3}"><span class="val" id="ch-3v">${k3}</span></label>
      <button class="btn" id="ch-dir">切换：反向 ⇄ 前向</button>`);
    const draw = () => {
      const total = k3 * k2 * k1;
      // 反向：从 L 端开始，vᵀ ← vᵀ·J；前向：从 x 端开始 J ← J·J
      const steps = dir === "backward"
        ? [{ t: "种子 ∂L/∂L = 1", v: 1 },
           { t: "× ∂L/∂v → 得 ∂L/∂v", v: k3 },
           { t: "× ∂v/∂u → 得 ∂L/∂u", v: k3 * k2 },
           { t: "× ∂u/∂x → 得 ∂L/∂x", v: total }]
        : [{ t: "种子 ∂x/∂x = 1", v: 1 },
           { t: "× ∂u/∂x → 得 ∂u/∂x", v: k1 },
           { t: "× ∂v/∂u → 得 ∂v/∂x", v: k1 * k2 },
           { t: "× ∂L/∂v → 得 ∂L/∂x", v: total }];
      const names = dir === "backward" ? ["L", "v", "u", "x"] : ["x", "u", "v", "L"];
      const ks = dir === "backward" ? [k3, k2, k1] : [k1, k2, k3];
      const X = i => 90 + i * 130;
      let nodes = "", edges = "", acc = "";
      names.forEach((n, i) => {
        nodes += `<circle cx="${X(i)}" cy="90" r="26" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.6"/>
          <text x="${X(i)}" y="95" text-anchor="middle" font-size="15" font-weight="700" fill="var(--accent-ink)">${n}</text>`;
        if (i < 3) {
          const fwd = dir === "forward";
          edges += `<line x1="${X(i) + (fwd ? 28 : -28)}" y1="90" x2="${X(i + 1) + (fwd ? -28 : 28)}" y2="90" stroke="var(--ink-3)" stroke-width="1.6" marker-end="url(#chm)"/>
            <text x="${(X(i) + X(i + 1)) / 2}" y="72" text-anchor="middle" font-size="12.5" fill="var(--warn)">${fmt(ks[i], 1)}</text>`;
        }
        acc += `<rect x="${X(i) - 52}" y="150" width="104" height="52" rx="8" fill="${i === 3 ? "var(--ok-soft)" : "var(--panel)"}" stroke="${i === 3 ? "var(--ok)" : "var(--line)"}" stroke-width="1.4"/>
          <text x="${X(i)}" y="171" text-anchor="middle" font-size="10.5" fill="var(--ink-3)">${steps[i].t}</text>
          <text x="${X(i)}" y="192" text-anchor="middle" font-size="14" font-weight="700" fill="${i === 3 ? "var(--ok)" : "var(--ink)"}">${fmt(steps[i].v, 3)}</text>`;
      });
      body("chain", `
      <svg viewBox="0 0 560 230">
        <defs><marker id="chm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--ink-3)"/></marker></defs>
        <text x="280" y="24" text-anchor="middle" font-size="12.5" fill="var(--ink-3)">${dir === "backward" ? "反向模式：从损失 L 往输入 x 传（每步 向量×标量）" : "前向模式：从输入 x 往损失 L 传（每维输入各跑一遍）"}</text>
        ${edges}${nodes}${acc}
      </svg>`);
      out("chain", `总导数 ∂L/∂x = ${fmt(k3, 1)} × ${fmt(k2, 1)} × ${fmt(k1, 1)} = <b>${fmt(total, 3)}</b>——两种方向结果相同（乘法结合律）。
        差别在成本：这里都是标量看不出；换成 d×d 雅可比，反向每步是「行向量×矩阵」O(d²)，前向要对 d 个输入各跑一遍 O(d³)·d。
        百万参数、1 个损失 → 反向完胜。这就是深度学习选反向传播的原因（标准 AD 理论，推断标注见自检清单）。`);
    };
    [["1", v => k1 = v], ["2", v => k2 = v], ["3", v => k3 = v]].forEach(([k, set]) => {
      $("#ch-" + k).oninput = (e) => { set(+e.target.value); $("#ch-" + k + "v").textContent = (+e.target.value).toFixed(1); draw(); };
    });
    $("#ch-dir").onclick = () => { dir = dir === "backward" ? "forward" : "backward"; draw(); };
    draw();
  }

  /* ---------------- 4. 拓扑排序实验台：f=(ab)(a+b) 算图（源码运行数值注入） ---------------- */
  function initTopo() {
    if (!$("#lab-topo")) return;
    const GL = (window.__COURSE_DATA__ || {}).graphLab;
    if (!GL) { out("topo", "缺少 graphLab 注入数据（请重新运行 build_data.py）。"); return; }
    const N = {}; GL.nodes.forEach(n => N[n.name[0]] = n);
    const JR = GL.jacobian_rows;
    // 算图布局：a b → d e → f
    const pos = { a: [90, 200], b: [90, 80], d: [260, 200], e: [260, 80], f: [430, 140] };
    const edges = [["a", "d"], ["b", "d"], ["a", "e"], ["b", "e"], ["d", "f"], ["e", "f"]];
    const topoOrder = ["a", "b", "d", "e", "f"];        // DFS 后序（build_topo）
    const backOrder = ["f", "e", "d", "b", "a"];        // reversed(topo)
    // 每步反向传播的动作与 grad 快照（数值来自注入数据）
    const bwSteps = [
      { node: null, msg: "初始：所有 grad=0（__init__）。前向只填 data。", grads: { a: 0, b: 0, d: 0, e: 0, f: 0 } },
      { node: "f", msg: `种子：f.grad = 1（∂f/∂f=1）。backward() 第一行。`, grads: { a: 0, b: 0, d: 0, e: 0, f: 1 } },
      { node: "f", msg: `调 f._backward：d.grad += e.data×f.grad = ${N.e.data}×1 = ${N.d.grad}；e.grad += d.data×f.grad = (${N.d.data})×1 = ${N.e.grad}。局部雅可比 [∂f/∂d, ∂f/∂e]=[${JR.f.dd}, ${JR.f.de}]。`, grads: { a: 0, b: 0, d: N.d.grad, e: N.e.grad, f: 1 } },
      { node: "e", msg: `调 e._backward（加法原样分配）：a.grad += e.grad = ${N.e.grad}；b.grad += ${N.e.grad}。`, grads: { a: N.e.grad, b: N.e.grad, d: N.d.grad, e: N.e.grad, f: 1 } },
      { node: "d", msg: `调 d._backward：a.grad += b.data×d.grad = ${N.b.data}×${N.d.grad} = ${N.b.data * N.d.grad}；b.grad += a.data×d.grad = (${N.a.data})×${N.d.grad} = ${N.a.data * N.d.grad}。注意 a 是 += 不是 =！`, grads: { a: N.a.grad, b: N.b.grad, d: N.d.grad, e: N.e.grad, f: 1 } },
      { node: "b", msg: `调 b._backward：叶子，无输入，空操作。b.grad=${N.b.grad} 已收齐两条路径：${N.e.grad} + (${N.a.data * N.d.grad}) = ${N.b.grad}。`, grads: { a: N.a.grad, b: N.b.grad, d: N.d.grad, e: N.e.grad, f: 1 } },
      { node: "a", msg: `调 a._backward：叶子，空操作。a.grad=${N.a.grad} = ${N.e.grad} + ${N.b.data * N.d.grad}（分叉累加）。手工 ∂f/∂a=b(2a+b)=${N.b.data}×(${2 * N.a.data + N.b.data})=${N.a.grad} ✓`, grads: { a: N.a.grad, b: N.b.grad, d: N.d.grad, e: N.e.grad, f: 1 } },
    ];
    let phase = "topo", step = 0;
    ctl("topo", `
      <button class="btn" id="tp-prev">← 上一步</button>
      <button class="btn primary" id="tp-next">下一步 →</button>
      <button class="btn" id="tp-reset">重置</button>
      <span class="val" id="tp-step" style="margin-left:8px"></span>`);
    const totalSteps = topoOrder.length + bwSteps.length;
    const draw = () => {
      const inTopo = phase === "topo";
      const done = inTopo ? topoOrder.slice(0, step + 1) : topoOrder;
      const bw = inTopo ? null : bwSteps[step - topoOrder.length];
      const grads = inTopo ? { a: 0, b: 0, d: 0, e: 0, f: 0 } : bw.grads;
      const active = inTopo ? topoOrder[step] : bw.node;
      let es = edges.map(([u, v]) => {
        const [x1, y1] = pos[u], [x2, y2] = pos[v];
        const lit = !inTopo && bw.node === v;
        return `<line x1="${x1 + 30}" y1="${y1}" x2="${x2 - 30}" y2="${y2}" stroke="${lit ? "var(--warn)" : "var(--line-2)"}" stroke-width="${lit ? 2.4 : 1.4}" marker-end="url(#tpm${lit ? "w" : ""})"/>`;
      }).join("");
      let ns = Object.keys(pos).map(k => {
        const [x, y] = pos[k];
        const visited = done.includes(k);
        const isActive = active === k;
        const fill = isActive ? "var(--warn-soft)" : visited ? "var(--accent-soft)" : "var(--panel)";
        const stroke = isActive ? "var(--warn)" : visited ? "var(--accent)" : "var(--line)";
        const g = grads[k];
        const fork = (k === "a" || k === "b");
        return `<circle cx="${x}" cy="${y}" r="28" fill="${fill}" stroke="${stroke}" stroke-width="${isActive ? 2.6 : 1.6}"/>
          <text x="${x}" y="${y - 4}" text-anchor="middle" font-size="14" font-weight="700" fill="var(--ink)">${k}</text>
          <text x="${x}" y="${y + 12}" text-anchor="middle" font-size="10.5" fill="var(--ink-3)">${N[k].data}</text>
          <text x="${x}" y="${y + 46}" text-anchor="middle" font-size="12" font-weight="700" fill="${g !== 0 ? "var(--ok)" : "var(--ink-3)"}">grad=${fmt(g, 0)}</text>
          ${fork ? `<text x="${x}" y="${y - 36}" text-anchor="middle" font-size="10" fill="var(--bad)">分叉：被用 2 次</text>` : ""}`;
      }).join("");
      const orderTxt = inTopo
        ? `DFS 后序 append：[${done.join(", ")}]${step === topoOrder.length - 1 ? " ← 拓扑序完成（父在子前）" : ""}`
        : `reversed(topo)：[${backOrder.join(", ")}] · 当前第 ${step - topoOrder.length + 1}/${bwSteps.length} 个反向动作`;
      const msg = inTopo
        ? `build_topo 递归访问 _prev，先递归完所有输入再 append 自己 → 后代在前、祖先在后。当前 append「${topoOrder[step]}」。`
        : bw.msg;
      body("topo", `
      <svg viewBox="0 0 540 280">
        <defs>
        <marker id="tpm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/></marker>
        <marker id="tpmw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        </defs>
        <text x="270" y="22" text-anchor="middle" font-size="12.5" fill="var(--ink-3)">${orderTxt}</text>
        ${es}${ns}
        <text x="270" y="268" text-anchor="middle" font-size="11.5" fill="var(--ink-3)">节点内小字=data（前向值），下方=grad。f=(a·b)(a+b)，a=${N.a.data}, b=${N.b.data}</text>
      </svg>`);
      $("#tp-step").textContent = `${step + 1}/${totalSteps}`;
      out("topo", msg + (inTopo ? "" : ` <br>数值来源：scan.py <b>import 真实 micrograd 源码运行</b>，非手抄。`));
    };
    $("#tp-next").onclick = () => {
      if (step < totalSteps - 1) { step++; if (step === topoOrder.length) phase = "back"; }
      draw();
    };
    $("#tp-prev").onclick = () => {
      if (step > 0) { step--; if (step < topoOrder.length) phase = "topo"; }
      draw();
    };
    $("#tp-reset").onclick = () => { phase = "topo"; step = 0; draw(); };
    draw();
  }

  /* ---------------- 5. 训练闭环实验台：损失曲线（教学简化模型） ---------------- */
  function initTrain() {
    if (!$("#lab-train")) return;
    let lr = 0.5, decay = true, zeroGrad = true, seed = 7;
    ctl("train", `
      <label>初始学习率 <input type="range" id="tr-lr" min="0.05" max="1.5" step="0.05" value="${lr}"><span class="val" id="tr-lrv">${lr}</span></label>
      <button class="btn" id="tr-d">衰减：开</button>
      <button class="btn" id="tr-z">zero_grad：开</button>
      <button class="btn" id="tr-s">换随机种子</button>`);
    // 教学简化：二次碗 loss(w)=0.5*((w1-2)²+3*(w2+1)²)，模拟「梯度方向对/错」的宏观效果
    // 注意：这是教学模型，不是 micrograd demo 的 hinge loss 复算（demo 真实数值见 12 节事实表）
    const run = () => {
      let rnd = seed;
      const rand = () => { rnd = (rnd * 9301 + 49297) % 233280; return rnd / 233280; };
      let w = [rand() * 4 - 2, rand() * 4 - 2];
      let acc = [0, 0]; // 不 zero_grad 时的历史累加器
      const losses = [];
      const loss = (u) => 0.5 * ((u[0] - 2) ** 2 + 3 * (u[1] + 1) ** 2);
      for (let k = 0; k < 100; k++) {
        losses.push(loss(w));
        const g = [w[0] - 2, 3 * (w[1] + 1)];
        if (zeroGrad) acc = [0, 0];
        acc[0] += g[0]; acc[1] += g[1];
        const rate = decay ? lr * (1.0 - 0.9 * k / 100) : lr; // 对应 demo 的 1.0−0.9k/100
        w = [w[0] - rate * acc[0], w[1] - rate * acc[1]];
        if (!isFinite(w[0]) || Math.abs(w[0]) > 1e6) { for (let j = k + 1; j < 100; j++) losses.push(NaN); break; }
      }
      return losses;
    };
    const draw = () => {
      const L = run();
      const valid = L.filter(v => isFinite(v));
      const maxL = Math.max(...valid, 0.001);
      const W = 520, H = 220, ox = 40, oy = 250;
      const pts = L.map((v, i) => isFinite(v) ? `${ox + i / 99 * W},${oy - Math.min(v / maxL, 1) * H}` : null);
      let path = "", pen = false;
      pts.forEach(p => { if (p) { path += (pen ? " L" : "M") + p; pen = true; } else pen = false; });
      const last = valid[valid.length - 1];
      const diverged = L.some(v => !isFinite(v)) || last > L[0];
      body("train", `
      <svg viewBox="0 0 580 290">
        <line x1="${ox}" y1="${oy}" x2="${ox + W}" y2="${oy}" stroke="var(--line-2)"/>
        <line x1="${ox}" y1="${oy}" x2="${ox}" y2="${oy - H - 10}" stroke="var(--line-2)"/>
        <text x="${ox - 6}" y="${oy - H}" text-anchor="end" font-size="10.5" fill="var(--ink-3)">${fmt(maxL, 2)}</text>
        <text x="${ox - 6}" y="${oy}" text-anchor="end" font-size="10.5" fill="var(--ink-3)">0</text>
        <text x="${ox + W}" y="${oy + 16}" text-anchor="end" font-size="10.5" fill="var(--ink-3)">step 100</text>
        <path d="${path}" fill="none" stroke="${diverged ? "var(--bad)" : "var(--accent)"}" stroke-width="2.2"/>
        <text x="300" y="20" text-anchor="middle" font-size="12.5" font-weight="700" fill="${diverged ? "var(--bad)" : "var(--ok)"}">
          ${diverged ? "发散/不降！" : `100 步后 loss=${last < 1e-4 ? last.toExponential(2) : fmt(last, 4)}`}</text>
        <text x="300" y="284" text-anchor="middle" font-size="11" fill="var(--ink-3)">教学简化模型：二次碗 + SGD（demo 真实 hinge loss 数值见 12 节事实表）</text>
      </svg>`);
      out("train", zeroGrad
        ? `每步流程：前向算 loss → <b>zero_grad()</b> → backward() → w −= lr·grad。学习率${decay ? "按 1.0−0.9k/100 线性衰减（demo.ipynb 同款调度）" : "恒定（后期在谷底附近震荡，试试关掉衰减对比）"}。`
        : `<b>zero_grad 已关</b>：grad 用 += 跨步累加，等效学习率越滚越大 → 震荡甚至发散。这就是「backward 前必须 zero_grad」的可视化证明（源码 demo 每步第一步就是 zero_grad）。把 lr 调小可暂时掩盖问题——但方向仍是错的。`);
    };
    $("#tr-lr").oninput = (e) => { lr = +e.target.value; $("#tr-lrv").textContent = lr.toFixed(2); draw(); };
    $("#tr-d").onclick = () => { decay = !decay; $("#tr-d").textContent = "衰减：" + (decay ? "开" : "关"); draw(); };
    $("#tr-z").onclick = () => { zeroGrad = !zeroGrad; $("#tr-z").textContent = "zero_grad：" + (zeroGrad ? "开" : "关"); draw(); };
    $("#tr-s").onclick = () => { seed = (seed * 31 + 17) % 1000; draw(); };
    draw();
  }

  window.__initLabs = function () {
    initJacobian(); initRelu(); initChain(); initTopo(); initTrain();
  };
})();