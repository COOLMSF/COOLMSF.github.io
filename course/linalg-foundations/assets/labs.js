/* 第 0 课 · 五个交互实验台（纯原生 JS + SVG，无依赖）
   数值与 scan.py 复算一致：simple-ctx A/B 从源码解析 */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (x, n = 2) => (Math.abs(x) < 1e-12 ? 0 : x).toFixed(n);

  function ctl(id, html) { const el = $("#ctl-" + id); if (el) el.innerHTML = html; }
  function body(id, html) { const el = $("#body-" + id); if (el) el.innerHTML = html; }
  function out(id, html) { const el = $("#out-" + id); if (el) el.innerHTML = html; }

  /* ---------------- 1. 变换实验台 ---------------- */
  function initTransform() {
    if (!$("#lab-transform")) return;
    let a = 1.5, b = 0.5, c = 0.5, d = 1.0;
    ctl("transform", `
      <label>a <input type="range" id="tf-a" min="-2" max="2" step="0.1" value="${a}"><span class="val" id="tf-av">${a}</span></label>
      <label>b <input type="range" id="tf-b" min="-2" max="2" step="0.1" value="${b}"><span class="val" id="tf-bv">${b}</span></label>
      <label>c <input type="range" id="tf-c" min="-2" max="2" step="0.1" value="${c}"><span class="val" id="tf-cv">${c}</span></label>
      <label>d <input type="range" id="tf-d" min="-2" max="2" step="0.1" value="${d}"><span class="val" id="tf-dv">${d}</span></label>
      <button class="btn" id="tf-rot">旋转 45°</button>
      <button class="btn" id="tf-shear">剪切</button>
      <button class="btn" id="tf-flat">压扁(det=0)</button>`);
    const S = 52, cx = 130, cy = 150, cx2 = 430;
    const grid = (ox) => [-2, -1, 1, 2].map(i =>
      `<line x1="${ox + i * S}" y1="20" x2="${ox + i * S}" y2="280" stroke="var(--line)" stroke-width="0.6"/>
       <line x1="${ox - 120}" y1="${cy + i * S}" x2="${ox + 120}" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.6"/>`).join("");
    const draw = () => {
      const T = (x, y) => [a * x + b * y, c * x + d * y];
      const det = a * d - b * c;
      const sq = [[0, 0], [1, 0], [1, 1], [0, 1]];
      const sq2 = sq.map(([x, y]) => T(x, y));
      const poly = (pts, ox) => pts.map(([x, y]) => `${ox + x * S},${cy - y * S}`).join(" ");
      const e1 = T(1, 0), e2 = T(0, 1);
      // 变换后的网格线（原网格的像）
      let tgrid = "";
      for (let i = -2; i <= 2; i++) {
        const p1 = T(i, -2), p2 = T(i, 2), p3 = T(-2, i), p4 = T(2, i);
        tgrid += `<line x1="${cx2 + p1[0] * S}" y1="${cy - p1[1] * S}" x2="${cx2 + p2[0] * S}" y2="${cy - p2[1] * S}" stroke="var(--line-2)" stroke-width="0.7"/>
                  <line x1="${cx2 + p3[0] * S}" y1="${cy - p3[1] * S}" x2="${cx2 + p4[0] * S}" y2="${cy - p4[1] * S}" stroke="var(--line-2)" stroke-width="0.7"/>`;
      }
      body("transform", `
      <svg viewBox="0 0 560 300">
        <defs><marker id="tfa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker>
        <marker id="tfb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--ok)"/></marker></defs>
        ${grid(cx)}${grid(cx2)}
        <text x="${cx}" y="14" text-anchor="middle" font-size="12" fill="var(--ink-3)">变换前</text>
        <text x="${cx2}" y="14" text-anchor="middle" font-size="12" fill="var(--ink-3)">变换后（整个平面）</text>
        <polygon points="${poly(sq, cx)}" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.4"/>
        ${tgrid}
        <polygon points="${poly(sq2, cx2)}" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.6"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + S}" y2="${cy}" stroke="var(--accent)" stroke-width="2.4" marker-end="url(#tfa)"/>
        <line x1="${cx}" y1="${cy}" x2="${cx}" y2="${cy - S}" stroke="var(--ok)" stroke-width="2.4" marker-end="url(#tfb)"/>
        <line x1="${cx2}" y1="${cy}" x2="${cx2 + e1[0] * S}" y2="${cy - e1[1] * S}" stroke="var(--accent)" stroke-width="2.4" marker-end="url(#tfa)"/>
        <line x1="${cx2}" y1="${cy}" x2="${cx2 + e2[0] * S}" y2="${cy - e2[1] * S}" stroke="var(--ok)" stroke-width="2.4" marker-end="url(#tfb)"/>
        <text x="${cx + S + 4}" y="${cy + 14}" font-size="12" fill="var(--accent-ink)">e₁</text>
        <text x="${cx + 6}" y="${cy - S - 4}" font-size="12" fill="var(--ok)">e₂</text>
        <text x="${cx2 + e1[0] * S + 4}" y="${cy - e1[1] * S}" font-size="11.5" fill="var(--accent-ink)">(${fmt(a, 1)},${fmt(c, 1)})</text>
        <text x="${cx2 + e2[0] * S + 4}" y="${cy - e2[1] * S}" font-size="11.5" fill="var(--ok)">(${fmt(b, 1)},${fmt(d, 1)})</text>
        <text x="280" y="292" text-anchor="middle" font-size="13" font-weight="700" fill="${Math.abs(det) < 0.05 ? "var(--bad)" : "var(--ink)"}">det = ${fmt(det)} ${Math.abs(det) < 0.05 ? "→ 压扁！不可逆" : "· 面积 ×" + fmt(Math.abs(det))}</text>
      </svg>`);
      out("transform", `矩阵两列就是 e₁ e₂ 的新去处：<b>第一列 (${fmt(a, 1)}, ${fmt(c, 1)})，第二列 (${fmt(b, 1)}, ${fmt(d, 1)})</b>。整个平面的网格跟着基向量走——这就是「矩阵=变换」。试试「压扁」按钮：两列共线，det=0，平面被压成一条线。`);
    };
    [["a", v => a = v], ["b", v => b = v], ["c", v => c = v], ["d", v => d = v]].forEach(([k, set]) => {
      $("#tf-" + k).oninput = (e) => { set(+e.target.value); $("#tf-" + k + "v").textContent = (+e.target.value).toFixed(1); draw(); };
    });
    const setAll = (na, nb, nc, nd) => {
      a = na; b = nb; c = nc; d = nd;
      [["a", a], ["b", b], ["c", c], ["d", d]].forEach(([k, v]) => { $("#tf-" + k).value = v; $("#tf-" + k + "v").textContent = v.toFixed(1); });
      draw();
    };
    $("#tf-rot").onclick = () => setAll(0.7, -0.7, 0.7, 0.7);
    $("#tf-shear").onclick = () => setAll(1, 1, 0, 1);
    $("#tf-flat").onclick = () => setAll(1, 2, 0.5, 1);
    draw();
  }

  /* ---------------- 2. 换基实验台 ---------------- */
  function initBasis() {
    if (!$("#lab-basis")) return;
    let vx = 1.6, vy = 1.0, ang = 45;
    ctl("basis", `
      <label>v₁ <input type="range" id="bs-x" min="-2" max="2" step="0.1" value="${vx}"><span class="val" id="bs-xv">${vx}</span></label>
      <label>v₂ <input type="range" id="bs-y" min="-2" max="2" step="0.1" value="${vy}"><span class="val" id="bs-yv">${vy}</span></label>
      <label>新基旋转 <input type="range" id="bs-a" min="0" max="90" step="5" value="${ang}"><span class="val" id="bs-av">${ang}°</span></label>`);
    const S = 60, cx = 190, cy = 160;
    const draw = () => {
      const th = ang * Math.PI / 180;
      const b1 = [Math.cos(th), Math.sin(th)], b2 = [-Math.sin(th), Math.cos(th)];
      // 新坐标：正交基 → 点积即坐标
      const u = vx * b1[0] + vy * b1[1], w = vx * b2[0] + vy * b2[1];
      body("basis", `
      <svg viewBox="0 0 560 320">
        <defs><marker id="bsv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--warn)"/></marker>
        <marker id="bsb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--infer)"/></marker></defs>
        ${[-2, -1, 1, 2].map(i => `<line x1="${cx + i * S}" y1="20" x2="${cx + i * S}" y2="300" stroke="var(--line)" stroke-width="0.6"/><line x1="30" y1="${cy + i * S}" x2="350" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.6"/>`).join("")}
        <line x1="30" y1="${cy}" x2="350" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="20" x2="${cx}" y2="300" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + b1[0] * S}" y2="${cy - b1[1] * S}" stroke="var(--infer)" stroke-width="2" marker-end="url(#bsb)" stroke-dasharray="5 3"/>
        <line x1="${cx}" y1="${cy}" x2="${cx + b2[0] * S}" y2="${cy - b2[1] * S}" stroke="var(--infer)" stroke-width="2" marker-end="url(#bsb)" stroke-dasharray="5 3"/>
        <text x="${cx + b1[0] * S + 6}" y="${cy - b1[1] * S}" font-size="12" fill="var(--infer)">b₁</text>
        <text x="${cx + b2[0] * S + 6}" y="${cy - b2[1] * S}" font-size="12" fill="var(--infer)">b₂</text>
        <line x1="${cx}" y1="${cy}" x2="${cx + vx * S}" y2="${cy - vy * S}" stroke="var(--warn)" stroke-width="2.6" marker-end="url(#bsv)"/>
        <text x="${cx + vx * S + 6}" y="${cy - vy * S - 6}" font-size="13" font-weight="700" fill="var(--warn)">v（箭头没动）</text>
        <text x="385" y="70" font-size="14" font-weight="700" fill="var(--ink)">标准基坐标</text>
        <text x="385" y="96" font-size="15" font-family="var(--mono)" fill="var(--accent-ink)">(${fmt(vx, 1)}, ${fmt(vy, 1)})</text>
        <text x="385" y="140" font-size="14" font-weight="700" fill="var(--ink)">新基坐标（旋转 ${ang}°）</text>
        <text x="385" y="166" font-size="15" font-family="var(--mono)" fill="var(--infer)">(${fmt(u)}, ${fmt(w)})</text>
        <text x="385" y="210" font-size="12" fill="var(--ink-2)">验证：u·b₁ + w·b₂</text>
        <text x="385" y="232" font-size="12" font-family="var(--mono)" fill="var(--ink-2)">= (${fmt(u * b1[0] + w * b2[0])}, ${fmt(u * b1[1] + w * b2[1])})</text>
        <text x="385" y="270" font-size="11.5" fill="var(--ink-3)">同一支箭头，两套读数。</text>
        <text x="385" y="288" font-size="11.5" fill="var(--ink-3)">数据不动，「尺子」动。</text>
      </svg>`);
      out("basis", `箭头 v 在内存里就是 (${fmt(vx, 1)}, ${fmt(vy, 1)}) 两个 float。换基后读数是 (${fmt(u)}, ${fmt(w)})——<b>变的只是解释方式</b>。ggml 的 view/transpose 是同一思想：data 不动，ne/nb 动。`);
    };
    [["x", v => vx = v, 1], ["y", v => vy = v, 1], ["a", v => ang = v, 0]].forEach(([k, set, dec]) => {
      $("#bs-" + k).oninput = (e) => { set(+e.target.value); $("#bs-" + k + "v").textContent = dec ? (+e.target.value).toFixed(1) : e.target.value + "°"; draw(); };
    });
    draw();
  }

  /* ---------------- 3. 行列式实验台 ---------------- */
  function initDet() {
    if (!$("#lab-det")) return;
    let a = 2, b = 1, c = 1, d = 3;
    ctl("det", `
      <label>a <input type="range" id="dt-a" min="-3" max="3" step="0.1" value="${a}"><span class="val" id="dt-av">${a}</span></label>
      <label>b <input type="range" id="dt-b" min="-3" max="3" step="0.1" value="${b}"><span class="val" id="dt-bv">${b}</span></label>
      <label>c <input type="range" id="dt-c" min="-3" max="3" step="0.1" value="${c}"><span class="val" id="dt-cv">${c}</span></label>
      <label>d <input type="range" id="dt-d" min="-3" max="3" step="0.1" value="${d}"><span class="val" id="dt-dv">${d}</span></label>
      <button class="btn" id="dt-singular">共线(det=0)</button>
      <button class="btn" id="dt-flip">翻转(det&lt;0)</button>`);
    const S = 42, cx = 170, cy = 200;
    const draw = () => {
      const det = a * d - b * c;
      const pts = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([x, y]) => [a * x + b * y, c * x + d * y]);
      const poly = pts.map(([x, y]) => `${cx + x * S},${cy - y * S}`).join(" ");
      const dead = Math.abs(det) < 0.05;
      body("det", `
      <svg viewBox="0 0 560 300">
        ${[-3, -2, -1, 1, 2, 3].map(i => `<line x1="${cx + i * S}" y1="10" x2="${cx + i * S}" y2="290" stroke="var(--line)" stroke-width="0.5"/><line x1="20" y1="${cy + i * S}" x2="330" y2="${cy + i * S}" stroke="var(--line)" stroke-width="0.5"/>`).join("")}
        <line x1="20" y1="${cy}" x2="330" y2="${cy}" stroke="var(--line-2)"/>
        <line x1="${cx}" y1="10" x2="${cx}" y2="290" stroke="var(--line-2)"/>
        <rect x="${cx}" y="${cy - S}" width="${S}" height="${S}" fill="none" stroke="var(--ink-3)" stroke-dasharray="4 3" stroke-width="1"/>
        <text x="${cx + S / 2}" y="${cy - S - 6}" text-anchor="middle" font-size="11" fill="var(--ink-3)">原面积 1</text>
        <polygon points="${poly}" fill="${dead ? "var(--bad-soft)" : det < 0 ? "var(--warn-soft)" : "var(--ok-soft)"}" stroke="${dead ? "var(--bad)" : det < 0 ? "var(--warn)" : "var(--ok)"}" stroke-width="2"/>
        <text x="370" y="60" font-size="14" font-weight="700" fill="var(--ink)">det = ad − bc</text>
        <text x="370" y="88" font-size="13" font-family="var(--mono)" fill="var(--ink-2)">= ${fmt(a, 1)}×${fmt(d, 1)} − ${fmt(b, 1)}×${fmt(c, 1)}</text>
        <text x="370" y="122" font-size="22" font-weight="700" font-family="var(--mono)" fill="${dead ? "var(--bad)" : det < 0 ? "var(--warn)" : "var(--ok)"}">${fmt(det)}</text>
        <text x="370" y="160" font-size="12.5" fill="var(--ink-2)">面积缩放 |det| = ${fmt(Math.abs(det))}</text>
        <text x="370" y="184" font-size="12.5" fill="var(--ink-2)">定向：${det > 0.05 ? "保持（逆时针）" : det < -0.05 ? "翻转（镜面）" : "压扁"}</text>
        <text x="370" y="222" font-size="12.5" font-weight="700" fill="${dead ? "var(--bad)" : "var(--ok)"}">${dead ? "不可逆：信息丢了" : "可逆：能解 Ax=b"}</text>
        <text x="370" y="252" font-size="11.5" fill="var(--ink-3)">ggml 的 solve_tri 在对角元=0 时</text>
        <text x="370" y="270" font-size="11.5" fill="var(--ink-3)">直接 assert——同一件事的代码版。</text>
      </svg>`);
      out("det", dead
        ? `两列共线 → 平行四边形压成线段，面积 0。<b>det=0 的变换不可逆</b>：无穷多个输入映到同一个输出，Ax=b 没有唯一解。`
        : `单位正方形 → 面积 ${fmt(Math.abs(det))} 的平行四边形${det < 0 ? "（定向翻转，det 为负）" : ""}。解方程课里「主元乘积=det」就是这台压面机的逐轴分解。`);
    };
    [["a", v => a = v], ["b", v => b = v], ["c", v => c = v], ["d", v => d = v]].forEach(([k, set]) => {
      $("#dt-" + k).oninput = (e) => { set(+e.target.value); $("#dt-" + k + "v").textContent = (+e.target.value).toFixed(1); draw(); };
    });
    const setAll = (na, nb, nc, nd) => {
      a = na; b = nb; c = nc; d = nd;
      [["a", a], ["b", b], ["c", c], ["d", d]].forEach(([k, v]) => { $("#dt-" + k).value = v; $("#dt-" + k + "v").textContent = v.toFixed(1); });
      draw();
    };
    $("#dt-singular").onclick = () => setAll(1, 2, 0.5, 1);
    $("#dt-flip").onclick = () => setAll(0, 1, 1, 0);
    draw();
  }

  /* ---------------- 4. stride 实验台 ---------------- */
  function initStride() {
    if (!$("#lab-stride")) return;
    // 16 个 float 的教学内存条（教学数值）
    const mem = Array.from({ length: 16 }, (_, i) => i + 1);
    let mode = "2x8", sel = -1;
    ctl("stride", `
      <div class="seg" id="st-mode">
        <button data-m="2x8" class="on">ne={8,2}（2 行 8 列）</button>
        <button data-m="8x2">ne={2,8}（8 行 2 列）</button>
        <button data-m="T">8×2 的转置视图</button>
      </div>`);
    const draw = () => {
      const layouts = {
        "2x8": { ne: [8, 2], nb: [4, 32], rows: 2, cols: 8, note: "连续：nb[1]=4×8=32" },
        "8x2": { ne: [2, 8], nb: [4, 8], rows: 8, cols: 2, note: "连续：nb[1]=4×2=8" },
        "T": { ne: [8, 2], nb: [8, 4], rows: 2, cols: 8, note: "转置视图：nb[0]=8≠4，行内不连续！data 没动" },
      };
      const L = layouts[mode];
      const cells = mem.map((v, i) =>
        `<div class="mem-cell ${sel === i ? "sel" : ""}" data-i="${i}" style="display:inline-flex;flex-direction:column;align-items:center;justify-content:center;width:44px;height:44px;margin:2px;border:1.5px solid ${sel === i ? "var(--accent)" : "var(--line-2)"};border-radius:7px;background:${sel === i ? "var(--accent-soft)" : "var(--panel)"};cursor:pointer;font-family:var(--mono)">
          <b style="font-size:14px">${v}</b><span style="font-size:9px;color:var(--ink-3)">+${i * 4}B</span></div>`).join("");
      let grid = "";
      for (let r = 0; r < L.rows; r++) {
        grid += "<tr>";
        for (let c = 0; c < L.cols; c++) {
          // 元素 (r,c) 的字节地址 = r*nb[1] + c*nb[0]
          const byteOff = r * L.nb[1] + c * L.nb[0];
          const idx = byteOff / 4;
          const ok = Number.isInteger(idx) && idx >= 0 && idx < 16;
          grid += `<td style="border:1px solid var(--line);padding:6px 10px;text-align:center;font-family:var(--mono);font-size:13px;background:${ok && sel === idx ? "var(--accent-soft)" : "transparent"}">${ok ? mem[idx] : "?"}<div style="font-size:9px;color:var(--ink-3)">+${byteOff}B</div></td>`;
        }
        grid += "</tr>";
      }
      body("stride", `
        <div style="margin:8px 0"><b style="font-size:12.5px">内存条（16 个 float，64 字节，从未变过）</b><div style="margin-top:6px">${cells}</div></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th colspan="${L.cols}">按 ne={${L.ne.join(",")}} nb={${L.nb.join(",")}} 读出的「矩阵」 · ${L.note}</th></tr></thead><tbody>${grid}</tbody></table></div>`);
      const addr = sel >= 0 ? `选中 mem[${sel}]（字节 +${sel * 4}）。` : "点内存格子或看每格下方的字节偏移。";
      out("stride", `${addr}三种读法共享同一段内存——<b>「矩阵」只是 ne/nb 强加给 float 流的解释</b>。转置视图那行 nb[0]=8：走一「列」要跳 8 字节，因为原来的行变成了现在的列。地址公式：addr = data + j×nb[1] + i×nb[0]。`);
      document.querySelectorAll("#body-stride .mem-cell").forEach(el => {
        el.onclick = () => { sel = +el.dataset.i; draw(); };
      });
    };
    $("#st-mode").onclick = (e) => {
      const b = e.target.closest("button"); if (!b) return;
      mode = b.dataset.m;
      document.querySelectorAll("#st-mode button").forEach(x => x.classList.toggle("on", x === b));
      draw();
    };
    draw();
  }

  /* ---------------- 5. GEMM 实验台（simple-ctx 原题） ---------------- */
  function initGemm() {
    if (!$("#lab-gemm")) return;
    // A/B 来自 data.js 的 gemmLab（scan.py 从 simple-ctx.cpp 源码解析）
    const A = window.__COURSE_DATA__.gemmLab.A;
    const B = window.__COURSE_DATA__.gemmLab.B;
    let selR = 0, selC = 0;
    ctl("gemm", `<span style="font-size:12.5px;color:var(--ink-2)">点结果矩阵任意一格 → 高亮参与点积的 a 行与 b 行（result = a·bᵀ）</span>`);
    const draw = () => {
      const cell = (v, r, c, hot, tag) => `<td data-r="${r}" data-c="${c}" class="gemm-cell" style="border:1px solid var(--line);padding:7px 12px;text-align:center;font-family:var(--mono);font-size:13.5px;cursor:pointer;background:${hot ? "var(--accent-soft)" : "transparent"};font-weight:${hot ? 700 : 400}">${v}</td>`;
      let aRows = "", bRows = "", cRows = "";
      A.forEach((row, j) => {
        aRows += `<tr><td style="padding:4px 8px;font-size:11px;color:var(--ink-3)">a${j}</td>` + row.map(v => `<td style="border:1px solid var(--line);padding:6px 12px;font-family:var(--mono);background:${j === selC ? "var(--ok-soft)" : "transparent"};font-weight:${j === selC ? 700 : 400}">${v}</td>`).join("") + "</tr>";
      });
      B.forEach((row, i) => {
        bRows += `<tr><td style="padding:4px 8px;font-size:11px;color:var(--ink-3)">b${i}</td>` + row.map(v => `<td style="border:1px solid var(--line);padding:6px 12px;font-family:var(--mono);background:${i === selR ? "var(--warn-soft)" : "transparent"};font-weight:${i === selR ? 700 : 400}">${v}</td>`).join("") + "</tr>";
      });
      for (let i = 0; i < 3; i++) {
        cRows += "<tr>";
        for (let j = 0; j < 4; j++) {
          const v = B[i][0] * A[j][0] + B[i][1] * A[j][1];
          cRows += cell(v, i, j, i === selR && j === selC);
        }
        cRows += "</tr>";
      }
      const dot = B[selR][0] * A[selC][0] + B[selR][1] * A[selC][1];
      body("gemm", `
      <div style="display:flex;gap:26px;flex-wrap:wrap;align-items:flex-start">
        <div><div style="font-size:12px;color:var(--ink-3);margin-bottom:4px">a（ne={2,4}，4 行）</div><table style="border-collapse:collapse">${aRows}</table></div>
        <div><div style="font-size:12px;color:var(--ink-3);margin-bottom:4px">b（ne={2,3}，3 行）</div><table style="border-collapse:collapse">${bRows}</table></div>
        <div><div style="font-size:12px;color:var(--ink-3);margin-bottom:4px">result = a·bᵀ（ne={3,4}）点格子</div><table style="border-collapse:collapse" id="gemm-c">${cRows}</table></div>
      </div>
      <div style="margin-top:12px;font-family:var(--mono);font-size:14px">
        C[${selR}][${selC}] = b${selR}·a${selC} = ${B[selR][0]}×${A[selC][0]} + ${B[selR][1]}×${A[selC][1]} = <b style="color:var(--accent-ink)">${dot}</b>
      </div>`);
      out("gemm", `每一格就是一次 <code>for(k) s+=a[k]*b[k]</code>。12 格 = 12 次点积，每次 2 乘 1 加。放大到 4096×4096：1600 万格 × 4096 乘加 ≈ 1370 亿次浮点运算——这就是「GEMM 吃掉模型 90% 算力」的算术。SIMD 一条指令算 4 个乘加（NEON），分块让行数据留在缓存里。`);
      document.querySelectorAll("#gemm-c .gemm-cell").forEach(el => {
        el.onclick = () => { selR = +el.dataset.r; selC = +el.dataset.c; draw(); };
      });
    };
    draw();
  }

  /* ---------------- 6. 零拷贝实验台 ---------------- */
  function initView() {
    if (!$("#lab-view")) return;
    // simple-ctx 的 A（scan.py 源码解析）：行主序 8 个 float
    const mem = window.__COURSE_DATA__.gemmLab.A.flat();
    let transposed = false;
    ctl("view", `
      <div class="seg" id="vw-mode">
        <button data-t="0" class="on">原视图 ne={2,4}</button>
        <button data-t="1">转置视图 ne={4,2}</button>
      </div>`);
    const draw = () => {
      const ne = transposed ? [4, 2] : [2, 4];
      const nb = transposed ? [8, 4] : [4, 8];
      const rows = ne[1], cols = ne[0];
      const cells = mem.map((v, i) =>
        `<div style="display:inline-flex;flex-direction:column;align-items:center;justify-content:center;width:46px;height:46px;margin:2px;border:1.5px solid var(--line-2);border-radius:7px;background:var(--panel);font-family:var(--mono)"><b style="font-size:14px">${v}</b><span style="font-size:9px;color:var(--ink-3)">+${i * 4}B</span></div>`).join("");
      let grid = "";
      for (let r = 0; r < rows; r++) {
        grid += "<tr>";
        for (let c = 0; c < cols; c++) {
          const byteOff = r * nb[1] + c * nb[0];
          const idx = byteOff / 4;
          grid += `<td style="border:1px solid var(--line);padding:7px 12px;text-align:center;font-family:var(--mono);font-size:13.5px">${mem[idx]}<div style="font-size:9px;color:var(--ink-3)">data+${byteOff}B</div></td>`;
        }
        grid += "</tr>";
      }
      body("view", `
        <div style="margin:8px 0"><b style="font-size:12.5px">data 指针指向的 8 个 float（两种视图完全相同）</b><div style="margin-top:6px">${cells}</div></div>
        <div style="font-family:var(--mono);font-size:13px;margin:8px 0">ne={${ne.join(",")}} · nb={${nb.join(",")}} · <b style="color:${transposed ? "var(--warn)" : "var(--ok)"}">nb[0]=${nb[0]} ${transposed ? "≠4 → 行内不连续" : "=4 → 连续"}</b></div>
        <div class="tbl-wrap"><table class="tbl"><tbody>${grid}</tbody></table></div>`);
      out("view", transposed
        ? `转置后「第 0 行」读的是 mem[0],mem[2],mem[4],mem[6]——跳着读（nb[0]=8）。<b>内存一个字节没动</b>，动的只有 ne/nb。此时把它喂给 mul_mat 的 a 位会被 assert 拒收（要求 nb00==4），要先 ggml_cont 真拷贝。`
        : `原视图：行内连续（nb[0]=4），换行跳 8 字节。点「转置视图」看同一段内存怎么被读成 4 行 2 列——这就是 transpose 的全部实现。`);
    };
    $("#vw-mode").onclick = (e) => {
      const b = e.target.closest("button"); if (!b) return;
      transposed = b.dataset.t === "1";
      document.querySelectorAll("#vw-mode button").forEach(x => x.classList.toggle("on", x === b));
      draw();
    };
    draw();
  }

  window.__initLabs = function () {
    initTransform(); initBasis(); initDet(); initStride(); initView(); initGemm();
  };
})();
