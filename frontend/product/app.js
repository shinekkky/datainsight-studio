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
    tasks: [],
    traces: [],
    traceId: null,
    traceDetail: null,
    benchmark: null,
    benchmarkResult: null,
    experimentResult: null,
    experimentType: null,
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
    traces: "执行 Trace",
  };

  const NODE_LABEL = {
    intent: "意图识别",
    schema_retrieval: "Schema 检索",
    plan: "分析计划",
    llm_call: "模型调用",
    sql_generation: "SQL 生成",
    sql_validation: "SQL 校验",
    sql_execution: "SQL 执行",
    error_repair: "错误修正",
    result_validation: "结果校验",
    conclusion: "结论生成",
    evidence_validation: "证据校验",
    analysis_execution: "分析执行",
  };

  const KIND_LABEL = {
    overview: "经营总览",
    sql_query: "SQL 查询",
    anomaly: "异动诊断",
    funnel: "转化漏斗",
    retention: "留存复购",
    dimension: "多维对比",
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
          <div class="kv" style="padding:9px 0;border-bottom:1px solid var(--line);${h.task_id ? "cursor:pointer" : ""}" ${h.task_id ? `data-task-id="${U.esc(h.task_id)}"` : ""}>
            <div style="min-width:0">
              <div class="small" style="font-weight:700;color:var(--ink)">${U.esc(h.question || h.answer || KIND_LABEL[h.kind] || h.kind).slice(0, 42)}</div>
              <div class="tiny muted">${U.esc(KIND_LABEL[h.kind] || h.kind)} · ${U.esc((h.created_at || "").replace("T", " "))}${h.task_id ? ` · <span class="mono">${U.esc(h.task_id)}</span>` : ""}</div>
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

    const dq = overview.data_quality || {};
    const dataStatus = dq.status || "normal";
    const statusCls = dataStatus === "normal" ? "good" : dataStatus === "delayed" ? "warn" : "bad";
    const lastUpdated = dq.last_updated ? String(dq.last_updated).replace("T", " ").slice(0, 16) : "—";
    setView(`
      <section class="card" style="padding:24px 24px 20px;background:linear-gradient(135deg,var(--surface) 0%,var(--series-1-soft) 120%)">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:18px;flex-wrap:wrap">
          <div style="min-width:0">
            <span class="pill info"><span class="dot"></span>业务分析工作台</span>
            <h1 class="page-title" style="font-size:30px;margin-top:10px">今天想了解什么？</h1>
            <p class="page-sub">用自然语言取数，用标准工作台做分析，用可验证的证据支撑决策。${state.apiOk ? "" : " 当前为原型模式，数据来自本地模拟。"}</p>
          </div>
          <div class="tiny muted" style="text-align:right;line-height:1.8">
            ${pill(`数据${dq.status_label || "状态未知"}`, statusCls)}<br>
            数据周期 <b style="color:var(--ink)">${U.esc(overview.data_range?.start || "—")} ~ ${U.esc(overview.data_range?.end || "—")}</b><br>
            最后更新 <b style="color:var(--ink)">${U.esc(lastUpdated)}</b><br>
            ${U.esc(dq.source || "合成演示数据")}
          </div>
        </div>
        <form id="homeAsk" class="ask-hero-row" style="margin-top:18px">
          <input class="input" id="homeAskInput" autocomplete="off" placeholder="例如：最近 7 天 GMV 趋势如何？为什么下降了？" aria-label="输入问题" />
          <button class="btn btn-primary" type="submit">开始分析 →</button>
        </form>
        <div class="chips">
          ${["最近 7 天 GMV 趋势如何？", "哪个城市 GMV 最高？", "为什么最近 GMV 下降了？", "实验组的表现是否显著？"].map((q) => `<button class="chip" data-home-q="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
        </div>
        ${dataStatus !== "normal" ? `<div class="notice" style="margin-top:12px">${U.esc(dq.note || "数据状态需要关注，请先确认数据是否最新。")}</div>` : ""}
      </section>

      <div class="stat-grid" style="margin-top:18px">${kpis}</div>

      <div class="split-2" style="margin-top:18px">
        <div class="card">
          <div class="card-head">
            <div><div class="card-title">异常提醒</div><div class="card-sub">最近 3 天 vs 前 3 天，城市维度贡献额</div></div>
            <a class="btn btn-sm btn-ghost" href="#/analysis">查看异动诊断 →</a>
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
          <div class="kv"><span class="k">最后更新</span><span class="v">${U.esc(lastUpdated)}</span></div>
          <div class="kv"><span class="k">数据状态</span><span class="v">${U.esc(dataStatus === "normal" ? "正常" : dq.status_label || dataStatus)}</span></div>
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
    $$("[data-task-id]").forEach((el) => el.addEventListener("click", () => showTask(el.dataset.taskId)));
  }

  /* =====================================================================
     Ask
     ===================================================================== */
  async function renderAsk() {
    const [overview] = await Promise.all([
      safeGet("/api/business/overview", window.MOCK.overview).catch(() => state.overview),
      loadMetrics().catch(() => {}),
    ]);
    if (overview) state.overview = overview;
    const dq = state.overview?.data_quality || {};
    const askLastUpdated = dq.last_updated ? String(dq.last_updated).replace("T", " ").slice(0, 16) : "—";
    const askStatusCls = dq.status === "normal" ? "good" : dq.status === "delayed" ? "warn" : "bad";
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
            ${["最近天津哪个品类的 GMV 最高？", "各城市 GMV 排名", "最近 7 天订单量趋势", "GMV 怎么样？"].map((q) => `<button class="chip" data-ask-example="${U.esc(q)}">${U.esc(q)}</button>`).join("")}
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
              <div><span class="k">时间</span> ${U.esc(state.overview?.data_range?.start || "2026-09-08")} ~ ${U.esc(state.overview?.data_range?.end || "2026-09-14")}</div>
              <div><span class="k">维度</span> 城市 × 品类 × 日期</div>
              <div><span class="k">更新</span> ${U.esc(askLastUpdated)} ${pill(`数据${dq.status_label || "未知"}`, askStatusCls)}</div>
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
        <div class="msg"><div class="msg-avatar">DS</div><div class="msg-bubble"><div class="answer-card"><div class="typing"><span class="dots"><span></span><span></span><span></span></span> 正在检索口径、生成 SQL 并执行查询…</div></div></div></div>`;
    }
    const user = `<div class="msg user"><div class="msg-bubble">${U.esc(item.question)}</div><div class="msg-avatar">你</div></div>`;
    if (item.error) {
      return user + `<div class="msg"><div class="msg-avatar">DS</div><div class="msg-bubble"><div class="answer-card">
        <div class="error-box"><b>这次没有完成：</b>${U.esc(item.error)}<br><span class="small muted">${state.askMode === "llm" ? "LLM 模式需要后端配置 ANTHROPIC_API_KEY；也可以切回规则模式 v1。" : "可以换一种问法，或查看右侧示例问题。"}</span></div>
      </div></div></div>`;
    }
    const status = item.status || item.result?.status || "ok";
    if (status !== "ok") {
      return user + `<div class="msg"><div class="msg-avatar">DS</div><div class="msg-bubble">${renderAskStatus(item, status)}</div></div>`;
    }
    return user + `<div class="msg"><div class="msg-avatar">DS</div><div class="msg-bubble">${answerCard(item)}</div></div>`;
  }

  function renderAskStatus(item, status) {
    const r = item.result || {};
    const suggestions = r.suggestions || [];
    const chipHtml = suggestions.length
      ? `<div class="chips" style="margin-top:12px">${suggestions.map((q) => `<button class="chip" data-ask-suggestion="${U.esc(q)}">${U.esc(q)}</button>`).join("")}</div>`
      : "";
    const meta = `<div class="answer-meta">${pill(item.mode === "llm" ? "LLM 模式 v2" : "规则模式 v1", item.mode === "llm" ? "orange" : "info")}${item.latency ? pill(`${Math.round(item.latency)} ms`, "plain") : ""}${r.task_id ? pill(`任务 ${r.task_id}`, "plain") : ""}</div>`;
    if (status === "needs_clarification") {
      const missing = (r.missing || []).map((x) => `<span class="pill warn" style="margin:2px">${U.esc(x)}</span>`).join("");
      return `<div class="answer-card">
        ${meta}
        <div class="answer-text"><b>还差一点信息。</b> ${U.esc(r.answer || "请补充时间范围、指标或分析维度。")}</div>
        ${missing ? `<div style="margin-top:10px"><div class="tiny muted" style="margin-bottom:6px">需要补充</div>${missing}</div>` : ""}
        ${chipHtml}
        <details class="trace" style="margin-top:10px"><summary>为什么不能直接回答？</summary>
          <div class="step-text">缺少时间范围或维度时，系统不猜默认值，避免给出看似正确但口径不明的结论。</div>
        </details>
      </div>`;
    }
    if (status === "insufficient_data") {
      return `<div class="answer-card">
        ${meta}
        <div class="answer-text"><b>当前数据不足以支持结论。</b> ${U.esc(r.answer || "查询结果为空或样本不足，系统不会据此生成业务结论。")}</div>
        <div class="notice" style="margin-top:10px">可以放宽时间范围、减少筛选条件，或先到「数据管理」确认数据覆盖范围。</div>
        ${chipHtml}
      </div>`;
    }
    if (status === "unsupported") {
      return `<div class="answer-card">
        ${meta}
        <div class="answer-text"><b>这个问题暂不支持。</b> ${U.esc(r.answer || "当前版本只覆盖预设的取数与分析问法。")}</div>
        ${chipHtml}
        <div class="answer-tools" style="margin-top:12px">
          <a class="btn btn-sm btn-primary" href="#/analysis">去指标分析</a>
          <button class="btn btn-sm" data-ask-mode="llm">切换 LLM 模式 v2</button>
        </div>
      </div>`;
    }
    return `<div class="answer-card">
      ${meta}
      <div class="error-box"><b>这次没有完成：</b>${U.esc(r.error || r.answer || "未知错误")}</div>
      ${chipHtml}
    </div>`;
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
    const task = r.task_id ? pill(`任务 ${r.task_id}`, "plain") : "";
    const tokens = r.usage && (r.usage.input_tokens || r.usage.output_tokens)
      ? pill(`${r.usage.input_tokens || 0} in / ${r.usage.output_tokens || 0} out`, "plain")
      : "";
    return `<div class="answer-card">
      <div class="answer-meta">
        ${pill(modeLabel, item.mode === "llm" ? "orange" : "info")}
        ${pill(`${rows.length} 行结果`, "plain")}
        ${item.latency ? pill(`${Math.round(item.latency)} ms`, "plain") : ""}
        ${truncated}${model}${tokens}${task}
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
        return;
      }
      const suggestion = e.target.closest("[data-ask-suggestion]");
      if (suggestion) {
        askQuestion(suggestion.dataset.askSuggestion);
        return;
      }
      const modeBtn = e.target.closest("[data-ask-mode]");
      if (modeBtn) {
        state.askMode = modeBtn.dataset.askMode;
        renderAsk();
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
      item.status = result.status || (result.error ? "failed" : (result.rows?.length ? "ok" : result.sql ? "insufficient_data" : "needs_clarification"));
      if (result.error && item.status === "ok") {
        item.error = result.error;
        item.status = "failed";
      }
      if (item.status === "ok") {
        track("task_completed", "ask", { status: "success", duration_ms: item.latency });
      } else {
        track("task_failed", "ask", { status: item.status, duration_ms: item.latency });
      }
    } catch (e) {
      item.pending = false;
      item.error = e.message || String(e);
      item.status = "failed";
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
    $$("[data-tab-link]").forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault();
      state.analysisTab = a.dataset.tabLink;
      renderAnalysis();
    }));
  }

  function taskNote(label, data) {
    return data && data.task_id ? `${label} · ${data.task_id}` : label;
  }

  function fiveQuestionsCard(items, note = "") {
    return `<div class="card" style="margin-bottom:16px">
      <div class="card-head">
        <div><div class="card-title">结论五问</div><div class="card-sub">变化是什么 → 集中在哪里 → 哪些因素可能相关 → 证据是什么 → 下一步做什么</div></div>
        ${note ? pill(note, "plain") : ""}
      </div>
      <div class="step-list" style="margin-top:2px">
        ${items.map((x) => `<div class="step-item">
          <div class="step-num">${U.esc(x.n)}</div>
          <div class="step-body"><div class="step-title">${U.esc(x.q)}</div><div class="step-text">${x.a}</div></div>
        </div>`).join("")}
      </div>
    </div>`;
  }

  async function overviewTab() {
    const o = state.overview || await safeGet("/api/business/overview", window.MOCK.overview);
    state.overview = o;
    await loadMetrics().catch(() => {});
    const metric = (state.metrics || []).find((m) => m.key === state.analysisMetric);
    const gmvKpi = (o.kpis || []).find((k) => k.key === "gmv") || (o.kpis || [])[0];
    const topDriver = (o.anomaly_preview || [])[0];
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: gmvKpi ? `${U.esc(gmvKpi.label)} 当前周期 ${U.fmtValue(gmvKpi.value, gmvKpi.format)}，对比期 ${U.fmtValue(gmvKpi.baseline, gmvKpi.format)}，${U.esc(deltaInfo(gmvKpi).text)}。` : "暂无可用指标。" },
      { n: "2", q: "变化集中在哪里？", a: topDriver ? `城市维度贡献最大的变化来自 <b>${U.esc(topDriver.name)}</b>：${U.signedMoney(topDriver.change)}，贡献占比 ${U.pct(topDriver.contribution_ratio)}。` : "当前维度没有明显变化。" },
      { n: "3", q: "哪些因素可能相关？", a: "总览只展示 KPI 与贡献预览；具体归因需要进入异动诊断。这里描述的是相关与贡献，不判定因果。" },
      { n: "4", q: "证据是什么？", a: `数据周期 ${U.esc(o.data_range.start)} ~ ${U.esc(o.data_range.end)}（${U.esc(o.data_range.days)} 天），对比期 ${U.esc(o.baseline_period.start)} ~ ${U.esc(o.baseline_period.end)}；指标口径见指标中心。` },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/analysis" data-tab-link="anomaly">进入异动诊断</a>定位贡献维度，或直接<a href="#/reports">生成经营报告</a>。` },
    ], taskNote("总览", o));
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
      ${five}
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
    const topDriversText = (d.top_drivers || []).slice(0, 3)
      .map((x) => `${x.city}·${x.category} ${U.signedMoney(x.change)}（贡献 ${U.pct(x.contribution_ratio)}）`)
      .join("；") || "当前没有明显驱动维度";
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: `${U.esc(d.metric_label)} 从对比期 ${U.money(d.baseline_period.total)} 变为当前 ${U.money(d.current_period.total)}，变化 <b>${U.signedMoney(d.change.absolute)}</b>（${U.pct(d.change.relative)}）。` },
      { n: "2", q: "变化集中在哪里？", a: U.esc(topDriversText) + "。" },
      { n: "3", q: "哪些因素可能相关？", a: "贡献度拆解指出变化集中的城市 × 品类；这是相关与贡献，不是确定的因果结论。下一步应结合漏斗或单变量实验验证。" },
      { n: "4", q: "证据是什么？", a: U.esc(d.evidence || "见下方贡献明细。") },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/analysis" data-tab-link="funnel">查看转化漏斗</a>定位损耗环节，或<a href="#/reports">生成专题报告</a>沉淀结论。` },
    ], taskNote(d.metric_label, d));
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
      <div class="table-note" style="margin:-4px 0 14px">
        当前异动诊断支持 GMV / 订单量 / 点击量 / 曝光量；下单转化率请在「转化漏斗」查看。
        渠道字段尚未接入，当前用城市 × 品类承接。
      </div>
      ${five}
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
    const stageText = (d.stages || []).map((s) => `${s.label} ${U.num(s.value)}`).join(" → ");
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: U.esc(d.answer || `${stageText}。`) },
      { n: "2", q: "变化集中在哪里？", a: `最大损耗环节是 <b>${U.esc(d.bottleneck?.label || "—")}</b>：${U.esc(d.bottleneck?.hint || "")}` },
      { n: "3", q: "哪些因素可能相关？", a: "漏斗只定位损耗环节，不直接判定原因；建议一次只改一个环节做单变量实验，避免把多个改动混在一起。" },
      { n: "4", q: "证据是什么？", a: `统计窗口 ${U.esc(d.window?.start || "—")} ~ ${U.esc(d.window?.end || "—")}；CTR = 点击 / 曝光，点击转化 = 下单 / 点击，且先汇总再相除。` },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/experiment">设计 A/B 实验</a>验证损耗环节的优化方案，或<a href="#/reports">生成报告</a>。` },
    ], taskNote("漏斗", d));
    return `
      <div class="inline-controls" style="margin-bottom:14px">
        <span class="small muted">拆分维度</span>
        <select class="select" id="funnelDim">
          <option value="city" ${state.funnelDim === "city" ? "selected" : ""}>城市</option>
          <option value="category" ${state.funnelDim === "category" ? "selected" : ""}>品类</option>
        </select>
        <span class="tag-note">最近 7 天 · ${U.esc(d.window.start)} ~ ${U.esc(d.window.end)}</span>
      </div>
      ${five}
      <div class="split-2">
        <div class="card">
          <div class="card-head"><div><div class="card-title">曝光 → 点击 → 下单</div><div class="card-sub">条形长度按相对曝光的比例绘制</div></div></div>
          ${U.funnel(d.stages)}
          <div class="funnel-callout" style="margin-top:16px"><span>⚠</span><div><b>主要损耗点：${U.esc(d.bottleneck.label)}</b><br>${U.esc(d.bottleneck.hint)} 建议优先做单变量实验验证，而不是同时改多个环节。</div></div>
        </div>
        <div class="card">
          <div class="card-head"><div><div class="card-title">分维度转化</div><div class="card-sub">先汇总再相除，避免小流量日期拉偏</div></div></div>
          ${dataTable(cols, d.by_dimension || [])}
          <div class="table-note">CTR = 点击 / 曝光；点击转化 = 下单 / 点击。分母为 0 时记 0。数据源：daily_metrics（合成演示数据）。</div>
        </div>
      </div>
    `;
  }

  async function retentionTab() {
    const d = await safeGet("/api/business/retention", window.MOCK.retention);
    const dist = (d.activity_distribution || d.distribution || []).map((x) => ({ label: x.bucket, value: x.users, note: `占比 ${U.pct(x.share)}` }));
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: `复购率 <b>${U.pct(d.repurchase_rate)}</b>（${d.repeat_users} / ${d.total_users} 人），D1 回访率 ${U.pct(d.d1_retention || 0)}，人均 ${U.num(d.avg_orders_per_user, 1)} 单。` },
      { n: "2", q: "变化集中在哪里？", a: "本页展示整体留存口径；分城市 / 品类差异请到「用户/商家分层」与「多维对比」查看。" },
      { n: "3", q: "哪些因素可能相关？", a: `${U.esc(d.caveats || "")} 这是口径限制，不能直接当作业务原因。` },
      { n: "4", q: "证据是什么？", a: `观察窗口 ${U.esc(d.window.start)} ~ ${U.esc(d.window.end)}；Cohort 按首单日期分组，展示 D0–D6 回访率。` },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/analysis" data-tab-link="segments">查看用户分层</a>判断差异是否集中在某类用户，或<a href="#/reports">生成报告</a>。` },
    ], taskNote("留存", d));
    return `
      <div class="stat-grid">
        <div class="stat"><div class="stat-label">复购率</div><div class="stat-value">${U.pct(d.repurchase_rate)}</div><div class="stat-note">${d.repeat_users} / ${d.total_users} 人</div></div>
        <div class="stat"><div class="stat-label">D1 回访率</div><div class="stat-value">${U.pct(d.d1_retention || 0)}</div><div class="stat-note">首单次日仍活跃</div></div>
        <div class="stat"><div class="stat-label">人均订单数</div><div class="stat-value">${U.num(d.avg_orders_per_user, 1)}</div><div class="stat-note">单 / 人</div></div>
        <div class="stat"><div class="stat-label">人均 GMV</div><div class="stat-value">${U.money(d.avg_gmv_per_user)}</div><div class="stat-note">元 / 人</div></div>
      </div>
      ${five}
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
          <div class="table-note">复购率 = 下单次数 ≥ 2 的用户 / 下单用户；D1 回访率 = 首单次日仍活跃用户 / cohort 用户。数据源：user_orders（合成演示数据）。</div>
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
    const highTier = (users.segments || [])[0];
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: `${U.esc(users.answer || "")} ${U.esc(shops.answer || "")}` },
      { n: "2", q: "变化集中在哪里？", a: highTier ? `用户侧：${U.esc(highTier.tier)} ${highTier.user_count} 人，贡献 ${U.pct(highTier.gmv_share)} GMV；商家侧：前 20% 商家贡献 ${U.pct(shops.pareto?.top_20pct_shop_share || 0)} GMV。` : "暂无分层数据。" },
      { n: "3", q: "哪些因素可能相关？", a: "分层只描述结构集中度，不判定原因；头部集中可能来自供给、品类结构或用户行为，需要结合多维与漏斗继续看。" },
      { n: "4", q: "证据是什么？", a: `共 ${users.total_users} 个下单用户；用户按累计 GMV 切三档，商家按 GMV 排序计算前 20% 集中度。` },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/analysis" data-tab-link="dimension">查看多维对比</a>确认集中在哪些城市 / 品类，或<a href="#/reports">生成报告</a>。` },
    ], taskNote("分层", users));
    return `
      ${five}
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
    const path = `/api/business/dimension?metric=${state.analysisMetric}&dimension=${state.dimensionDim}`;
    const d = await safeGet(path, window.mockFor ? window.mockFor(path) : window.MOCK.anomaly);
    const metricLabel = d.metric_label || state.analysisMetric;
    const isMoney = state.analysisMetric === "gmv";
    const fmt = isMoney ? (v) => U.money(v) : (v) => U.num(v);
    const rows = (d.rows || []).map((r) => ({ label: r.name, value: r.current, note: `变化 ${isMoney ? U.signedMoney(r.change) : U.signed(r.change)}` }));
    const topRow = (d.rows || [])[0];
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: `${U.esc(metricLabel)} 当前周期合计 ${fmt(d.total_current || 0)}，变化 <b>${isMoney ? U.signedMoney(d.total_change || 0) : U.signed(d.total_change || 0)}</b>。` },
      { n: "2", q: "变化集中在哪里？", a: topRow ? `当前 ${state.dimensionDim === "city" ? "城市" : "品类"} 中，${U.esc(topRow.name)} 规模最大（${fmt(topRow.current)}），贡献占比 ${U.pct(topRow.contribution_ratio)}。` : "暂无维度数据。" },
      { n: "3", q: "哪些因素可能相关？", a: "多维对比展示维度结构，不直接判定原因；需要结合异动诊断与漏斗继续验证。" },
      { n: "4", q: "证据是什么？", a: `对比期 ${U.esc(d.baseline_period?.start || "—")} ~ ${U.esc(d.baseline_period?.end || "—")}，当前期 ${U.esc(d.current_period?.start || "—")} ~ ${U.esc(d.current_period?.end || "—")}；指标口径见指标中心。` },
      { n: "5", q: "接下来怎么办？", a: `<a href="#/analysis" data-tab-link="anomaly">进入异动诊断</a>看贡献拆解，或<a href="#/reports">生成报告</a>。` },
    ], taskNote(metricLabel, d));
    return `
      <div class="inline-controls" style="margin-bottom:14px">
        <span class="small muted">拆分维度</span>
        <select class="select" id="dimDimension">
          <option value="city" ${state.dimensionDim === "city" ? "selected" : ""}>城市</option>
          <option value="category" ${state.dimensionDim === "category" ? "selected" : ""}>品类</option>
        </select>
        <span class="tag-note">指标：${U.esc(metricLabel)} · 最近 3 天 vs 前 3 天</span>
      </div>
      ${five}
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
    const five = fiveQuestionsCard([
      { n: "1", q: "发生了什么？", a: `主指标人均 GMV 从对照组 ${U.money(d.control.avg_gmv)} 变为实验组 ${U.money(d.treatment.avg_gmv)}，相对提升 <b>${lift >= 0 ? "+" : ""}${U.pct(lift)}</b>。` },
      { n: "2", q: "变化集中在哪里？", a: `差异体现在实验组整体；SRM 检查${d.srm.pass ? "通过" : "异常"}（p=${d.srm.p_value.toFixed(4)}，实际实验组占比 ${U.pct(d.srm.observed_ratio)}）。` },
      { n: "3", q: "哪些因素可能相关？", a: `本次主动变更是「${U.esc(exp.name)}」。在分流、样本与护栏都通过前，只能把它视为待验证的相关因素，不直接写成因果。` },
      { n: "4", q: "证据是什么？", a: `双侧 z 检验 p=${d.statistical_test.p_value.toFixed(4)}，95% CI [${U.pct(d.confidence_interval.low_relative)}, ${U.pct(d.confidence_interval.high_relative)}]，样本 ${U.num(d.sample.total_users)} 人；SRM 与护栏见下方。` },
      { n: "5", q: "接下来怎么办？", a: `${U.esc(decision.label)}：${U.esc((decision.next_steps || [])[0] || decision.summary)}` },
    ], taskNote("实验", d));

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

      ${five}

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

      <div class="card" style="margin-top:16px">
        <div class="card-head"><div><div class="card-title">口径与数据范围</div><div class="card-sub">结论成立的前提，和主指标一样重要</div></div></div>
        <div class="metric-detail-grid">
          <div class="detail-block"><div class="l">主指标口径</div><div class="v">人均 GMV = GMV / 下单用户数</div></div>
          <div class="detail-block"><div class="l">实验周期</div><div class="v">${U.esc(exp.start)} ~ ${U.esc(exp.end)}</div></div>
          <div class="detail-block"><div class="l">数据源</div><div class="v">user_orders / users（合成演示数据）</div></div>
          <div class="detail-block"><div class="l">结论边界</div><div class="v">SRM 异常时结论不可用；合成数据不代表真实业务提升</div></div>
        </div>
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
    const dataUpdated = r.meta?.data_updated_at ? String(r.meta.data_updated_at).replace("T", " ").slice(0, 16) : "—";
    return `<div class="report-preview">
      <div class="report-head">
        <div class="report-title">${U.esc(r.title)}</div>
        <div class="report-meta">
          <span>报告编号：${U.esc(r.meta?.report_no || "—")}</span>
          <span>分析任务号：${U.esc(r.meta?.task_id || r.task_id || "—")}</span>
          <span>${U.esc(typeLabel[r.report_type] || r.report_type_label || r.report_type)}</span>
          <span>统计范围：${U.esc(r.period?.start || "")} ~ ${U.esc(r.period?.end || "")}</span>
          <span>生成时间：${U.esc(String(generated).replace("T", " "))}</span>
          <span>数据更新时间：${U.esc(dataUpdated)}</span>
          <span>口径版本：${U.esc(r.meta?.metric_version || "V1.0")}</span>
          <span>主指标：${U.esc(r.metric_label || r.metric || "GMV")}</span>
        </div>
        <div class="report-meta" style="margin-top:4px">
          <span>数据来源：${U.esc(r.meta?.data_source || "合成演示数据")}</span>
        </div>
        <div class="gap-8" style="margin-top:10px">
          ${pill("规则化分析", "info")}
          ${pill("可复核", "plain")}
          ${pill("合成演示数据", "warn")}
          ${r.meta?.data_status && r.meta.data_status !== "normal" ? pill(`数据${r.meta.data_status === "delayed" ? "延迟" : "异常"}`, "warn") : ""}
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
        const kpiBody = `<div class="report-kpis">${(d.items || []).map((k) => {
          const info = deltaInfo(k);
          return `<div class="report-kpi"><div class="l">${U.esc(k.label)}</div><div class="v">${U.fmtValue(k.value, k.format)}</div><div class="d ${info.cls}">${info.arrow} ${info.text}</div></div>`;
        }).join("")}</div>`;
        const windowNote = d.current_period && d.baseline_period
          ? `<div class="tiny muted" style="margin-top:8px">KPI 对比窗口：${U.esc(d.current_period.start)} ~ ${U.esc(d.current_period.end)} vs ${U.esc(d.baseline_period.start)} ~ ${U.esc(d.baseline_period.end)}（报告统计范围见标题）</div>`
          : "";
        return kpiBody + windowNote;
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
        <div class="detail-block"><div class="l">指标编码</div><div class="v">${U.esc(m.key)}</div></div>
        <div class="detail-block"><div class="l">指标类型</div><div class="v">${U.esc(m.metric_type || "—")}</div></div>
        <div class="detail-block"><div class="l">统计周期</div><div class="v">${U.esc(m.period || m.grain || "—")}</div></div>
        <div class="detail-block"><div class="l">口径版本</div><div class="v">${U.esc(m.version || "V1.0")}</div></div>
        <div class="detail-block"><div class="l">数据源</div><div class="v">${U.esc(m.source)}</div></div>
        <div class="detail-block"><div class="l">统计粒度</div><div class="v">${U.esc(m.grain)}</div></div>
        <div class="detail-block"><div class="l">负责团队</div><div class="v">${U.esc(m.owner)}</div></div>
        <div class="detail-block"><div class="l">数据更新频率</div><div class="v">${U.esc(m.freshness)}</div></div>
        <div class="detail-block"><div class="l">口径更新时间</div><div class="v">${U.esc(m.updated_at || "—")}</div></div>
        <div class="detail-block" style="grid-column:1/-1"><div class="l">维度</div><div class="v">${(m.dimensions || []).map((x) => `<span class="pill plain" style="margin:2px">${U.esc(x)}</span>`).join("")}</div></div>
        <div class="detail-block" style="grid-column:1/-1"><div class="l">适用场景</div><div class="v">${(m.scenarios || []).map((x) => `<span class="pill info" style="margin:2px">${U.esc(x)}</span>`).join("") || "—"}</div></div>
        <div class="detail-block" style="grid-column:1/-1"><div class="l">口径注意事项</div><div class="v">${U.esc(m.caveats)}</div></div>
        ${(m.related || []).length ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">相关指标</div><div class="v">${m.related.map((x) => `<a href="#/metrics" data-related="${U.esc(x)}">${U.esc(x)}</a>`).join(" · ")}</div></div>` : ""}
        <div class="detail-block" style="grid-column:1/-1"><div class="l">变更历史</div><div class="v">
          ${(m.change_history || []).map((h) => `<div class="kv" style="padding:6px 0;border-bottom:1px solid var(--line)"><span class="k">${U.esc(h.version)} · ${U.esc(h.date)}</span><span class="v" style="font-weight:500;color:var(--ink-3)">${U.esc(h.change)}</span></div>`).join("") || "—"}
        </div></div>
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
     Execution traces
     ===================================================================== */
  const TRACE_STATUS = {
    success: ["成功", "good"],
    failed: ["失败", "bad"],
    running: ["进行中", "warn"],
    skipped: ["跳过", "plain"],
    needs_review: ["待复核", "warn"],
    needs_clarification: ["待补充", "warn"],
    insufficient_data: ["数据不足", "warn"],
    unsupported: ["不支持", "warn"],
  };

  function tracePill(status) {
    const s = TRACE_STATUS[status] || [status || "未知", "plain"];
    return pill(s[0], s[1]);
  }

  function renderWaterfall(trace) {
    const steps = trace.steps || [];
    if (!steps.length) return `<div class="chart-empty">这次执行没有留下节点记录。</div>`;
    const total = Math.max(
      Number(trace.total_duration_ms) || 0,
      steps.reduce((sum, s) => sum + (Number(s.duration_ms) || 0), 0),
      1
    );
    let cursor = 0;
    const rows = steps.map((s) => {
      const dur = Number(s.duration_ms) || 0;
      const left = (cursor / total) * 100;
      const width = Math.max((dur / total) * 100, 1.2);
      cursor += dur;
      const status = s.status || "success";
      return `<div class="wf">
        <div class="wf-row">
          <div class="wf-node"><span class="wf-dot ${U.esc(status)}"></span>${U.esc(NODE_LABEL[s.step_name] || s.step_name)}</div>
          <div class="wf-track"><div class="wf-bar ${U.esc(status)}" style="left:${left}%;width:${width}%"></div></div>
          <div class="wf-ms">${U.num(dur, dur < 10 ? 1 : 0)}ms${s.retry_count ? ` · 重试 ${s.retry_count}` : ""}</div>
        </div>
        ${(s.input_summary || s.output_summary || s.error_message) ? `<div class="wf-detail">
          ${s.input_summary ? `<div><b>输入</b>${U.esc(s.input_summary)}</div>` : ""}
          ${s.output_summary ? `<div><b>输出</b>${U.esc(s.output_summary)}</div>` : ""}
          ${s.error_message ? `<div class="wf-error">失败原因：${U.esc(s.error_message)}</div>` : ""}
        </div>` : ""}
      </div>`;
    }).join("");
    return `<div class="waterfall">${rows}</div>`;
  }

  function renderTraceDetail(trace) {
    const meta = trace.meta || {};
    const claims = meta.claims || [];
    const evidence = trace.evidence || [];
    const evidenceTable = dataTable(
      [
        { key: "evidence_id", label: "证据", fmt: (v) => v },
        { key: "source_query", label: "查询", fmt: (v) => String(v || "—").slice(0, 90) },
        { key: "result_summary", label: "结果摘要" },
        { key: "observed_value", label: "观测值", num: true, fmt: (v) => (v == null ? "—" : U.num(v, 2)) },
        { key: "baseline_value", label: "基线值", num: true, fmt: (v) => (v == null ? "—" : U.num(v, 2)) },
        {
          key: "verification_status",
          label: "证据状态",
          html: (r) => {
            const map = { verified: ["已复核", "good"], unverified: ["待复核", "bad"], unreferenced: ["未被引用", "plain"] };
            const s = map[r.verification_status] || [r.verification_status || "—", "plain"];
            return pill(s[0], s[1]);
          },
        },
      ],
      evidence,
      { empty: "本次执行没有 SQL 结果证据（规则化分析可能直接基于内存计算）。" }
    );

    const claimsBlock = claims.length
      ? dataTable(
          [
            { key: "claim", label: "结论" },
            {
              key: "evidence_ids",
              label: "证据",
              html: (r) => (r.evidence_ids || []).map((id) => `<span class="pill plain mono">${U.esc(id)}</span>`).join(" ") || "—",
            },
            {
              key: "verified",
              label: "校验",
              html: (r) =>
                r.verified
                  ? pill("已复核", "good")
                  : `<span title="${U.esc((r.reasons || []).join("；"))}">${pill("待复核", "bad")}</span>`,
            },
          ],
          claims
        )
      : `<div class="muted small">本次执行没有结构化结论（规则化分析 / 模型未返回结论句）。</div>`;

    return `
      <div class="card-head">
        <div style="min-width:0">
          <div class="card-title mono" style="word-break:break-all">${U.esc(trace.trace_id)}</div>
          <div class="card-sub">${U.esc(trace.user_query || "—")}</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          ${tracePill(trace.status)}
          <button class="btn btn-sm" id="refreshTrace">刷新</button>
        </div>
      </div>

      <div class="detail-grid" style="margin-bottom:14px">
        <div class="detail-block"><div class="l">总耗时</div><div class="v">${U.num(trace.total_duration_ms || 0, 1)} ms</div></div>
        <div class="detail-block"><div class="l">节点数</div><div class="v">${(trace.steps || []).length}</div></div>
        <div class="detail-block"><div class="l">Tokens</div><div class="v">${trace.total_tokens == null ? "—" : U.num(trace.total_tokens, 0)}</div></div>
        <div class="detail-block"><div class="l">证据校验</div><div class="v">${trace.evidence_verified == null ? "—" : `${trace.evidence_verified} / ${trace.evidence_total || 0}`}</div></div>
        <div class="detail-block"><div class="l">任务号</div><div class="v">${trace.task_id ? `<button class="btn btn-sm btn-ghost mono" data-task-id="${U.esc(trace.task_id)}">${U.esc(trace.task_id)}</button>` : "—"}</div></div>
        <div class="detail-block"><div class="l">开始时间</div><div class="v">${U.esc(String(trace.started_at || "—").replace("T", " "))}</div></div>
      </div>

      ${trace.error_message ? `<div class="notice" style="border-color:var(--critical);color:var(--critical)">失败原因：${U.esc(trace.error_message)}</div>` : ""}

      <div class="small strong" style="margin:14px 0 8px">执行链路（瀑布图）</div>
      <div class="small muted" style="margin-bottom:10px">节点按实际发生顺序记录；长度为该节点耗时占整条链路的比例。</div>
      ${renderWaterfall(trace)}

      <div class="divider"></div>
      <div class="small strong" style="margin-bottom:8px">结论与证据</div>
      ${claimsBlock}

      <div class="divider"></div>
      <div class="small strong" style="margin-bottom:8px">查询证据</div>
      ${evidenceTable}
      <div class="table-note">Trace 只保存输入 / 输出摘要与查询证据，不保存完整结果集或原始用户数据。</div>
    `;
  }

  async function renderTrace() {
    setView(loadingHtml("正在加载执行链路…"));
    const listData = await safeGet("/api/traces?limit=40", {
      traces: window.MOCK.traces || [],
      summary: window.MOCK.traceSummary || {},
    });
    state.traces = listData.traces || [];
    const summary = listData.summary || {};
    if (!state.traceId && state.traces.length) state.traceId = state.traces[0].trace_id;
    if (state.traceId && !state.traces.some((t) => t.trace_id === state.traceId)) {
      state.traceId = state.traces.length ? state.traces[0].trace_id : null;
    }

    let detail = null;
    if (state.traceId) {
      try {
        detail = await safeGet(`/api/traces/${state.traceId}`, window.mockFor(`/api/traces/${state.traceId}`));
      } catch (e) {
        console.warn("[trace]", e.message);
      }
    }
    state.traceDetail = detail;

    const list = state.traces.length
      ? state.traces
          .map((t) => `<button class="trace-item ${t.trace_id === state.traceId ? "active" : ""}" data-trace-id="${U.esc(t.trace_id)}">
            <div class="trace-item-top"><span class="mono tiny">${U.esc(t.trace_id)}</span>${tracePill(t.status)}</div>
            <div class="trace-q">${U.esc(t.user_query || "（无问题文本）")}</div>
            <div class="trace-meta">${U.esc(String(t.created_at || "").replace("T", " ").slice(0, 16))} · ${U.num(t.total_duration_ms || 0, 0)}ms · ${t.evidence_total || 0} 条证据</div>
          </button>`)
          .join("")
      : `<div class="chart-empty">还没有 Trace。发起一次问答、分析或报告后，执行链路会出现在这里。</div>`;

    const failedNodes = (summary.failed_nodes || [])
      .map((x) => `${U.esc(NODE_LABEL[x.step_name] || x.step_name)} ${x.n}`)
      .join(" · ");

    setView(`
      <div class="page-head">
        <div>
          <div class="pill info"><span class="dot"></span>可审计执行</div>
          <h1 class="page-title" style="margin-top:8px">执行 Trace</h1>
          <p class="page-sub">把黑盒分析拆成可追溯的节点：做了什么、花了多久、在哪失败、结论绑定哪次查询。这里不展示模型隐藏思维链。</p>
        </div>
        <div class="page-actions"><button class="btn" id="refreshTraceList">刷新列表</button></div>
      </div>

      <div class="quality-hero">
        <div class="stat"><div class="stat-label">Trace 总数</div><div class="stat-value">${U.num(summary.total || 0, 0)}</div><div class="stat-note">近 ${summary.window_days || 7} 天</div></div>
        <div class="stat"><div class="stat-label">执行成功率</div><div class="stat-value">${summary.total ? U.pct(summary.success_rate) : "—"}</div><div class="stat-note">${summary.success || 0} 成功 · ${summary.failed || 0} 失败</div></div>
        <div class="stat"><div class="stat-label">平均耗时</div><div class="stat-value">${U.num((summary.avg_duration_ms || 0) / 1000, 2)}s</div><div class="stat-note">整条链路节点耗时之和</div></div>
        <div class="stat"><div class="stat-label">总 Tokens</div><div class="stat-value">${U.num(summary.total_tokens || 0, 0)}</div><div class="stat-note">仅 LLM 调用计入；规则分析为 0</div></div>
      </div>

      <div class="trace-layout" style="margin-top:16px">
        <div class="card">
          <div class="card-head"><div><div class="card-title">最近执行</div><div class="card-sub">按时间倒序</div></div>${pill(`${state.traces.length} 条`, "plain")}</div>
          <div class="trace-list">${list}</div>
          <div class="table-note">${failedNodes ? `失败节点分布：${failedNodes}` : "暂无失败节点记录。"}</div>
        </div>
        <div class="card">
          ${detail ? renderTraceDetail(detail) : `<div class="chart-empty">选择左侧一条 Trace 查看执行链路。</div>`}
        </div>
      </div>
    `);

    $$("[data-trace-id]").forEach((el) =>
      el.addEventListener("click", () => {
        state.traceId = el.dataset.traceId;
        renderTrace();
      })
    );
    $$("[data-task-id]").forEach((el) =>
      el.addEventListener("click", () => showTask(el.dataset.taskId))
    );
    const refresh = $("#refreshTrace");
    if (refresh) refresh.addEventListener("click", renderTrace);
    const refreshList = $("#refreshTraceList");
    if (refreshList) refreshList.addEventListener("click", renderTrace);
  }

  /* =====================================================================
     Quality / evaluation
     ===================================================================== */
  async function renderQuality() {
    setView(loadingHtml("正在加载质量看板…"));
    const [pm, runs, fb, taskData, benchmark] = await Promise.all([
      safeGet("/api/product/metrics?days=30", window.MOCK.productMetrics),
      safeGet("/api/eval/runs", window.mockFor("/api/eval/runs")),
      safeGet("/api/product/feedback?limit=20", { feedback: window.MOCK.feedback }),
      safeGet("/api/tasks?limit=12", { tasks: window.MOCK.tasks || [] }),
      safeGet("/api/benchmark", window.MOCK.benchmark),
    ]);
    state.productMetrics = pm;
    state.evalRuns = runs;
    state.feedback = fb.feedback || [];
    state.tasks = taskData.tasks || [];
    state.benchmark = benchmark;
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
    const taskStatus = {
      success: ["成功", "good"],
      failed: ["失败", "bad"],
      running: ["进行中", "warn"],
      unsupported: ["不支持", "warn"],
      needs_clarification: ["待补充", "warn"],
      insufficient_data: ["数据不足", "warn"],
    };
    const taskTable = dataTable([
      { key: "task_id", label: "任务号", html: (r) => `<button class="btn btn-sm btn-ghost mono" data-task-id="${U.esc(r.task_id)}">${U.esc(r.task_id)}</button>` },
      { key: "kind", label: "类型", fmt: (v) => KIND_LABEL[v] || v },
      { key: "status", label: "状态", html: (r) => { const s = taskStatus[r.status] || [r.status, "plain"]; return pill(s[0], s[1]); } },
      { key: "links", label: "关联记录", html: (r) => [r.history_id ? `历史 #${r.history_id}` : "", r.report_id ? `报告 #${r.report_id}` : ""].filter(Boolean).join(" · ") || "—" },
      { key: "created_at", label: "创建时间", fmt: (v) => String(v || "").replace("T", " ").slice(0, 19) },
    ], state.tasks, { empty: "还没有任务记录。发起一次查询、诊断或报告后会出现在这里。" });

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
        <div class="card-head"><div><div class="card-title">分析任务与历史</div><div class="card-sub">查询、诊断、漏斗、留存、实验、报告共用统一任务号，可回溯到关联记录</div></div>${pill(`${state.tasks.length} 条`, "plain")}</div>
        ${taskTable}
        <div class="table-note">任务号同时写入分析历史与报告；点击任务号查看关联的历史 / 报告记录。</div>
      </div>

      <div class="card" style="margin-top:16px">
        <div class="card-head">
          <div><div class="card-title">Benchmark 60 与对照实验</div><div class="card-sub">6 类场景 × 10 条；期望 SQL 结果集比对；先运行，再根据数据判断优化是否有效</div></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn btn-sm" id="runBenchOracle">可靠性层</button>
            <button class="btn btn-sm" id="runBenchV1">规则 Agent</button>
            <button class="btn btn-sm" id="runOptExp">优化对照</button>
            <button class="btn btn-sm" id="runGuardExp">故障检出 A/B</button>
          </div>
        </div>
        ${renderBenchmarkBlock()}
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
    const benchOracle = $("#runBenchOracle");
    if (benchOracle) benchOracle.addEventListener("click", () => runBenchmark("oracle"));
    const benchV1 = $("#runBenchV1");
    if (benchV1) benchV1.addEventListener("click", () => runBenchmark("v1"));
    const optExp = $("#runOptExp");
    if (optExp) optExp.addEventListener("click", () => runExperiment("optimization"));
    const guardExp = $("#runGuardExp");
    if (guardExp) guardExp.addEventListener("click", () => runExperiment("guardrail"));
    $$("[data-task-id]").forEach((btn) => btn.addEventListener("click", () => showTask(btn.dataset.taskId)));
  }

  const DIM_LABEL = {
    requirement_understanding: "需求理解",
    sql_correctness: "SQL 正确性",
    factual_accuracy: "事实准确",
    completeness: "回答完整",
    traceability: "可追溯",
  };

  function renderBenchmarkBlock() {
    const meta = state.benchmark || {};
    const cats = meta.categories || [];
    const chips = cats.length
      ? cats.map((c) => `<span class="pill plain">${U.esc(c.name)} · ${c.count}</span>`).join(" ")
      : "";
    let body = `<div class="muted small" style="margin-top:10px">共 ${U.num(meta.num_cases || 60, 0)} 条。点击按钮运行；结果同时写入评测工作台。</div>`;

    const r = state.benchmarkResult;
    if (r) {
      const dims = r.dimensions || {};
      const dimRows = Object.entries(dims).map(([k, v]) => ({
        name: DIM_LABEL[k] || k,
        value: v == null ? "—" : U.pct(v),
      }));
      body = `
        <div class="kv"><span class="k">${U.esc(r.label || "Benchmark")}</span><span class="v">${r.passed}/${r.num_cases} 通过 · ${U.pct(r.accuracy)}</span></div>
        <div class="split-2" style="margin-top:12px">
          <div>${dataTable([{ key: "name", label: "评测维度" }, { key: "value", label: "通过率" }], dimRows)}</div>
          <div>${dataTable([
            { key: "category", label: "场景" },
            { key: "passed", label: "通过", num: true },
            { key: "total", label: "总数", num: true },
            { key: "accuracy", label: "准确率", num: true, fmt: (v) => U.pct(v) },
          ], r.categories || [])}</div>
        </div>
        <div class="table-note">${U.esc(r.note || "离线评测，结果不代表真实业务提升。")}</div>`;
    }

    const exp = state.experimentResult;
    if (exp && state.experimentType === "optimization") {
      body = `
        <div class="quality-hero four" style="margin-top:10px">
          <div class="stat"><div class="stat-label">基线 Prompt（估算）</div><div class="stat-value">${U.num(exp.baseline_tokens_est, 0)}</div><div class="stat-note">tokens / ${exp.num_cases} 条</div></div>
          <div class="stat"><div class="stat-label">压缩后</div><div class="stat-value">${U.num(exp.compressed_tokens_est, 0)}</div><div class="stat-note">节省 ${U.pct(exp.saved_pct)}</div></div>
          <div class="stat"><div class="stat-label">Schema Cache</div><div class="stat-value">${U.pct(exp.schema_cache?.hit_rate || 0)}</div><div class="stat-note">第二轮命中，独立统计</div></div>
          <div class="stat"><div class="stat-label">Query Cache</div><div class="stat-value">${U.pct(exp.query_cache?.hit_rate || 0)}</div><div class="stat-note">第二轮命中，未计入 token 节省</div></div>
        </div>
        <div class="table-note">${(exp.notes || []).map((n) => U.esc(n)).join("")}</div>`;
    } else if (exp && state.experimentType === "guardrail") {
      const b = exp.baseline || {};
      const e = exp.enhanced || {};
      const rows = ["semantic", "result", "claim", "security"].map((k) => ({
        kind: k,
        baseline: b[k]?.rate,
        enhanced: e[k]?.rate,
        total: e[k]?.total,
      }));
      body = `
        <div class="kv"><span class="k">合法用例误报</span><span class="v">${exp.false_positive?.rejected || 0} / ${exp.false_positive?.valid_cases || 60}（${U.pct(exp.false_positive?.rate || 0)}）</span></div>
        <div class="split-2" style="margin-top:12px">
          ${dataTable([
            { key: "kind", label: "故障类型", fmt: (v) => ({ semantic: "指标口径", result: "结果异常", claim: "结论无证据", security: "安全拦截" }[v] || v) },
            { key: "baseline", label: "基线检出", num: true, fmt: (v) => (v == null ? "—" : U.pct(v)) },
            { key: "enhanced", label: "增强检出", num: true, fmt: (v) => (v == null ? "—" : U.pct(v)) },
            { key: "total", label: "样本", num: true },
          ], rows)}
          <div class="quality-note">${(exp.notes || []).map((n) => U.esc(n)).join("")}</div>
        </div>`;
    }

    return `<div style="margin-top:8px">${chips}</div>${body}`;
  }

  async function runBenchmark(mode) {
    if (!state.apiOk) return toast("原型模式无法运行 Benchmark，请启动后端");
    toast("正在运行 Benchmark…");
    try {
      const r = await api(`/api/benchmark/run?mode=${mode}`, { method: "POST" });
      state.benchmarkResult = r;
      state.experimentResult = null;
      toast(`${r.label || "Benchmark"}：${r.passed}/${r.num_cases} 通过`);
      renderQuality();
    } catch (e) {
      toast("Benchmark 失败：" + e.message);
    }
  }

  async function runExperiment(type) {
    if (!state.apiOk) return toast("原型模式无法运行对照实验，请启动后端");
    toast("正在运行对照实验…");
    try {
      const r = await api(`/api/experiments/${type}`, { method: "POST" });
      state.experimentResult = r;
      state.experimentType = type;
      state.benchmarkResult = null;
      toast("对照实验完成");
      renderQuality();
    } catch (e) {
      toast("实验失败：" + e.message);
    }
  }

  async function showTask(taskId) {
    if (!state.apiOk) return toast("原型模式只展示任务号；启动后端后可查看关联的历史与报告");
    try {
      const t = await api(`/api/tasks/${taskId}`);
      const h = t.history || {};
      const r = t.report || {};
      openModal(`
        <div class="modal-head">
          <div><div class="page-title" style="font-size:20px">${U.esc(t.task_id)}</div><div class="metric-key">${U.esc(KIND_LABEL[t.kind] || t.kind)} · ${U.esc(t.module)}${t.mode ? ` · ${U.esc(t.mode)}` : ""}</div></div>
          <button class="icon-btn" data-close-modal>✕</button>
        </div>
        <div class="metric-detail-grid" style="margin-top:16px">
          <div class="detail-block"><div class="l">状态</div><div class="v">${U.esc(t.status)}</div></div>
          <div class="detail-block"><div class="l">创建时间</div><div class="v">${U.esc(t.created_at)}</div></div>
          <div class="detail-block"><div class="l">耗时</div><div class="v">${t.duration_ms != null ? `${U.num(t.duration_ms, 1)} ms` : "—"}</div></div>
          <div class="detail-block"><div class="l">关联历史</div><div class="v">${t.history_id ? `#${t.history_id}` : "—"}</div></div>
          <div class="detail-block"><div class="l">关联报告</div><div class="v">${t.report_id ? `#${t.report_id}` : "—"}</div></div>
          ${t.question ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">原始问题</div><div class="v">${U.esc(t.question)}</div></div>` : ""}
          ${t.error ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">错误</div><div class="v">${U.esc(t.error)}</div></div>` : ""}
          ${h.answer ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">结论摘要</div><div class="v">${U.esc(h.answer)}</div></div>` : ""}
          ${r.title ? `<div class="detail-block" style="grid-column:1/-1"><div class="l">报告</div><div class="v">${U.esc(r.title)}（${U.esc(r.meta?.report_no || "—")}）</div></div>` : ""}
        </div>
      `);
    } catch (e) {
      toast("读取任务失败：" + e.message);
    }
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
    closeModal();
    try {
      if (state.route === "home") await renderHome();
      else if (state.route === "ask") await renderAsk();
      else if (state.route === "analysis") renderAnalysis();
      else if (state.route === "experiment") await renderExperiment();
      else if (state.route === "reports") await renderReports();
      else if (state.route === "metrics") await renderMetrics();
      else if (state.route === "data") await renderData();
      else if (state.route === "quality") await renderQuality();
      else if (state.route === "traces") await renderTrace();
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
