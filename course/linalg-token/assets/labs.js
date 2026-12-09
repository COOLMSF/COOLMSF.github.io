/* 课程 1 · 五个交互实验台（纯原生 JS + SVG，无依赖） */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (x, n = 3) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);

  function ctl(id, html) { const el = $("#ctl-" + id); if (el) el.innerHTML = html; }
  function body(id, html) { const el = $("#body-" + id); if (el) el.innerHTML = html; }
  function out(id, html) { const el = $("#out-" + id); if (el) el.innerHTML = html; }

  /* ---------------- 1. 点积实验室 ---------------- */
  function initDot() {
    if (!$("#lab-dot")) return;
    let a1 = 1, a2 = 0.4, b1 = 0.7, b2 = 0.9;
    ctl("dot", `
      <label>a₁ <input type="range" id="d-a1" min="-2" max="2" step="0.1" value="${a1}"><span class="val" id="d-a1v">${a1}</span></label>
      <label>a₂ <input type="range" id="d-a2" min="-2" max="2" step="0.1" value="${a2}"><span class="val" id="d-a2v">${a2}</span></label>
      <label>b₁ <input type="range" id="d-b1" min="-2" max="2" step="0.1" value="${b1}"><span class="val" id="d-b1v">${b1}</span></label>
      <label>b₂ <input type="range" id="d-b2" min="-2" max="2" step="0.1" value="${b2}"><span class="val" id="d-b2v">${b2}</span></label>`);
    const draw = () => {
      const dot = a1 * b1 + a2 * b2;
      const na = Math.hypot(a1, a2), nb = Math.hypot(b1, b2);
      const cos = na && nb ? dot / (na * nb) : 0;
      const ang = Math.acos(Math.max(-1, Math.min(1, cos))) * 180 / Math.PI;
      const S = 70, cx = 190, cy = 150;
      const ax = cx + a1 * S, ay = cy - a2 * S, bx = cx + b1 * S, by = cy - b2 * S;
      body("dot", `
      <svg viewBox="0 0 560 300">
        <defs><marker id="dha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        <marker id="dhb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--ok)"/></marker></defs>
        ${[-2,-1,1,2].map(i=>`<line x1="${cx+i*S}" y1="10" x2="${cx+i*S}" y2="290" stroke="var(--line)" stroke-width="0.6"/><line x1="20" y1="${cy+i*S}" x2="360" y2="${cy+i*S}" stroke="var(--line)" stroke-width="0.6"/>`).join("")}
        <line x1="20" y1="${cy}" x2="360" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="10" x2="${cx}" y2="290" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="${cy}" x2="${ax}" y2="${ay}" stroke="var(--accent)" stroke-width="2.4" marker-end="url(#dha)"/>
        <line x1="${cx}" y1="${cy}" x2="${bx}" y2="${by}" stroke="var(--ok)" stroke-width="2.4" marker-end="url(#dhb)"/>
        <text x="${ax+6}" y="${ay-6}" fill="var(--accent-ink)" font-size="13" font-weight="700">a=(${fmt(a1,1)}, ${fmt(a2,1)})</text>
        <text x="${bx+6}" y="${by+14}" fill="var(--ok)" font-size="13" font-weight="700">b=(${fmt(b1,1)}, ${fmt(b2,1)})</text>
        <text x="390" y="60" fill="var(--ink)" font-size="14" font-weight="700">a·b = a₁b₁ + a₂b₂</text>
        <text x="390" y="86" fill="var(--ink-2)" font-size="12.5" font-family="var(--mono)">= ${fmt(a1,1)}×${fmt(b1,1)} + ${fmt(a2,1)}×${fmt(b2,1)}</text>
        <text x="390" y="112" fill="var(--accent-ink)" font-size="17" font-weight="700" font-family="var(--mono)">= ${fmt(dot)}</text>
        <text x="390" y="150" fill="var(--ink-2)" font-size="12.5">夹角 θ = ${fmt(ang,1)}°</text>
        <text x="390" y="174" fill="var(--ink-2)" font-size="12.5">cos θ = ${fmt(cos)}</text>
        <text x="390" y="198" fill="var(--ink-2)" font-size="12.5">|a|·|b|·cos θ = ${fmt(na*nb*cos)}</text>
        <text x="390" y="236" fill="var(--ink-3)" font-size="11.5">${Math.abs(ang-90)<3?"≈垂直：点积≈0，语义「无关」":cos>0.7?"方向相近：点积大，语义「相关」":cos<-0.3?"方向相反：点积为负":"夹角中等"}</text>
      </svg>`);
      out("dot", `点积 <b>${fmt(dot)}</b> = |a||b|cosθ = ${fmt(na,2)}×${fmt(nb,2)}×${fmt(cos,3)}。注意力打分就是这个数：方向越一致分越高。试着把 b 拖到与 a 垂直——点积归零。`);
    };
    ["a1","a2","b1","b2"].forEach(k => {
      $("#d-"+k).oninput = (e) => {
        const v = parseFloat(e.target.value);
        if (k==="a1") a1=v; if (k==="a2") a2=v; if (k==="b1") b1=v; if (k==="b2") b2=v;
        $("#d-"+k+"v").textContent = v.toFixed(1);
        draw();
      };
    });
    draw();
  }

  /* ---------------- 2. GEMM 实验室 ---------------- */
  function initMatmul() {
    if (!$("#lab-matmul")) return;
    const A = [[1,2,0,1],[3,1,2,0],[0,1,1,2]];
    const B = [[2,0,1],[1,3,0],[0,1,2],[1,0,1]];
    let sel = [0, 0];
    const C = A.map(r => B[0].map((_, j) => r.reduce((s, v, t) => s + v * B[t][j], 0)));
    ctl("matmul", `<span style="font-size:12.4px;color:var(--ink-2)">点击结果矩阵 C 的任意格子，看它是怎么由「A 的一行 · B 的一列」算出来的。</span>`);
    const mat = (M, name, hlRow, hlCol) => `<div><table class="mat">${M.map((r, i) =>
      `<tr>${r.map((v, j) => `<td class="${i === hlRow ? "hl" : ""} ${j === hlCol && hlCol >= 0 && name === "B" ? "hl" : ""} ${v === 0 ? "zero" : ""}">${v}</td>`).join("")}</tr>`).join("")}</table><div class="mat-cap">${name}</div></div>`;
    const draw = () => {
      const [i, j] = sel;
      const terms = A[i].map((v, t) => `${v}×${B[t][j]}`);
      body("matmul", `
      <div class="mgrid">
        ${mat(A, "A (3×4)", i, -1)}
        <div style="align-self:center;font-size:20px;color:var(--ink-3)">×</div>
        ${mat(B, "B (4×3)", -1, j)}
        <div style="align-self:center;font-size:20px;color:var(--ink-3)">=</div>
        <div><table class="mat">${C.map((r, ri) => `<tr>${r.map((v, cj) =>
          `<td data-i="${ri}" data-j="${cj}" style="cursor:pointer" class="${ri === i && cj === j ? "hl" : ""}">${v}</td>`).join("")}</tr>`).join("")}</table><div class="mat-cap">C (3×3) · 点格子</div></div>
      </div>
      <div class="eq">C[${i}][${j}] = A 第${i}行 · B 第${j}列 = ${terms.join(" + ")} = <b style="color:var(--accent-ink)">${C[i][j]}</b> <span class="cm">// 4 次乘法 + 3 次加法 = 一次 4 维点积</span></div>`);
      $("#body-matmul").querySelectorAll("td[data-i]").forEach(td => {
        td.onclick = () => { sel = [+td.dataset.i, +td.dataset.j]; draw(); };
      });
      out("matmul", `整个 C 需要 3×3=9 次点积，共 3×3×4×2=72 FLOPs。放大到 nanoGPT：c_attn 是 (B·T)×768×2304×2 FLOPs——同一件事，只是行数多了几千倍。`);
    };
    draw();
  }

  /* ---------------- 3. 查表演示 ---------------- */
  function initEmbed() {
    if (!$("#lab-embed")) return;
    const W = [
      [0.2,0.9,0.1,0.4],[0.8,0.1,0.6,0.2],[0.5,0.5,0.9,0.1],[0.1,0.7,0.3,0.8],
      [0.9,0.2,0.4,0.6],[0.3,0.8,0.2,0.5],[0.6,0.3,0.8,0.3],[0.4,0.6,0.5,0.9]];
    const words = ["The","cat","sat","on","the","mat","dog","run"];
    let idx = 1;
    ctl("embed", `<label>token id <input type="range" id="e-idx" min="0" max="7" step="1" value="${idx}"><span class="val" id="e-idxv">${idx} (${words[idx]})</span></label>`);
    const draw = () => {
      const onehot = W.map((_, i) => i === idx ? 1 : 0);
      body("embed", `
      <div class="mgrid">
        <div><table class="mat">${onehot.map((v, i) => `<tr><td class="${v ? "hl" : "zero"}">${v}</td></tr>`).join("")}</table><div class="mat-cap">one-hot (8×1)</div></div>
        <div style="align-self:center;font-size:20px;color:var(--ink-3)">×</div>
        <div><table class="mat">${W.map((r, i) => `<tr>${r.map(v => `<td class="${i === idx ? "hl" : ""}">${v.toFixed(1)}</td>`).join("")}<td style="border:0;background:none;color:var(--ink-3);font-size:10px">${words[i]}${i === idx ? " ←" : ""}</td></tr>`).join("")}</table><div class="mat-cap">W_e (8×4) · 迷你词表</div></div>
        <div style="align-self:center;font-size:20px;color:var(--ink-3)">=</div>
        <div><table class="mat"><tr>${W[idx].map(v => `<td class="hl">${v.toFixed(1)}</td>`).join("")}</tr></table><div class="mat-cap">取出的行 (1×4)</div></div>
      </div>
      <div class="eq">实现上不做这次乘法：<code>W_e[${idx}]</code> 直接 memcpy 一行，O(1)。one-hot 乘矩阵只是数学等价解释。<span class="cm">// nanoGPT: wte(idx)，50304 行 768 列</span></div>`);
      out("embed", `id=${idx}（"${words[idx]}"）→ 第 ${idx} 行 [${W[idx].map(v=>v.toFixed(1)).join(", ")}]。出口处 lm_head 用<b>同一张表的转置</b>：768 维向量与每行点积 = 与每个词画像的相似度。`);
    };
    $("#e-idx").oninput = (e) => { idx = +e.target.value; $("#e-idxv").textContent = `${idx} (${words[idx]})`; draw(); };
    draw();
  }

  /* ---------------- 4. Softmax 实验室 ---------------- */
  function initSoftmax() {
    if (!$("#lab-softmax")) return;
    const base = [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865];
    const labels = ["Your","journey","starts","with","one","step"];
    let T = 1.0, amp = 1;
    ctl("softmax", `
      <label>温度 T <input type="range" id="s-t" min="0.2" max="5" step="0.1" value="${T}"><span class="val" id="s-tv">${T.toFixed(1)}</span></label>
      <label>分数放大 <input type="range" id="s-amp" min="1" max="60" step="1" value="${amp}"><span class="val" id="s-ampv">×${amp}</span></label>`);
    const sm = (xs) => { const m = Math.max(...xs); const e = xs.map(x => Math.exp(x - m)); const s = e.reduce((a, b) => a + b, 0); return e.map(v => v / s); };
    const draw = () => {
      const scores = base.map(v => v * amp / T);
      const p = sm(scores);
      const naiveExp = base.map(v => Math.exp(v * amp));
      const overflow = naiveExp.some(v => !isFinite(v) || v > 3.4e38);
      const bars = p.map((v, i) => `<div class="bar-row"><span class="bl">${labels[i]}</span><div class="bar" style="width:${v * 260}px;${i === 1 ? "background:var(--ok)" : ""}"></div><span class="bv">${(v * 100).toFixed(2)}%</span></div>`).join("");
      body("softmax", `
      <div style="display:flex;gap:20px;flex-wrap:wrap">
        <div style="flex:1;min-width:260px">${bars}</div>
        <div style="flex:1;min-width:240px;font-size:12.5px;color:var(--ink-2)">
          <div class="eq" style="white-space:normal">softmax(x/T)ᵢ = e^(xᵢ/T) / Σ e^(xⱼ/T)<br><span class="cm">稳定版：先减 max(x/T) 再 exp（恒等变形）</span></div>
          <p>最大概率：<b style="color:var(--accent-ink)">${(Math.max(...p) * 100).toFixed(2)}%</b>（${labels[p.indexOf(Math.max(...p))]}）</p>
          <p>概率和：${p.reduce((a, b) => a + b, 0).toFixed(6)}</p>
          <p>naive 版 e^(x×${amp})：${overflow ? '<b style="color:var(--bad)">溢出 inf！</b>float32 上限 ≈3.4e38，e^89 即 inf' : '尚未溢出（最大 e^' + fmt(Math.max(...base) * amp, 1) + '）'}</p>
          <p style="color:var(--ink-3)">T→0.2 分布趋近 argmax（确定）；T→5 趋近均匀（随机）。注意力里 T=√d_k=8。</p>
        </div>
      </div>`);
      out("softmax", `温度 T=${T.toFixed(1)}，分数放大 ×${amp}。${overflow ? "naive 版已溢出而稳定版（减最大值）完全正常——这就是 torch.softmax 内部做的事。" : "把「分数放大」拉到 30 以上，看 naive 版溢出。"} 缩放 ÷√d_k 本质就是设温度。`);
    };
    $("#s-t").oninput = (e) => { T = +e.target.value; $("#s-tv").textContent = T.toFixed(1); draw(); };
    $("#s-amp").oninput = (e) => { amp = +e.target.value; $("#s-ampv").textContent = "×" + amp; draw(); };
    draw();
  }

  /* ---------------- 5. 形状对账器 ---------------- */
  function initShape() {
    if (!$("#lab-shape")) return;
    let B = 2, T = 4, H = 4, D = 16;
    const stepsDef = () => {
      const hd = D / H;
      return [
        ["输入 x", [B, T, D], "—"],
        ["c_attn GEMM", [B, T, 3 * D], `内维 ${D} 相等`],
        ["split ×3", [B, T, D], `${3 * D}=3×${D}，视图零拷贝`],
        ["view 拆头", [B, T, H, hd], `${D}=${H}×${hd} 总数守恒`],
        ["transpose(1,2)", [B, H, T, hd], "头进批量维"],
        ["q@k^T 打分", [B, H, T, T], `内维 ${hd} 相等`],
        ["att@v 聚合", [B, H, T, hd], `内维 ${T} 相等`],
        ["transpose+contiguous", [B, T, H, hd], "真拷贝一次"],
        ["view 合头", [B, T, D], `${H}×${hd}=${D}`],
        ["c_proj", [B, T, D], `方阵 ${D}×${D}`],
      ];
    };
    ctl("shape", `
      <label>B <input type="range" id="sh-b" min="1" max="4" step="1" value="${B}"><span class="val" id="sh-bv">${B}</span></label>
      <label>T <input type="range" id="sh-t" min="2" max="8" step="1" value="${T}"><span class="val" id="sh-tv">${T}</span></label>
      <label>n_head <input type="range" id="sh-h" min="1" max="8" step="1" value="${H}"><span class="val" id="sh-hv">${H}</span></label>
      <span style="font-size:12px;color:var(--ink-3)">n_embd=${D}（固定）</span>`);
    const draw = () => {
      const valid = D % H === 0;
      if (!valid) {
        body("shape", `<div class="empty">n_embd=${D} 不能被 n_head=${H} 整除 → nanoGPT 的 assert 会直接崩溃（model.py:33）。这就是形状代数的硬约束。</div>`);
        out("shape", `整除约束：n_embd % n_head == 0。试试 H=3 或 5 看「崩溃」。`);
        return;
      }
      const rows = stepsDef().map(([name, shape, rule], i) => {
        const total = shape.reduce((a, b) => a * b, 1);
        return `<tr><td>${i + 1}. ${name}</td><td style="font-family:var(--mono);color:var(--accent-ink)">(${shape.join(", ")})</td><td style="font-family:var(--mono)">${total.toLocaleString()}</td><td style="font-size:12px;color:var(--ink-2)">${rule}</td></tr>`;
      }).join("");
      body("shape", `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>步骤</th><th>形状</th><th>元素总数</th><th>规则依据</th></tr></thead><tbody>${rows}</tbody></table></div>`);
      out("shape", `B=${B}, T=${T}, n_head=${H}, head_dim=${D / H}。注意元素总数：split/view/transpose 全程守恒（${(B * T * D).toLocaleString()}），只有 c_attn 升 3 倍、打分升 T/${D / H} 倍——GEMM 才改变总量，reshape 永远不。`);
    };
    [["b", v => B = v], ["t", v => T = v], ["h", v => H = v]].forEach(([k, set]) => {
      $("#sh-" + k).oninput = (e) => { set(+e.target.value); $("#sh-" + k + "v").textContent = e.target.value; draw(); };
    });
    draw();
  }

  window.__initLabs = function () {
    initDot(); initMatmul(); initEmbed(); initSoftmax(); initShape();
  };
})();