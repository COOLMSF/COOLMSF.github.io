/* 课程 3 · 三个交互实验台：SVD 单位圆→椭圆 / LoRA 低秩旁路 / 量化网格误差
   公式与 llama.cpp 422534b 参考实现对齐：
   - q4_0: ggml-quants.c quantize_row_q4_0_ref（d=max/-8，+8.5f 取整，MIN(15,·)）
   - q4_1: ggml-quants.c quantize_row_q4_1_ref（d=(max-min)/15，m=min，+0.5f）
   - LoRA scale: llama-adapter.h get_scale = alpha / rank */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (x, n = 3) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);
  function ctl(id, h) { const e = $("#ctl-" + id); if (e) e.innerHTML = h; }
  function body(id, h) { const e = $("#body-" + id); if (e) e.innerHTML = h; }
  function out(id, h) { const e = $("#out-" + id); if (e) e.innerHTML = h; }

  /* ---------------- 1. SVD：单位圆 → 椭圆 ---------------- */
  function initSVD() {
    if (!$("#lab-svd")) return;
    let A = [1.5, 0.5, 0.5, 1.0]; // [a,b,c,d] 行主序
    const mul = (M, v) => [M[0] * v[0] + M[1] * v[1], M[2] * v[0] + M[3] * v[1]];
    // 2×2 SVD：用 A^T A 的特征分解（对称矩阵解析解），σ = sqrt(特征值)
    function svd2(M) {
      const [a, b, c, d] = M;
      const g00 = a * a + c * c, g01 = a * b + c * d, g11 = b * b + d * d;
      const tr = g00 + g11, det = g00 * g11 - g01 * g01;
      const disc = Math.sqrt(Math.max(0, tr * tr / 4 - det));
      const l1 = tr / 2 + disc, l2 = Math.max(0, tr / 2 - disc);
      const s1 = Math.sqrt(l1), s2 = Math.sqrt(l2);
      // V 的列 = A^T A 的特征向量
      let v1;
      if (Math.abs(g01) > 1e-12) v1 = [l1 - g11, g01];
      else v1 = g00 >= g11 ? [1, 0] : [0, 1];
      const n1 = Math.hypot(v1[0], v1[1]) || 1; v1 = [v1[0] / n1, v1[1] / n1];
      const v2 = [-v1[1], v1[0]];
      const detA = a * d - b * c;
      return { s1, s2, v1, v2, detA };
    }
    const slider = (id, label, i) =>
      `<label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px">${label}
       <input type="range" id="svd-${id}" min="-2" max="2" step="0.1" value="${A[i]}" style="width:110px">
       <b id="svd-v${i}" style="font-family:var(--mono)">${fmt(A[i], 1)}</b></label>`;
    ctl("svd", `
      <div style="display:flex;flex-wrap:wrap;gap:10px 18px">
        ${slider("a", "a", 0)}${slider("b", "b", 1)}${slider("c", "c", 2)}${slider("d", "d", 3)}
        <button class="btn" id="svd-rank1" style="font-size:12px">试试秩 1（第二行=第一行×0.5）</button>
        <button class="btn" id="svd-reset" style="font-size:12px">复位</button>
      </div>`);
    const draw = () => {
      const { s1, s2, v1, detA } = svd2(A);
      const S = 90, cx = 170, cy = 190, cx2 = 470;
      const pts = [], img = [];
      for (let k = 0; k <= 72; k++) {
        const t = k / 72 * 2 * Math.PI, v = [Math.cos(t), Math.sin(t)];
        pts.push([cx + v[0] * S, cy - v[1] * S]);
        const w = mul(A, v);
        img.push([cx2 + w[0] * S, cy - w[1] * S]);
      }
      const path = (P) => "M" + P.map(p => `${fmt(p[0], 1)},${fmt(p[1], 1)}`).join("L") + "Z";
      // 主轴：u1 方向 = A·v1（归一化），长度 σ1
      const Av1 = mul(A, v1);
      const u1 = s1 > 1e-9 ? [Av1[0] / s1, Av1[1] / s1] : [1, 0];
      const u2 = [-u1[1], u1[0]];
      const axis = (u, s, col, lab) => s < 1e-6 ? "" : `
        <line x1="${cx2 - u[0] * s * S}" y1="${cy + u[1] * s * S}" x2="${cx2 + u[0] * s * S}" y2="${cy - u[1] * s * S}" stroke="${col}" stroke-width="2" stroke-dasharray="5 3"/>
        <text x="${cx2 + u[0] * s * S + 6}" y="${cy - u[1] * s * S}" font-size="11.5" fill="${col}" font-weight="700">${lab}=${fmt(s, 2)}</text>`;
      const rankTxt = s2 < 1e-6 ? "秩 1：椭圆压成线段（信息只剩一个方向）" : Math.abs(s2) < 0.15 ? "接近秩亏：椭圆很扁，σ₂≈0" : "满秩 2：两个方向都携带信息";
      body("svd", `
      <svg viewBox="0 0 640 380">
        <text x="${cx}" y="30" text-anchor="middle" font-size="13" font-weight="700" fill="var(--ink)">输入：单位圆（所有 ‖x‖=1）</text>
        <text x="${cx2}" y="30" text-anchor="middle" font-size="13" font-weight="700" fill="var(--ink)">输出：A·x 的椭圆</text>
        <line x1="${cx - 130}" y1="${cy}" x2="${cx + 130}" y2="${cy}" stroke="var(--line)"/>
        <line x1="${cx}" y1="${cy - 130}" x2="${cx}" y2="${cy + 130}" stroke="var(--line)"/>
        <line x1="${cx2 - 130}" y1="${cy}" x2="${cx2 + 130}" y2="${cy}" stroke="var(--line)"/>
        <line x1="${cx2}" y1="${cy - 130}" x2="${cx2}" y2="${cy + 130}" stroke="var(--line)"/>
        <path d="${path(pts)}" fill="color-mix(in srgb, var(--accent) 12%, transparent)" stroke="var(--accent)" stroke-width="2"/>
        <path d="${path(img)}" fill="color-mix(in srgb, var(--ok) 12%, transparent)" stroke="var(--ok)" stroke-width="2"/>
        ${axis(u1, s1, "var(--accent-ink)", "σ₁")}
        ${axis(u2, s2, "var(--warn)", "σ₂")}
        <text x="320" y="185" text-anchor="middle" font-size="20" fill="var(--ink-3)">→ A →</text>
        <text x="320" y="352" text-anchor="middle" font-size="12.5" fill="var(--ink-2)" font-family="var(--mono)">A = [${fmt(A[0], 1)} ${fmt(A[1], 1)}; ${fmt(A[2], 1)} ${fmt(A[3], 1)}]   det=${fmt(detA, 2)}   σ₁=${fmt(s1, 3)}  σ₂=${fmt(s2, 3)}</text>
        <text x="320" y="372" text-anchor="middle" font-size="12" fill="${s2 < 1e-6 ? "var(--bad)" : "var(--ink-3)"}">${rankTxt}</text>
      </svg>`);
      out("svd", `SVD 说：任何矩阵对单位圆做的事都是「旋转→沿主轴拉伸 σ₁/σ₂→再旋转」。奇异值就是椭圆的半轴长。σ₂→0 时二维信息坍缩成一维——这正是低秩近似「砍掉小 σ」的几何含义：把扁椭圆干脆压成线段，丢掉的那点信息就是误差（Eckart-Young：这是同秩下丢得最少的砍法）。`);
    };
    ["a", "b", "c", "d"].forEach((id, i) => {
      $("#svd-" + id).oninput = (e) => { A[i] = +e.target.value; $("#svd-v" + i).textContent = fmt(A[i], 1); draw(); };
    });
    const sync = () => ["a", "b", "c", "d"].forEach((id, i) => { $("#svd-" + id).value = A[i]; $("#svd-v" + i).textContent = fmt(A[i], 1); });
    $("#svd-rank1").onclick = () => { A = [1.2, 0.6, 0.6, 0.3]; sync(); draw(); };
    $("#svd-reset").onclick = () => { A = [1.5, 0.5, 0.5, 1.0]; sync(); draw(); };
    draw();
  }

  /* ---------------- 2. LoRA：低秩旁路 ---------------- */
  function initLoRA() {
    if (!$("#lab-lora")) return;
    // 固定 4×4 底座与小随机 A/B（确定性种子，便于复现）
    const d = 4;
    const W = [[0.8, -0.2, 0.1, 0.3], [0.0, 0.5, -0.4, 0.2], [0.3, 0.1, 0.7, -0.1], [-0.2, 0.4, 0.0, 0.6]];
    let seed = 42;
    const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return (seed / 2147483648) * 2 - 1; };
    const Bmax = [], Amax = [];
    for (let i = 0; i < d; i++) { Bmax.push([]); for (let k = 0; k < d; k++) Bmax[i].push(+(rnd() * 0.5).toFixed(3)); }
    for (let k = 0; k < d; k++) { Amax.push([]); for (let j = 0; j < d; j++) Amax[k].push(+(rnd() * 0.5).toFixed(3)); }
    let r = 1, alpha = 8;
    const x = [1.0, 0.5, -0.5, 0.8];
    const mv = (M, v) => M.map(row => row.reduce((s, w, j) => s + w * v[j], 0));
    ctl("lora", `
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px">秩 r
        <input type="range" id="lora-r" min="1" max="4" step="1" value="1" style="width:120px">
        <b id="lora-rv" style="font-family:var(--mono)">1</b></label>
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px;margin-left:16px">alpha
        <input type="range" id="lora-a" min="0" max="16" step="1" value="8" style="width:120px">
        <b id="lora-av" style="font-family:var(--mono)">8</b></label>
      <label style="cursor:pointer;margin-left:16px;font-size:12.5px"><input type="checkbox" id="lora-on" checked> 启用旁路</label>`);
    const draw = () => {
      const on = $("#lora-on").checked;
      const B = Bmax.map(row => row.slice(0, r));       // d×r
      const Am = Amax.slice(0, r);                       // r×d
      const scale = alpha / r;                           // llama-adapter.h get_scale
      const Ax = mv(Am, x);                              // r 维
      const BAx = mv(B, Ax);                             // d 维
      const Wx = mv(W, x);
      const y = Wx.map((v, i) => v + (on ? scale * BAx[i] : 0));
      const full = d * d, lora = 2 * d * r;
      const pct = (lora / full * 100).toFixed(1);
      const dW = B.map(row => Am[0].map((_, j) => { let s = 0; for (let k = 0; k < r; k++) s += row[k] * Am[k][j]; return s; }));
      const mat = (M, name, hl) => `<table style="border-collapse:collapse;font-family:var(--mono);font-size:11px"><caption style="font-size:11.5px;color:var(--ink-2);padding-bottom:3px">${name}</caption>${M.map(row => `<tr>${row.map(v => `<td style="border:1px solid var(--line);padding:2px 6px;text-align:right;${hl ? "background:color-mix(in srgb, var(--accent) 10%, transparent)" : ""}">${fmt(v, 2)}</td>`).join("")}</tr>`).join("")}</table>`;
      body("lora", `
      <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start">
        ${mat(W, "W (4×4, 冻结)")}
        ${mat(B, `B (4×${r})`, true)}
        ${mat(Am, `A (${r}×4)`, true)}
        ${mat(dW, `ΔW = B·A (秩 ≤ ${r})`, true)}
      </div>
      <svg viewBox="0 0 640 150" style="margin-top:8px">
        <text x="20" y="30" font-size="12.5" fill="var(--ink)" font-family="var(--mono)">x = [${x.map(v => fmt(v, 1)).join(", ")}]</text>
        <text x="20" y="62" font-size="12.5" fill="var(--ink-2)" font-family="var(--mono)">W·x        = [${Wx.map(v => fmt(v, 3)).join(", ")}]</text>
        <text x="20" y="90" font-size="12.5" fill="${on ? "var(--accent-ink)" : "var(--ink-3)"}" font-family="var(--mono)">(α/r)·B·A·x = [${(on ? BAx.map(v => scale * v) : [0, 0, 0, 0]).map(v => fmt(v, 3)).join(", ")}]   α/r = ${fmt(scale, 2)}</text>
        <text x="20" y="122" font-size="13.5" font-weight="700" fill="var(--ink)" font-family="var(--mono)">y = W·x + 旁路 = [${y.map(v => fmt(v, 3)).join(", ")}]</text>
      </svg>`);
      out("lora", `可训练参数：底座 ${full} 个 vs 旁路 ${lora} 个（<b>${pct}%</b>）。r=1 时 ΔW 的每一行都是 A 第一行的倍数——秩 1，整张修正只有一个「方向」。参数量打平点在 2dr = d²，即 r = d/2：本例 d=4，r=2 时旁路 16 个参数已等于底座；r=4 反而是底座的 2 倍——所以真实模型（d=4096）才用 r=8/16 这种极小的秩。scale=alpha/r 来自 <code>llama-adapter.h get_scale</code>：换 r 不换 alpha 时输出幅度自动补偿，这就是「调 rank 不用重调学习率」的机制。`);
    };
    $("#lora-r").oninput = (e) => { r = +e.target.value; $("#lora-rv").textContent = r; draw(); };
    $("#lora-a").oninput = (e) => { alpha = +e.target.value; $("#lora-av").textContent = alpha; draw(); };
    $("#lora-on").onchange = draw;
    draw();
  }

  /* ---------------- 3. 量化：4bit 网格与 outlier ---------------- */
  function initQuant() {
    if (!$("#lab-quant")) return;
    // 32 个值一块（QK4_0=32）。31 个「正常值」固定在 ±0.3 内，1 个 outlier 可调。
    let seed = 7;
    const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return (seed / 2147483648) * 2 - 1; };
    const base = []; for (let i = 0; i < 31; i++) base.push(+(rnd() * 0.3).toFixed(4));
    let outlier = 0.3, mode = "q4_0";
    // 与源码一致的参考量化（反量化视角）
    function q40(xs) {
      let amax = 0, max = 0;
      for (const v of xs) if (amax < Math.abs(v)) { amax = Math.abs(v); max = v; }
      const dd = max / -8, id = dd ? 1 / dd : 0;
      return xs.map(v => {
        const xi = Math.min(15, Math.trunc(v * id + 8.5));
        return { q: xi - 8, hat: dd * (xi - 8), d: dd };
      });
    }
    function q41(xs) {
      const mn = Math.min(...xs), mx = Math.max(...xs);
      const dd = (mx - mn) / 15, id = dd ? 1 / dd : 0;
      return xs.map(v => {
        const xi = Math.min(15, Math.trunc((v - mn) * id + 0.5));
        return { q: xi, hat: dd * xi + mn, d: dd, m: mn };
      });
    }
    ctl("quant", `
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px">outlier 强度
        <input type="range" id="qt-o" min="0.3" max="10" step="0.1" value="0.3" style="width:150px">
        <b id="qt-ov" style="font-family:var(--mono)">0.3</b></label>
      <select id="qt-mode" style="margin-left:14px;font-size:12.5px;padding:3px 6px">
        <option value="q4_0">Q4_0 对称：x ≈ d·q（18B/32值）</option>
        <option value="q4_1">Q4_1 仿射：x ≈ d·q + m（20B/32值）</option>
      </select>`);
    const draw = () => {
      const xs = base.concat([outlier]);
      const res = mode === "q4_0" ? q40(xs) : q41(xs);
      const dd = res[0].d;
      const err = xs.map((v, i) => Math.abs(v - res[i].hat));
      const errNormal = err.slice(0, 31).reduce((s, v) => s + v, 0) / 31;
      const errAll = err.reduce((s, v) => s + v, 0) / 32;
      // 数轴：范围随 outlier 自适应
      const lo = mode === "q4_0" ? -Math.abs(outlier) * 1.1 : Math.min(0, ...xs) - 0.05;
      const hi = Math.max(...xs) * 1.1 + 0.05;
      const X = (v) => 40 + (v - lo) / (hi - lo) * 560;
      const grid = [];
      if (mode === "q4_0") { for (let q = -8; q <= 7; q++) grid.push(dd * q); }
      else { const mn = res[0].m; for (let q = 0; q <= 15; q++) grid.push(dd * q + mn); }
      const ticks = grid.map(g => `<line x1="${fmt(X(g), 1)}" y1="96" x2="${fmt(X(g), 1)}" y2="116" stroke="var(--accent)" stroke-width="1.6"/>`).join("");
      const dots = xs.map((v, i) => {
        const isOut = i === 31;
        return `<circle cx="${fmt(X(v), 1)}" cy="${isOut ? 70 : 82}" r="${isOut ? 6 : 3.5}" fill="${isOut ? "var(--bad)" : "var(--ink-2)"}" opacity="${isOut ? 1 : 0.75}"/>
        <line x1="${fmt(X(v), 1)}" y1="${isOut ? 76 : 86}" x2="${fmt(X(res[i].hat), 1)}" y2="96" stroke="${err[i] > 0.05 ? "var(--bad)" : "var(--line)"}" stroke-width="${err[i] > 0.05 ? 1.6 : 0.8}"/>`;
      }).join("");
      body("quant", `
      <svg viewBox="0 0 640 240">
        <text x="40" y="28" font-size="12.5" fill="var(--ink-2)">上：32 个原始值（红=outlier）；下：16 个量化格点。连线=量化误差，红线的值全被 outlier 挤压。</text>
        <line x1="40" y1="106" x2="600" y2="106" stroke="var(--ink-3)" stroke-width="1.5"/>
        ${ticks}${dots}
        <text x="40" y="145" font-size="12" fill="var(--ink)" font-family="var(--mono)">d = ${fmt(dd, 5)}${mode === "q4_1" ? `   m = ${fmt(res[0].m, 4)}` : ""}   格点间距 = |d|</text>
        <text x="40" y="172" font-size="12.5" fill="${errNormal > 0.05 ? "var(--bad)" : "var(--ink-2)"}">31 个正常值平均误差：<b>${fmt(errNormal, 4)}</b>（正常值本身只在 ±0.3 内）</text>
        <text x="40" y="196" font-size="12.5" fill="var(--ink-2)">全块平均误差：${fmt(errAll, 4)}   最大单值误差：${fmt(Math.max(...err), 4)}</text>
        <text x="40" y="222" font-size="12" fill="var(--ink-3)">outlier=0.3 时误差≈${mode === "q4_0" ? "0.02" : "0.01"}量级；拉到 10 看看正常值被「绑架」成什么样。</text>
      </svg>`);
      out("quant", `一块只有一个 d（Q4_0），它被块内绝对值最大的数决定（<code>d = max / -8</code>）。outlier 越大 → |d| 越大 → 16 个格点铺得越开 → 挤在 ±0.3 的正常值只能落到寥寥几个格点上，误差暴涨——这就是「outlier 绑架缩放因子」。对策正是 Q4_K 的招：<b>块切小</b>（256 值拆 8 个子块各配 6bit 缩放）让 outlier 只污染自己所在的子块；以及混合精度里把 outlier 多的敏感层升到 Q6_K/Q8_0。`);
    };
    $("#qt-o").oninput = (e) => { outlier = +e.target.value; $("#qt-ov").textContent = fmt(outlier, 1); draw(); };
    $("#qt-mode").onchange = (e) => { mode = e.target.value; draw(); };
    draw();
  }

  window.__initLabs = function () { initSVD(); initLoRA(); initQuant(); };
})();