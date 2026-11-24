/* DataInsight Studio · 产品工作台前端
   一个零依赖的单页应用：工作台 / 智能问答 / 指标分析 / A/B 实验 / 智能报告
   / 指标中心 / 数据管理 / 评测与质量。

   连接后端时走真实 API；直接用 file:// 打开时退回 mock.js 的演示数据，
   保证高保真原型可以独立点击演示。 */

(function () {
  "use strict";

  const U = window.U;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const view = () => $("#view");

  const SID = (() => {
    let v = localStorage.getItem("di_sid");
    if (!v) {
      v = "s_" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem("di_sid", v);
    }
    return v;
  })();

  const state = {
    route: "home",
    apiOk: false,
    metrics: null,
    overview: null,
    askMode: "v1",
    askHistory: [],
    pendingQuestion: null,
    analysisTab: "overview",
    analysisMetric: "gmv",
    analysisToken: 0,
    anomalyDays: 3,
    funnelDim: "city",
    dimensionDim: "city",
    report: null,
    reportType: "weekly",
    reportMetric: "gmv",
    reportList: [],
    pendingReportType: null,
    metricQuery: "",
    metricCategory: "全部",
    tables: [],
    experiment: null,
    productMetrics: null,
    evalRuns: null,
    feedback: [],
  };

  const ROUTES = {
    home: "工作台",
    ask: "智能问答",
    analysis: "指标分析",
    experiment: "A/B 实验",
    reports: "智能报告",
    metrics: "指标中心",
    data: "数据管理",
    quality: "评测与质量",
  };

  const KIND_LABEL = {
    sql_query: "SQL 查询",
    anomaly: "异动诊断",
    segmentation: "分层分析",
    ab_experiment: "A/B 实验",
    report: "智能报告",
  };

  const MODE_LABEL = {
    report: "报告",
    business: "分析",
    v1: "v1",
    llm: "v2",
    product: "评测",
  };

  const clone = (x) => JSON.parse(JSON.stringify(x));

  /* ---------- API ---------- */
  async function api(path, opts = {}) {
    const init = { ...opts, headers: { "Content-Type": "application/json", ...(opts.headers || {}) } };
    const res = await fetch(path, init);
    if (!res.ok) {
      let msg = res.statusText || `HTTP ${res.status}`;
      try {
        const j = await res.json();
        msg = j.error || j.detail || msg;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  }

  async function safeGet(path, mock) {
    if (state.apiOk) {
      try {
        return await api(path);
      } catch (e) {
        console.warn("[api]", path, e.message);
      }
    }
    if (mock !== undefined) return clone(mock);
    const m = window.mockFor ? window.mockFor(path) : null;
    if (m != null) return clone(m);
    throw new Error("后端不可用，且没有对应的原型数据");
  }

  function track(event, module, extra = {}) {
    if (!state.apiOk) return;
    fetch("/api/product/events", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        event,
        session_id: SID,
        module,
        page: state.route,
        ...extra,
      }),
    }).catch(() => {});
  }

  async function sendFeedback(targetType, targetId, helpful) {
    if (!state.apiOk) {
      toast("原型模式：反馈已记录在当前页面");
      return;
    }
    try {
      await api("/api/product/feedback", {
        method: "POST",
        body: JSON.stringify({
          session_id: SID,
          target_type: targetType,
          target_id: String(targetId),
          helpful,
        }),
      });
      toast("感谢反馈，已记录");
    } catch (e) {
      toast("反馈失败：" + e.message);
    }
  }

  /* ---------- Toast / modal ---------- */
  let toastTimer = null;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
  }

  function openModal(html) {
    const modal = $("#modal");
    modal.innerHTML = `<div class="modal-card">${html}</div>`;
    modal.classList.remove("hidden");
  }
  function closeModal() {
    const modal = $("#modal");
    modal.classList.add("hidden");
    modal.innerHTML = "";
  }
  $("#modal").addEventListener("click", (e) => {
    if (e.target.id === "modal" || e.target.closest("[data-close-modal]")) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
  });

  /* ---------- Theme / layout ---------- */
  function initTheme() {
    const saved = localStorage.getItem("di_theme");
    const dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("di_theme", next);
    render();
  }

  $("#themeBtn").addEventListener("click", toggleTheme);

  function setSidebarOpen(open) {
    $("#sidebar").classList.toggle("open", open);
    $("#sidebarBackdrop").classList.toggle("show", open);
  }
  $("#menuBtn").addEventListener("click", () => setSidebarOpen(!$("#sidebar").classList.contains("open")));
  $("#sidebarBackdrop").addEventListener("click", () => setSidebarOpen(false));

  /* ---------- Common render helpers ---------- */
  function setView(html) {
    view().innerHTML = html;
    U.bindCharts(view());
  }

  function pill(text, kind = "") {
    return `<span class="pill ${kind}">${U.esc(text)}</span>`;
  }

  function deltaInfo(kpi) {
    const fmt = kpi.format;
    const threshold = fmt === "percent" ? 0.0005 : 0.5;
    const flat = Math.abs(kpi.delta || 0) < threshold;
    const cls = flat ? "flat" : kpi.delta > 0 ? "up" : "down";
    const arrow = flat ? "→" : kpi.delta > 0 ? "↑" : "↓";
    const text = flat ? (fmt === "percent" ? "0.0pp" : "0") : U.fmtDelta(kpi);
    return { cls, arrow, text };
  }

  function statTile(kpi) {
    const d = deltaInfo(kpi);
    return `<div class="stat">
      <div class="stat-label"><span>${U.esc(kpi.label)}</span><span class="tag-note">${kpi.format === "percent" ? "转化" : "vs 对比期"}</span></div>
      <div class="stat-value">${U.fmtValue(kpi.value, kpi.format)}</div>
      <div class="stat-foot">
        <div>
          <span class="delta ${d.cls}">${d.arrow} ${d.text}</span>
          <div class="stat-note">对比期 ${U.fmtValue(kpi.baseline, kpi.format)}</div>
        </div>
        ${U.sparkline((kpi.trend || []).map((t) => t.value), { width: 108, height: 30 })}
      </div>
    </div>`;
  }

  function dataTable(cols, rows, opts = {}) {
    if (!rows || !rows.length) return `<div class="chart-empty">${U.esc(opts.empty || "暂无数据")}</div>`;
    const head = cols.map((c) => `<th class="${c.num ? "num" : ""}">${U.esc(c.label)}</th>`).join("");
    const body = rows.map((r) => `<tr>${cols.map((c) => {
      let content;
      if (c.html) content = c.html(r);
      else if (c.fmt) content = U.esc(c.fmt(r[c.key], r));
      else content = U.esc(r[c.key] == null ? "—" : r[c.key]);
      return `<td class="${c.num ? "num" : ""}">${content}</td>`;
    }).join("")}</tr>`).join("");
    const note = opts.note ? `<div class="table-note">${U.esc(opts.note)}</div>` : "";
    return `<div class="table-wrap"><table class="data"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>${note}`;
  }

  function rowsTable(rows, limit = 12) {
    if (!rows || !rows.length) return `<div class="chart-empty">查询返回 0 行</div>`;
    const keys = Object.keys(rows[0]);
    const cols = keys.map((k) => ({
      key: k,
      label: k,
      num: typeof rows[0][k] === "number",
      fmt: typeof rows[0][k] === "number" ? (v) => U.num(v, Number.isInteger(v) ? 0 : 2) : null,
    }));
    const shown = rows.slice(0, limit);
    return dataTable(cols, shown, {
      note: rows.length > limit ? `共 ${rows.length} 行，仅展示前 ${limit} 行。` : "",
    });
  }

  function inferChart(rows) {
    if (!rows || rows.length < 2) return "";
    const keys = Object.keys(rows[0]);
    const labelKey = keys.find((k) => typeof rows[0][k] === "string");
    const numKey = keys.find((k) => typeof rows[0][k] === "number");
    if (!labelKey || !numKey) return "";
    const items = rows.slice(0, 10).map((r) => ({ label: String(r[labelKey]), value: Number(r[numKey]) }));
    if (!items.some((d) => Number.isFinite(d.value))) return "";
    return `<div class="result-chart">
      <div class="chart-legend"><span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-1")}"></span>${U.esc(numKey)} by ${U.esc(labelKey)}</span></div>
      ${U.barList(items, { format: (v) => U.num(v, Number.isInteger(v) ? 0 : 2) })}
    </div>`;
  }

  async function loadMetrics() {
    if (state.metrics) return state.metrics;
    const r = await safeGet("/api/metrics", { metrics: window.MOCK.metrics });
    state.metrics = r.metrics || [];
    return state.metrics;
  }

  function matchedMetrics(text) {
    const q = String(text || "").toLowerCase();
    if (!q.trim()) return [];
    return (state.metrics || [])
      .map((m) => {
        let score = 0;
        if (q.includes(String(m.key).toLowerCase())) score += 3;
        if (q.includes(String(m.name).toLowerCase())) score += 3;
        (m.aliases || []).forEach((a) => {
          if (a && q.includes(String(a).toLowerCase())) score += 2;
        });
        return { m, score };
      })
      .filter((x) => x.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 3)
      .map((x) => x.m);
  }

  function metricDefinition(metric) {
    if (!metric) return "";
    return `<div class="definition">
      <div class="term">${U.esc(metric.name)} <span class="tiny muted">${U.esc(metric.key)}</span></div>
      <div class="desc">${U.esc(metric.definition)}</div>
      <div class="formula">${U.esc(metric.formula)}</div>
    </div>`;
  }

  function footnote(text) {
    return `<div class="notice">${text}</div>`;
  }

  function emptyState(title, sub, action = "") {
    return `<div class="empty"><div class="e-title">${U.esc(title)}</div><div>${U.esc(sub || "")}</div>${action}</div>`;
  }

  function loadingHtml(text = "正在加载…") {
    return `<div class="loading"><span class="spinner"></span>${U.esc(text)}</div>`;
  }

  function errorHtml(e) {
    return `<div class="error-box"><b>加载失败：</b>${U.esc(e.message || e)}<br><span class="small muted">请确认后端已启动（python main.py），或使用原型模式数据。</span></div>`;
  }

  function go(route) {
    if (location.hash === `#/${route}`) render();
    else location.hash = `#/${route}`;
  }

  function goAsk(question) {
    state.pendingQuestion = question;
    go("ask");
  }

  function excerptKey() {
    return "di_excerpts";
  }
  function getExcerpts() {
    try {
      return JSON.parse(localStorage.getItem(excerptKey()) || "[]");
    } catch (_) {
      return [];
    }
  }
  function saveExcerpt(item) {
    const list = getExcerpts();
    list.unshift({
      id: Date.now(),
      question: item.question,
      answer: item.answer,
      sql: item.sql,
      createdAt: new Date().toISOString(),
    });
    localStorage.setItem(excerptKey(), JSON.stringify(list.slice(0, 20)));
  }
  function removeExcerpt(id) {
    localStorage.setItem(excerptKey(), JSON.stringify(getExcerpts().filter((x) => x.id !== id)));
  }

  /* =====================================================================
     Home
     ===================================================================== */
  async function renderHome() {
    setView(loadingHtml("正在加载经营总览…"));
    const [overview, history, metrics] = await Promise.all([
      safeGet("/api/business/overview", window.MOCK.overview),
      safeGet("/api/analysis/history?limit=6", { history: window.MOCK.history }),
      loadMetrics(),
    ]);
    state.overview = overview;

    const kpis = (overview.kpis || []).map(statTile).join("");
    const drivers = (overview.anomaly_preview || []).map((d) => ({
      label: d.name,
      value: d.change,
      note: `贡献占比 ${U.pct(d.contribution_ratio)}`,
    }));
    const driversMixed = drivers.some((d) => d.value < 0);
    const recent = (history.history || []).slice(0, 5);
    const recentHtml = recent.length
      ? `<div class="stack" style="gap:0">${recent.map((h) => `
          <div class="kv" style="padding:9px 0;border-bottom:1px solid var(--line)">
            <div style="min-width:0">
              <div class="small" style="font-weight:700;color:var(--ink)">${U.esc(h.question || h.answer || h.kind).slice(0, 42)}</div>
              <div class="tiny muted">${U.esc(KIND_LABEL[h.kind] || h.kind)} · ${U.esc((h.created_at || "").replace("T", " "))}</div>
            </div>
            <div class="tiny muted nowrap">${h.mode ? pill(MODE_LABEL[h.mode] || h.mode, "plain") : ""}</div>
          </div>`).join("")}</div>`
      : `<div class="muted small">还没有分析记录。从上面的问题开始，或打开指标分析。</div>`;

    const quick = [
      ["analysis", "异动诊断", "定位指标变化来自哪个城市 / 品类，附贡献度证据", "⌁"],
      ["analysis", "转化漏斗", "曝光 → 点击 → 下单，找到最大损耗环节", "▽"],
      ["experiment", "A/B 实验", "显著性、置信区间、护栏指标与放量建议", "◫"],
      ["reports", "智能报告", "把指标、归因、建议组装成可导出的周报", "▧"],
    ];

    setView(`
      <section class="card" style="padding:24px 24px 20px;background:linear-gradient(135deg,var(--surface) 0%,var(--series-1-soft) 120%)">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:18px;flex-wrap:wrap">
          <div style="min-width:0">
            <span class="pill info"><span class="dot"></span>业务分析工作台</span>
            <h1 class="page-title" style="font-size:30px;margin-top:10px">今天想了解什么？</h1>
            <p class="page-sub">用自然语言取数，用标准工作台做分析，用可验证的证据支撑决策。${state.apiOk ? "" : " 当前为原型模式，数据来自本地模拟。"}</p>
          </div>
          <div class="tiny muted" style="text-align:right;line-height:1.7">
            数据周期<br><b style="color:var(--ink)">${U.esc(overview.data_range?.start || "—")} ~ ${U.esc(overview.data_range?.end || "—")}</b><br>
            ${U.esc(overview.data_quality?.source || "合成演示数据")}
          </div>
        </div>
        <form id="homeAsk" class="ask-hero-row" style="margin-top:18px">
          <input class="input" id="homeAskInput" autocomplete="off" placeholder="例如：最近 7 天 GMV 趋势如何？为什么下降了？" aria-label="输入问题" />
          <button class="btn btn-primary" type="submit">开始分析 →</button>
        </form>
        <div class="chips">
          ${["最近 7 天 GMV 趋势如何？", "哪个城市 GMV 最高？", "为什么最近 GMV 下降了？", "实验组的表现是否显著？"].map((q) => `<button class="chip" data-home-q="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
        </div>
      </section>

      <div class="stat-grid" style="margin-top:18px">${kpis}</div>

      <div class="split-2" style="margin-top:18px">
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">今日异动</div><div class="card-sub">最近 3 天 vs 前 3 天，城市维度贡献额</div></div>
            <a class="btn btn-sm btn-ghost" href="#/analysis">查看诊断 →</a>
          </div>
          ${driversMixed ? `<div class="chart-legend">
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-1")}"></span>增长</span>
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--critical")}"></span>下降</span>
          </div>` : ""}
          ${U.barList(drivers, { diverging: driversMixed, format: (v) => U.signedMoney(v) })}
          <div class="quote" style="margin-top:14px">${U.esc(overview.insight)}</div>
        </div>
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">快捷分析</div><div class="card-sub">从问题到结论的四个入口</div></div>
          </div>
          <div class="grid-2" style="gap:10px">
            ${quick.map(([route, title, sub, icon]) => `
              <a class="metric-card" href="#/${route}" style="padding:13px;gap:5px;box-shadow:none">
                <div style="font-size:18px;color:var(--series-1)">${icon}</div>
                <div class="metric-name" style="font-size:13.5px">${U.esc(title)}</div>
                <div class="tiny muted" style="line-height:1.45">${U.esc(sub)}</div>
              </a>`).join("")}
          </div>
        </div>
      </div>

      <div class="split-2" style="margin-top:18px">
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">最近任务</div><div class="card-sub">查询、诊断、报告都可回溯</div></div>
            <a class="btn btn-sm btn-ghost" href="#/quality">查看质量看板 →</a>
          </div>
          ${recentHtml}
        </div>
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">数据与口径</div><div class="card-sub">分析可信的两个前提</div></div>
            <a class="btn btn-sm btn-ghost" href="#/metrics">指标中心 →</a>
          </div>
          <div class="kv"><span class="k">数据源</span><span class="v">${U.esc(overview.data_quality?.source || "合成演示数据")}</span></div>
          <div class="kv"><span class="k">覆盖范围</span><span class="v">${U.esc(overview.data_range?.days || "—")} 天 · ${U.esc(overview.top_city?.name || "")} 等 4 城</span></div>
          <div class="kv"><span class="k">指标口径</span><span class="v">${(metrics || []).length} 个已登记</span></div>
          <div class="kv"><span class="k">SQL 安全</span><span class="v">只读 SELECT · 超时中断</span></div>
          <div class="notice" style="margin-top:12px">${U.esc(overview.data_quality?.note || "演示数据，不代表真实业务表现。")}</div>
        </div>
      </div>
    `);

    $("#homeAsk").addEventListener("submit", (e) => {
      e.preventDefault();
      const q = $("#homeAskInput").value.trim();
      if (q) goAsk(q);
    });
    $$("[data-home-q]").forEach((btn) => btn.addEventListener("click", () => goAsk(btn.dataset.homeQ)));
  }

  /* =====================================================================
     Ask
     ===================================================================== */
  async function renderAsk() {
    await loadMetrics().catch(() => {});
    const lastQ = [...state.askHistory].reverse().find((x) => x.question)?.question || "";
    const defs = matchedMetrics(lastQ);
    const fallback = (state.metrics || []).find((m) => m.key === "gmv");
    const railMetrics = (defs.length ? defs : fallback ? [fallback] : []).slice(0, 2);

    const historyHtml = state.askHistory.length
      ? state.askHistory.map(renderAskItem).join("")
      : `<div class="empty" style="min-height:260px">
          <div class="e-title">问一个业务问题，不用写 SQL</div>
          <div>系统会检索指标口径、生成 SQL、执行并基于真实结果回答。每一步都可展开查看。</div>
          <div class="chips" style="justify-content:center">
            ${["最近天津哪个品类的 GMV 最高？", "各城市 GMV 排名", "最近 7 天订单量趋势"].map((q) => `<button class="chip" data-ask-example="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
          </div>
        </div>`;

    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>自然语言取数</div>
          <h1 class="page-title" style="margin-top:8px">智能问答</h1>
          <p class="page-sub">不会写 SQL 也能取数。回答基于真实查询结果，展示 SQL 与执行过程，可反馈、可加入报告。</p>
        </div>
        <div class="page-actions">
          <div class="inline-controls">
            <button class="btn btn-sm ${state.askMode === "v1" ? "btn-primary" : ""}" data-mode="v1">规则模式 v1</button>
            <button class="btn btn-sm ${state.askMode === "llm" ? "btn-primary" : ""}" data-mode="llm">LLM 模式 v2</button>
          </div>
        </div>
      </div>

      <div class="ask-layout">
        <div class="chat-col">
          <div class="ask-hero">
            <form id="askForm" class="ask-hero-row">
              <input class="input" id="askInput" autocomplete="off" placeholder="输入业务问题，例如：最近天津哪个品类的 GMV 最高？" aria-label="输入问题" />
              <button class="btn btn-blue" type="submit" id="askSubmit">提问</button>
            </form>
            <div class="chips">
              ${["最近天津哪个品类的 GMV 最高？", "哪个城市 GMV 最高？", "最近 7 天订单量趋势"].map((q) => `<button class="chip" data-ask-example="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
              <span class="tag-note" style="margin-left:auto">${state.askMode === "llm" ? "LLM 模式需要后端配置 ANTHROPIC_API_KEY" : "规则模式免 key，可离线演示"}</span>
            </div>
          </div>
          <div class="chat-stream" id="chatStream">${historyHtml}</div>
        </div>

        <aside class="rail">
          <div class="rail-card">
            <div class="rail-title">指标口径 <a class="tiny" href="#/metrics">全部 →</a></div>
            ${railMetrics.length ? railMetrics.map(metricDefinition).join("") : `<div class="muted small">输入问题后自动匹配口径。</div>`}
          </div>
          <div class="rail-card">
            <div class="rail-title">示例问题</div>
            <div class="example-list">
              ${["最近天津哪个品类的 GMV 最高？", "哪个城市 GMV 最高？", "最近 7 天订单量趋势如何？", "各品类曝光和点击的转化怎么样？"].map((q) => `<button class="example-btn" data-ask-example="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
            </div>
          </div>
          <div class="rail-card">
            <div class="rail-title">数据范围</div>
            <div class="scope-list">
              <div><span class="k">主表</span> daily_metrics（112 行）</div>
              <div><span class="k">明细</span> users / shops / user_orders</div>
              <div><span class="k">时间</span> 2026-09-08 ~ 2026-09-14</div>
              <div><span class="k">维度</span> 城市 × 品类 × 日期</div>
            </div>
          </div>
          <div class="rail-card">
            <div class="rail-title">安全边界</div>
            <div class="safety-box">SQL 执行层只放行只读 SELECT，DDL/DML 一律拒绝；查询有 5 秒超时与 200 行截断保护。分析结论由规则计算，不靠 LLM 编造数字。</div>
          </div>
        </aside>
      </div>
    `);

    $("#askForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const q = $("#askInput").value.trim();
      if (q) askQuestion(q);
    });
    $$("[data-ask-example]").forEach((btn) => btn.addEventListener("click", () => {
      const input = $("#askInput");
      if (input) input.value = btn.dataset.askExample;
      askQuestion(btn.dataset.askExample);
    }));
    $$("[data-mode]").forEach((btn) => btn.addEventListener("click", () => {
      state.askMode = btn.dataset.mode;
      renderAsk();
    }));
    bindAskActions();

    if (state.pendingQuestion) {
      const q = state.pendingQuestion;
      state.pendingQuestion = null;
      setTimeout(() => askQuestion(q), 30);
    }
  }

  function renderAskItem(item) {
    if (item.pending) {
      return `<div class="msg user"><div class="msg-bubble">${U.esc(item.question)}</div><div class="msg-avatar">你</div></div>
        <div class="msg"><div class="msg-avatar">DI</div><div class="msg-bubble"><div class="answer-card"><div class="typing"><span class="dots"><span></span><span></span><span></span></span> 正在检索口径、生成 SQL 并执行查询…</div></div></div></div>`;
    }
    const user = `<div class="msg user"><div class="msg-bubble">${U.esc(item.question)}</div><div class="msg-avatar">你</div></div>`;
    if (item.error) {
      return user + `<div class="msg"><div class="msg-avatar">DI</div><div class="msg-bubble"><div class="answer-card">
        <div class="error-box"><b>这次没有完成：</b>${U.esc(item.error)}<br><span class="small muted">${state.askMode === "llm" ? "LLM 模式需要后端配置 ANTHROPIC_API_KEY；也可以切回规则模式 v1。" : "可以换一种问法，或查看右侧示例问题。"}</span></div>
      </div></div></div>`;
    }
    return user + `<div class="msg"><div class="msg-avatar">DI</div><div class="msg-bubble">${answerCard(item)}</div></div>`;
  }

  function traceSteps(item) {
    const r = item.result || {};
    if (item.mode === "llm" && Array.isArray(r.steps) && r.steps.length) {
      return r.steps.map((s, i) => {
        const tools = (s.tool_uses || []).map((t) => `<div class="step-text">调用 <b>${U.esc(t.name)}</b>：<span class="mono">${U.esc((t.input || {}).sql || JSON.stringify(t.input))}</span></div>`).join("");
        const results = (s.tool_results || []).map((t) => `<div class="step-text">返回 ${t.row_count} 行${String(t.result || "").includes("截断") ? "（已截断）" : ""}</div>`).join("");
        return `<div class="step-item"><div class="step-num">${i + 1}</div><div class="step-body">
          <div class="step-title">第 ${i + 1} 步${s.assistant_text ? "：" + U.esc(s.assistant_text.slice(0, 80)) : ""}</div>
          ${tools}${results}
        </div></div>`;
      }).join("");
    }
    const rows = (r.rows || []).length;
    return [
      ["识别意图", r.intent ? `命中 skill：${r.intent}` : "未命中预置规则"],
      ["检索口径", "按问题关键词匹配指标定义与业务术语"],
      ["生成 SQL", "使用参数化查询模板，避免 SQL 注入"],
      ["执行查询", `返回 ${rows} 行${r.truncated ? "（已截断）" : ""}`],
      ["组织回答", "基于结果生成结论，不编造数字"],
    ].map(([t, s], i) => `<div class="step-item"><div class="step-num">${i + 1}</div><div class="step-body"><div class="step-title">${t}</div><div class="step-text">${U.esc(s)}</div></div></div>`).join("");
  }

  function answerCard(item) {
    const r = item.result || {};
    const modeLabel = item.mode === "llm" ? "LLM 模式 v2" : "规则模式 v1";
    const rows = r.rows || [];
    const chart = inferChart(rows);
    const truncated = r.truncated ? pill("结果已截断", "warn") : "";
    const model = r.model ? pill(r.model, "plain") : "";
    const tokens = r.usage && (r.usage.input_tokens || r.usage.output_tokens)
      ? pill(`${r.usage.input_tokens || 0} in / ${r.usage.output_tokens || 0} out`, "plain")
      : "";
    return `<div class="answer-card">
      <div class="answer-meta">
        ${pill(modeLabel, item.mode === "llm" ? "orange" : "info")}
        ${pill(`${rows.length} 行结果`, "plain")}
        ${item.latency ? pill(`${Math.round(item.latency)} ms`, "plain") : ""}
        ${truncated}${model}${tokens}
      </div>
      <div class="answer-text">${U.esc(r.answer || "（无文本回答）")}</div>
      ${chart}
      <details class="trace">
        <summary>查看分析过程与 SQL（${item.mode === "llm" ? "agent trace" : "规则链路"}）</summary>
        <div class="step-list">${traceSteps(item)}</div>
        ${r.sql ? `<pre class="sql-block">${U.esc(r.sql)}</pre>` : ""}
      </details>
      <details class="trace">
        <summary>查看结果明细（${rows.length} 行）</summary>
        <div style="margin-top:10px">${rowsTable(rows)}</div>
      </details>
      <div class="answer-tools">
        <button class="feedback-btn ${item.feedback === "up" ? "active" : ""}" data-feedback="up" data-item="${item.id}">👍 有用</button>
        <button class="feedback-btn negative ${item.feedback === "down" ? "active" : ""}" data-feedback="down" data-item="${item.id}">👎 没用</button>
        <button class="btn btn-sm btn-ghost" data-excerpt="${item.id}">加入报告草稿</button>
        ${r.sql ? `<button class="btn btn-sm btn-ghost" data-copy-sql="${item.id}">复制 SQL</button>` : ""}
      </div>
    </div>`;
  }

  function bindAskActions() {
    const stream = $("#chatStream");
    if (!stream) return;
    stream.addEventListener("click", (e) => {
      const fb = e.target.closest("[data-feedback]");
      if (fb) {
        const item = state.askHistory.find((x) => String(x.id) === fb.dataset.item);
        if (!item) return;
        const next = fb.dataset.feedback;
        item.feedback = item.feedback === next ? null : next;
        sendFeedback("answer", item.id, next === "up");
        renderAsk();
        return;
      }
      const ex = e.target.closest("[data-excerpt]");
      if (ex) {
        const item = state.askHistory.find((x) => String(x.id) === ex.dataset.excerpt);
        if (item && item.result) {
          saveExcerpt({ question: item.question, answer: item.result.answer, sql: item.result.sql });
          toast("已加入报告草稿，可在「智能报告」查看");
        }
        return;
      }
      const copy = e.target.closest("[data-copy-sql]");
      if (copy) {
        const item = state.askHistory.find((x) => String(x.id) === copy.dataset.copySql);
        if (item?.result?.sql && navigator.clipboard) {
          navigator.clipboard.writeText(item.result.sql).then(() => toast("SQL 已复制"));
        }
      }
    });
  }

  async function askQuestion(question) {
    const item = {
      id: `q${Date.now()}`,
      question,
      mode: state.askMode,
      pending: true,
      ts: Date.now(),
      result: null,
      error: null,
      feedback: null,
    };
    state.askHistory.push(item);
    renderAsk();
    const started = performance.now();
    track("task_started", "ask", { meta: { mode: state.askMode, question } });
    try {
      const path = `/api/sql-agent/${state.askMode === "llm" ? "llm" : "query"}?question=${encodeURIComponent(question)}`;
      let result;
      if (state.apiOk) {
        result = await api(path);
      } else if (state.askMode === "llm") {
        throw new Error("原型模式不支持 LLM 模式，请启动后端并配置 ANTHROPIC_API_KEY");
      } else {
        result = window.mockFor(path);
      }
      if (!result) throw new Error("原型模式没有该问题的模拟结果，请启动后端");
      item.result = result;
      item.latency = performance.now() - started;
      item.pending = false;
      if (result.error) {
        item.error = result.error;
        track("task_failed", "ask", { status: "error", duration_ms: item.latency });
      } else {
        track("task_completed", "ask", { status: "success", duration_ms: item.latency });
      }
    } catch (e) {
      item.pending = false;
      item.error = e.message || String(e);
      item.latency = performance.now() - started;
      track("task_failed", "ask", { status: "error", duration_ms: item.latency });
    }
    renderAsk();
    setTimeout(() => {
      const stream = $("#chatStream");
      if (stream) stream.lastElementChild?.scrollIntoView({ behavior: "smooth", block: "end" });
    }, 30);
    if ($("#askInput")) $("#askInput").value = "";
  }

  /* =====================================================================
     Analysis
     ===================================================================== */
  const ANALYSIS_TABS = [
    ["overview", "总览"],
    ["anomaly", "异动诊断"],
    ["funnel", "转化漏斗"],
    ["retention", "留存复购"],
    ["segments", "用户/商家分层"],
    ["dimension", "多维对比"],
  ];

  function renderAnalysis() {
    const tabs = ANALYSIS_TABS.map(([key, label]) => `<button class="tab ${state.analysisTab === key ? "active" : ""}" data-tab="${key}">${label}</button>`).join("");
    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>业务分析工作台</div>
          <h1 class="page-title" style="margin-top:8px">指标分析</h1>
          <p class="page-sub">从总览到归因、漏斗、留存、分层与多维对比。所有结论都带数字证据，可复核。</p>
        </div>
        <div class="page-actions">
          <select class="select" id="analysisMetric" aria-label="主指标">
            <option value="gmv" ${state.analysisMetric === "gmv" ? "selected" : ""}>GMV</option>
            <option value="orders" ${state.analysisMetric === "orders" ? "selected" : ""}>订单量</option>
            <option value="clicks" ${state.analysisMetric === "clicks" ? "selected" : ""}>点击量</option>
            <option value="impressions" ${state.analysisMetric === "impressions" ? "selected" : ""}>曝光量</option>
          </select>
          <button class="btn btn-primary" id="analysisReportBtn">生成报告</button>
        </div>
      </div>
      <div class="tabs">${tabs}</div>
      <div id="analysisBody">${loadingHtml()}</div>
    `);

    $("#analysisMetric").addEventListener("change", (e) => {
      state.analysisMetric = e.target.value;
      loadAnalysisTab();
    });
    $("#analysisReportBtn").addEventListener("click", () => {
      state.pendingReportType = "weekly";
      go("reports");
    });
    $$("[data-tab]").forEach((btn) => btn.addEventListener("click", () => {
      state.analysisTab = btn.dataset.tab;
      renderAnalysis();
    }));
    loadAnalysisTab();
  }

  async function loadAnalysisTab() {
    const body = $("#analysisBody");
    if (!body) return;
    const token = ++state.analysisToken;
    body.innerHTML = loadingHtml("正在计算…");
    try {
      let html;
      if (state.analysisTab === "overview") html = await overviewTab();
      else if (state.analysisTab === "anomaly") html = await anomalyTab();
      else if (state.analysisTab === "funnel") html = await funnelTab();
      else if (state.analysisTab === "retention") html = await retentionTab();
      else if (state.analysisTab === "segments") html = await segmentsTab();
      else html = await dimensionTab();
      if (token !== state.analysisToken) return;
      body.innerHTML = html;
      U.bindCharts(body);
      bindAnalysisControls();
    } catch (e) {
      if (token !== state.analysisToken) return;
      body.innerHTML = errorHtml(e);
    }
  }

  function bindAnalysisControls() {
    const days = $("#anomalyDays");
    if (days) days.addEventListener("change", (e) => {
      state.anomalyDays = Number(e.target.value);
      loadAnalysisTab();
    });
    const funnelDim = $("#funnelDim");
    if (funnelDim) funnelDim.addEventListener("change", (e) => {
      state.funnelDim = e.target.value;
      loadAnalysisTab();
    });
    const dimDim = $("#dimDimension");
    if (dimDim) dimDim.addEventListener("change", (e) => {
      state.dimensionDim = e.target.value;
      loadAnalysisTab();
    });
    const rerun = $("#anomalyRun");
    if (rerun) rerun.addEventListener("click", loadAnalysisTab);
  }

  async function overviewTab() {
    const o = state.overview || await safeGet("/api/business/overview", window.MOCK.overview);
    state.overview = o;
    await loadMetrics().catch(() => {});
    const metric = (state.metrics || []).find((m) => m.key === state.analysisMetric);
    const gmvSeries = [{ name: "GMV", points: o.trend.map((t) => ({ x: t.date, y: t.gmv })) }];
    const chart = U.lineChart(gmvSeries, { area: true, compactY: true, height: 280, label: "GMV 趋势" });
    const mini = [["订单量", "orders", (v) => U.num(v)], ["点击率", "ctr", U.pct], ["客单价", "aov", (v) => U.money(v, 0)]]
      .map(([label, key, fmt]) => {
        const vals = o.trend.map((t) => t[key]);
        const last = vals[vals.length - 1];
        return `<div class="card tight">
          <div class="mini-chart">
            <div class="mini-head"><span class="mini-label">${label}</span><span class="mini-value">${fmt(last)}</span></div>
            ${U.sparkline(vals, { width: 280, height: 46 })}
          </div>
        </div>`;
      }).join("");
    const table = dataTable(
      [
        { key: "date", label: "日期" },
        { key: "gmv", label: "GMV", num: true, fmt: (v) => U.money(v) },
        { key: "orders", label: "订单量", num: true, fmt: (v) => U.num(v) },
        { key: "ctr", label: "点击率", num: true, fmt: (v) => U.pct(v) },
        { key: "order_cvr", label: "下单转化率", num: true, fmt: (v) => U.pct(v) },
        { key: "aov", label: "客单价", num: true, fmt: (v) => U.money(v, 2) },
      ],
      o.trend
    );
    return `
      <div class="stat-grid">${o.kpis.map(statTile).join("")}</div>
      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">GMV 日趋势</div><div class="card-sub">${U.esc(o.data_range.start)} ~ ${U.esc(o.data_range.end)} · 鼠标悬停查看每日值</div></div>
            ${pill("单系列 · 无图例", "plain")}
          </div>
          ${chart}
          <details class="trace"><summary>查看数据表</summary><div style="margin-top:10px">${table}</div></details>
        </div>
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">指标口径</div><div class="card-sub">当前主指标：${U.esc(metric?.name || state.analysisMetric)}</div></div>
            <a class="btn btn-sm btn-ghost" href="#/metrics">指标中心 →</a>
          </div>
          ${metric ? `<div class="definition">
            <div class="term">${U.esc(metric.name)}</div>
            <div class="desc">${U.esc(metric.definition)}</div>
            <div class="formula">${U.esc(metric.formula)}</div>
          </div>
          <div class="divider"></div>
          <div class="kv"><span class="k">数据源</span><span class="v">${U.esc(metric.source)}</span></div>
          <div class="kv"><span class="k">统计粒度</span><span class="v">${U.esc(metric.grain)}</span></div>
          <div class="kv"><span class="k">负责团队</span><span class="v">${U.esc(metric.owner)}</span></div>
          <div class="kv"><span class="k">更新频率</span><span class="v">${U.esc(metric.freshness)}</span></div>
          <div class="notice" style="margin-top:10px">${U.esc(metric.caveats)}</div>` : `<div class="muted">未找到指标口径。</div>`}
        </div>
      </div>
      <div class="grid-3" style="margin-top:16px">${mini}</div>
    `;
  }

  async function anomalyTab() {
    const d = await safeGet(`/api/business/anomaly?metric=${state.analysisMetric}&current_days=${state.anomalyDays}&baseline_days=${state.anomalyDays}`, window.MOCK.anomaly);
    const drivers = (d.top_drivers || []).slice(0, 8).map((x) => ({
      label: `${x.city || ""}·${x.category || ""}`,
      value: x.change,
      note: `贡献占比 ${U.pct(x.contribution_ratio)}`,
    }));
    const driversMixed = drivers.some((x) => x.value < 0);
    const table = dataTable(
      [
        { key: "city", label: "城市" },
        { key: "category", label: "品类" },
        { key: "baseline", label: "对比期", num: true, fmt: (v) => U.money(v) },
        { key: "current", label: "当前", num: true, fmt: (v) => U.money(v) },
        { key: "change", label: "变化", num: true, fmt: (v) => U.signedMoney(v) },
        { key: "contribution_ratio", label: "贡献占比", num: true, fmt: (v) => U.pct(v) },
      ],
      d.top_drivers || []
    );
    return `
      <div class="inline-controls" style="margin-bottom:14px">
        <span class="small muted">对比周期</span>
        <select class="select" id="anomalyDays">
          ${[2, 3, 4].map((n) => `<option value="${n}" ${state.anomalyDays === n ? "selected" : ""}>最近 ${n} 天 vs 前 ${n} 天</option>`).join("")}
        </select>
        <button class="btn btn-sm" id="anomalyRun">重新诊断</button>
        <span class="tag-note">指标：${U.esc(d.metric_label)} · 贡献度之和恒等于总变化</span>
      </div>
      <div class="stat-grid">
        <div class="stat"><div class="stat-label">当前周期</div><div class="stat-value">${U.money(d.current_period.total)}</div><div class="stat-note">${U.esc(d.current_period.start)} ~ ${U.esc(d.current_period.end)}</div></div>
        <div class="stat"><div class="stat-label">对比期</div><div class="stat-value">${U.money(d.baseline_period.total)}</div><div class="stat-note">${U.esc(d.baseline_period.start)} ~ ${U.esc(d.baseline_period.end)}</div></div>
        <div class="stat"><div class="stat-label">变化额</div><div class="stat-value" style="color:${d.change.absolute >= 0 ? "var(--good)" : "var(--critical)"}">${U.signedMoney(d.change.absolute)}</div><div class="stat-note">相对变化 ${U.pct(d.change.relative)}</div></div>
        <div class="stat"><div class="stat-label">主要驱动</div><div class="stat-value" style="font-size:20px">${U.esc(d.top_drivers?.[0] ? `${d.top_drivers[0].city}·${d.top_drivers[0].category}` : "—")}</div><div class="stat-note">按变动绝对值排序</div></div>
      </div>
      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">贡献额拆解</div><div class="card-sub">城市 × 品类，正向为增长、负向为拖累</div></div></div>
          ${driversMixed ? `<div class="chart-legend">
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-1")}"></span>增长</span>
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--critical")}"></span>下降</span>
          </div>` : ""}
          ${U.barList(drivers, { diverging: driversMixed, format: (v) => U.signedMoney(v) })}
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">结论与证据</div><div class="card-sub">可追溯到具体维度</div></div></div>
          <div class="quote">${U.esc(d.evidence)}</div>
          <div class="divider"></div>
          <div class="kv"><span class="k">城市维度贡献合计</span><span class="v">${U.signedMoney(U.sum((d.city_contributions || []).map((x) => x.change)))}</span></div>
          <div class="kv"><span class="k">品类维度贡献合计</span><span class="v">${U.signedMoney(U.sum((d.category_contributions || []).map((x) => x.change)))}</span></div>
          <div class="kv"><span class="k">总变化</span><span class="v">${U.signedMoney(d.change.absolute)}</span></div>
          <div class="notice" style="margin-top:12px">硬约束：各维度贡献额之和 = 总变化额。这是分析可信度的锚点，也有自动化校验。</div>
        </div>
      </div>
      <div class="card" style="margin-top:16px">
        <div class="card-head"><div><div class="card-title">主要驱动维度明细</div><div class="card-sub">前 6 个城市 × 品类组合</div></div></div>
        ${table}
      </div>
    `;
  }

  async function funnelTab() {
    const d = await safeGet(`/api/business/funnel?days=7&dimension=${state.funnelDim}`, window.MOCK.funnel);
    const cols = [
      { key: "name", label: state.funnelDim === "city" ? "城市" : "品类" },
      { key: "impressions", label: "曝光", num: true, fmt: (v) => U.num(v) },
      { key: "clicks", label: "点击", num: true, fmt: (v) => U.num(v) },
      { key: "orders", label: "下单", num: true, fmt: (v) => U.num(v) },
      { key: "ctr", label: "CTR", num: true, fmt: (v) => U.pct(v) },
      { key: "order_cvr", label: "点击转化", num: true, fmt: (v) => U.pct(v) },
    ];
    return `
      <div class="inline-controls" style="margin-bottom:14px">
        <span class="small muted">拆分维度</span>
        <select class="select" id="funnelDim">
          <option value="city" ${state.funnelDim === "city" ? "selected" : ""}>城市</option>
          <option value="category" ${state.funnelDim === "category" ? "selected" : ""}>品类</option>
        </select>
        <span class="tag-note">最近 7 天 · ${U.esc(d.window.start)} ~ ${U.esc(d.window.end)}</span>
      </div>
      <div class="split-2">
        <div class="card">
          <div class="card-head"><div><div class="card-title">曝光 → 点击 → 下单</div><div class="card-sub">条形长度按相对曝光的比例绘制</div></div></div>
          ${U.funnel(d.stages)}
          <div class="funnel-callout" style="margin-top:16px"><span>⚠</span><div><b>主要损耗点：${U.esc(d.bottleneck.label)}</b><br>${U.esc(d.bottleneck.hint)} 建议优先做单变量实验验证，而不是同时改多个环节。</div></div>
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">分维度转化</div><div class="card-sub">先汇总再相除，避免小流量日期拉偏</div></div></div>
          ${dataTable(cols, d.by_dimension || [])}
          <div class="table-note">CTR = 点击 / 曝光；点击转化 = 下单 / 点击。分母为 0 时记 0。</div>
        </div>
      </div>
    `;
  }

  async function retentionTab() {
    const d = await safeGet("/api/business/retention", window.MOCK.retention);
    const dist = (d.activity_distribution || d.distribution || []).map((x) => ({ label: x.bucket, value: x.users, note: `占比 ${U.pct(x.share)}` }));
    return `
      <div class="stat-grid">
        <div class="stat"><div class="stat-label">复购率</div><div class="stat-value">${U.pct(d.repurchase_rate)}</div><div class="stat-note">${d.repeat_users} / ${d.total_users} 人</div></div>
        <div class="stat"><div class="stat-label">D1 回访率</div><div class="stat-value">${U.pct(d.d1_retention || 0)}</div><div class="stat-note">首单次日仍活跃</div></div>
        <div class="stat"><div class="stat-label">人均订单数</div><div class="stat-value">${U.num(d.avg_orders_per_user, 1)}</div><div class="stat-note">单 / 人</div></div>
        <div class="stat"><div class="stat-label">人均 GMV</div><div class="stat-value">${U.money(d.avg_gmv_per_user)}</div><div class="stat-note">元 / 人</div></div>
      </div>
      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">Cohort 留存热力图</div><div class="card-sub">按首单日期分组，D0-D6 回访率</div></div></div>
          ${U.heatmap(d.cohorts || [])}
          <div class="notice" style="margin-top:12px">${U.esc(d.caveats)}</div>
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">活跃天数分布</div><div class="card-sub">按有下单的不同日期数分桶（比订单频次更有区分度）</div></div></div>
          ${U.barList(dist, { format: (v) => `${U.num(v)} 人` })}
          <div class="divider"></div>
          <div class="kv"><span class="k">观察窗口</span><span class="v">${U.esc(d.window.start)} ~ ${U.esc(d.window.end)}</span></div>
          <div class="kv"><span class="k">口径提醒</span><span class="v" style="font-weight:500;color:var(--ink-3);max-width:220px">订单频次被固定为 10 单，因此用活跃天数补充观察</span></div>
        </div>
      </div>
    `;
  }

  async function segmentsTab() {
    const [users, shops] = await Promise.all([
      safeGet("/api/business/segments/users", window.MOCK.users),
      safeGet("/api/business/segments/shops", window.MOCK.shops),
    ]);
    const tiers = (users.segments || []).map((s) => ({ label: s.tier, value: s.gmv, note: `${s.user_count} 人 · 占比 ${U.pct(s.gmv_share)}` }));
    return `
      <div class="split-2">
        <div class="card">
          <div class="card-head"><div><div class="card-title">用户价值分层</div><div class="card-sub">按累计 GMV 从高到低切三档</div></div>${pill(`共 ${users.total_users} 人`, "plain")}</div>
          ${U.barList(tiers, { format: (v) => U.money(v) })}
          <div class="divider"></div>
          ${dataTable([
            { key: "tier", label: "分层" },
            { key: "user_count", label: "用户数", num: true, fmt: (v) => U.num(v) },
            { key: "gmv", label: "GMV", num: true, fmt: (v) => U.money(v) },
            { key: "gmv_share", label: "GMV 占比", num: true, fmt: (v) => U.pct(v) },
            { key: "avg_gmv_per_user", label: "人均 GMV", num: true, fmt: (v) => U.money(v) },
          ], users.segments || [])}
          <div class="quote" style="margin-top:12px">${U.esc(users.answer)}</div>
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">商家集中度</div><div class="card-sub">头部商家对 GMV 的贡献</div></div></div>
          <div class="pareto"><span class="big">${U.pct(shops.pareto.top_20pct_shop_share)}</span><span class="lbl">前 20% 商家贡献的 GMV</span></div>
          <div class="divider"></div>
          ${dataTable([
            { key: "shop_name", label: "商家" },
            { key: "city", label: "城市" },
            { key: "category", label: "品类" },
            { key: "gmv", label: "GMV", num: true, fmt: (v) => U.money(v) },
            { key: "gmv_share", label: "占比", num: true, fmt: (v) => U.pct(v) },
          ], shops.top_shops || [])}
          <div class="quote" style="margin-top:12px">${U.esc(shops.answer)}</div>
        </div>
      </div>
    `;
  }

  async function dimensionTab() {
    const d = await safeGet(`/api/business/dimension?metric=${state.analysisMetric}&dimension=${state.dimensionDim}`, window.MOCK.anomaly);
    const metricLabel = d.metric_label || state.analysisMetric;
    const isMoney = state.analysisMetric === "gmv";
    const fmt = isMoney ? (v) => U.money(v) : (v) => U.num(v);
    const rows = (d.rows || []).map((r) => ({ label: r.name, value: r.current, note: `变化 ${isMoney ? U.signedMoney(r.change) : U.signed(r.change)}` }));
    return `
      <div class="inline-controls" style="margin-bottom:14px">
        <span class="small muted">拆分维度</span>
        <select class="select" id="dimDimension">
          <option value="city" ${state.dimensionDim === "city" ? "selected" : ""}>城市</option>
          <option value="category" ${state.dimensionDim === "category" ? "selected" : ""}>品类</option>
        </select>
        <span class="tag-note">指标：${U.esc(metricLabel)} · 最近 3 天 vs 前 3 天</span>
      </div>
      <div class="split-2">
        <div class="card">
          <div class="card-head"><div><div class="card-title">${U.esc(metricLabel)} 分维度对比</div><div class="card-sub">当前周期规模</div></div></div>
          ${U.barList(rows, { format: fmt })}
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">明细</div><div class="card-sub">当前值、对比期、变化与贡献</div></div></div>
          ${dataTable([
            { key: "name", label: state.dimensionDim === "city" ? "城市" : "品类" },
            { key: "current", label: "当前", num: true, fmt: fmt },
            { key: "baseline", label: "对比期", num: true, fmt: fmt },
            { key: "change", label: "变化", num: true, fmt: (v) => (isMoney ? U.signedMoney(v) : U.signed(v)) },
            { key: "share", label: "占比", num: true, fmt: (v) => U.pct(v) },
            { key: "contribution_ratio", label: "贡献占比", num: true, fmt: (v) => U.pct(v) },
          ], d.rows || [])}
          <div class="quote" style="margin-top:12px">${U.esc(d.answer)}</div>
        </div>
      </div>
    `;
  }

  /* =====================================================================
     Experiment
     ===================================================================== */
  async function renderExperiment() {
    setView(loadingHtml("正在加载实验分析…"));
    const d = state.experiment || await safeGet("/api/business/experiment", window.MOCK.experiment);
    state.experiment = d;
    const exp = d.experiment;
    const lift = d.lift.relative;
    const sig = d.statistical_test.significant;
    const guardrails = dataTable([
      { key: "label", label: "护栏指标" },
      { key: "control", label: "对照组", num: true, fmt: (v, r) => (r.key === "aov" ? U.money(v, 2) : U.num(v, 1)) },
      { key: "treatment", label: "实验组", num: true, fmt: (v, r) => (r.key === "aov" ? U.money(v, 2) : U.num(v, 1)) },
      { key: "relative", label: "相对变化", num: true, fmt: (v) => `${v >= 0 ? "+" : ""}${U.pct(v)}` },
      { key: "p_value", label: "p 值", num: true, fmt: (v) => v.toFixed(4) },
      {
        key: "status", label: "结论",
        html: (r) => `<span class="${r.pass ? "guardrail-ok" : "guardrail-bad"}">${r.pass ? "✓" : "✕"} ${U.esc(r.status)}</span>`,
      },
    ], d.guardrails || []);
    const decision = d.decision;
    const decisionMeta = {
      ship: ["good", "✓", "可放量"],
      canary: ["warn", "!", "需灰度"],
      hold: ["warn", "…", "继续观测"],
      stop: ["bad", "✕", "建议停止"],
      blocked: ["bad", "✕", "结论不可用"],
    }[decision.status] || ["plain", "·", ""];
    const comparison = U.barList(
      [
        { label: "对照组 control", value: d.control.avg_gmv },
        { label: "实验组 treatment", value: d.treatment.avg_gmv },
      ],
      { format: (v) => U.money(v), colors: [U.cssVar("--series-1"), U.cssVar("--series-2")] }
    );
    const valid = [
      ["SRM 分流检查", d.srm.pass ? "通过" : "异常", `p=${d.srm.p_value.toFixed(4)}，实际 ${U.pct(d.srm.observed_ratio)}`],
      ["MDE（80% power）", U.pct(d.power.mde_relative), `当前样本能检测的最小相对效应`],
      ["样本量", U.num(d.sample.total_users), `${d.sample.control_users} vs ${d.sample.treatment_users}`],
      ["检验方法", "z 检验", "Welch t 大样本近似"],
    ].map(([l, v, h]) => `<div class="validity"><div class="l">${l}</div><div class="v">${v}</div><div class="h">${h}</div></div>`).join("");

    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>实验评估</div>
          <h1 class="page-title" style="margin-top:8px">A/B 实验</h1>
          <p class="page-sub">不只看提升幅度：同时检查显著性、置信区间、样本比例、护栏指标，再给放量建议。</p>
        </div>
        <div class="page-actions">
          <button class="btn" id="expRefresh">重新分析</button>
          <button class="btn btn-primary" id="expReport">生成实验报告</button>
        </div>
      </div>

      <div class="exp-hero">
        <div>
          <div class="exp-kicker">${U.esc(exp.status)} · ${U.esc(exp.owner)}</div>
          <div class="exp-title">${U.esc(exp.name)}</div>
          <div class="exp-hypothesis">${U.esc(exp.hypothesis)}</div>
          <div class="gap-8" style="margin-top:12px">
            ${pill(`主指标：${exp.primary_metric}`, "info")}
            ${pill(exp.design, "plain")}
            ${pill(`${exp.start} ~ ${exp.end}`, "plain")}
          </div>
        </div>
        <div class="exp-hero-metric">
          <div class="exp-kicker">主指标相对提升</div>
          <div class="exp-lift ${lift < 0 ? "down" : ""}">${lift >= 0 ? "+" : ""}${U.pct(lift)}</div>
          <div class="exp-lift-note">${U.money(d.control.avg_gmv)} → ${U.money(d.treatment.avg_gmv)} 人均 GMV</div>
          <div style="margin-top:10px">${sig ? pill(`差异显著 p=${d.statistical_test.p_value.toFixed(4)}`, "good") : pill(`不显著 p=${d.statistical_test.p_value.toFixed(4)}`, "warn")}</div>
        </div>
        <div style="grid-column:1/-1">
          <div class="exp-result-grid">
            <div class="exp-result-stat"><div class="l">95% 置信区间</div><div class="v">[${U.pct(d.confidence_interval.low_relative)}, ${U.pct(d.confidence_interval.high_relative)}]</div></div>
            <div class="exp-result-stat"><div class="l">对照组 / 实验组</div><div class="v">${U.money(d.control.avg_gmv)} / ${U.money(d.treatment.avg_gmv)}</div></div>
            <div class="exp-result-stat"><div class="l">实验样本</div><div class="v">${U.num(d.sample.total_users)} 人</div></div>
          </div>
        </div>
      </div>

      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">主指标对比</div><div class="card-sub">人均 GMV（元 / 人）</div></div></div>
          <div class="chart-legend">
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-1")}"></span>对照组</span>
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-2")}"></span>实验组</span>
          </div>
          ${comparison}
          <div class="divider"></div>
          <div class="kv"><span class="k">绝对提升</span><span class="v">${U.signedMoney(d.lift.absolute)}</span></div>
          <div class="kv"><span class="k">置信区间</span><span class="v">${U.signedMoney(d.confidence_interval.low)} ~ ${U.signedMoney(d.confidence_interval.high)}</span></div>
          <div class="kv"><span class="k">p 值</span><span class="v">${d.statistical_test.p_value.toFixed(4)}</span></div>
        </div>
        <div class="decision-card ${decision.status}">
          <div class="decision-status">${pill(decisionMeta[2], decisionMeta[0])} 决策建议</div>
          <div class="decision-label">${U.esc(decision.label)}</div>
          <div class="decision-summary">${U.esc(decision.summary)}</div>
          <div class="decision-rationale">${(decision.rationale || []).map((r) => `<div>· ${U.esc(r)}</div>`).join("")}</div>
          <div class="decision-next"><b>下一步</b><ol>${(decision.next_steps || []).map((s) => `<li>${U.esc(s)}</li>`).join("")}</ol></div>
        </div>
      </div>

      <div class="card" style="margin-top:16px">
        <div class="card-head"><div><div class="card-title">护栏指标</div><div class="card-sub">主指标提升不能以牺牲其他指标为代价</div></div>${pill("阈值：相对下降 > 5% 且显著 = 未通过", "plain")}</div>
        ${guardrails}
      </div>

      <div class="card" style="margin-top:16px">
        <div class="card-head"><div><div class="card-title">统计有效性检查</div><div class="card-sub">先确认实验本身可信，再谈业务结论</div></div></div>
        <div class="validity-grid">${valid}</div>
        <div class="notice" style="margin-top:12px">${U.esc(d.power.note)} ${U.esc(d.srm.note)} 实验数据为合成演示数据，结论仅用于展示评估方法。</div>
      </div>
    `);

    $("#expRefresh").addEventListener("click", () => {
      state.experiment = null;
      renderExperiment();
    });
    $("#expReport").addEventListener("click", () => {
      state.pendingReportType = "experiment";
      go("reports");
    });
  }

  /* =====================================================================
     Reports
     ===================================================================== */
  async function renderReports() {
    setView(loadingHtml("正在加载报告…"));
    loadMetrics().catch(() => {});
    const [list] = await Promise.all([
      safeGet("/api/reports?limit=20", { reports: [{ id: 1, title: window.MOCK.report.title, report_type: "weekly", period_start: "2026-09-08", period_end: "2026-09-14", summary: window.MOCK.report.summary, created_at: new Date().toISOString() }] }),
    ]);
    state.reportList = list.reports || [];

    if (state.pendingReportType) {
      state.reportType = state.pendingReportType;
      state.pendingReportType = null;
      await generateReport();
      return;
    }

    const typeLabel = { weekly: "经营周报", experiment: "实验复盘", adhoc: "专题分析" };
    const sectionMap = {
      weekly: ["核心结论", "核心指标", "异动归因", "转化漏斗", "用户复购与留存", "用户与商家分层", "实验评估", "行动建议", "数据说明"],
      experiment: ["核心结论", "核心指标", "实验评估", "行动建议", "数据说明"],
      adhoc: ["核心结论", "核心指标", "异动归因", "转化漏斗", "行动建议", "数据说明"],
    };
    const excerpts = getExcerpts();

    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>智能报告</div>
          <h1 class="page-title" style="margin-top:8px">智能报告</h1>
          <p class="page-sub">把指标变化、异动归因、漏斗、实验结论和行动建议组装成一份可复核、可导出的报告。</p>
        </div>
        <div class="page-actions">
          ${state.report ? `<button class="btn" id="reportPrint">打印 / PDF</button><button class="btn" id="reportCopy">复制 Markdown</button><button class="btn btn-primary" id="reportDownload">导出 .md</button>` : ""}
        </div>
      </div>

      <div class="report-layout">
        <div class="report-config">
          <div class="card">
            <div class="card-head"><div><div class="card-title">生成配置</div><div class="card-sub">选择报告类型与主指标</div></div></div>
            <div class="field">
              <label>报告类型</label>
              <select class="select" id="reportType">
                <option value="weekly" ${state.reportType === "weekly" ? "selected" : ""}>经营周报</option>
                <option value="experiment" ${state.reportType === "experiment" ? "selected" : ""}>实验复盘</option>
                <option value="adhoc" ${state.reportType === "adhoc" ? "selected" : ""}>专题分析</option>
              </select>
            </div>
            <div class="field" style="margin-top:10px">
              <label>主指标</label>
              <select class="select" id="reportMetric">
                ${[["gmv", "GMV"], ["orders", "订单量"], ["clicks", "点击量"], ["impressions", "曝光量"]].map(([k, v]) => `<option value="${k}" ${state.reportMetric === k ? "selected" : ""}>${v}</option>`).join("")}
              </select>
            </div>
            <div class="field" style="margin-top:10px">
              <label>报告结构</label>
              <div class="small muted" style="line-height:1.8">${sectionMap[state.reportType].map((s) => `✓ ${s}`).join("<br>")}</div>
            </div>
            <button class="btn btn-primary" id="reportGenerate" style="width:100%;margin-top:14px">生成报告</button>
            <div class="notice" style="margin-top:10px">报告由规则化分析生成，不是 LLM 自由撰写；每条结论都有数据依据。</div>
          </div>

          <div class="card" style="margin-top:14px">
            <div class="card-head"><div><div class="card-title">报告历史</div><div class="card-sub">最近生成</div></div></div>
            <div class="report-history">
              ${state.reportList.length ? state.reportList.map((r) => `<button class="history-item" data-report-id="${r.id}"><span class="t">${U.esc(r.title)}</span><span class="d">${U.esc(typeLabel[r.report_type] || r.report_type)} · ${U.esc((r.created_at || "").replace("T", " "))}</span></button>`).join("") : `<div class="muted small">还没有报告，点上方生成。</div>`}
            </div>
          </div>

          <div class="card" style="margin-top:14px">
            <div class="card-head"><div><div class="card-title">分析摘录</div><div class="card-sub">从问答加入的内容</div></div></div>
            ${excerpts.length ? excerpts.map((x) => `<div class="feedback-item" style="margin-bottom:8px"><div class="top"><span class="small strong">${U.esc(x.question || "分析摘录")}</span><button class="btn btn-sm btn-ghost" data-remove-excerpt="${x.id}">移除</button></div><div class="txt">${U.esc(String(x.answer || "").slice(0, 90))}</div></div>`).join("") : `<div class="muted small">在智能问答里点「加入报告草稿」，会出现在这里。</div>`}
          </div>
        </div>

        <div id="reportPreview">
          ${state.report ? renderReport(state.report) : `<div class="empty-report card"><div><div class="e-title">生成第一份报告</div><div class="muted small" style="margin-top:6px">选择类型与主指标，点击「生成报告」。<br>经营周报会包含指标、归因、漏斗、留存、分层与实验结论。</div></div></div>`}
        </div>
      </div>
    `);

    $("#reportType").addEventListener("change", (e) => {
      state.reportType = e.target.value;
      state.report = null;
      renderReports();
    });
    $("#reportMetric").addEventListener("change", (e) => {
      state.reportMetric = e.target.value;
      state.report = null;
      renderReports();
    });
    $("#reportGenerate").addEventListener("click", generateReport);
    $$("[data-report-id]").forEach((btn) => btn.addEventListener("click", () => loadReport(Number(btn.dataset.reportId))));
    $$("[data-remove-excerpt]").forEach((btn) => btn.addEventListener("click", () => {
      removeExcerpt(Number(btn.dataset.removeExcerpt));
      renderReports();
    }));
    if (state.report) {
      $("#reportPrint")?.addEventListener("click", () => window.print());
      $("#reportCopy")?.addEventListener("click", copyReportMarkdown);
      $("#reportDownload")?.addEventListener("click", downloadReportMarkdown);
    }
    const preview = $("#reportPreview");
    if (preview) {
      preview.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-report-feedback]");
        if (!btn) return;
        const up = btn.dataset.reportFeedback === "up";
        $$("[data-report-feedback]", preview).forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        sendFeedback("report", state.report?.id || "current", up);
      });
    }
    U.bindCharts(view());
  }

  async function generateReport() {
    const btn = $("#reportGenerate");
    if (btn) { btn.disabled = true; btn.textContent = "生成中…"; }
    const started = performance.now();
    track("task_started", "reports", { meta: { report_type: state.reportType } });
    try {
      let report;
      if (state.apiOk) {
        report = await api(`/api/reports/generate?type=${state.reportType}&metric=${state.reportMetric}`, { method: "POST" });
      } else {
        report = clone(window.MOCK.report);
        report.report_type = state.reportType;
        report.title = state.reportType === "experiment" ? "实验复盘：结算页改版实验" : state.reportType === "adhoc" ? "专题分析：GMV 异动归因" : report.title;
      }
      state.report = report;
      state.reportList = [{ id: report.id || "mock", title: report.title, report_type: report.report_type, created_at: new Date().toISOString(), summary: report.summary }, ...state.reportList].slice(0, 20);
      track("report_generated", "reports", { status: "success", duration_ms: performance.now() - started });
      track("task_completed", "reports", { status: "success", duration_ms: performance.now() - started });
      toast("报告已生成");
      renderReports();
    } catch (e) {
      track("report_generated", "reports", { status: "failed", duration_ms: performance.now() - started });
      track("task_failed", "reports", { status: "error", duration_ms: performance.now() - started });
      toast("生成失败：" + e.message);
      if (btn) { btn.disabled = false; btn.textContent = "生成报告"; }
    }
  }

  async function loadReport(id) {
    try {
      const r = await safeGet(`/api/reports/${id}`, window.MOCK.report);
      state.report = r;
      renderReports();
      toast("已加载报告");
    } catch (e) {
      toast("加载失败：" + e.message);
    }
  }

  function renderReport(r) {
    const typeLabel = { weekly: "经营周报", experiment: "实验复盘", adhoc: "专题分析" };
    const sections = (r.sections || []).map(renderReportSection).join("");
    const generated = r.meta?.generated_at || r.created_at || "";
    return `<div class="report-preview">
      <div class="report-head">
        <div class="report-title">${U.esc(r.title)}</div>
        <div class="report-meta">
          <span>${U.esc(typeLabel[r.report_type] || r.report_type_label || r.report_type)}</span>
          <span>${U.esc(r.period?.start || "")} ~ ${U.esc(r.period?.end || "")}</span>
          <span>主指标：${U.esc(r.metric_label || r.metric || "GMV")}</span>
          <span>生成于 ${U.esc(String(generated).replace("T", " "))}</span>
        </div>
        <div class="gap-8" style="margin-top:10px">
          ${pill("规则化分析", "info")}
          ${pill("可复核", "plain")}
          ${pill("合成演示数据", "warn")}
        </div>
      </div>
      ${sections}
      <div class="report-section">
        <div class="report-callout">${U.esc(r.meta?.disclaimer || "本报告为项目演示与评测材料，不代表真实企业业务提升。")}</div>
      </div>
      <div class="report-actions">
        <button class="btn" id="reportPrint">打印 / PDF</button>
        <button class="btn" id="reportCopy">复制 Markdown</button>
        <button class="btn btn-primary" id="reportDownload">导出 .md</button>
      </div>
      <div class="answer-tools" style="margin-top:12px">
        <span class="tiny muted">这份报告有用吗？</span>
        <button class="feedback-btn" data-report-feedback="up">👍 有用</button>
        <button class="feedback-btn negative" data-report-feedback="down">👎 没用</button>
      </div>
    </div>`;
  }

  function renderReportSection(s) {
    const d = s.data || {};
    const body = (() => {
      if (s.kind === "text") return `<p>${U.esc(s.body)}</p>`;
      if (s.kind === "kpis") {
        return `<div class="report-kpis">${(d.items || []).map((k) => {
          const info = deltaInfo(k);
          return `<div class="report-kpi"><div class="l">${U.esc(k.label)}</div><div class="v">${U.fmtValue(k.value, k.format)}</div><div class="d ${info.cls}">${info.arrow} ${info.text}</div></div>`;
        }).join("")}</div>`;
      }
      if (s.kind === "anomaly") {
        const drivers = (d.top_drivers || []).slice(0, 6).map((x) => ({ label: `${x.city || ""}·${x.category || ""}`, value: x.change }));
        const mixed = drivers.some((x) => x.value < 0);
        return `<div class="report-callout">${U.esc(d.evidence || "")}</div>
          ${mixed ? `<div class="chart-legend" style="margin-top:10px">
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--series-1")}"></span>增长</span>
            <span class="legend-item"><span class="legend-swatch" style="background:${U.cssVar("--critical")}"></span>下降</span>
          </div>` : ""}
          <div style="margin-top:12px">${U.barList(drivers, { diverging: mixed, format: (v) => U.signedMoney(v) })}</div>
          <div style="margin-top:12px">${dataTable([
            { key: "city", label: "城市" }, { key: "category", label: "品类" },
            { key: "baseline", label: "对比期", num: true, fmt: (v) => U.money(v) },
            { key: "current", label: "当前", num: true, fmt: (v) => U.money(v) },
            { key: "change", label: "变化", num: true, fmt: (v) => U.signedMoney(v) },
            { key: "contribution_ratio", label: "贡献占比", num: true, fmt: (v) => U.pct(v) },
          ], d.top_drivers || [])}</div>`;
      }
      if (s.kind === "funnel") return U.funnel(d.stages || []);
      if (s.kind === "retention") {
        return `<div class="report-kpis">
          <div class="report-kpi"><div class="l">复购率</div><div class="v">${U.pct(d.repurchase_rate)}</div></div>
          <div class="report-kpi"><div class="l">D1 回访率</div><div class="v">${U.pct(d.d1_retention || 0)}</div></div>
          <div class="report-kpi"><div class="l">人均订单数</div><div class="v">${U.num(d.avg_orders_per_user, 1)}</div></div>
          <div class="report-kpi"><div class="l">人均 GMV</div><div class="v">${U.money(d.avg_gmv_per_user)}</div></div>
        </div><div class="report-callout" style="margin-top:10px">${U.esc(d.caveats || "")}</div>`;
      }
      if (s.kind === "segments") {
        return `<div class="grid-2">
          <div>${dataTable([{ key: "tier", label: "分层" }, { key: "user_count", label: "用户数", num: true }, { key: "gmv_share", label: "GMV 占比", num: true, fmt: (v) => U.pct(v) }], d.user?.segments || [])}</div>
          <div>${dataTable([{ key: "shop_name", label: "商家" }, { key: "gmv", label: "GMV", num: true, fmt: (v) => U.money(v) }, { key: "gmv_share", label: "占比", num: true, fmt: (v) => U.pct(v) }], d.shop?.top_shops || [])}</div>
        </div>`;
      }
      if (s.kind === "experiment") {
        return `<div class="report-kpis">
          <div class="report-kpi"><div class="l">对照组</div><div class="v">${U.money(d.control?.avg_gmv)}</div></div>
          <div class="report-kpi"><div class="l">实验组</div><div class="v">${U.money(d.treatment?.avg_gmv)}</div></div>
          <div class="report-kpi"><div class="l">提升幅度</div><div class="v" style="color:var(--good)">${d.lift ? (d.lift.relative >= 0 ? "+" : "") + U.pct(d.lift.relative) : "—"}</div></div>
          <div class="report-kpi"><div class="l">p 值</div><div class="v">${d.statistical_test ? d.statistical_test.p_value.toFixed(4) : "—"}</div></div>
        </div>
        <div class="report-callout" style="margin-top:10px"><b>${U.esc(d.decision?.label || "")}</b>：${U.esc(d.decision?.summary || "")}</div>`;
      }
      if (s.kind === "recommendations") {
        return (d.items || []).map((x) => `<div class="rec-item">
          <div class="rec-priority">${pill(x.priority, x.priority === "P0" ? "bad" : x.priority === "P1" ? "warn" : "plain")}</div>
          <div class="rec-body"><div class="rec-action">${U.esc(x.action)}</div><div class="rec-evidence">依据：${U.esc(x.evidence)}</div></div>
        </div>`).join("");
      }
      return "";
    })();
    return `<section class="report-section"><h3>${U.esc(s.title)}</h3>${body}</section>`;
  }

  function reportMarkdown() {
    if (!state.report) return "";
    let md = state.report.markdown || "";
    const excerpts = getExcerpts();
    if (excerpts.length) {
      md += "\n\n## 分析摘录\n\n";
      excerpts.forEach((x, i) => {
        md += `### ${i + 1}. ${x.question || "分析摘录"}\n\n${x.answer || ""}\n\n`;
        if (x.sql) md += "```sql\n" + x.sql + "\n```\n\n";
      });
    }
    return md;
  }

  async function copyReportMarkdown() {
    const md = reportMarkdown();
    if (!md) return;
    try {
      await navigator.clipboard.writeText(md);
      toast("Markdown 已复制");
    } catch (_) {
      toast("复制失败，请使用导出 .md");
    }
  }

  function downloadReportMarkdown() {
    const md = reportMarkdown();
    if (!md) return;
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${(state.report.title || "report").replace(/[\\/:*?"<>|]/g, "_")}.md`;
    a.click();
    URL.revokeObjectURL(a.href);
    toast("已导出 Markdown");
  }

  /* =====================================================================
     Metrics catalog
     ===================================================================== */
  async function renderMetrics() {
    setView(loadingHtml("正在加载指标口径…"));
    const fallbackMetrics = window.MOCK.metrics || [];
    const data = await safeGet("/api/metrics", {
      metrics: fallbackMetrics,
      categories: ["全部", ...new Set(fallbackMetrics.map((m) => m.category))],
      summary: {
        total: fallbackMetrics.length,
        certified: fallbackMetrics.filter((m) => m.status === "certified").length,
        watch: fallbackMetrics.filter((m) => m.status === "watch").length,
      },
    });
    const metrics = data.metrics || [];
    state.metrics = metrics;
    const cats = ["全部", ...new Set(metrics.map((m) => m.category))];
    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>指标口径知识库</div>
          <h1 class="page-title" style="margin-top:8px">指标中心</h1>
          <p class="page-sub">同一个指标，运营、产品、分析师各说各话——这里把定义、公式、数据源、负责人和口径坑位统一登记。LLM 生成 SQL 前也会检索它。</p>
        </div>
        <div class="page-actions">
          <span class="pill good">${data.summary?.certified ?? 0} 个认证口径</span>
          <span class="pill warn">${data.summary?.watch ?? 0} 个观察指标</span>
        </div>
      </div>
      <div class="card tight" style="margin-bottom:16px">
        <div class="inline-controls">
          <input class="input" id="metricSearch" placeholder="搜索指标名、定义或 key…" style="min-width:280px" value="${U.esc(state.metricQuery)}" />
          <div class="chips" style="margin:0">
            ${cats.map((c) => `<button class="chip" data-cat="${U.esc(c)}" style="${state.metricCategory === c ? "background:var(--series-1);color:#fff;border-color:var(--series-1)" : ""}">${U.esc(c)}</button>`).join("")}
          </div>
        </div>
      </div>
      <div class="metric-grid" id="metricGrid"></div>
    `);
    renderMetricGrid();
    $("#metricSearch").addEventListener("input", (e) => {
      state.metricQuery = e.target.value;
      renderMetricGrid();
    });
    $$("[data-cat]").forEach((btn) => btn.addEventListener("click", () => {
      state.metricCategory = btn.dataset.cat;
      $$("[data-cat]").forEach((b) => {
        if (b.dataset.cat === state.metricCategory) {
          b.style.background = "var(--series-1)"; b.style.color = "#fff"; b.style.borderColor = "var(--series-1)";
        } else {
          b.style.background = ""; b.style.color = ""; b.style.borderColor = "";
        }
      });
      renderMetricGrid();
    }));
  }

  function renderMetricGrid() {
    const grid = $("#metricGrid");
    if (!grid) return;
    const q = state.metricQuery.trim().toLowerCase();
    const list = (state.metrics || []).filter((m) => {
      const catOk = state.metricCategory === "全部" || m.category === state.metricCategory;
      const qOk = !q || [m.key, m.name, m.definition, m.formula, ...(m.aliases || [])].join(" ").toLowerCase().includes(q);
      return catOk && qOk;
    });
    grid.innerHTML = list.length ? list.map((m) => `
      <div class="metric-card" data-metric-key="${U.esc(m.key)}">
        <div class="metric-card-top">
          <span class="metric-name">${U.esc(m.name)}</span>
          ${pill(m.status === "certified" ? "认证" : "观察", m.status === "certified" ? "good" : "warn")}
        </div>
        <div class="metric-key">${U.esc(m.key)}</div>
        <div class="metric-def">${U.esc(m.definition)}</div>
        <div class="metric-formula">${U.esc(m.formula)}</div>
        <div class="metric-tags">
          <span class="pill plain">${U.esc(m.category)}</span>
          <span class="pill plain">${U.esc(m.owner)}</span>
        </div>
      </div>`).join("") : `<div class="empty" style="grid-column:1/-1">没有匹配的指标</div>`;
    $$("[data-metric-key]", grid).forEach((card) => card.addEventListener("click", () => showMetric(card.dataset.metricKey)));
  }

  function showMetric(key) {
    const m = (state.metrics || []).find((x) => x.key === key);
    if (!m) return;
    openModal(`
      <div class="modal-head">
        <div><div class="page-title" style="font-size:22px">${U.esc(m.name)}</div><div class="metric-key">${U.esc(m.key)} · ${U.esc(m.category)}</div></div>
        <button class="icon-btn" data-close-modal>✕</button>
      </div>
      <div class="definition" style="margin-top:0"><div class="desc">${U.esc(m.definition)}</div><div class="formula">${U.esc(m.formula)}</div></div>
      <div class="metric-detail-grid" style="margin-top:16px">
        <div class="detail-block"><div class="l">数据源</div><div class="v">${U.esc(m.source)}</div></div>
        <div class="detail-block"><div class="l">统计粒度</div><div class="v">${U.esc(m.grain)}</div></div>
        <div class="detail-block"><div class="l">负责团队</div><div class="v">${U.esc(m.owner)}</div></div>
        <div class="detail-block"><div class="l">更新频率</div><div class="v">${U.esc(m.freshness)}</div></div>
        <div class="detail-block" style="grid-column:1/-1"><div class="l">维度</div><div class="v">${(m.dimensions || []).map((x) => `<span class="pill plain" style="margin:2px">${U.esc(x)}</span>`).join("")}</div></div>
        <div class="detail-block" style="grid-column:1/-1"><div class="l">口径注意事项</div><div class="v">${U.esc(m.caveats)}</div></div>
        ${(m.related || []).length ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">相关指标</div><div class="v">${m.related.map((x) => `<a href="#/metrics" data-related="${U.esc(x)}">${U.esc(x)}</a>`).join(" · ")}</div></div>` : ""}
      </div>
    `);
    $$("[data-related]", $("#modal")).forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault();
      showMetric(a.dataset.related);
    }));
  }

  /* =====================================================================
     Data management
     ===================================================================== */
  async function renderData() {
    setView(loadingHtml("正在加载数据表…"));
    const data = await safeGet("/api/data/tables", { tables: window.MOCK.tables });
    state.tables = data.tables || [];
    const rows = state.tables.map((t) => `
      <div class="table-item">
        <div style="min-width:0">
          <div class="name">${U.esc(t.table_name)} ${t.source === "builtin" ? pill("内置", "plain") : pill("上传", "info")}</div>
          <div class="meta">${U.esc(t.display_name || "")} · ${U.num(t.row_count)} 行 · ${(t.columns || []).length} 列</div>
        </div>
        <div class="gap-8">
          <button class="btn btn-sm" data-schema="${U.esc(t.table_name)}">查看结构</button>
          ${t.source !== "builtin" ? `<button class="btn btn-sm btn-danger" data-drop="${U.esc(t.table_name)}">删除</button>` : ""}
        </div>
      </div>`).join("");
    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>数据资产</div>
          <h1 class="page-title" style="margin-top:8px">数据管理</h1>
          <p class="page-sub">上传任意 CSV 自动建表、推断列类型；上传后 LLM 经动态 schema 可跨表分析。</p>
        </div>
        <div class="page-actions">${pill(state.apiOk ? "后端已连接" : "原型模式", state.apiOk ? "good" : "warn")}</div>
      </div>
      <div class="split-2">
        <div class="card">
          <div class="card-head"><div><div class="card-title">上传 CSV</div><div class="card-sub">最大 10MB，同名表覆盖</div></div></div>
          <div class="dropzone" id="dropzone">
            <div style="font-size:22px;margin-bottom:6px">⬆</div>
            <div class="big">拖拽 CSV 到这里，或点击选择文件</div>
            <div class="small muted" style="margin-top:4px">自动建表 + 列类型推断（int / float / 日期）</div>
            <input type="file" id="csvFile" accept=".csv" class="hidden" />
            <div style="margin-top:12px"><button class="btn btn-primary" id="pickFile">选择 CSV</button></div>
          </div>
          <div id="uploadOut" style="margin-top:12px"></div>
          <div class="notice" style="margin-top:12px">上传数据只走 LLM 模式（v2）分析；v1 规则模式是针对本地生活平台写死的。执行层仍然是只读 SELECT。</div>
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">已接入数据表</div><div class="card-sub">${state.tables.length} 张表 · 内置 + 上传</div></div></div>
          <div class="table-list">${rows || `<div class="muted small">暂无数据表</div>`}</div>
        </div>
      </div>
      <div class="card" style="margin-top:16px" id="schemaCard">
        <div class="card-head"><div><div class="card-title">表结构</div><div class="card-sub">点击「查看结构」查看列与类型</div></div></div>
        <div class="muted small" id="schemaOut">尚未选择数据表。</div>
      </div>
    `);

    const drop = $("#dropzone");
    const file = $("#csvFile");
    $("#pickFile").addEventListener("click", () => file.click());
    file.addEventListener("change", () => file.files[0] && uploadCsv(file.files[0]));
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("drag"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("drag"));
    drop.addEventListener("drop", (e) => {
      e.preventDefault();
      drop.classList.remove("drag");
      if (e.dataTransfer.files[0]) uploadCsv(e.dataTransfer.files[0]);
    });
    $$("[data-schema]").forEach((btn) => btn.addEventListener("click", () => showSchema(btn.dataset.schema)));
    $$("[data-drop]").forEach((btn) => btn.addEventListener("click", () => dropTable(btn.dataset.drop)));
  }

  async function uploadCsv(file) {
    const out = $("#uploadOut");
    if (!state.apiOk) {
      out.innerHTML = `<div class="error-box">原型模式无法真正上传文件。请运行 <code>python main.py</code> 后使用。</div>`;
      return;
    }
    out.innerHTML = loadingHtml("正在上传并建表…");
    track("task_started", "data", { meta: { file: file.name } });
    const fd = new FormData();
    fd.append("file", file, file.name);
    try {
      const res = await fetch("/api/data/upload", { method: "POST", body: fd });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error || res.statusText);
      out.innerHTML = `<div class="notice">已创建表 <b>${U.esc(j.table_name || file.name)}</b>，${U.num(j.row_count || 0)} 行。现在可以在智能问答里分析它。</div>`;
      track("task_completed", "data", { status: "success" });
      toast("上传成功");
      renderData();
    } catch (e) {
      out.innerHTML = `<div class="error-box">上传失败：${U.esc(e.message)}</div>`;
      track("task_failed", "data", { status: "error" });
    }
  }

  async function showSchema(table) {
    const out = $("#schemaOut");
    out.innerHTML = loadingHtml();
    try {
      const d = await safeGet(`/api/data/schema?table=${encodeURIComponent(table)}`, window.mockFor(`/api/data/schema?table=${encodeURIComponent(table)}`));
      out.innerHTML = `<div class="small muted" style="margin-bottom:8px">表 <b>${U.esc(table)}</b></div>` +
        dataTable([{ key: "name", label: "列名" }, { key: "type", label: "类型" }, { key: "date_format", label: "日期格式", fmt: (v) => v || "—" }], d.columns || []);
    } catch (e) {
      out.innerHTML = `<div class="error-box">${U.esc(e.message)}</div>`;
    }
  }

  async function dropTable(name) {
    if (!state.apiOk) return toast("原型模式无法删除");
    if (!confirm(`确认删除表 ${name}？`)) return;
    try {
      await api(`/api/data/tables/${encodeURIComponent(name)}`, { method: "DELETE" });
      toast("已删除");
      renderData();
    } catch (e) {
      toast("删除失败：" + e.message);
    }
  }

  /* =====================================================================
     Quality / evaluation
     ===================================================================== */
  async function renderQuality() {
    setView(loadingHtml("正在加载质量看板…"));
    const [pm, runs, fb] = await Promise.all([
      safeGet("/api/product/metrics?days=30", window.MOCK.productMetrics),
      safeGet("/api/eval/runs", window.mockFor("/api/eval/runs")),
      safeGet("/api/product/feedback?limit=20", { feedback: window.MOCK.feedback }),
    ]);
    state.productMetrics = pm;
    state.evalRuns = runs;
    state.feedback = fb.feedback || [];
    const comp = runs.comparison || [];
    const usage = (pm.feature_usage || []).map((x) => ({ label: x.module, value: x.tasks }));
    const daily = (pm.daily_tasks || []);
    const dailyChart = daily.length >= 2
      ? U.lineChart(
          [
            { name: "开始", points: daily.map((x) => ({ x: x.date, y: x.started })) },
            { name: "完成", points: daily.map((x) => ({ x: x.date, y: x.completed })) },
          ],
          { height: 220, compactY: false, yDigits: 0, label: "每日任务量" }
        )
      : daily.length === 1
        ? U.barList(
            [
              { label: "发起", value: daily[0].started },
              { label: "完成", value: daily[0].completed },
              { label: "失败", value: daily[0].failed },
            ],
            { format: (v) => `${U.num(v)} 次` }
          )
        : `<div class="chart-empty">暂无任务事件。去智能问答或生成一份报告，埋点会开始记录。</div>`;
    const csatValue = pm.feedback_count ? `${U.num(pm.csat, 1)}<span style="font-size:14px;color:var(--ink-3)"> / 5</span>` : `—<span style="font-size:14px;color:var(--ink-3)"> / 5</span>`;
    const evalTable = dataTable([
      { key: "label", label: "评测" },
      { key: "mode", label: "模式" },
      { key: "model", label: "模型", fmt: (v) => v || "—" },
      { key: "num_cases", label: "case", num: true },
      { key: "passed", label: "通过", num: true },
      { key: "accuracy", label: "正确率", num: true, fmt: (v) => U.pct(v) },
      { key: "total_latency_ms", label: "耗时", num: true, fmt: (v) => `${U.num(v, 0)}ms` },
      { key: "est_cost_usd", label: "成本", num: true, fmt: (v) => `$${Number(v || 0).toFixed(4)}` },
      { key: "created_at", label: "时间", fmt: (v) => String(v || "").replace("T", " ").slice(0, 16) },
    ], runs.runs || []);
    const displayComp = comp.length ? dataTable([
      { key: "mode", label: "模式" },
      { key: "model", label: "模型", fmt: (v) => v || "规则" },
      { key: "run_count", label: "运行次数", num: true },
      { key: "avg_accuracy", label: "平均正确率", num: true, fmt: (v) => U.pct(v) },
      { key: "avg_latency_ms", label: "平均耗时", num: true, fmt: (v) => `${U.num(v, 0)}ms` },
      { key: "total_cost_usd", label: "累计成本", num: true, fmt: (v) => `$${Number(v || 0).toFixed(4)}` },
    ], comp) : `<div class="muted small">还没有评测记录。</div>`;

    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>效果评估</div>
          <h1 class="page-title" style="margin-top:8px">评测与质量</h1>
          <p class="page-sub">回答是否可信、用户是否完成、失败在哪一步、报告是否完整——用指标而不是感觉来回答。</p>
        </div>
        <div class="page-actions">
          <button class="btn" id="runProductEval">跑分析一致性评测</button>
          <button class="btn btn-primary" id="runSqlEval">跑 NL2SQL 评测</button>
        </div>
      </div>

      <div class="quality-hero">
        <div class="stat"><div class="stat-label">任务完成率</div><div class="stat-value">${U.pct(pm.task_completion_rate)}</div><div class="stat-note">${pm.tasks.completed} 完成 · ${pm.tasks.failed} 失败 · ${pm.tasks.started} 发起</div></div>
        <div class="stat"><div class="stat-label">SQL 执行成功率</div><div class="stat-value">${pm.sql_executions?.attempts ? U.pct(pm.sql_execution_success_rate) : "—"}</div><div class="stat-note">${pm.sql_executions?.success ?? 0} / ${pm.sql_executions?.attempts ?? 0} 次执行</div></div>
        <div class="stat"><div class="stat-label">平均任务耗时</div><div class="stat-value">${U.num((pm.avg_task_duration_ms || 0) / 1000, 2)}s</div><div class="stat-note">从发起到拿到结果</div></div>
        <div class="stat"><div class="stat-label">用户满意度</div><div class="stat-value">${csatValue}</div><div class="stat-note">${pm.feedback_count ? `${pm.feedback_count} 条反馈 · 有用率 ${U.pct(pm.helpful_rate)}` : "还没有反馈，去问答里点「有用 / 没用」"}</div></div>
        <div class="stat"><div class="stat-label">报告生成成功率</div><div class="stat-value">${U.pct(pm.report_success_rate)}</div><div class="stat-note">${pm.report_success} / ${pm.report_attempts} 次</div></div>
      </div>

      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">每日任务量</div><div class="card-sub">开始 vs 完成，缺口就是失败或放弃</div></div></div>
          ${dailyChart}
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">功能使用分布</div><div class="card-sub">按完成的任务数统计</div></div></div>
          ${usage.length ? U.barList(usage, { format: (v) => `${U.num(v)} 次` }) : `<div class="chart-empty">暂无任务事件</div>`}
          <div class="quality-note" style="margin-top:14px">${(pm.notes || [])[0] || "演示环境事件量小，仅用于验证口径。"}</div>
        </div>
      </div>

      <div class="card" style="margin-top:16px">
        <div class="card-head"><div><div class="card-title">评测工作台</div><div class="card-sub">版本对比：正确率 / 延迟 / token / 成本</div></div><button class="btn btn-sm" id="refreshEval">刷新</button></div>
        <div class="tabs" style="margin-bottom:12px"><button class="tab active">版本对比</button></div>
        ${displayComp}
        <div class="divider"></div>
        <div class="small muted" style="margin-bottom:8px">最近运行</div>
        ${evalTable}
        <div class="table-note">NL2SQL 用结果集比对（execution accuracy）；分析一致性评测校验贡献度守恒、漏斗单调、实验统计自洽、报告完整性等 10 项。</div>
      </div>

      <div class="split-2" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">最近反馈</div><div class="card-sub">来自回答 / 报告的主动评分；分析反馈可通过 API 记录</div></div></div>
          ${state.feedback.length ? `<div class="feedback-list">${state.feedback.map((f) => `<div class="feedback-item">
            <div class="top"><span class="small strong">${U.esc(f.target_type)}</span><span class="stars">${"★".repeat(f.rating || 0)}${"☆".repeat(5 - (f.rating || 0))}</span></div>
            ${f.comment ? `<div class="txt">${U.esc(f.comment)}</div>` : `<div class="txt muted">未填写文字反馈</div>`}
          </div>`).join("")}</div>` : `<div class="muted small">还没有反馈。在智能问答里点「有用 / 没用」即可产生。</div>`}
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">怎么读这些指标</div><div class="card-sub">项目评测，不是真实企业效果</div></div></div>
          <div class="quality-note">这里的事件与反馈来自演示环境（可能包含你刚才的点击）。指标用于验证埋点链路与产品口径，不代表真实用户表现，也不代表真实业务提升。</div>
          <div class="divider"></div>
          <div class="kv"><span class="k">离线正确率</span><span class="v">结果集比对 · 16 cases</span></div>
          <div class="kv"><span class="k">分析结果准确率</span><span class="v">一致性口径 · 10 项</span></div>
          <div class="kv"><span class="k">可用性测试</span><span class="v">方案见 docs/PRODUCT_EVALUATION.md</span></div>
          <div class="kv"><span class="k">过度声明防护</span><span class="v">报告与页面均标注合成数据</span></div>
        </div>
      </div>
    `);

    $("#runSqlEval").addEventListener("click", () => runEval("v1"));
    $("#runProductEval").addEventListener("click", () => runEval("product"));
    $("#refreshEval").addEventListener("click", renderQuality);
  }

  async function runEval(mode) {
    if (!state.apiOk) return toast("原型模式无法触发评测，请启动后端");
    const label = mode === "product" ? "分析一致性评测" : "NL2SQL 评测";
    track("task_started", "quality", { meta: { mode } });
    toast(`正在跑${label}…`);
    try {
      const r = await api(`/api/eval/run?mode=${mode}`, { method: "POST" });
      toast(`${label}完成：${r.passed}/${r.num_cases} 通过`);
      track("task_completed", "quality", { status: "success" });
      renderQuality();
    } catch (e) {
      track("task_failed", "quality", { status: "error" });
      toast("评测失败：" + e.message);
    }
  }

  /* =====================================================================
     Routing / boot
     ===================================================================== */
  function syncRoute() {
    const raw = (location.hash || "#/home").replace(/^#\/?/, "");
    const route = ROUTES[raw] ? raw : "home";
    state.route = route;
    $$("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.route === route));
    const crumb = $("#crumb");
    crumb.innerHTML = `<b>${ROUTES[route]}</b> <span style="margin:0 6px">/</span> DataInsight Studio`;
    document.title = `${ROUTES[route]} · DataInsight Studio`;
    $("#sidebar").classList.remove("open");
    $("#sidebarBackdrop").classList.remove("show");
    track("page_view", route);
  }

  async function render() {
    syncRoute();
    try {
      if (state.route === "home") await renderHome();
      else if (state.route === "ask") await renderAsk();
      else if (state.route === "analysis") renderAnalysis();
      else if (state.route === "experiment") await renderExperiment();
      else if (state.route === "reports") await renderReports();
      else if (state.route === "metrics") await renderMetrics();
      else if (state.route === "data") await renderData();
      else if (state.route === "quality") await renderQuality();
    } catch (e) {
      console.error(e);
      setView(`<div class="page-head"><div><h1 class="page-title">页面加载失败</h1></div></div>${errorHtml(e)}`);
    }
  }

  async function checkApi() {
    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      state.apiOk = res.ok;
    } catch (_) {
      state.apiOk = false;
    }
    const badge = $("#apiBadge");
    badge.textContent = state.apiOk ? "已连接 · 合成演示数据" : "原型模式 · 本地模拟数据";
    badge.className = "demo-badge " + (state.apiOk ? "live" : "mock");
  }

  window.addEventListener("hashchange", render);

  (async function boot() {
    initTheme();
    await checkApi();
    await render();
  })();
})();
