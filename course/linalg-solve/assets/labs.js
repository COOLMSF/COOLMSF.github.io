/* 解方程课 · 五个交互实验台（纯原生 JS + SVG）
   数值与 scan.py 复算一致 */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (x, n = 3) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);
  function ctl(id, html) { const el = $("#ctl-" + id); if (el) el.innerHTML = html; }
  function body(id, html) { const el = $("#body-" + id); if (el) el.innerHTML = html; }
  function out(id, html) { const el = $("#out-" + id); if (el) el.innerHTML = html; }

  /* ---------------- 1. 2×2 交点实验台 ---------------- */
  function initSolve2d() {
    if (!$("#lab-solve2d")) return;
    let a1 = 2, b1 = 1, c1 = 8, a2 = -1, b2 = 2, c2 = 2;
    ctl("solve2d", `
      <label>a₁ <input type="range" id="s2-a1" min="-3" max="3" step="0.1" value="${a1}"><span class="val" id="s2-a1v">${a1}</span></label>
      <label>b₁ <input type="range" id="s2-b1" min="-3" max="3" step="0.1" value="${b1}"><span class="val" id="s2-b1v">${b1}</span></label>
      <label>c₁ <input type="range" id="s2-c1" min="-6" max="10" step="0.5" value="${c1}"><span class="val" id="s2-c1v">${c1}</span></label>
      <label>a₂ <input type="range" id="s2-a2" min="-3" max="3" step="0.1" value="${a2}"><span class="val" id="s2-a2v">${a2}</span></label>
      <label>b₂ <input type="range" id="s2-b2" min="-3" max="3" step="0.1" value="${b2}"><span class="val" id="s2-b2v">${b2}</span></label>
      <label>c₂ <input type="range" id="s2-c2" min="-6" max="10" step="0.5" value="${c2}"><span class="val" id="s2-c2v">${c2}</span></label>
      <button class="btn" id="s2-par">平行(det=0)</button>`);
    const S = 34, cx = 180, cy = 160;
    const draw = () => {
      const det = a1 * b2 - a2 * b1;
      const singular = Math.abs(det) < 1e-9;
      let x = 0, y = 0;
      if (!singular) { x = (c1 * b2 - c2 * b1) / det; y = (a1 * c2 - a2 * c1) / det; }
      const line = (a, b, c, color) => {
        // ax+by=c → 取 x=±6 两端
        let p1, p2;
        if (Math.abs(b) > 1e-9) { p1 = [-6, (c + 6 * a) / b]; p2 = [6, (c - 6 * a) / b]; }
        else { p1 = [c / a, -6]; p2 = [c / a, 6]; }
        return `<line x1="${cx + p1[0] * S}" y1="${cy - p1[1] * S}" x2="${cx + p2[0] * S}" y2="${cy - p2[1] * S}" stroke="${color}" stroke-width="2"/>`;
      };
      body("solve2d", `
      <svg viewBox="0 0 560 320">
        ${[-4, -2, 2, 4].map(i => `<line x1="${cx + i * S}" y1="10" x2="${cx + i * S}" y2="310" stroke="var(--line)" stroke-width="0.5"/><line x1="20" y1="${cy + i * S}" x2="340" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.5"/>`).join("")}
        <line x1="20" y1="${cy}" x2="340" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="10" x2="${cx}" y2="310" stroke="var(--line-2)"/>
        ${line(a1, b1, c1, "var(--accent)")}
        ${line(a2, b2, c2, "var(--ok)")}
        ${!singular && Math.abs(x) < 8 && Math.abs(y) < 8 ? `<circle cx="${cx + x * S}" cy="${cy - y * S}" r="6" fill="var(--warn)"/><text x="${cx + x * S + 9}" y="${cy - y * S - 8}" font-size="13" font-weight="700" fill="var(--warn)">(${fmt(x, 2)}, ${fmt(y, 2)})</text>` : ""}
        <text x="380" y="60" font-size="13.5" fill="var(--accent-ink)" font-family="var(--mono)">${fmt(a1, 1)}x + ${fmt(b1, 1)}y = ${fmt(c1, 1)}</text>
        <text x="380" y="86" font-size="13.5" fill="var(--ok)" font-family="var(--mono)">${fmt(a2, 1)}x + ${fmt(b2, 1)}y = ${fmt(c2, 1)}</text>
        <text x="380" y="130" font-size="14" font-weight="700" fill="var(--ink)">det = ${fmt(det)}</text>
        <text x="380" y="160" font-size="12.5" fill="${singular ? "var(--bad)" : "var(--ink-2)"}">${singular ? "平行/重合：无唯一解" : "唯一解 = 交点"}</text>
        <text x="380" y="200" font-size="12" fill="var(--ink-3)">克莱姆法则：</text>
        <text x="380" y="222" font-size="12" font-family="var(--mono)" fill="var(--ink-3)">x=(c₁b₂−c₂b₁)/det</text>
        <text x="380" y="242" font-size="12" font-family="var(--mono)" fill="var(--ink-3)">y=(a₁c₂−a₂c₁)/det</text>
        <text x="380" y="280" font-size="11.5" fill="var(--ink-3)">det 在分母——det→0 解→∞，</text>
        <text x="380" y="298" font-size="11.5" fill="var(--ink-3)">这就是病态的几何图像。</text>
      </svg>`);
      out("solve2d", singular
        ? `两直线平行（或重合）：det=0，变换把平面压成线，<b>无法唯一找回原像</b>。`
        : `交点 (${fmt(x, 2)}, ${fmt(y, 2)}) 就是解。注意 det 在克莱姆法则的分母上——把两条线拖到接近平行，看交点飞出屏幕：det≈0 时 b 的微小变化让解剧烈移动。`);
    };
    [["a1", v => a1 = v], ["b1", v => b1 = v], ["c1", v => c1 = v], ["a2", v => a2 = v], ["b2", v => b2 = v], ["c2", v => c2 = v]].forEach(([k, set]) => {
      $("#s2-" + k).oninput = (e) => { set(+e.target.value); $("#s2-" + k + "v").textContent = (+e.target.value).toFixed(1); draw(); };
    });
    $("#s2-par").onclick = () => {
      a2 = a1 * 0.5; b2 = b1 * 0.5;
      ["a2", "b2"].forEach(k => { const v = k === "a2" ? a2 : b2; $("#s2-" + k).value = v; $("#s2-" + k + "v").textContent = v.toFixed(1); });
      draw();
    };
    draw();
  }

  /* ---------------- 2. 消元实验台 ---------------- */
  function initElim() {
    if (!$("#lab-elim")) return;
    // 消元步骤来自 data.js 的 elimLab（scan.py 复算，单一事实源）
    const D = window.__COURSE_DATA__;
    const notes = ["增广矩阵 [A|b]", "部分主元：|−3| 最大", "f=2/(−3)=−0.667，第 0 列清零", "f=(−2)/(−3)=0.667", "第 1 列选主元：1.667>0.333", "上三角完成！"];
    const steps = D.elimLab.map((st, i) => ({ kind: st.kind, M: st.M, note: notes[i] || "" }));
    steps.push({ kind: "回代 x₂", M: steps[steps.length-1].M, note: "x₂ = −0.2/0.2 = −1", x: [null, null, -1] });
    steps.push({ kind: "回代 x₁", M: steps[steps.length-1].M, note: "x₁ = (4.333−0.667×(−1))/1.667 = 3", x: [null, 3, -1] });
    steps.push({ kind: "回代 x₀", M: steps[steps.length-1].M, note: "x₀ = (−11+3−2×(−1))/(−3) = 2 ✓", x: [2, 3, -1] });
    let i = 0;
    ctl("elim", `
      <button class="btn" id="el-prev">← 上一步</button>
      <button class="btn primary" id="el-next">下一步 →</button>
      <button class="btn" id="el-reset">重置</button>
      <span style="font-size:12.5px;color:var(--ink-2)" id="el-cnt"></span>`);
    const draw = () => {
      const s = steps[i];
      const rows = s.M.map((row, r) => `<tr>${row.map((v, c) =>
        `<td style="border:1px solid var(--line);padding:7px 13px;font-family:var(--mono);font-size:13.5px;text-align:right;${c === 3 ? "border-left:2.5px solid var(--accent);" : ""}${r > 0 && c < r && Math.abs(v) < 1e-9 ? "color:var(--ink-3);background:var(--bg-soft)" : ""}">${fmt(v, 3)}</td>`).join("")}</tr>`).join("");
      const xrow = s.x ? `<div style="margin-top:10px;font-family:var(--mono);font-size:14px">解向量 x = [${s.x.map(v => v === null ? "?" : `<b style="color:var(--ok)">${v}</b>`).join(", ")}]</div>` : "";
      body("elim", `
        <div style="font-size:13px;margin-bottom:8px"><b>第 ${i + 1}/${steps.length} 步 · ${s.kind}</b> — ${s.note}</div>
        <table style="border-collapse:collapse">${rows}</table>${xrow}`);
      $("#el-cnt").textContent = `${i + 1} / ${steps.length}`;
      $("#el-prev").disabled = i === 0;
      $("#el-next").disabled = i === steps.length - 1;
      out("elim", i < 6
        ? `灰色格子是被消掉的 0。每一步只做「换行」或「倍加」——<b>解集严格不变</b>。竖线右边是 b，跟着一起做同样的行变换。`
        : `回代：从底行往上，每行只多一个未知数。公式 x[i]=(c[i]−ΣU[i][j]x[j])/U[i][i] 与 ggml 前代内核同构（方向相反）。最终 x=(2,3,−1)，代入原方程验证 ✓。`);
    };
    $("#el-prev").onclick = () => { if (i > 0) { i--; draw(); } };
    $("#el-next").onclick = () => { if (i < steps.length - 1) { i++; draw(); } };
    $("#el-reset").onclick = () => { i = 0; draw(); };
    draw();
  }

  /* ---------------- 3. 前代实验台（ggml 同公式） ---------------- */
  function initTri() {
    if (!$("#lab-trisolve")) return;
    const L = window.__COURSE_DATA__.triLab.L;
    const b = window.__COURSE_DATA__.triLab.b;
    let i = 0;
    ctl("trisolve", `
      <button class="btn" id="tr-prev">← 上一步</button>
      <button class="btn primary" id="tr-next">下一行 →</button>
      <button class="btn" id="tr-reset">重置</button>`);
    const draw = () => {
      const x = [0, 0, 0];
      const sums = [];
      for (let r = 0; r <= Math.min(i, 2); r++) {
        let s = 0;
        for (let t = 0; t < r; t++) s += L[r][t] * x[t];
        sums.push(s);
        x[r] = (b[r] - s) / L[r][r];
      }
      const rows = L.map((row, r) => `<tr>${row.map((v, c) =>
        `<td style="border:1px solid var(--line);padding:7px 14px;font-family:var(--mono);font-size:13.5px;text-align:right;${c > r ? "color:var(--ink-3);background:var(--bg-soft)" : ""}${r === i ? "background:var(--accent-soft);font-weight:700" : ""}">${v}</td>`).join("")}
        <td style="border:1px solid var(--line);padding:7px 14px;font-family:var(--mono);border-left:2.5px solid var(--accent)">${b[r]}</td>
        <td style="padding:7px 14px;font-family:var(--mono);color:${r <= i ? "var(--ok)" : "var(--ink-3)"};font-weight:700">${r <= i ? fmt(x[r], 3) : "?"}</td></tr>`).join("");
      const r = Math.min(i, 2);
      const s = sums[r] || 0;
      body("trisolve", `
        <table style="border-collapse:collapse"><thead><tr><th colspan="3" style="font-size:12px;color:var(--ink-3);padding:4px">L（下三角）</th><th style="font-size:12px;color:var(--ink-3)">b</th><th style="font-size:12px;color:var(--ink-3)">x</th></tr></thead><tbody>${rows}</tbody></table>
        <div style="margin-top:12px;font-family:var(--mono);font-size:13.5px;line-height:2">
          <div>// 第 ${r} 行（ggml 内核 i00=${r}）</div>
          <div>sum = Σ<sub>t&lt;${r}</sub> L[${r}][t]·x[t] = <b>${fmt(s, 3)}</b></div>
          <div>diag = L[${r}][${r}] = <b>${L[r][r]}</b> ${L[r][r] === 0 ? '<span style="color:var(--bad)">→ assert 崩溃！</span>' : ""}</div>
          <div>x[${r}] = (b[${r}] − sum) / diag = (${b[r]} − ${fmt(s, 3)}) / ${L[r][r]} = <b style="color:var(--ok)">${fmt(x[r], 3)}</b></div>
        </div>`);
      $("#tr-prev").disabled = i === 0;
      $("#tr-next").disabled = i >= 2;
      out("trisolve", `这四行就是 ggml_compute_forward_solve_tri_f32 的全部数学：<code>sum += A[i*n+t]*X[t]; X[i]=(B[i]-sum)/diag</code>。列内串行（行 ${r} 依赖前面的解），列间独立（多列 B 可并行）。x=(2,3,−1)，L·x=b 验证 ✓。`);
    };
    $("#tr-prev").onclick = () => { if (i > 0) { i--; draw(); } };
    $("#tr-next").onclick = () => { if (i < 2) { i++; draw(); } };
    $("#tr-reset").onclick = () => { i = 0; draw(); };
    draw();
  }

  /* ---------------- 4. 病态实验台 ---------------- */
  function initCond() {
    if (!$("#lab-cond")) return;
    let eps = 0.1, mode = "ill";
    ctl("cond", `
      <div class="seg" id="cd-mode">
        <button data-m="well" class="on">良态 κ≈2.6</button>
        <button data-m="ill">病态 κ≈4000</button>
      </div>
      <label>b₁ 扰动 <input type="range" id="cd-e" min="0" max="1" step="0.05" value="${eps}"><span class="val" id="cd-ev">${eps}%</span></label>`);
    const draw = () => {
      // 良态：[[2,1],[1,3]]；病态：[[1,1],[1,1.001]]
      const A = mode === "well" ? [[2, 1], [1, 3]] : [[1, 1], [1, 1.001]];
      const b0 = [3, 4];
      const det = A[0][0] * A[1][1] - A[0][1] * A[1][0];
      const solve = (b) => [(b[0] * A[1][1] - b[1] * A[0][1]) / det, (A[0][0] * b[1] - A[1][0] * b[0]) / det];
      const x0 = solve(b0);
      const b1 = [b0[0] * (1 + eps / 100), b0[1]];
      const x1 = solve(b1);
      const relB = eps / 100;
      const relX = Math.hypot(x1[0] - x0[0], x1[1] - x0[1]) / Math.hypot(x0[0], x0[1]);
      const amp = relB > 0 ? relX / relB : 0;
      const kappa = mode === "well" ? 2.6 : 4002;
      body("cond", `
      <div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>量</th><th>原始 b=[3,4]</th><th>b₁ +${eps}%</th><th>相对变化</th></tr></thead>
        <tbody>
          <tr><td>解 x</td><td style="font-family:var(--mono)">(${fmt(x0[0], 4)}, ${fmt(x0[1], 4)})</td><td style="font-family:var(--mono)">(${fmt(x1[0], 4)}, ${fmt(x1[1], 4)})</td><td style="font-family:var(--mono);color:${amp > 10 ? "var(--bad)" : "var(--ok)"};font-weight:700">${fmt(relX * 100, 2)}%</td></tr>
          <tr><td>b 扰动</td><td colspan="2" style="font-family:var(--mono)">${eps}%</td><td style="font-family:var(--mono)">${eps}%</td></tr>
          <tr><td>放大率</td><td colspan="3" style="font-family:var(--mono);font-weight:700;color:${amp > 10 ? "var(--bad)" : "var(--ok)"}">${fmt(amp, 1)}× （理论上界 κ≈${kappa}）</td></tr>
        </tbody></table></div>
      <svg viewBox="0 0 560 120">
        <text x="20" y="30" font-size="12.5" fill="var(--ink-2)">b 的扰动</text>
        <rect x="120" y="16" width="${Math.max(2, eps * 3)}" height="18" fill="var(--accent)" rx="3"/>
        <text x="20" y="80" font-size="12.5" fill="var(--ink-2)">解的扰动</text>
        <rect x="120" y="66" width="${Math.min(420, Math.max(2, relX * 100 * 3))}" height="18" fill="${amp > 10 ? "var(--bad)" : "var(--ok)"}" rx="3"/>
        <text x="${Math.min(420, Math.max(2, relX * 100 * 3)) + 128}" y="80" font-size="12" font-family="var(--mono)" fill="var(--ink)">${fmt(relX * 100, 2)}%</text>
      </svg>`);
      out("cond", mode === "well"
        ? `良态系统：b 动 ${eps}%，解也动差不多比例——误差没有被放大。κ≈2.6 是放大率的理论上界。`
        : `病态系统（两行几乎相同）：b 动 ${eps}%，解动 ${fmt(relX * 100, 1)}%——放大 ${fmt(amp, 0)} 倍！F32 只有 7 位有效数字，κ=4000 意味着结果可能只剩 3~4 位可信。<b>ggml 的 assert(diag≠0) 防不了这种「接近奇异」</b>。`);
    };
    $("#cd-mode").onclick = (e) => {
      const btn = e.target.closest("button"); if (!btn) return;
      mode = btn.dataset.m;
      document.querySelectorAll("#cd-mode button").forEach(x => x.classList.toggle("on", x === btn));
      draw();
    };
    $("#cd-e").oninput = (e) => { eps = +e.target.value; $("#cd-ev").textContent = eps + "%"; draw(); };
    draw();
  }

  /* ---------------- 5. 优化器下山实验台 ---------------- */
  function initSgd() {
    if (!$("#lab-sgd")) return;
    let lr = 0.08, opt = "sgd", steps = 40;
    ctl("sgd", `
      <div class="seg" id="sg-opt">
        <button data-o="sgd" class="on">SGD</button>
        <button data-o="adam">Adam</button>
      </div>
      <label>学习率 <input type="range" id="sg-lr" min="0.01" max="0.5" step="0.01" value="${lr}"><span class="val" id="sg-lrv">${lr}</span></label>
      <button class="btn" id="sg-run">重跑</button>`);
    const draw = () => {
      // 损失面 f(x,y)=x²+10y²（病态：y 方向陡 10 倍）——教学数值
      const grad = (x, y) => [2 * x, 20 * y];
      let x = 1.8, y = 0.9;
      const path = [[x, y]];
      let m = [0, 0], v = [0, 0];
      const b1 = 0.9, b2 = 0.999, epsA = 1e-8;
      for (let t = 1; t <= steps; t++) {
        const g = grad(x, y);
        if (opt === "sgd") { x -= lr * g[0]; y -= lr * g[1]; }
        else {
          m = [b1 * m[0] + (1 - b1) * g[0], b1 * m[1] + (1 - b1) * g[1]];
          v = [b2 * v[0] + (1 - b2) * g[0] * g[0], b2 * v[1] + (1 - b2) * g[1] * g[1]];
          const mh = [m[0] / (1 - Math.pow(b1, t)), m[1] / (1 - Math.pow(b1, t))];
          const vh = [v[0] / (1 - Math.pow(b2, t)), v[1] / (1 - Math.pow(b2, t))];
          x -= lr * mh[0] / (Math.sqrt(vh[0]) + epsA);
          y -= lr * mh[1] / (Math.sqrt(vh[1]) + epsA);
        }
        path.push([x, y]);
        if (!isFinite(x) || Math.abs(x) > 1e6) break;
      }
      const diverged = !isFinite(x) || Math.abs(x) > 5 || Math.abs(y) > 5;
      const S = 55, cx = 190, cy = 150;
      // 等高线椭圆 x²+10y²=c
      const ellipses = [0.5, 2, 5, 10, 20].map(c =>
        `<ellipse cx="${cx}" cy="${cy}" rx="${Math.sqrt(c) * S}" ry="${Math.sqrt(c / 10) * S}" fill="none" stroke="var(--line-2)" stroke-width="0.8"/>`).join("");
      const pts = path.filter(p => Math.abs(p[0]) < 4 && Math.abs(p[1]) < 3);
      const polyline = pts.map(p => `${cx + p[0] * S},${cy - p[1] * S}`).join(" ");
      const last = pts[pts.length - 1] || [0, 0];
      body("sgd", `
      <svg viewBox="0 0 560 300">
        ${ellipses}
        <line x1="30" y1="${cy}" x2="350" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="20" x2="${cx}" y2="280" stroke="var(--line-2)"/>
        <polyline points="${polyline}" fill="none" stroke="${diverged ? "var(--bad)" : "var(--accent)"}" stroke-width="2"/>
        ${pts.map((p, i) => `<circle cx="${cx + p[0] * S}" cy="${cy - p[1] * S}" r="${i === pts.length - 1 ? 5 : 2.2}" fill="${i === pts.length - 1 ? (diverged ? "var(--bad)" : "var(--ok)") : "var(--accent)"}"/>`).join("")}
        <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="11" fill="var(--ink-3)">谷底 (0,0)</text>
        <text x="385" y="60" font-size="13.5" font-weight="700" fill="var(--ink)">f(x,y) = x² + 10y²</text>
        <text x="385" y="86" font-size="12" fill="var(--ink-2)">y 方向陡 10 倍（病态损失面）</text>
        <text x="385" y="120" font-size="12.5" fill="var(--ink-2)">${opt === "sgd" ? "SGD: θ←θ−αg" : "Adam: 矩估计+自适应步长"}</text>
        <text x="385" y="146" font-size="12.5" font-family="var(--mono)" fill="var(--ink-2)">α=${lr}, ${steps} 步</text>
        <text x="385" y="180" font-size="12.5" font-weight="700" fill="${diverged ? "var(--bad)" : "var(--ok)"}">${diverged ? "发散/震荡！" : `终点 (${fmt(last[0], 3)}, ${fmt(last[1], 3)})`}</text>
        <text x="385" y="216" font-size="11.5" fill="var(--ink-3)">SGD 在陡方向震荡、缓方向爬——</text>
        <text x="385" y="234" font-size="11.5" fill="var(--ink-3)">同一个 α 伺候不了两种曲率。</text>
        <text x="385" y="252" font-size="11.5" fill="var(--ink-3)">Adam 给每个坐标配自适应步长，</text>
        <text x="385" y="270" font-size="11.5" fill="var(--ink-3)">正是 ggml adamw 内核的 m̂/√v̂。</text>
      </svg>`);
      out("sgd", diverged
        ? `α=${lr} 太大：陡方向（y）的梯度被放大，步子跨过谷底越荡越远。ggml 只 assert α>0，不防过大——调参是用户责任。`
        : opt === "sgd"
          ? `SGD 用同一个 α 走所有方向：y 陡所以震荡，x 缓所以慢。把 α 调到 0.1 以上看发散，0.02 以下看爬不动。`
          : `Adam 的 √v̂ 给陡方向自动小步、缓方向自动大步——病态损失面上明显更直。这就是 ggml 默认优化器选 AdamW 的原因（mnist 示例用它）。`);
    };
    $("#sg-opt").onclick = (e) => {
      const btn = e.target.closest("button"); if (!btn) return;
      opt = btn.dataset.o;
      document.querySelectorAll("#sg-opt button").forEach(x => x.classList.toggle("on", x === btn));
      draw();
    };
    $("#sg-lr").oninput = (e) => { lr = +e.target.value; $("#sg-lrv").textContent = lr; draw(); };
    $("#sg-run").onclick = draw;
    draw();
  }

  window.__initLabs = function () {
    initSolve2d(); initElim(); initTri(); initCond(); initSgd();
  };
})();
