/* 课程 2 · 三个交互实验台：打分热图 / 因果掩码 / 在线 softmax */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = (x, n = 3) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);
  function ctl(id, h) { const e = $("#ctl-" + id); if (e) e.innerHTML = h; }
  function body(id, h) { const e = $("#body-" + id); if (e) e.innerHTML = h; }
  function out(id, h) { const e = $("#out-" + id); if (e) e.innerHTML = h; }

  /* ---------------- 1. 打分热图 ---------------- */
  function initQK() {
    if (!$("#lab-qk")) return;
    const D = window.LINALG_ATTENTION;
    const X = D.inputs; // 6×3，来自 scan.py 复算事实
    const words = ["Your", "journey", "starts", "with", "one", "step"];
    const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
    // 投影矩阵（固定小例，演示对称性破缺）
    const Wq = [[0.5, -0.2], [0.3, 0.8], [-0.4, 0.6]];
    const Wk = [[0.7, 0.1], [-0.3, 0.9], [0.2, -0.5]];
    let projected = false, sel = [1, 2];
    ctl("qk", `
      <label style="cursor:pointer"><input type="checkbox" id="qk-proj"> 施加 W_q / W_k 投影（破缺对称）</label>
      <span style="font-size:12px;color:var(--ink-3)">点热图任意格子看那次点积</span>`);
    const draw = () => {
      const Q = projected ? X.map(x => Wq[0].map((_, j) => x.reduce((s, v, i) => s + v * Wq[i][j], 0))) : X;
      const K = projected ? X.map(x => Wk[0].map((_, j) => x.reduce((s, v, i) => s + v * Wk[i][j], 0))) : X;
      const S = Q.map(q => K.map(k => dot(q, k)));
      const mx = Math.max(...S.flat().map(Math.abs));
      const cell = 52, ox = 90, oy = 40;
      const heat = S.map((r, i) => r.map((v, j) => {
        const t = v / mx;
        const fill = t >= 0 ? `color-mix(in srgb, var(--accent) ${Math.round(t * 70)}%, var(--panel))` : `color-mix(in srgb, var(--bad) ${Math.round(-t * 70)}%, var(--panel))`;
        const isSel = i === sel[0] && j === sel[1];
        return `<rect x="${ox + j * cell}" y="${oy + i * cell}" width="${cell - 2}" height="${cell - 2}" fill="${fill}" stroke="${isSel ? "var(--ink)" : "var(--line)"}" stroke-width="${isSel ? 2 : 0.6}" data-i="${i}" data-j="${j}" style="cursor:pointer"/>
        <text x="${ox + j * cell + cell / 2}" y="${oy + i * cell + cell / 2 + 4}" text-anchor="middle" font-size="10.5" fill="var(--ink)" font-family="var(--mono)" pointer-events="none">${fmt(v, 2)}</text>`;
      }).join("")).join("");
      const [i, j] = sel;
      const terms = Q[i].map((v, t) => `${fmt(v, 2)}×${fmt(K[j][t], 2)}`);
      body("qk", `
      <svg viewBox="0 0 640 380">
        ${words.map((w, k) => `<text x="${ox + k * cell + cell / 2}" y="${oy - 10}" text-anchor="middle" font-size="11" fill="var(--ink-2)">K:${w}</text>
        <text x="${ox - 8}" y="${oy + k * cell + cell / 2 + 4}" text-anchor="end" font-size="11" fill="var(--ink-2)">Q:${w}</text>`).join("")}
        ${heat}
        <text x="430" y="60" font-size="13" font-weight="700" fill="var(--ink)">S[${i}][${j}] = Q[${words[i]}] · K[${words[j]}]</text>
        <text x="430" y="86" font-size="11.5" fill="var(--ink-2)" font-family="var(--mono)">= ${terms.join(" + ")}</text>
        <text x="430" y="112" font-size="16" font-weight="700" fill="var(--accent-ink)" font-family="var(--mono)">= ${fmt(S[i][j])}</text>
        <text x="430" y="150" font-size="11.5" fill="var(--ink-2)">S[${j}][${i}] = ${fmt(S[j][i])} ${projected ? "（≠ 上面，不对称！）" : "（= 上面，X·X^T 对称）"}</text>
        <text x="430" y="186" font-size="11.5" fill="var(--ink-3)">${projected ? "Q≠K → 我关注你 ≠ 你关注我" : "未投影时 Q=K=X，打分对称"}</text>
        <text x="430" y="222" font-size="11.5" fill="var(--ink-3)">真实模型还要 ÷√d_k 再 softmax</text>
        <text x="430" y="258" font-size="11.5" fill="var(--ink-3)">蓝=正相关 红=负相关</text>
      </svg>`);
      $("#body-qk").querySelectorAll("rect[data-i]").forEach(r => {
        r.onclick = () => { sel = [+r.dataset.i, +r.dataset.j]; draw(); };
      });
      out("qk", `投影前 X·X^T 对称；投影后 Q=XW_q、K=XW_k 不同，S 不对称——「我关注你」不等于「你关注我」。这就是为什么 Q 和 K 要两张不同的表。`);
    };
    $("#qk-proj").onchange = (e) => { projected = e.target.checked; draw(); };
    draw();
  }

  /* ---------------- 2. 因果掩码 ---------------- */
  function initMask() {
    if (!$("#lab-mask")) return;
    const D = window.LINALG_ATTENTION;
    const X = D.inputs;
    const words = ["Your", "journey", "starts", "with", "one", "step"];
    const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
    const S = X.map(q => X.map(k => dot(q, k) / Math.sqrt(3)));
    let maskOn = true, fillNegInf = true;
    ctl("mask", `
      <label style="cursor:pointer"><input type="checkbox" id="mk-on" checked> 开因果掩码</label>
      <label style="cursor:pointer"><input type="radio" name="mk-fill" id="mk-ninf" checked> 填 -inf（正确）</label>
      <label style="cursor:pointer"><input type="radio" name="mk-fill" id="mk-zero"> 填 0（bug！）</label>`);
    const softmaxRow = (row) => { const m = Math.max(...row); const e = row.map(v => Math.exp(v - m)); const s = e.reduce((a, b) => a + b, 0); return e.map(v => v / s); };
    const draw = () => {
      const fill = fillNegInf ? -Infinity : 0;
      const M = S.map((r, i) => r.map((v, j) => (maskOn && j > i) ? fill : v));
      const P = M.map(softmaxRow);
      const cell = 52, ox = 90, oy = 40;
      const heat = P.map((r, i) => r.map((v, j) => {
        const masked = maskOn && j > i;
        const fillc = masked ? (fillNegInf ? "var(--bg-soft)" : "var(--warn-soft)") : `color-mix(in srgb, var(--ok) ${Math.round(v * 100)}%, var(--panel))`;
        return `<rect x="${ox + j * cell}" y="${oy + i * cell}" width="${cell - 2}" height="${cell - 2}" fill="${fillc}" stroke="var(--line)" stroke-width="0.6"/>
        <text x="${ox + j * cell + cell / 2}" y="${oy + i * cell + cell / 2 + 4}" text-anchor="middle" font-size="10" fill="${masked && fillNegInf ? "var(--ink-3)" : "var(--ink)"}" font-family="var(--mono)">${masked && fillNegInf ? "0" : fmt(v, 2)}</text>`;
      }).join("")).join("");
      // 泄露检测：未来位置权重和
      let leak = 0;
      P.forEach((r, i) => r.forEach((v, j) => { if (j > i) leak += v; }));
      body("mask", `
      <svg viewBox="0 0 640 380">
        ${words.map((w, k) => `<text x="${ox + k * cell + cell / 2}" y="${oy - 10}" text-anchor="middle" font-size="11" fill="var(--ink-2)">${w}</text>
        <text x="${ox - 8}" y="${oy + k * cell + cell / 2 + 4}" text-anchor="end" font-size="11" fill="var(--ink-2)">${w}</text>`).join("")}
        ${heat}
        <text x="430" y="60" font-size="13" font-weight="700" fill="var(--ink)">softmax 后的权重 P</text>
        <text x="430" y="90" font-size="12" fill="var(--ink-2)">掩码：${maskOn ? "开" : "关"} · 填充：${fillNegInf ? "-inf" : "0"}</text>
        <text x="430" y="126" font-size="12" fill="${leak > 1e-9 ? "var(--bad)" : "var(--ok)"}" font-weight="700">未来位置权重总和 = ${fmt(leak, 4)}</text>
        <text x="430" y="162" font-size="11.5" fill="var(--ink-2)">${leak > 1e-9 ? "⚠ 泄露未来！模型能偷看答案" : "✓ 未来精确归零，自回归安全"}</text>
        <text x="430" y="198" font-size="11.5" fill="var(--ink-3)">每行和为 1（按 key 维归一）</text>
        <text x="430" y="234" font-size="11.5" fill="var(--ink-3)">灰=被掩码 绿=权重深浅</text>
        <text x="430" y="270" font-size="11.5" fill="var(--ink-3)">填 0 时 e^0=1，未来仍分概率</text>
      </svg>`);
      out("mask", fillNegInf ? `填 -inf：e^(-inf)=0，未来位置权重精确 0，且不占其他位置份额（分母里贡献 0）。` : `<b style="color:var(--bad)">填 0 是经典 bug</b>：e^0=1，未来位置仍分到概率（泄露总和 ${fmt(leak, 4)}）。模型训练时能偷看未来，loss 虚低，推理时崩溃。`);
    };
    $("#mk-on").onchange = (e) => { maskOn = e.target.checked; draw(); };
    $("#mk-ninf").onchange = () => { fillNegInf = true; draw(); };
    $("#mk-zero").onchange = () => { fillNegInf = false; draw(); };
    draw();
  }

  /* ---------------- 3. 在线 softmax ---------------- */
  function initOnline() {
    if (!$("#lab-online")) return;
    const scores = [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865, 0.62, 1.21];
    const labels = ["Your", "journey", "starts", "with", "one", "step", "x7", "x8"];
    const V = scores.map((_, i) => [Math.sin(i + 1), Math.cos(i + 1)]); // 2 维值向量
    let stepIdx = 0; // 0=初始, 1=处理块A, 2=处理块B(重缩放), 3=归一
    const splitAt = 4;
    ctl("online", `
      <button class="btn" id="on-prev">← 上一步</button>
      <button class="btn primary" id="on-next">下一步 →</button>
      <button class="btn" id="on-reset">重置</button>
      <span style="font-size:12px;color:var(--ink-3)" id="on-step"></span>`);
    const compute = () => {
      // 块 A
      const A = scores.slice(0, splitAt), B = scores.slice(splitAt);
      const mA = Math.max(...A);
      const lA = A.reduce((s, v) => s + Math.exp(v - mA), 0);
      const OA = A.reduce((o, v, i) => [o[0] + Math.exp(v - mA) * V[i][0], o[1] + Math.exp(v - mA) * V[i][1]], [0, 0]);
      // 块 B
      const mB = Math.max(...B);
      const mNew = Math.max(mA, mB);
      const alpha = Math.exp(mA - mNew);
      const lB = B.reduce((s, v) => s + Math.exp(v - mNew), 0);
      const lNew = alpha * lA + lB;
      const OB = B.reduce((o, v, i) => [o[0] + Math.exp(v - mNew) * V[splitAt + i][0], o[1] + Math.exp(v - mNew) * V[splitAt + i][1]], [0, 0]);
      const ONew = [alpha * OA[0] + OB[0], alpha * OA[1] + OB[1]];
      const OFinal = [ONew[0] / lNew, ONew[1] / lNew];
      // 全局对照
      const mG = Math.max(...scores);
      const lG = scores.reduce((s, v) => s + Math.exp(v - mG), 0);
      const OG = scores.reduce((o, v, i) => [o[0] + Math.exp(v - mG) * V[i][0], o[1] + Math.exp(v - mG) * V[i][1]], [0, 0]);
      const OGlobal = [OG[0] / lG, OG[1] / lG];
      return { mA, lA, OA, mB, mNew, alpha, lB, lNew, OB, ONew, OFinal, OGlobal };
    };
    const c = compute();
    const draw = () => {
      const steps = [
        ["初始", "手里只有：m=-inf, l=0, O=[0,0]。8 个分数分 2 块（前 4 / 后 4），还没开始。", ""],
        ["处理块 A（前 4）", `m_A = max(块A) = ${fmt(c.mA)}<br>l_A = Σe^(x-m_A) = ${fmt(c.lA)}<br>O_A = Σe^(x-m_A)·V = [${fmt(c.OA[0])}, ${fmt(c.OA[1])}]<br><span style="color:var(--ink-3)">Is_first=true：直接初始化，无需重缩放</span>`, `块 A 处理完，手里是 (m_A, l_A, O_A)。注意 O_A 还没除以 l_A——先攒着。`],
        ["处理块 B（后 4）→ 重缩放", `m_new = max(m_A, m_B) = ${fmt(c.mNew)}${c.mB > c.mA ? "（被块 B 刷新！）" : "（块 A 仍最大）"}<br><b style="color:var(--accent-ink)">α = e^(m_A - m_new) = ${fmt(c.alpha, 4)}</b><br>l_new = α·l_A + l_B = ${fmt(c.alpha, 4)}×${fmt(c.lA)} + ${fmt(c.lB)} = ${fmt(c.lNew)}<br>O_new = α·O_A + O_B = [${fmt(c.ONew[0])}, ${fmt(c.ONew[1])}]<br><span style="color:var(--ink-3)">旧贡献统一打折 α，再加新块——这就是 softmax.h:157-160</span>`, `关键：若块 B 刷新了最大值，旧的 l_A 和 O_A 必须乘 α 修正。直接相加是错的！`],
        ["最终归一", `O = O_new / l_new = [${fmt(c.OFinal[0], 5)}, ${fmt(c.OFinal[1], 5)}]<br>全局 softmax 对照 = [${fmt(c.OGlobal[0], 5)}, ${fmt(c.OGlobal[1], 5)}]<br><b style="color:var(--ok)">完全一致 ✓</b><br><span style="color:var(--ink-3)">lse = m_new + log(l_new) = ${fmt(c.mNew + Math.log(c.lNew), 4)}（反向传播用）</span>`, `分块增量 = 全局 softmax，数学恒等。全程手里只有 m/l/O 三个小量，从未物化 8×8 打分表。`],
      ];
      const [title, detail, note] = steps[stepIdx];
      $("#on-step").textContent = `第 ${stepIdx + 1} / 4 步 · ${title}`;
      body("online", `
      <div style="display:flex;gap:16px;flex-wrap:wrap">
        <div style="flex:1;min-width:240px">
          <div class="eq" style="white-space:normal;font-size:12.5px">${detail}</div>
          <p style="font-size:12.5px;color:var(--ink-2)">${note}</p>
        </div>
        <div style="flex:1;min-width:220px;font-size:12px;color:var(--ink-2)">
          <div style="font-weight:700;margin-bottom:6px">分数（8 个，分 2 块）</div>
          ${scores.map((v, i) => `<div class="bar-row"><span class="bl" style="${i < splitAt ? "color:var(--accent-ink)" : "color:var(--ok)"}">${labels[i]}</span><div class="bar" style="width:${v * 90}px;background:${i < splitAt ? "var(--accent)" : "var(--ok)"};opacity:${stepIdx === 0 ? 0.4 : (i < splitAt ? (stepIdx >= 1 ? 1 : 0.4) : (stepIdx >= 2 ? 1 : 0.4))}"></div><span class="bv">${fmt(v)}</span></div>`).join("")}
          <div style="margin-top:8px;color:var(--ink-3)">蓝=块A 绿=块B</div>
        </div>
      </div>`);
      out("online", stepIdx === 3 ? `在线 softmax 与全局结果一致到 5 位小数。FlashAttention 把这个恒等式用在 T×T 打分上：S/P 永远只在寄存器小块里，HBM 只有 Q/K/V/O。` : `点「下一步」看块 B 如何用 α=e^(m_old-m_new) 重缩放旧贡献。`);
      $("#on-prev").disabled = stepIdx === 0;
      $("#on-next").disabled = stepIdx === 3;
    };
    $("#on-next").onclick = () => { if (stepIdx < 3) { stepIdx++; draw(); } };
    $("#on-prev").onclick = () => { if (stepIdx > 0) { stepIdx--; draw(); } };
    $("#on-reset").onclick = () => { stepIdx = 0; draw(); };
    draw();
  }

  window.__initLabs = function () { initQK(); initMask(); initOnline(); };
})();