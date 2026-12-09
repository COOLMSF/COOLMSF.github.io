/* 特征值与 PCA 课 · 五个交互实验台
   数值与 scan.py 复算一致（powerLab/prLab/pcaLab 由 data.js 注入） */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (x, n = 3) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);
  function ctl(id, html) { const el = $("#ctl-" + id); if (el) el.innerHTML = html; }
  function body(id, html) { const el = $("#body-" + id); if (el) el.innerHTML = html; }
  function out(id, html) { const el = $("#out-" + id); if (el) el.innerHTML = html; }

  /* ---------------- 1. 特征方向实验台 ---------------- */
  function initEigen() {
    if (!$("#lab-eigen")) return;
    let vx = 1.5, vy = 0.3;
    const A = [[2, 1], [1, 2]];
    ctl("eigen", `
      <label>v₁ <input type="range" id="eg-x" min="-2" max="2" step="0.05" value="${vx}"><span class="val" id="eg-xv">${vx}</span></label>
      <label>v₂ <input type="range" id="eg-y" min="-2" max="2" step="0.05" value="${vy}"><span class="val" id="eg-yv">${vy}</span></label>
      <button class="btn" id="eg-u1">对准 u₁(λ=3)</button>
      <button class="btn" id="eg-u2">对准 u₂(λ=1)</button>`);
    const S = 55, cx = 180, cy = 160;
    const draw = () => {
      const ax = A[0][0] * vx + A[0][1] * vy, ay = A[1][0] * vx + A[1][1] * vy;
      const cross = vx * ay - vy * ax;
      const dot = vx * ax + vy * ay;
      const nv = Math.hypot(vx, vy), na = Math.hypot(ax, ay);
      const collinear = Math.abs(cross) < 0.03 * nv * na;
      const lambda = nv > 0 ? dot / (nv * nv) : 0;
      const u1 = [Math.SQRT1_2, Math.SQRT1_2], u2 = [Math.SQRT1_2, -Math.SQRT1_2];
      body("eigen", `
      <svg viewBox="0 0 560 320">
        <defs><marker id="egv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        <marker id="ega" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker></defs>
        ${[-2, -1, 1, 2].map(i => `<line x1="${cx + i * S}" y1="20" x2="${cx + i * S}" y2="300" stroke="var(--line)" stroke-width="0.5"/><line x1="30" y1="${cy + i * S}" x2="330" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.5"/>`).join("")}
        <line x1="30" y1="${cy}" x2="330" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="20" x2="${cx}" y2="300" stroke="var(--line-2)"/>
        <line x1="${cx - u1[0] * 2.4 * S}" y1="${cy + u1[1] * 2.4 * S}" x2="${cx + u1[0] * 2.4 * S}" y2="${cy - u1[1] * 2.4 * S}" stroke="var(--ok)" stroke-width="1" stroke-dasharray="5 4" opacity="0.6"/>
        <line x1="${cx - u2[0] * 2.4 * S}" y1="${cy + u2[1] * 2.4 * S}" x2="${cx + u2[0] * 2.4 * S}" y2="${cy - u2[1] * 2.4 * S}" stroke="var(--infer)" stroke-width="1" stroke-dasharray="5 4" opacity="0.6"/>
        <text x="${cx + u1[0] * 2.5 * S}" y="${cy - u1[1] * 2.5 * S}" font-size="11" fill="var(--ok)">u₁ 方向 λ=3</text>
        <text x="${cx + u2[0] * 2.5 * S}" y="${cy - u2[1] * 2.5 * S}" font-size="11" fill="var(--infer)">u₂ 方向 λ=1</text>
        <line x1="${cx}" y1="${cy}" x2="${cx + vx * S}" y2="${cy - vy * S}" stroke="var(--warn)" stroke-width="2.6" marker-end="url(#egv)"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + ax * S}" y2="${cy - ay * S}" stroke="var(--accent)" stroke-width="2.6" marker-end="url(#ega)"/>
        <text x="${cx + vx * S + 6}" y="${cy - vy * S}" font-size="12.5" font-weight="700" fill="var(--warn)">v</text>
        <text x="${cx + ax * S + 6}" y="${cy - ay * S}" font-size="12.5" font-weight="700" fill="var(--accent-ink)">Av</text>
        <text x="370" y="60" font-size="13.5" font-family="var(--mono)" fill="var(--ink-2)">v=(${fmt(vx, 2)}, ${fmt(vy, 2)})</text>
        <text x="370" y="86" font-size="13.5" font-family="var(--mono)" fill="var(--ink-2)">Av=(${fmt(ax, 2)}, ${fmt(ay, 2)})</text>
        <text x="370" y="126" font-size="14" font-weight="700" fill="${collinear ? "var(--ok)" : "var(--bad)"}">${collinear ? "共线！这是特征方向" : "不共线：转向了"}</text>
        <text x="370" y="156" font-size="12.5" fill="var(--ink-2)">叉积 v×Av = ${fmt(cross, 4)}</text>
        <text x="370" y="182" font-size="12.5" fill="var(--ink-2)">瑞利商 λ ≈ ${fmt(lambda, 4)}</text>
        <text x="370" y="222" font-size="11.5" fill="var(--ink-3)">只有两条虚线方向上 Av 与 v 共线。</text>
        <text x="370" y="240" font-size="11.5" fill="var(--ink-3)">u₁ 拉伸 3 倍，u₂ 不变（λ=1）。</text>
      </svg>`);
      out("eigen", collinear
        ? `Av 与 v 共线——你找到了特征方向！λ≈${fmt(lambda, 3)}。沿这个方向，变换退化为简单数乘。`
        : `Av 转向了（叉积≠0）。试试两个「对准」按钮，或拖到 45°/−45° 方向——只有那两个方向不转。`);
    };
    [["x", v => vx = v], ["y", v => vy = v]].forEach(([k, set]) => {
      $("#eg-" + k).oninput = (e) => { set(+e.target.value); $("#eg-" + k + "v").textContent = (+e.target.value).toFixed(2); draw(); };
    });
    const setV = (x, y) => { vx = x; vy = y; $("#eg-x").value = x; $("#eg-y").value = y; $("#eg-xv").textContent = x.toFixed(2); $("#eg-yv").textContent = y.toFixed(2); draw(); };
    $("#eg-u1").onclick = () => setV(1.2, 1.2);
    $("#eg-u2").onclick = () => setV(1.2, -1.2);
    draw();
  }

  /* ---------------- 2. 对角化三步动画 ---------------- */
  function initDiag() {
    if (!$("#lab-diag")) return;
    let l1 = 3, l2 = 1, step = 0;
    ctl("diag", `
      <label>λ₁ <input type="range" id="dg-l1" min="0.5" max="4" step="0.5" value="${l1}"><span class="val" id="dg-l1v">${l1}</span></label>
      <label>λ₂ <input type="range" id="dg-l2" min="0.5" max="4" step="0.5" value="${l2}"><span class="val" id="dg-l2v">${l2}</span></label>
      <div class="seg" id="dg-step">
        <button data-s="0" class="on">① P⁻¹ 换坐标</button>
        <button data-s="1">② D 逐轴缩放</button>
        <button data-s="2">③ P 换回来</button>
      </div>`);
    const S = 42, cy = 150;
    const draw = () => {
      const s2 = Math.SQRT1_2;
      // 测试向量集合（单位正方形 + 几个箭头）
      const vecs = [[1, 0], [0, 1], [1, 1], [1.5, 0.5]];
      const P = [[s2, s2], [s2, -s2]];   // 列=u1,u2
      const Pi = [[s2, s2], [s2, -s2]];  // 正交 P⁻¹=Pᵀ（本例对称）
      const apply = (M, v) => [M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1]];
      const stage = (v) => {
        const a = apply(Pi, v);           // 换到特征坐标
        if (step === 0) return a;
        const b = [l1 * a[0], l2 * a[1]]; // 对角缩放
        if (step === 1) return b;
        return apply(P, b);               // 换回来 = Av
      };
      const panels = [
        { ox: 100, label: "原坐标 v", vecs: vecs, color: "var(--ink-3)" },
        { ox: 300, label: step === 0 ? "特征坐标 P⁻¹v" : step === 1 ? "缩放后 D·P⁻¹v" : "回到原坐标 Av", vecs: vecs.map(stage), color: "var(--accent)" },
      ];
      let svg = "";
      panels.forEach(p => {
        svg += `<text x="${p.ox}" y="24" text-anchor="middle" font-size="12" fill="var(--ink-3)">${p.label}</text>`;
        svg += `<line x1="${p.ox - 80}" y1="${cy}" x2="${p.ox + 80}" y2="${cy}" stroke="var(--line-2)"/><line x1="${p.ox}" y1="40" x2="${p.ox}" y2="260" stroke="var(--line-2)"/>`;
        p.vecs.forEach(v => {
          svg += `<line x1="${p.ox}" y1="${cy}" x2="${p.ox + v[0] * S}" y2="${cy - v[1] * S}" stroke="${p.color}" stroke-width="2"/>`;
        });
      });
      // 特征坐标轴（第二面板画 u1/u2 方向参考）
      if (step >= 1) {
        svg += `<line x1="300" y1="${cy}" x2="${300 + 2 * S}" y2="${cy}" stroke="var(--ok)" stroke-dasharray="4 3"/><text x="${300 + 2 * S + 4}" y="${cy + 4}" font-size="10.5" fill="var(--ok)">u₁ 轴 ×${l1}</text>`;
        svg += `<line x1="300" y1="${cy}" x2="300" y2="${cy - 2 * S}" stroke="var(--infer)" stroke-dasharray="4 3"/><text x="304" y="${cy - 2 * S}" font-size="10.5" fill="var(--infer)">u₂ 轴 ×${l2}</text>`;
      }
      body("diag", `<svg viewBox="0 0 420 280">${svg}</svg>`);
      out("diag", step === 0
        ? `第一步：乘 P⁻¹ 把向量换到特征坐标系。注意 (1,1) 变成了纯 u₁ 轴上的向量——在「正确坐标系」里它只有一个分量。`
        : step === 1
          ? `第二步：对角缩放。每个坐标独立乘自己的 λ——没有交叉项，这就是「对角」的威力。u₁ 分量 ×${l1}，u₂ 分量 ×${l2}。`
          : `第三步：乘 P 换回原坐标。三步合起来 = Av。A=PDP⁻¹ 的全部意义：<b>复杂变换 = 换坐标 + 逐轴拉伸 + 换回来</b>。`);
    };
    [["l1", v => l1 = v], ["l2", v => l2 = v]].forEach(([k, set]) => {
      $("#dg-" + k).oninput = (e) => { set(+e.target.value); $("#dg-" + k + "v").textContent = e.target.value; draw(); };
    });
    $("#dg-step").onclick = (e) => {
      const b = e.target.closest("button"); if (!b) return;
      step = +b.dataset.s;
      document.querySelectorAll("#dg-step button").forEach(x => x.classList.toggle("on", x === b));
      draw();
    };
    draw();
  }

  /* ---------------- 3. 幂迭代实验台 ---------------- */
  function initPower() {
    if (!$("#lab-power")) return;
    let a = 2, b = 1, c = 1, d = 2, k = 0;
    let iters = [];
    const recompute = () => {
      iters = [];
      let v = [1, 0];
      for (let i = 0; i < 12; i++) {
        const av = [a * v[0] + b * v[1], c * v[0] + d * v[1]];
        const n = Math.hypot(av[0], av[1]);
        const rq = (v[0] * av[0] + v[1] * av[1]) / (v[0] * v[0] + v[1] * v[1]);
        iters.push({ v: v.slice(), av, rq });
        if (n < 1e-12) break;
        v = [av[0] / n, av[1] / n];
      }
    };
    recompute();
    ctl("power", `
      <label>a <input type="range" id="pw-a" min="0.5" max="4" step="0.5" value="${a}"><span class="val" id="pw-av">${a}</span></label>
      <label>b=c <input type="range" id="pw-b" min="0" max="3" step="0.5" value="${b}"><span class="val" id="pw-bv">${b}</span></label>
      <button class="btn" id="pw-prev">← 上一轮</button>
      <button class="btn primary" id="pw-next">下一轮 →</button>
      <button class="btn" id="pw-auto">▶ 自动</button>`);
    const S = 70, cx = 170, cy = 160;
    let timer = null;
    const draw = () => {
      const it = iters[Math.min(k, iters.length - 1)];
      const v = it.v, av = it.av;
      const n = Math.hypot(av[0], av[1]);
      const nv = n > 0 ? [av[0] / n, av[1] / n] : v;
      // 解析特征值（2×2 对称）
      const tr = a + d, det = a * d - b * c;
      const disc = Math.sqrt(Math.max(0, tr * tr / 4 - det));
      const l1 = tr / 2 + disc, l2 = tr / 2 - disc;
      body("power", `
      <svg viewBox="0 0 560 320">
        <defs><marker id="pwv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        <marker id="pwa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker></defs>
        <circle cx="${cx}" cy="${cy}" r="${S * 1.5}" fill="none" stroke="var(--line)" stroke-dasharray="3 3"/>
        <line x1="30" y1="${cy}" x2="320" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="30" x2="${cx}" y2="290" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + v[0] * S * 1.5}" y2="${cy - v[1] * S * 1.5}" stroke="var(--warn)" stroke-width="2.6" marker-end="url(#pwv)"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + nv[0] * S * 1.5}" y2="${cy - nv[1] * S * 1.5}" stroke="var(--accent)" stroke-width="2" stroke-dasharray="6 3" marker-end="url(#pwa)"/>
        <text x="${cx + v[0] * S * 1.5 + 6}" y="${cy - v[1] * S * 1.5}" font-size="12" fill="var(--warn)">v_${k}</text>
        <text x="${cx + nv[0] * S * 1.5 + 6}" y="${cy - nv[1] * S * 1.5 + 14}" font-size="12" fill="var(--accent-ink)">v_${k + 1}</text>
        <text x="360" y="60" font-size="13.5" font-weight="700" fill="var(--ink)">第 ${k + 1} 轮</text>
        <text x="360" y="90" font-size="12.5" font-family="var(--mono)" fill="var(--ink-2)">v=(${fmt(v[0], 4)}, ${fmt(v[1], 4)})</text>
        <text x="360" y="114" font-size="12.5" font-family="var(--mono)" fill="var(--ink-2)">Av=(${fmt(av[0], 4)}, ${fmt(av[1], 4)})</text>
        <text x="360" y="146" font-size="13" fill="var(--ink-2)">瑞利商 λ ≈ <b style="color:var(--accent-ink)">${fmt(it.rq, 6)}</b></text>
        <text x="360" y="176" font-size="12.5" fill="var(--ink-2)">解析 λ₁=${fmt(l1, 3)}, λ₂=${fmt(l2, 3)}</text>
        <text x="360" y="202" font-size="12.5" fill="var(--ink-2)">间隙 |λ₂/λ₁|=${fmt(Math.abs(l2 / l1), 3)}</text>
        <text x="360" y="240" font-size="11.5" fill="var(--ink-3)">每轮误差 ×间隙。b=c=0 时一轮收敛</text>
        <text x="360" y="258" font-size="11.5" fill="var(--ink-3)">（已对角）；λ₁=λ₂ 时永不收敛。</text>
      </svg>`);
      out("power", `v_${k}→v_${k + 1}：乘 A 再归一化。瑞利商 ${fmt(it.rq, 6)} 逼近 λ₁=${fmt(l1, 3)}。把 b=c 拖到 0 看「一轮收敛」，拖大看收敛变慢——间隙决定一切。`);
      $("#pw-prev").disabled = k === 0;
      $("#pw-next").disabled = k >= iters.length - 1;
    };
    $("#pw-prev").onclick = () => { if (k > 0) { k--; draw(); } };
    $("#pw-next").onclick = () => { if (k < iters.length - 1) { k++; draw(); } };
    $("#pw-auto").onclick = () => {
      if (timer) { clearInterval(timer); timer = null; $("#pw-auto").textContent = "▶ 自动"; return; }
      $("#pw-auto").textContent = "⏸ 暂停";
      timer = setInterval(() => {
        if (k < iters.length - 1) { k++; draw(); }
        else { clearInterval(timer); timer = null; $("#pw-auto").textContent = "▶ 自动"; }
      }, 800);
    };
    [["a", v => { a = v; d = v; }], ["b", v => { b = v; c = v; }]].forEach(([key, set]) => {
      $("#pw-" + key).oninput = (e) => { set(+e.target.value); $("#pw-" + key + "v").textContent = e.target.value; k = 0; recompute(); draw(); };
    });
    draw();
  }

  /* ---------------- 4. PageRank 实验台 ---------------- */
  function initPR() {
    if (!$("#lab-pagerank")) return;
    const links = { 0: [1, 2], 1: [2], 2: [0], 3: [2] };
    const N = 4;
    let d = 0.85, k = 0;
    let history = [];
    const recompute = () => {
      history = [];
      let r = [0.25, 0.25, 0.25, 0.25];
      history.push(r.slice());
      for (let i = 0; i < 40; i++) {
        const nr = [(1 - d) / N, (1 - d) / N, (1 - d) / N, (1 - d) / N];
        for (const src in links) for (const dst of links[src]) nr[dst] += d * r[src] / links[src].length;
        r = nr;
        history.push(r.slice());
      }
    };
    recompute();
    const pos = [[110, 90], [300, 70], [210, 210], [420, 200]];
    ctl("pagerank", `
      <label>阻尼 d <input type="range" id="pr-d" min="0.5" max="1" step="0.05" value="${d}"><span class="val" id="pr-dv">${d}</span></label>
      <button class="btn" id="pr-prev">←</button>
      <button class="btn primary" id="pr-next">迭代 →</button>
      <button class="btn" id="pr-auto">▶ 自动</button>
      <button class="btn" id="pr-reset">重置</button>`);
    let timer = null;
    const draw = () => {
      const r = history[Math.min(k, history.length - 1)];
      let edges = "";
      for (const src in links) for (const dst of links[src]) {
        const [x1, y1] = pos[src], [x2, y2] = pos[dst];
        const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy);
        const ux = dx / L, uy = dy / L;
        edges += `<line x1="${x1 + ux * 26}" y1="${y1 + uy * 26}" x2="${x2 - ux * 30}" y2="${y2 - uy * 30}" stroke="var(--line-2)" stroke-width="1.6" marker-end="url(#prarr)"/>`;
      }
      const nodes = pos.map(([x, y], i) => {
        const rad = 14 + r[i] * 55;
        return `<circle cx="${x}" cy="${y}" r="${rad}" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/>
          <text x="${x}" y="${y + 4}" text-anchor="middle" font-size="13" font-weight="700" fill="var(--accent-ink)">${i}</text>
          <text x="${x}" y="${y + rad + 15}" text-anchor="middle" font-size="11.5" font-family="var(--mono)" fill="var(--ink-2)">${fmt(r[i], 4)}</text>`;
      }).join("");
      body("pagerank", `
      <svg viewBox="0 0 520 300">
        <defs><marker id="prarr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--line-2)"/></marker></defs>
        ${edges}${nodes}
        <text x="20" y="285" font-size="12" fill="var(--ink-3)">第 ${k} 轮 · Σr=${fmt(r.reduce((a, b) => a + b, 0), 4)} · 节点大小=重要性</text>
      </svg>`);
      out("pagerank", `边 0→1,0→2, 1→2, 2→0, 3→2。节点 2 被三个节点指向，最终 r₂≈0.394 最高；节点 3 只出不进，r₃≈0.037 最低（只靠随机跳转保底）。${d >= 0.99 ? "<b>d→1：收敛变慢甚至震荡</b>——阻尼是收敛保证。" : "拖 d 到 1 看收敛变慢。"}`);
      $("#pr-prev").disabled = k === 0;
      $("#pr-next").disabled = k >= history.length - 1;
    };
    $("#pr-prev").onclick = () => { if (k > 0) { k--; draw(); } };
    $("#pr-next").onclick = () => { if (k < history.length - 1) { k++; draw(); } };
    $("#pr-reset").onclick = () => { k = 0; draw(); };
    $("#pr-auto").onclick = () => {
      if (timer) { clearInterval(timer); timer = null; $("#pr-auto").textContent = "▶ 自动"; return; }
      $("#pr-auto").textContent = "⏸ 暂停";
      timer = setInterval(() => {
        if (k < history.length - 1) { k++; draw(); }
        else { clearInterval(timer); timer = null; $("#pr-auto").textContent = "▶ 自动"; }
      }, 400);
    };
    $("#pr-d").oninput = (e) => { d = +e.target.value; $("#pr-dv").textContent = d.toFixed(2); k = 0; recompute(); draw(); };
    draw();
  }

  /* ---------------- 5. PCA 实验台 ---------------- */
  function initPCA() {
    if (!$("#lab-pca")) return;
    const base = window.__COURSE_DATA__.pcaLab.pts.map(p => p.slice());
    let pts = base.map(p => p.slice());
    let dragIdx = 0;
    ctl("pca", `
      <span style="font-size:12.5px;color:var(--ink-2)">拖动任意点（下拉选择），看主轴怎么转</span>
      <select id="pc-sel">${pts.map((_, i) => `<option value="${i}">点 ${i + 1}</option>`).join("")}</select>
      <label>x <input type="range" id="pc-x" min="0" max="4" step="0.1" value="${pts[0][0]}"><span class="val" id="pc-xv">${pts[0][0]}</span></label>
      <label>y <input type="range" id="pc-y" min="0" max="4" step="0.1" value="${pts[0][1]}"><span class="val" id="pc-yv">${pts[0][1]}</span></label>
      <button class="btn" id="pc-reset">重置</button>`);
    const S = 70, ox = 60, oy = 260;
    const draw = () => {
      const n = pts.length;
      const mx = pts.reduce((a, p) => a + p[0], 0) / n, my = pts.reduce((a, p) => a + p[1], 0) / n;
      const X = pts.map(p => [p[0] - mx, p[1] - my]);
      const c00 = X.reduce((a, x) => a + x[0] * x[0], 0) / (n - 1);
      const c01 = X.reduce((a, x) => a + x[0] * x[1], 0) / (n - 1);
      const c11 = X.reduce((a, x) => a + x[1] * x[1], 0) / (n - 1);
      const tr = c00 + c11, det = c00 * c11 - c01 * c01;
      const disc = Math.sqrt(Math.max(0, tr * tr / 4 - det));
      const l1 = tr / 2 + disc, l2 = tr / 2 - disc;
      let pc1 = Math.abs(c01) > 1e-12 ? [c01, l1 - c00] : [1, 0];
      const nn = Math.hypot(pc1[0], pc1[1]);
      pc1 = [pc1[0] / nn, pc1[1] / nn];
      const ratio = l1 / (l1 + l2);
      const dots = pts.map((p, i) => {
        const proj = (p[0] - mx) * pc1[0] + (p[1] - my) * pc1[1];
        const px = mx + proj * pc1[0], py = my + proj * pc1[1];
        return `<line x1="${ox + p[0] * S}" y1="${oy - p[1] * S}" x2="${ox + px * S}" y2="${oy - py * S}" stroke="var(--line-2)" stroke-width="0.8" stroke-dasharray="2 2"/>
          <circle cx="${ox + px * S}" cy="${oy - py * S}" r="3.5" fill="var(--ok)"/>
          <circle cx="${ox + p[0] * S}" cy="${oy - p[1] * S}" r="${i === dragIdx ? 7 : 5.5}" fill="${i === dragIdx ? "var(--warn)" : "var(--accent)"}"/>`;
      }).join("");
      const L = 2.2;
      body("pca", `
      <svg viewBox="0 0 560 300">
        <line x1="${ox}" y1="${oy}" x2="${ox + 4 * S}" y2="${oy}" stroke="var(--line-2)"/>
        <line x1="${ox}" y1="${oy}" x2="${ox}" y2="${oy - 3.4 * S}" stroke="var(--line-2)"/>
        <line x1="${ox + (mx - pc1[0] * L) * S}" y1="${oy - (my - pc1[1] * L) * S}" x2="${ox + (mx + pc1[0] * L) * S}" y2="${oy - (my + pc1[1] * L) * S}" stroke="var(--warn)" stroke-width="2.4"/>
        <line x1="${ox + (mx + pc1[1] * L * 0.5) * S}" y1="${oy - (my - pc1[0] * L * 0.5) * S}" x2="${ox + (mx - pc1[1] * L * 0.5) * S}" y2="${oy - (my + pc1[0] * L * 0.5) * S}" stroke="var(--infer)" stroke-width="1.4" stroke-dasharray="5 3"/>
        ${dots}
        <circle cx="${ox + mx * S}" cy="${oy - my * S}" r="3" fill="var(--ink-3)"/>
        <text x="380" y="50" font-size="13" font-weight="700" fill="var(--warn)">pc1（λ₁=${fmt(l1, 3)}）</text>
        <text x="380" y="74" font-size="12" fill="var(--infer)">pc2（λ₂=${fmt(l2, 3)}）</text>
        <text x="380" y="106" font-size="12.5" fill="var(--ink-2)">方差解释率 <b style="color:var(--ok)">${fmt(ratio * 100, 1)}%</b></text>
        <text x="380" y="136" font-size="11.5" fill="var(--ink-3)">绿点=投影到 pc1（降维后）。</text>
        <text x="380" y="154" font-size="11.5" fill="var(--ink-3)">虚线=投影误差（被丢掉的信息）。</text>
        <text x="380" y="184" font-size="11.5" fill="var(--ink-3)">拖动点让点云变圆：λ₁≈λ₂，</text>
        <text x="380" y="202" font-size="11.5" fill="var(--ink-3)">主轴失去意义（各方向等方差）。</text>
      </svg>`);
      out("pca", `橙色线=第一主成分（数据最 spread 的方向），绿点=一维投影。当前保留 ${fmt(ratio * 100, 1)}% 方差。把点拖成圆形分布看 λ₁/λ₂ 接近 1——这时降维必然丢大量信息。`);
    };
    $("#pc-sel").onchange = (e) => {
      dragIdx = +e.target.value;
      $("#pc-x").value = pts[dragIdx][0]; $("#pc-y").value = pts[dragIdx][1];
      $("#pc-xv").textContent = pts[dragIdx][0]; $("#pc-yv").textContent = pts[dragIdx][1];
      draw();
    };
    $("#pc-x").oninput = (e) => { pts[dragIdx][0] = +e.target.value; $("#pc-xv").textContent = e.target.value; draw(); };
    $("#pc-y").oninput = (e) => { pts[dragIdx][1] = +e.target.value; $("#pc-yv").textContent = e.target.value; draw(); };
    $("#pc-reset").onclick = () => { pts = base.map(p => p.slice()); $("#pc-x").value = pts[dragIdx][0]; $("#pc-y").value = pts[dragIdx][1]; draw(); };
    draw();
  }

  window.__initLabs = function () {
    initEigen(); initDiag(); initPower(); initPR(); initPCA();
  };
})();
