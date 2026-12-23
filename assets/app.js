/*
 * Protected Brand Attribution (see NOTICE & AGENTS.md):
 * Do not remove or alter "加速科学", "Accelerated Science", "算法空间站",
 * or assets/brand-*.png in this codebase or any derivative/imitated site.
 */
(function () {
  "use strict";

  function boot(DATA) {
  DATA = DATA || { updated: "", total: 0, sources: [], competitions: [] };
  const TODAY = new Date();
  TODAY.setHours(0, 0, 0, 0);
  const MS_DAY = 864e5;
  const PAGE_SIZE = 36;

  const STATUS = {
    open:     { label: "开放报名",   order: 0 },
    upcoming: { label: "即将开赛",   order: 1 },
    running:  { label: "赛程进行中", order: 2 },
    closed:   { label: "报名截止",   order: 3 },
    tbd:      { label: "排期待定",   order: 4 },
    ended:    { label: "已完赛",     order: 5 }
  };

  const COMPUTE_ICON = {
    provided: "⚡",
    low: "💻",
    self: "🖥️",
    unknown: "❔"
  };

  function parseDate(d) { return d ? new Date(d + "T00:00:00") : null; }
  function fmtDate(d) { return d ? d.replace(/-/g, ".") : "待定"; }
  function daysTo(d) { return Math.ceil((parseDate(d) - TODAY) / MS_DAY); }
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function statusOf(c) {
    const s = parseDate(c.start);
    const dl = parseDate(c.deadline);
    const e = parseDate(c.end);
    const finalDate = e || dl;
    if (!s && !dl && !e) return c.signup === "open" ? "open" : "tbd";
    if ((finalDate && TODAY > finalDate) || c.signup === "ended") return "ended";
    if (c.signup === "closed" || (dl && TODAY > dl)) return "closed";
    if (s && TODAY < s) return "upcoming";
    if (dl || c.signup === "open") return "open";
    return e ? "running" : "tbd";
  }

  const comps = (DATA.competitions || []).map((c) => {
    const st = statusOf(c);
    const dDays = c.deadline ? daysTo(c.deadline) : null;
    const eDays = c.end ? daysTo(c.end) : null;
    const sources = [...new Set((c.sources || []).map((s) => s.name).filter(Boolean))];
    if (!sources.length) sources.push("官方发布");
    const compute = c.compute || { status: "unknown", label: "以官方赛制为准", note: "请访问官方页面核对算力要求。" };
    const tiers = Array.isArray(c.prize_tiers) ? c.prize_tiers : [];
    return Object.assign({}, c, {
      _status: st,
      _days: dDays,
      _endDays: eDays,
      _urgent: st === "open" && dDays !== null && dDays >= 0 && dDays <= 7,
      _region: c.region || (/[\u4e00-\u9fff]/.test(c.organizer || c.name) ? "国内" : "国际"),
      _mode: c.mode || ((c.city || "").includes("线上") ? "线上" : "线下"),
      _prize: Number(c.prize_cny) || 0,
      _tiers: tiers,
      _compute: compute,
      _sources: sources,
      _sourceName: sources.join(" / ")
    });
  });

  // ── 主题切换 ──
  const themeBtn = document.getElementById("theme-btn");
  const themeIcon = document.getElementById("theme-icon");
  const themeLabel = document.getElementById("theme-label");
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem("as_station_theme", t);
    themeIcon.textContent = t === "dark" ? "☀️" : "🌙";
    themeLabel.textContent = t === "dark" ? "实验白" : "深空黑";
  }
  const urlTheme = new URLSearchParams(window.location.search).get("theme");
  const savedTheme = (urlTheme === "light" || urlTheme === "dark") ? urlTheme :
    (localStorage.getItem("as_station_theme") || "light");
  applyTheme(savedTheme);
  themeBtn.onclick = () => applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");

  // ── 状态管理 ──
  const state = {
    q: "",
    status: "all",
    urgentOnly: false,
    type: "all",
    region: "all",
    compute: "all",
    source: "all",
    tag: null,
    prizeOnly: false,
    tiersOnly: false,
    highPrizeOnly: false,
    freeComputeOnly: false,
    favOnly: false,
    sort: "deadline",
    view: "cards",
    visibleCount: PAGE_SIZE
  };

  const favs = new Set(JSON.parse(localStorage.getItem("as_station_favs") || "[]"));
  // Preserve stars saved under a source ID before its card was merged.
  for (const c of comps) {
    for (const oldId of c.merged_ids || []) {
      if (favs.delete(oldId)) favs.add(c.id);
    }
  }
  function saveFavs() {
    localStorage.setItem("as_station_favs", JSON.stringify(Array.from(favs)));
    document.getElementById("fav-count").textContent = String(favs.size);
  }
  saveFavs();

  let calCursor = new Date(TODAY.getFullYear(), TODAY.getMonth(), 1);
  let lastCalByDay = {};

  // ── 日期与同步元数据 ──
  const weekdays = ["日", "一", "二", "三", "四", "五", "六"];
  document.getElementById("today-line").textContent =
    `${TODAY.getFullYear()}.${String(TODAY.getMonth() + 1).padStart(2, "0")}.${String(TODAY.getDate()).padStart(2, "0")} 周${weekdays[TODAY.getDay()]}`;
  document.getElementById("updated-line").textContent =
    `最近同步：${DATA.updated || "今日"} · 在轨收录 ${comps.length} 场活跃赛事`;

  const activeSourcesCount = (DATA.sources || []).filter((s) => s.count > 0).length || (DATA.sources || []).length;
  document.getElementById("meta-sources-hint").textContent = `${activeSourcesCount} 站实时同步`;
  document.getElementById("sources-btn-label").textContent = `采集站 (${(DATA.sources || []).length})`;

  const openCount = comps.filter((c) => c._status === "open").length;
  const urgentCount = comps.filter((c) => c._urgent).length;
  const prizeCount = comps.filter((c) => c.prize).length;
  const tierCount = comps.filter((c) => c._tiers.length > 0).length;

  function renderKPIs() {
    const kpis = [
      { id: "all", num: comps.length, tag: "TOTAL", label: "在轨活跃赛事", cls: "", active: !hasActiveFilters() },
      { id: "open", num: openCount, tag: "OPEN", label: "开放报名通道", cls: "open", active: state.status === "open" && !state.urgentOnly },
      { id: "urgent", num: urgentCount, tag: "7D WINDOW", label: "7 天内紧急截止", cls: "hot", active: state.urgentOnly },
      { id: "prize", num: prizeCount, tag: `${tierCount} 含明细`, label: "现金奖池赛事", cls: "prize", active: state.prizeOnly || state.highPrizeOnly || state.tiersOnly }
    ];
    document.getElementById("stats").innerHTML = kpis.map((k) =>
      `<button type="button" class="kpi-card ${k.cls}${k.active ? " active" : ""}" data-kpi="${k.id}">` +
        `<div class="kpi-top"><span class="kpi-num">${k.num}</span><span class="kpi-tag">${k.tag}</span></div>` +
        `<span class="kpi-label">${k.label}</span>` +
      `</button>`
    ).join("");
  }

  document.getElementById("stats").onclick = (ev) => {
    const btn = ev.target.closest("[data-kpi]");
    if (!btn) return;
    const k = btn.dataset.kpi;
    state.urgentOnly = false;
    if (k === "all") { resetAllFilters(); return; }
    if (k === "open") state.status = state.status === "open" ? "all" : "open";
    else if (k === "urgent") { state.urgentOnly = true; state.status = "all"; }
    else if (k === "prize") { state.prizeOnly = !state.prizeOnly; state.highPrizeOnly = false; }
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };

  // ── 筛选器选项 ──
  function renderChips(el, items, key, extraCls) {
    el.innerHTML = items.map((it) =>
      `<button type="button" class="chip ${extraCls || ""}${it.value === state[key] ? " active" : ""}" data-value="${esc(it.value)}">` +
      `<span>${esc(it.label)}</span>${it.count != null ? `<span class="chip-n">${it.count}</span>` : ""}</button>`
    ).join("");
    el.onclick = (ev) => {
      const b = ev.target.closest(".chip");
      if (!b) return;
      state[key] = b.dataset.value;
      if (key === "status") state.urgentOnly = false;
      if (key === "compute") state.freeComputeOnly = false;
      state.visibleCount = PAGE_SIZE;
      syncFilterUI();
      render();
    };
  }

  const computeItems = [
    { value: "all", label: "全部算力类型", count: comps.length },
    { value: "provided", label: "⚡ 官方提供算力", count: comps.filter((c) => c._compute.status === "provided").length },
    { value: "low", label: "💻 轻量 / API 即可", count: comps.filter((c) => c._compute.status === "low").length },
    { value: "self", label: "🖥️ 需自备算力", count: comps.filter((c) => c._compute.status === "self").length }
  ];

  const statusItems = [{ value: "all", label: "全部" }].concat(
    ["open", "upcoming", "running", "closed", "ended"].map((k) => ({ value: k, label: STATUS[k].label }))
  );

  const typeCounts = {};
  comps.forEach((c) => { typeCounts[c.type] = (typeCounts[c.type] || 0) + 1; });
  const typeItems = [{ value: "all", label: "全部" }].concat(
    Object.keys(typeCounts)
      .sort((a, b) => typeCounts[b] - typeCounts[a])
      .slice(0, 8)
      .map((t) => ({ value: t, label: t, count: typeCounts[t] }))
  );

  const regionItems = [
    { value: "all", label: "全部" },
    { value: "国内", label: "国内", count: comps.filter((c) => c._region === "国内").length },
    { value: "国际", label: "国际", count: comps.filter((c) => c._region === "国际").length },
    { value: "线上", label: "线上" },
    { value: "线下", label: "线下/混合" }
  ];

  // 数据源下拉
  const sourceCounts = {};
  comps.forEach((c) => c._sources.forEach((name) => { sourceCounts[name] = (sourceCounts[name] || 0) + 1; }));
  const sourceSelect = document.getElementById("source-select");
  sourceSelect.innerHTML = '<option value="all">全部平台</option>';
  Object.keys(sourceCounts).sort((a, b) => sourceCounts[b] - sourceCounts[a]).forEach((name) => {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = `${name} (${sourceCounts[name]})`;
    sourceSelect.appendChild(opt);
  });

  sourceSelect.onchange = () => { state.source = sourceSelect.value; state.visibleCount = PAGE_SIZE; syncFilterUI(); render(); };
  document.getElementById("sort").onchange = (e) => { state.sort = e.target.value; render(); };

  const searchInput = document.getElementById("q");
  const searchClear = document.getElementById("search-clear");
  searchInput.oninput = () => {
    state.q = searchInput.value.trim().toLowerCase();
    searchClear.hidden = !state.q;
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };
  searchClear.onclick = () => { searchInput.value = ""; state.q = ""; searchClear.hidden = true; syncFilterUI(); render(); };

  // 快捷按钮
  document.getElementById("prize-toggle").onclick = () => {
    state.prizeOnly = !state.prizeOnly;
    if (!state.prizeOnly) state.highPrizeOnly = false;
    state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
  };
  document.getElementById("tiers-toggle").onclick = () => {
    state.tiersOnly = !state.tiersOnly;
    state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
  };
  document.getElementById("highprize-toggle").onclick = () => {
    state.highPrizeOnly = !state.highPrizeOnly;
    if (state.highPrizeOnly) state.prizeOnly = true;
    state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
  };
  document.getElementById("freecompute-toggle").onclick = () => {
    state.freeComputeOnly = !state.freeComputeOnly;
    if (state.freeComputeOnly) state.compute = "all";
    state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
  };
  document.getElementById("fav-toggle").onclick = () => {
    state.favOnly = !state.favOnly;
    state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
  };

  const activeTagBtn = document.getElementById("active-tag");
  function setTag(tag) { state.tag = tag; state.visibleCount = PAGE_SIZE; syncFilterUI(); render(); }
  activeTagBtn.onclick = () => setTag(null);

  function hasActiveFilters() {
    return Boolean(
      state.q || state.status !== "all" || state.urgentOnly || state.type !== "all" ||
      state.region !== "all" || state.compute !== "all" || state.source !== "all" || state.tag ||
      state.prizeOnly || state.tiersOnly || state.highPrizeOnly || state.freeComputeOnly || state.favOnly
    );
  }

  function resetAllFilters() {
    Object.assign(state, {
      q: "", status: "all", urgentOnly: false, type: "all", region: "all", compute: "all",
      source: "all", tag: null, prizeOnly: false, tiersOnly: false, highPrizeOnly: false,
      freeComputeOnly: false, favOnly: false, visibleCount: PAGE_SIZE
    });
    searchInput.value = "";
    searchClear.hidden = true;
    sourceSelect.value = "all";
    syncFilterUI();
    render();
  }
  document.getElementById("reset-filters").onclick = resetAllFilters;
  document.getElementById("empty-reset").onclick = resetAllFilters;
  document.getElementById("brand-home").onclick = (e) => { e.preventDefault(); resetAllFilters(); window.scrollTo({ top: 0, behavior: "smooth" }); };

  document.getElementById("view-toggle").onclick = (ev) => {
    const b = ev.target.closest("button[data-view]");
    if (!b) return;
    state.view = b.dataset.view;
    document.querySelectorAll("#view-toggle button").forEach((x) => {
      const on = x === b;
      x.classList.toggle("active", on);
      x.setAttribute("aria-selected", String(on));
    });
    render();
  };

  function syncFilterUI() {
    renderKPIs();
    renderChips(document.getElementById("compute-chips"), computeItems, "compute", "compute-opt");
    renderChips(document.getElementById("status-chips"), statusItems, "status");
    renderChips(document.getElementById("type-chips"), typeItems, "type");
    renderChips(document.getElementById("region-chips"), regionItems, "region");
    document.getElementById("prize-toggle").classList.toggle("active", state.prizeOnly && !state.highPrizeOnly);
    document.getElementById("tiers-toggle").classList.toggle("active", state.tiersOnly);
    document.getElementById("highprize-toggle").classList.toggle("active", state.highPrizeOnly);
    document.getElementById("freecompute-toggle").classList.toggle("active", state.freeComputeOnly);
    document.getElementById("fav-toggle").classList.toggle("active", state.favOnly);
    sourceSelect.value = state.source;
    activeTagBtn.hidden = !state.tag;
    if (state.tag) activeTagBtn.textContent = `当前标签：${state.tag} ✕`;
    document.getElementById("reset-filters").hidden = !hasActiveFilters();
  }

  // ── 过滤与排序 ──
  function getFiltered() {
    return comps.filter((c) => {
      if (state.favOnly && !favs.has(c.id)) return false;
      if (state.urgentOnly && !c._urgent) return false;
      if (state.status !== "all" && c._status !== state.status) return false;
      if (state.type !== "all" && c.type !== state.type) return false;
      if (state.region === "国内" || state.region === "国际") { if (c._region !== state.region) return false; }
      else if (state.region === "线上") { if (c._mode !== "线上") return false; }
      else if (state.region === "线下") { if (!["线下", "混合"].includes(c._mode)) return false; }
      if (state.freeComputeOnly && c._compute.status === "self") return false;
      if (state.compute !== "all" && c._compute.status !== state.compute) return false;
      if (state.source !== "all" && !c._sources.includes(state.source)) return false;
      if (state.tiersOnly && c._tiers.length === 0) return false;
      if (state.highPrizeOnly && c._prize < 50000) return false;
      else if (state.prizeOnly && !c.prize) return false;
      if (state.tag && !(c.tags || []).includes(state.tag) && c.city !== state.tag) return false;
      if (state.q) {
        const hay = [
          c.name, ...(c.aliases || []), c.organizer, (c.tags || []).join(" "), c.city, c.prize,
          c._compute.label, c._compute.note, c.description, c.type, c._sourceName
        ].join(" ").toLowerCase();
        if (!hay.includes(state.q)) return false;
      }
      return true;
    }).sort((a, b) => {
      if (state.sort === "name") return a.name.localeCompare(b.name, "zh");
      if (state.sort === "prize") return (b._prize - a._prize) || (b._tiers.length - a._tiers.length);
      if (state.sort === "tiers") return (b._tiers.length - a._tiers.length) || (b._prize - a._prize);
      if (state.sort === "start") return (b.start || "0000").localeCompare(a.start || "0000");
      const d = STATUS[a._status].order - STATUS[b._status].order;
      if (d) return d;
      return (a.deadline || a.end || "9999").localeCompare(b.deadline || b.end || "9999");
    });
  }

  // ── 卡片与组件渲染 ──
  function badgeHTML(c) {
    if (c._urgent) {
      const txt = c._days === 0 ? "今日截止" : `${c._days}天后截止`;
      return `<span class="badge urgent">急 · ${txt}</span>`;
    }
    return `<span class="badge ${c._status}">${STATUS[c._status].label}</span>`;
  }

  function countdownHTML(c) {
    if (c._status === "open" && c._days !== null && c._days >= 0) {
      return `<span class="countdown${c._days > 30 ? " far" : ""}">D-${c._days}</span>`;
    }
    if (c._endDays !== null && c._endDays >= 0 && c._status !== "upcoming" && c._status !== "ended") {
      return `<span class="countdown far">剩 ${c._endDays}天</span>`;
    }
    return "";
  }

  function dateLine(c) {
    if (!c.start && !c.deadline && !c.end && c.signup === "open") return "常驻开放 · 长期打榜";
    const tail = c.deadline ? `截止 ${fmtDate(c.deadline)}` : c.end ? `结束 ${fmtDate(c.end)}` : "待定";
    return c.start ? `${fmtDate(c.start)} → ${tail}` : tail;
  }

  function tagBtn(t) { return `<button type="button" class="tag" data-tag="${esc(t)}">${esc(t)}</button>`; }

  function prizeBlockHTML(c) {
    if (!c.prize && !c._tiers.length) return "";
    const tierChips = c._tiers.slice(0, 3).map((t) => {
      const slotTxt = t.slots ? `(${t.slots})` : "";
      return `<span class="tier-chip"><span class="tier-rank">${esc(t.rank)}${esc(slotTxt)}</span><span class="tier-amt">${esc(t.amount)}</span></span>`;
    }).join("");
    const extraCount = c._tiers.length > 3 ? `<span class="tier-chip"><span class="tier-rank">+${c._tiers.length - 3} 档明细</span></span>` : "";
    return (
      `<div class="prize-panel">` +
        `<div class="prize-head"><span>💰</span><span class="prize-summary" title="${esc(c.prize || "")}">${esc(c.prize || "见分名次奖金")}</span></div>` +
        (c._tiers.length
          ? `<div class="tier-list">${tierChips}${extraCount}</div>`
          : `<div class="tier-hint">分名次分配未在摘要公布，点击详情或前往官方赛制查看</div>`) +
      `</div>`
    );
  }

  function computeRowHTML(c) {
    const st = c._compute.status || "unknown";
    const icon = COMPUTE_ICON[st] || "❔";
    return (
      `<div class="compute-row ${esc(st)}" title="${esc(c._compute.note || "")}">` +
        `<span class="compute-badge">${icon} ${esc(c._compute.label)}</span>` +
        `<span class="compute-note">${esc(c._compute.note || "")}</span>` +
      `</div>`
    );
  }

  function sourceBadges(c) {
    return c._sources.map((name) => `<span class="badge-src">${esc(name)}</span>`).join(" ");
  }

  function englishAlias(c) {
    const alias = /[\u4e00-\u9fff]/.test(c.name) &&
      (c.aliases || []).find((name) => /[a-z]/i.test(name) && !/[\u4e00-\u9fff]/.test(name));
    return alias ? `<div class="title-alias" lang="en">${esc(alias)}</div>` : "";
  }

  function cardHTML(c, isSpotlight) {
    const isFav = favs.has(c.id);
    const modeLabel = c._mode === "线上" ? "线上" : (c.city || c._mode);
    return (
      `<article class="card s-${c._status}${isSpotlight ? " spotlight" : ""}" data-id="${esc(c.id)}">` +
        `<div class="card-top">` +
          `<div class="card-top-left">${badgeHTML(c)}${sourceBadges(c)}</div>` +
          `<div class="card-top-right">${countdownHTML(c)}` +
            `<button type="button" class="fav-btn${isFav ? " on" : ""}" data-fav="${esc(c.id)}" title="${isFav ? "取消追踪" : "加入追踪"}">${isFav ? "★" : "☆"}</button>` +
          `</div>` +
        `</div>` +
        `<div><h3 class="card-name" title="${esc(c.name)}">${esc(c.name)}</h3>${englishAlias(c)}</div>` +
        `<div class="card-meta">` +
          `<span class="card-org">${c.organizer ? `主办：${esc(c.organizer)}` : esc(c.type)}</span>` +
          `<span class="card-loc">${esc(c._region)} · ${esc(modeLabel)}</span>` +
        `</div>` +
        prizeBlockHTML(c) +
        computeRowHTML(c) +
        `<div class="card-tags">${tagBtn(c.type)}${(c.tags || []).filter((t) => t !== c.type && !c._sources.includes(t)).slice(0, 3).map(tagBtn).join("")}</div>` +
        `<div class="card-footer">` +
          `<span>${dateLine(c)}</span>` +
          (c.official_url ? `<a class="card-go" href="${esc(c.official_url)}" target="_blank" rel="noopener" data-stop="1">直达官网 ↗</a>` : "") +
        `</div>` +
      `</article>`
    );
  }

  function tableRowHTML(c) {
    const isFav = favs.has(c.id);
    const tierSummary = c._tiers.length
      ? c._tiers.slice(0, 3).map((t) => `${t.rank}${t.slots ? `(${t.slots})` : ""}:${t.amount}`).join(" · ")
      : (c.prize ? "名次明细见官网" : "—");
    const st = c._compute.status || "unknown";
    return (
      `<tr data-id="${esc(c.id)}">` +
        `<td><div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">${badgeHTML(c)}${countdownHTML(c)}</div></td>` +
        `<td><div class="tbl-title">${esc(c.name)}</div>${englishAlias(c)}<div class="tbl-org">${esc(c.organizer || "见官方页面")} · ${esc(c._region)} · ${esc(c._mode)}</div></td>` +
        `<td><div class="tbl-prize-main" title="${esc(c.prize || "")}">${c.prize ? esc(c.prize) : '<span style="color:var(--ink-muted);font-weight:400">未公布</span>'}</div><div class="tbl-tiers">${esc(tierSummary)}</div></td>` +
        `<td><span class="tbl-compute ${esc(st)}" title="${esc(c._compute.note || "")}">${COMPUTE_ICON[st] || ""} ${esc(c._compute.label)}</span></td>` +
        `<td class="tbl-mono">${c.deadline ? `止 ${fmtDate(c.deadline)}` : c.end ? `终 ${fmtDate(c.end)}` : "待定"}</td>` +
        `<td>${sourceBadges(c)}</td>` +
        `<td class="col-act">` +
          `<button type="button" class="fav-btn${isFav ? " on" : ""}" data-fav="${esc(c.id)}">${isFav ? "★" : "☆"}</button> ` +
          (c.official_url ? `<a class="card-go" href="${esc(c.official_url)}" target="_blank" rel="noopener" data-stop="1">官网 ↗</a>` : "") +
        `</td>` +
      `</tr>`
    );
  }

  function mdToHtml(s) {
    const out = [];
    let inList = false;
    esc(s).split(/\r?\n/).forEach((l) => {
      let m;
      if ((m = l.match(/^#{1,4}\s*(.*)/))) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<h4>${m[1]}</h4>`);
      } else if ((m = l.match(/^\s*[-*•]\s+(.*)/))) {
        if (!inList) { out.push("<ul>"); inList = true; }
        out.push(`<li>${m[1]}</li>`);
      } else if (!l.trim()) {
        if (inList) { out.push("</ul>"); inList = false; }
      } else {
        out.push(`<p>${l}</p>`);
      }
    });
    if (inList) out.push("</ul>");
    return out.join("").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  }

  // ── 主渲染 ──
  function render() {
    const list = getFiltered();
    const isCards = state.view === "cards";
    const isTable = state.view === "table";
    const isCal = state.view === "calendar";

    document.getElementById("cards-view").hidden = !isCards;
    document.getElementById("table-view").hidden = !isTable;
    document.getElementById("calendar-view").hidden = !isCal;

    // 焦点区：优先选既有高奖池又有明确名次明细的活跃赛事（2场）
    const spotlightSec = document.getElementById("spotlight-section");
    if (isCards && !hasActiveFilters()) {
      const picks = list
        .filter((c) => c._status !== "ended" && c._status !== "closed" && (c._prize >= 100000 || c._tiers.length >= 2))
        .sort((a, b) => {
          const sa = (a._tiers.length > 0 ? 1 : 0) * 1e7 + a._prize;
          const sb = (b._tiers.length > 0 ? 1 : 0) * 1e7 + b._prize;
          return sb - sa;
        })
        .slice(0, 2);
      spotlightSec.hidden = !picks.length;
      document.getElementById("spotlight-grid").innerHTML = picks.map((c) => cardHTML(c, true)).join("");
    } else {
      spotlightSec.hidden = true;
    }

    if (isCards) {
      const slice = list.slice(0, state.visibleCount);
      document.getElementById("card-grid").innerHTML = slice.map((c) => cardHTML(c, false)).join("");
      document.getElementById("list-count").textContent = `${list.length} 场`;
      document.getElementById("filter-summary").textContent = hasActiveFilters()
        ? `从 ${comps.length} 场在轨赛事中筛出 ${list.length} 场`
        : "展示完整名次奖金明细与算力供给评估";
      document.getElementById("empty").hidden = list.length > 0;
      const moreWrap = document.getElementById("load-more-wrap");
      moreWrap.hidden = list.length <= state.visibleCount;
      if (!moreWrap.hidden) {
        document.getElementById("load-more-btn").textContent =
          `展开更多赛事（剩余 ${list.length - state.visibleCount} 场）`;
      }
    } else if (isTable) {
      document.getElementById("table-count").textContent = `${list.length} 场`;
      document.getElementById("table-body").innerHTML = list.length
        ? list.map(tableRowHTML).join("")
        : `<tr><td colspan="7" style="text-align:center;padding:42px;color:var(--ink-muted)">暂无符合条件的赛事</td></tr>`;
    } else if (isCal) {
      renderCalendar(list);
    }
  }

  document.getElementById("load-more-btn").onclick = () => { state.visibleCount += PAGE_SIZE; render(); };

  // ── 月历 ──
  function renderCalendar(list) {
    const y = calCursor.getFullYear();
    const m = calCursor.getMonth();
    document.getElementById("cal-title").textContent = `${y} 年 ${m + 1} 月`;

    const byDay = {};
    list.forEach((c) => {
      const put = (d, kind) => { if (d) (byDay[d] = byDay[d] || []).push({ c, kind }); };
      put(c.deadline, "deadline");
      if (!c.deadline) put(c.end, "end");
      put(c.start, "start");
    });
    lastCalByDay = byDay;

    const first = new Date(y, m, 1);
    const startPad = first.getDay();
    const daysInMonth = new Date(y, m + 1, 0).getDate();
    let html = weekdays.map((w) => `<div class="cal-dow">周${w}</div>`).join("");

    for (let i = 0; i < startPad; i++) html += `<div class="cal-cell other"></div>`;
    for (let d = 1; d <= daysInMonth; d++) {
      const iso = `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      const dayItems = byDay[iso] || [];
      const ordered = ["deadline", "end", "start"].flatMap((k) => dayItems.filter((x) => x.kind === k));
      const isToday = parseDate(iso).getTime() === TODAY.getTime();
      html += `<div class="cal-cell${isToday ? " today-cell" : ""}"><div class="cal-day">${d}${isToday ? " · 今天" : ""}</div>`;
      ordered.slice(0, 3).forEach((x) => {
        const mark = { deadline: ["止 ", "（报名截止）"], end: ["终 ", "（赛事结束）"], start: ["始 ", "（开赛）"] }[x.kind];
        const cls = x.kind === "start" ? " start-mark" : x.kind === "end" ? " end-mark" : "";
        html += `<button type="button" class="cal-item${cls}" data-id="${esc(x.c.id)}" title="${esc(x.c.name)}${mark[1]}">${mark[0]}${esc(x.c.name)}</button>`;
      });
      if (ordered.length > 3) html += `<button type="button" class="cal-more" data-day="${iso}">+${ordered.length - 3} 场全部 ›</button>`;
      html += `</div>`;
    }
    document.getElementById("cal-grid").innerHTML = html;
  }

  document.getElementById("cal-prev").onclick = () => { calCursor.setMonth(calCursor.getMonth() - 1); render(); };
  document.getElementById("cal-next").onclick = () => { calCursor.setMonth(calCursor.getMonth() + 1); render(); };
  document.getElementById("cal-today").onclick = () => { calCursor = new Date(TODAY.getFullYear(), TODAY.getMonth(), 1); render(); };

  // ── .ics 导出 ──
  function downloadICS(c) {
    const baseStr = c.deadline || c.end || c.start || DATA.updated || "2026-12-31";
    const targetDate = baseStr.replace(/-/g, "");
    const nextDay = new Date(baseStr + "T00:00:00");
    nextDay.setDate(nextDay.getDate() + 1);
    const dtEnd = nextDay.toISOString().slice(0, 10).replace(/-/g, "");
    const label = c.deadline ? "报名截止" : c.end ? "比赛结束" : "开赛";
    const ics = [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Accelerated Science//Algorithm Space Station//ZH",
      "BEGIN:VEVENT",
      `UID:${c.id}@accelerated-science`,
      `DTSTART;VALUE=DATE:${targetDate}`,
      `DTEND;VALUE=DATE:${dtEnd}`,
      `SUMMARY:[算法空间站·${label}] ${c.name.replace(/[\r\n,;]/g, " ")}`,
      `DESCRIPTION:${[
        c.organizer ? `主办方: ${c.organizer}` : "",
        c.prize ? `奖金: ${c.prize}` : "",
        `算力要求: ${c._compute.label}`,
        c.official_url ? `链接: ${c.official_url}` : ""
      ].filter(Boolean).join("\\n").replace(/[\r\n]/g, " ")}`,
      c.official_url ? `URL:${c.official_url}` : "",
      "END:VEVENT", "END:VCALENDAR"
    ].filter(Boolean).join("\r\n");

    const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${c.id}.ics`;
    a.click();
    URL.revokeObjectURL(a.href);
    showToast("已导出日程文件 (.ics)");
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }

  // ── 弹窗逻辑 ──
  const modal = document.getElementById("modal");
  const sourcesModal = document.getElementById("sources-modal");
  const dayModal = document.getElementById("day-modal");

  function closeAllModals() {
    modal.hidden = true;
    sourcesModal.hidden = true;
    dayModal.hidden = true;
    document.body.style.overflow = "";
  }

  function openModal(c) {
    closeAllModals();
    const isFav = favs.has(c.id);
    const st = c._compute.status || "unknown";

    const prizeTableHTML = c._tiers.length
      ? `<table class="tier-table"><thead><tr><th>奖项 / 名次</th><th>名额</th><th>奖金金额</th></tr></thead><tbody>` +
        c._tiers.map((t) =>
          `<tr><td>${esc(t.rank)}</td><td>${esc(t.slots || "见官网")}</td><td class="amt">${esc(t.amount)}</td></tr>`
        ).join("") + `</tbody></table>`
      : `<p class="hl-note">${c.prize ? "当前公开摘要仅提供总奖池，各名次具体分配请点击下方按钮前往官方赛制页确认。" : "公开页面暂未标注现金奖金，请以官方页面为准。"}</p>`;

    const infoCells = [
      { k: "赛事状态", v: `${badgeHTML(c)} ${countdownHTML(c)}` },
      { k: "主办单位", v: esc(c.organizer || "详见官方页面") },
      { k: "赛道与形式", v: `${esc(c.type)} · ${esc(c._region)} · ${esc(c._mode)}${c.city && c.city !== "线上" ? ` (${esc(c.city)})` : ""}` },
      { k: "报名截止", v: c.deadline ? fmtDate(c.deadline) : "以官方页面为准", cls: "mono" },
      { k: "完整赛程", v: `${fmtDate(c.start)} → ${fmtDate(c.end || c.deadline)}`, cls: "mono" },
      { k: "采集平台", v: esc(c._sourceName) }
    ];
    if (c.participants) infoCells.push({ k: "参与热度", v: `${Number(c.participants).toLocaleString()} 人/队` });
    if (c.tags && c.tags.length) infoCells.push({ k: "赛题标签", v: c.tags.map(tagBtn).join(" "), full: true });

    document.getElementById("modal-body").innerHTML =
      `<h3 id="modal-title">${esc(c.name)}</h3>` + englishAlias(c) +
      `<div class="modal-highlight-grid">` +
        `<div class="hl-box prize-box">` +
          `<div class="hl-k">💰 奖金池与分名次明细</div>` +
          `<div class="hl-v">${esc(c.prize || "见官方公告")}</div>` +
          prizeTableHTML +
        `</div>` +
        `<div class="hl-box compute-box ${esc(st)}">` +
          `<div class="hl-k">⚡ 算力供给与门槛评估</div>` +
          `<div class="hl-v">${COMPUTE_ICON[st] || ""} ${esc(c._compute.label)}</div>` +
          `<p class="hl-note">${esc(c._compute.note)}</p>` +
        `</div>` +
      `</div>` +
      `<div class="modal-info-grid">` +
        infoCells.map((x) => `<div class="info-cell${x.full ? " full" : ""}"><span class="info-k">${x.k}</span><span class="info-v ${x.cls || ""}">${x.v}</span></div>`).join("") +
      `</div>` +
      (c.detail ? `<div class="modal-md">${mdToHtml(c.detail)}</div>`
        : c.description ? `<p class="modal-desc">${esc(c.description)}</p>` : "") +
      `<div class="modal-actions">` +
        (c.official_url ? `<a class="btn primary" href="${esc(c.official_url)}" target="_blank" rel="noopener">前往官方报名 ↗</a>` : "") +
        `<button type="button" class="btn" id="modal-ics">📅 导出日历 (.ics)</button>` +
        `<button type="button" class="btn" id="modal-copy">📋 复制情报卡片</button>` +
        `<button type="button" class="btn" id="modal-fav">${isFav ? "★ 已追踪" : "☆ 加入追踪"}</button>` +
        (c.sources || []).map((s) => `<a class="btn" href="${esc(s.url)}" target="_blank" rel="noopener">来源：${esc(s.name)} ↗</a>`).join("") +
      `</div>`;

    document.getElementById("modal-ics").onclick = () => downloadICS(c);
    document.getElementById("modal-copy").onclick = () => {
      const tiersTxt = c._tiers.length
        ? "名次奖金：" + c._tiers.map((t) => `${t.rank}${t.slots ? `(${t.slots})` : ""}:${t.amount}`).join(" / ")
        : "";
      const text = [
        `【${c.name}】`,
        c.organizer ? `主办方：${c.organizer}` : "",
        c.prize ? `奖池：${c.prize}` : "",
        tiersTxt,
        `算力要求：${c._compute.label}（${c._compute.note}）`,
        `关键时间：${dateLine(c)}`,
        c.official_url ? `官方链接：${c.official_url}` : "",
        "— 来自 加速科学 · 算法空间站"
      ].filter(Boolean).join("\n");
      navigator.clipboard.writeText(text).then(() => showToast("已复制赛事与算力情报"));
    };
    document.getElementById("modal-fav").onclick = () => {
      favs.has(c.id) ? favs.delete(c.id) : favs.add(c.id);
      saveFavs(); render(); openModal(c);
    };

    modal.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function openDayModal(iso) {
    closeAllModals();
    const items = lastCalByDay[iso] || [];
    const marks = { deadline: "报名截止", end: "赛事结束", start: "开赛" };
    document.getElementById("day-modal-body").innerHTML =
      `<h3>${fmtDate(iso)} 全部节点 (${items.length})</h3>` +
      `<div class="day-list">` +
        items.map((x) =>
          `<button type="button" class="day-list-item" data-id="${esc(x.c.id)}">` +
            `<div><strong>${esc(x.c.name)}</strong><div style="font-size:12px;color:var(--ink-muted)">${esc(x.c.organizer || x.c._sourceName)} · ${esc(x.c._compute.label)}${x.c.prize ? ` · ${esc(x.c.prize)}` : ""}</div></div>` +
            `<span class="badge ${x.kind === "deadline" ? "urgent" : "upcoming"}">${marks[x.kind]}</span>` +
          `</button>`
        ).join("") +
      `</div>`;
    dayModal.hidden = false;
    document.body.style.overflow = "hidden";
  }

  document.getElementById("sources-btn").onclick = () => {
    closeAllModals();
    const list = DATA.sources || [];
    document.getElementById("sources-list").innerHTML = list.map((s) =>
      `<button type="button" class="source-row" data-pick-source="${esc(s.name)}">` +
        `<div><div class="source-name">${esc(s.name)}</div><div class="source-date">同步于 ${esc(s.updated || DATA.updated)}</div></div>` +
        `<span class="source-cnt">${s.count}</span>` +
      `</button>`
    ).join("");
    sourcesModal.hidden = false;
    document.body.style.overflow = "hidden";
  };

  document.body.onclick = (ev) => {
    if (ev.target.closest("[data-stop]")) return;

    const pickSrc = ev.target.closest("[data-pick-source]");
    if (pickSrc) {
      const name = pickSrc.dataset.pickSource;
      closeAllModals();
      if (sourceCounts[name]) {
        state.source = name; state.visibleCount = PAGE_SIZE; syncFilterUI(); render();
        showToast(`已定位采集站：${name}`);
      } else {
        showToast(`${name} 当前暂无进行中赛题`);
      }
      return;
    }

    const dayBtn = ev.target.closest("[data-day]");
    if (dayBtn) { openDayModal(dayBtn.dataset.day); return; }

    const tag = ev.target.closest("[data-tag]");
    if (tag) { closeAllModals(); setTag(tag.dataset.tag === state.tag ? null : tag.dataset.tag); return; }

    const fav = ev.target.closest(".fav-btn");
    if (fav) {
      const id = fav.dataset.fav;
      favs.has(id) ? favs.delete(id) : favs.add(id);
      saveFavs(); render();
      showToast(favs.has(id) ? "已加入追踪列表" : "已移出追踪列表");
      return;
    }

    const el = ev.target.closest("[data-id]");
    if (el) {
      const c = comps.find((x) => x.id === el.dataset.id);
      if (c) openModal(c);
    }
  };

  document.getElementById("modal-close").onclick = closeAllModals;
  document.getElementById("sources-modal-close").onclick = closeAllModals;
  document.getElementById("day-modal-close").onclick = closeAllModals;
  [modal, sourcesModal, dayModal].forEach((m) => { m.onclick = (ev) => { if (ev.target === m) closeAllModals(); }; });

  document.onkeydown = (ev) => {
    if (ev.key === "Escape") closeAllModals();
    if (ev.key === "/" && document.activeElement !== searchInput && !ev.metaKey && !ev.ctrlKey) {
      ev.preventDefault(); searchInput.focus();
    }
  };

  const backTop = document.getElementById("back-top");
  window.onscroll = () => { backTop.hidden = window.scrollY < 450; };
  backTop.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });

  syncFilterUI();
  render();
  }

  // Instant synchronous first paint from data/data.js, followed by silent background refresh from competitions.json
  const initial = window.__DATA__ || { updated: "", total: 0, sources: [], competitions: [] };
  boot(initial);

  if (window.location.protocol === "http:" || window.location.protocol === "https:") {
    fetch("data/competitions.json?t=" + Date.now(), { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((fresh) => {
        if (!fresh || !Array.isArray(fresh.competitions)) return;
        if (fresh.total !== initial.total || fresh.updated !== initial.updated ||
            (fresh.sources || []).length !== (initial.sources || []).length) {
          boot(fresh);
        }
      })
      .catch(() => {});
  }
})();
