/* 轻量图表与格式化工具（零依赖，纯 SVG / HTML）。
   视觉规范：2px 线、>=8px 端点、4px 数据端圆角、细网格、文本不穿系列色。 */

(function () {
  const U = (window.U = window.U || {});

  U.uid = (() => {
    let n = 0;
    return (p = "id") => `${p}${++n}`;
  })();

  U.esc = (s) =>
    String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));

  U.cssVar = (name, fallback = "") => {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  };

  U.num = (v, digits = 0) =>
    Number(v || 0).toLocaleString("zh-CN", { maximumFractionDigits: digits, minimumFractionDigits: digits });

  U.money = (v, digits = 0) => `¥${U.num(v, digits)}`;

  U.compact = (v) => {
    const n = Number(v || 0);
    if (Math.abs(n) >= 1e8) return `${(n / 1e8).toFixed(1)}亿`;
    if (Math.abs(n) >= 1e4) return `${(n / 1e4).toFixed(1)}万`;
    return U.num(n, 0);
  };

  U.pct = (v, digits = 1) => `${(Number(v || 0) * 100).toFixed(digits)}%`;

  U.pp = (v) => {
    const x = Number(v || 0) * 100;
    return Math.abs(x) < 0.05 ? "0.0pp" : `${x > 0 ? "+" : ""}${x.toFixed(1)}pp`;
  };

  U.signed = (v, digits = 0) => `${Number(v) >= 0 ? "+" : ""}${U.num(v, digits)}`;

  U.signedMoney = (v, digits = 0) => `${Number(v) >= 0 ? "+" : "-"}¥${U.num(Math.abs(v), digits)}`;

  U.fmtValue = (v, format) => {
    if (format === "currency") return U.money(v);
    if (format === "percent") return U.pct(v);
    return U.num(v);
  };

  U.fmtDelta = (kpi) => {
    if (kpi.format === "percent") return U.pp(kpi.delta);
    if (kpi.format === "currency") return U.signedMoney(kpi.delta);
    return U.signed(kpi.delta);
  };

  U.deltaClass = (kpi) => {
    if (Math.abs(kpi.delta || 0) < 1e-9) return "flat";
    return kpi.delta > 0 ? "up" : "down";
  };

  U.arrow = (v) => (v > 0 ? "↑" : v < 0 ? "↓" : "→");

  U.clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  U.sum = (arr) => arr.reduce((a, b) => a + b, 0);

  U.shortDate = (d) => String(d || "").slice(5);

  U.niceTicks = (min, max, count = 4) => {
    if (min === max) {
      const pad = Math.abs(min) * 0.1 || 1;
      min -= pad;
      max += pad;
    }
    const span = max - min;
    const raw = span / count;
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const norm = raw / mag;
    const step = (norm >= 5 ? 5 : norm >= 2 ? 2 : 1) * mag;
    const start = Math.floor(min / step) * step;
    const end = Math.ceil(max / step) * step;
    const ticks = [];
    for (let v = start; v <= end + step * 0.5; v += step) ticks.push(Number(v.toFixed(10)));
    return ticks;
  };

  U.rampColor = (i, n) => {
    const steps = ["--heat-1", "--heat-2", "--heat-3", "--heat-4", "--heat-5", "--heat-6"];
    const idx = n <= 1 ? 3 : Math.round((i / (n - 1)) * (steps.length - 1));
    return U.cssVar(steps[U.clamp(idx, 0, steps.length - 1)], "#3987e5");
  };

  U.heatColor = (rate) => {
    if (rate == null) return "var(--surface-2)";
    const steps = ["--heat-0", "--heat-1", "--heat-2", "--heat-3", "--heat-4", "--heat-5", "--heat-6"];
    const idx = U.clamp(Math.round(rate * (steps.length - 1)), 0, steps.length - 1);
    return U.cssVar(steps[idx], "#3987e5");
  };

  U.heatText = (rate) => {
    if (rate == null) return "var(--ink-3)";
    const dark = document.documentElement.dataset.theme === "dark";
    // 亮色主题：高值深蓝底用白字；暗色主题反过来
    if (!dark) return rate >= 0.55 ? "#fff" : "var(--ink)";
    return rate >= 0.55 ? "#0b0b0b" : "#f0efec";
  };

  /* ---------- Sparkline ---------- */
  U.sparkline = (values, opts = {}) => {
    const w = opts.width || 108;
    const h = opts.height || 30;
    const pad = 4;
    const vals = (values || []).map(Number);
    if (vals.length < 2) return `<svg class="stat-spark" viewBox="0 0 ${w} ${h}"></svg>`;
    const color = opts.color || U.cssVar("--series-1", "#2a78d6");
    const surface = U.cssVar("--surface", "#fcfcfb");
    const min = Math.min(...vals);
    const max = Math.max(...vals);
    const span = max - min || 1;
    const x = (i) => pad + (i / (vals.length - 1)) * (w - pad * 2);
    const y = (v) => h - pad - ((v - min) / span) * (h - pad * 2);
    const pts = vals.map((v, i) => [x(i), y(v)]);
    const path = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(" ");
    const area = `${path} L${x(vals.length - 1).toFixed(2)},${h - pad} L${pad},${h - pad} Z`;
    const last = pts[pts.length - 1];
    return `<svg class="stat-spark" viewBox="0 0 ${w} ${h}" aria-hidden="true">
      <path d="${area}" fill="${color}" opacity="0.10"></path>
      <path d="${path}" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
      <circle cx="${last[0]}" cy="${last[1]}" r="4" fill="${color}" stroke="${surface}" stroke-width="2"></circle>
    </svg>`;
  };

  /* ---------- Line chart ---------- */
  U._charts = {};

  U.lineChart = (series, opts = {}) => {
    const id = U.uid("lc");
    const width = opts.width || 760;
    const height = opts.height || 270;
    const pad = { l: 56, r: 26, t: 18, b: 34 };
    const colors = [U.cssVar("--series-1", "#2a78d6"), U.cssVar("--series-2", "#eb6834"), U.cssVar("--series-3", "#1baf7a")];
    const normalized = series.map((s, i) => ({
      ...s,
      color: s.color || colors[i % colors.length],
      points: s.points || s.values.map((v, j) => ({ x: v.date || v.x || j, y: Number(v.value ?? v.y ?? v) })),
    }));
    const allY = normalized.flatMap((s) => s.points.map((p) => p.y));
    const ticks = U.niceTicks(Math.min(...allY), Math.max(...allY), opts.ticks || 4);
    const yMin = ticks[0];
    const yMax = ticks[ticks.length - 1];
    const ySpan = yMax - yMin || 1;
    const n = normalized[0]?.points.length || 0;
    const x = (i) => pad.l + (n <= 1 ? 0 : (i / (n - 1)) * (width - pad.l - pad.r));
    const y = (v) => pad.t + (1 - (v - yMin) / ySpan) * (height - pad.t - pad.b);

    const grid = ticks.map((t) => `
      <line class="grid-line" x1="${pad.l}" x2="${width - pad.r}" y1="${y(t).toFixed(1)}" y2="${y(t).toFixed(1)}"></line>
      <text class="axis-label" x="${pad.l - 9}" y="${(y(t) + 3.5).toFixed(1)}" text-anchor="end">${opts.compactY ? U.compact(t) : U.num(t, opts.yDigits || 0)}</text>
    `).join("");

    const xLabels = normalized[0]?.points.map((p, i) => {
      const step = Math.ceil(n / (opts.maxXLabels || 7));
      if (i !== 0 && i !== n - 1 && i % step !== 0) return "";
      return `<text class="axis-label" x="${x(i).toFixed(1)}" y="${height - 10}" text-anchor="middle">${U.esc(String(p.x).slice(5))}</text>`;
    }).join("");

    const linePaths = normalized.map((s) => {
      const path = s.points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(2)},${y(p.y).toFixed(2)}`).join(" ");
      const area = opts.area && normalized.length === 1
        ? `<path class="data-area" d="${path} L${x(n - 1).toFixed(2)},${height - pad.b} L${pad.l},${height - pad.b} Z" fill="${s.color}"></path>`
        : "";
      const last = s.points[n - 1];
      const dot = `<circle class="data-dot" cx="${x(n - 1).toFixed(2)}" cy="${y(last.y).toFixed(2)}" r="4" fill="${s.color}"></circle>`;
      const label = opts.endLabels !== false
        ? `<text class="axis-label" x="${(x(n - 1) + 8).toFixed(1)}" y="${(y(last.y) - 8).toFixed(1)}" fill="${U.cssVar("--ink-2", "#52514e")}" font-weight="700">${opts.compactY ? U.compact(last.y) : U.num(last.y, opts.yDigits || 0)}</text>`
        : "";
      return `${area}<path class="data-line" d="${path}" stroke="${s.color}"></path>${dot}${label}`;
    }).join("");

    const legend = normalized.length >= 2
      ? `<div class="chart-legend">${normalized.map((s) => `
          <span class="legend-item"><span class="legend-line" style="background:${s.color}"></span>${U.esc(s.name)}</span>
        `).join("")}</div>`
      : "";

    U._charts[id] = { series: normalized, width, height, pad, n, x, y, ticks, yMin, yMax };

    return `<div class="chart-box" data-chart-id="${id}">
      ${legend}
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${U.esc(opts.label || "趋势图")}">
        ${grid}
        <line class="axis-line" x1="${pad.l}" x2="${width - pad.r}" y1="${height - pad.b}" y2="${height - pad.b}"></line>
        ${linePaths}
        ${xLabels}
        <line class="crosshair" x1="0" x2="0" y1="${pad.t}" y2="${height - pad.b}" stroke="${U.cssVar("--line-strong", "#c3c2b7")}" stroke-width="1" stroke-dasharray="3 3" opacity="0"></line>
      </svg>
      <div class="chart-tooltip"></div>
    </div>`;
  };

  U.bindCharts = (root = document) => {
    root.querySelectorAll("[data-chart-id]").forEach((box) => {
      if (box.dataset.bound) return;
      const cfg = U._charts[box.dataset.chartId];
      if (!cfg) return;
      box.dataset.bound = "1";
      const svg = box.querySelector("svg");
      const tip = box.querySelector(".chart-tooltip");
      const cross = box.querySelector(".crosshair");
      if (!svg || !tip || !cross) return;
      const move = (evt) => {
        const pt = svg.createSVGPoint();
        pt.x = evt.clientX;
        pt.y = evt.clientY;
        const ctm = svg.getScreenCTM();
        if (!ctm) return;
        const sp = pt.matrixTransform(ctm.inverse());
        let idx = 0;
        let best = Infinity;
        for (let i = 0; i < cfg.n; i++) {
          const d = Math.abs(cfg.x(i) - sp.x);
          if (d < best) { best = d; idx = i; }
        }
        const px = cfg.x(idx);
        cross.setAttribute("x1", px);
        cross.setAttribute("x2", px);
        cross.setAttribute("opacity", "1");
        const label = cfg.series[0].points[idx].x;
        const rows = cfg.series.map((s) => {
          const v = s.points[idx]?.y;
          return `<div><span style="display:inline-block;width:7px;height:7px;border-radius:2px;background:${s.color};margin-right:5px"></span>${U.esc(s.name)} <b>${U.num(v, 1)}</b></div>`;
        }).join("");
        tip.innerHTML = `<div style="margin-bottom:3px;opacity:.75">${U.esc(String(label))}</div>${rows}`;
        const rect = box.getBoundingClientRect();
        const xPct = (px / cfg.width) * 100;
        tip.style.left = `${xPct}%`;
        tip.style.top = `${U.clamp((evt.clientY - rect.top) - 8, 10, rect.height - 10)}px`;
        tip.classList.add("show");
      };
      svg.addEventListener("mousemove", move);
      svg.addEventListener("mouseleave", () => {
        tip.classList.remove("show");
        cross.setAttribute("opacity", "0");
      });
    });
    if (window.U.bindBarHover) U.bindBarHover(root);
  };

  /* ---------- Horizontal bars ---------- */
  U.barList = (items, opts = {}) => {
    if (!items || !items.length) return `<div class="chart-empty">暂无数据</div>`;
    const values = items.map((d) => Number(d.value || 0));
    const diverging = opts.diverging || values.some((v) => v < 0);
    const maxAbs = Math.max(...values.map((v) => Math.abs(v)), 1);
    const max = Math.max(...values, 1);
    return `<div class="hbar-list">${items.map((d) => {
      const v = Number(d.value || 0);
      if (diverging) {
        const pct = (Math.abs(v) / maxAbs) * 50;
        const pos = v >= 0;
        return `<div class="hbar-row">
          <div class="hbar-label" title="${U.esc(d.label)}">${U.esc(d.label)}</div>
          <div class="hbar-track" title="${U.esc(d.label)}：${opts.format ? opts.format(v) : U.signedMoney(v)}">
            <div class="hbar-zero"></div>
            <div class="hbar-fill ${pos ? "pos" : "neg"}" style="${pos ? "left:50%" : `left:${50 - pct}%`};width:${pct}%"></div>
          </div>
          <div class="hbar-value ${pos ? "pos" : "neg"}">${opts.format ? opts.format(v) : U.signedMoney(v)}</div>
          ${d.note ? `<div class="hbar-note">${U.esc(d.note)}</div>` : ""}
        </div>`;
      }
      const pct = Math.max((v / max) * 100, v > 0 ? 1 : 0);
      const color = opts.colors ? opts.colors[items.indexOf(d) % opts.colors.length] : "";
      return `<div class="hbar-row">
        <div class="hbar-label" title="${U.esc(d.label)}">${U.esc(d.label)}</div>
        <div class="hbar-track" title="${U.esc(d.label)}：${opts.format ? opts.format(v) : U.num(v)}">
          <div class="hbar-fill neutral" style="left:0;width:${pct}%;${color ? `background:${color};` : ""}"></div>
        </div>
        <div class="hbar-value">${opts.format ? opts.format(v) : U.num(v)}</div>
        ${d.note ? `<div class="hbar-note">${U.esc(d.note)}</div>` : ""}
      </div>`;
    }).join("")}</div>`;
  };

  U.bindBarHover = () => {}; // 原生 title 已提供 hover；保留扩展点

  /* ---------- Funnel ---------- */
  U.funnel = (stages) => {
    if (!stages || !stages.length) return `<div class="chart-empty">暂无漏斗数据</div>`;
    const rows = [];
    stages.forEach((s, i) => {
      const pct = Math.max((s.rate_from_top || 0) * 100, 2);
      const color = U.rampColor(i, stages.length);
      rows.push(`<div class="funnel-stage">
        <div class="funnel-stage-label">${U.esc(s.label)}</div>
        <div class="funnel-bar-wrap"><div class="funnel-bar" style="width:${pct}%;background:${color}"></div></div>
        <div class="funnel-value">${U.num(s.value)}</div>
      </div>`);
      if (i < stages.length - 1) {
        rows.push(`<div class="funnel-rate">${U.esc(s.label)} → ${U.esc(stages[i + 1].label)}：${U.pct(stages[i + 1].rate_from_prev)}（环节损耗 ${U.pct(1 - stages[i + 1].rate_from_prev)}）</div>`);
      }
    });
    return `<div class="funnel">${rows.join("")}</div>`;
  };

  /* ---------- Retention heatmap ---------- */
  U.heatmap = (cohorts) => {
    if (!cohorts || !cohorts.length) return `<div class="chart-empty">暂无留存数据</div>`;
    const days = Math.max(...cohorts.map((c) => c.retention.length));
    const head = `<tr><th>cohort</th><th>人数</th>${Array.from({ length: days }, (_, i) => `<th>D${i}</th>`).join("")}</tr>`;
    const body = cohorts.map((c) => `<tr>
      <td>${U.esc(c.cohort)}</td>
      <td>${U.num(c.size)}</td>
      ${Array.from({ length: days }, (_, i) => {
        const r = c.retention[i];
        if (r == null) return `<td class="na">—</td>`;
        return `<td style="background:${U.heatColor(r)};color:${U.heatText(r)}" title="${U.pct(r)}">${U.pct(r, 0)}</td>`;
      }).join("")}
    </tr>`).join("");
    const ramp = Array.from({ length: 7 }, (_, i) => {
      const r = i / 6;
      return `<span style="background:${U.heatColor(r)}"></span>`;
    }).join("");
    return `<div class="heatmap-wrap"><table class="heatmap"><thead>${head}</thead><tbody>${body}</tbody></table></div>
      <div class="heatmap-legend"><span>低</span><span class="ramp">${ramp}</span><span>高</span><span style="margin-left:auto">缺失 / 未到观察日显示 “—”</span></div>`;
  };

  /* ---------- Tiny column row ---------- */
  U.miniColumns = (items, opts = {}) => {
    if (!items || !items.length) return `<div class="chart-empty">暂无数据</div>`;
    const max = Math.max(...items.map((d) => Number(d.value || 0)), 1);
    return `<div class="hbar-list">${items.map((d) => {
      const pct = Math.max((Number(d.value || 0) / max) * 100, 1);
      return `<div class="hbar-row">
        <div class="hbar-label">${U.esc(d.label)}</div>
        <div class="hbar-track"><div class="hbar-fill neutral" style="left:0;width:${pct}%"></div></div>
        <div class="hbar-value">${opts.format ? opts.format(d.value) : U.num(d.value)}</div>
      </div>`;
    }).join("")}</div>`;
  };
})();
