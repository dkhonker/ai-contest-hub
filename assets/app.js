(function () {
  "use strict";

  const DATA = window.__DATA__ || { updated: "", total: 0, sources: [], competitions: [] };
  const TODAY = new Date();
  TODAY.setHours(0, 0, 0, 0);
  const MS_DAY = 864e5;
  const PAGE_SIZE = 48;

  const STATUS = {
    open:     { label: "报名中",     order: 0 },
    upcoming: { label: "即将开始",   order: 1 },
    running:  { label: "进行中",     order: 2 },
    closed:   { label: "报名已结束", order: 3 },
    tbd:      { label: "日期待定",   order: 4 },
    ended:    { label: "已结束",     order: 5 }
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
    if (!s && !dl && !e) return "tbd";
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
    const primarySource = (c.sources && c.sources[0] && c.sources[0].name) || "官方";
    return Object.assign({}, c, {
      _status: st,
      _days: dDays,
      _endDays: eDays,
      _urgent: st === "open" && dDays !== null && dDays >= 0 && dDays <= 7,
      _region: c.region || (/[\u4e00-\u9fff]/.test(c.organizer || c.name) ? "国内" : "国际"),
      _mode: c.mode || ((c.city || "").includes("线上") ? "线上" : "线下"),
      _prize: Number(c.prize_cny) || 0,
      _sourceName: primarySource
    });
  });

  // ── 主题切换 ──
  const themeBtn = document.getElementById("theme-btn");
  const themeIcon = document.getElementById("theme-icon");
  const themeLabel = document.getElementById("theme-label");
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem("ach_theme", t);
    themeIcon.textContent = t === "dark" ? "☀️" : "🌙";
    themeLabel.textContent = t === "dark" ? "浅色" : "深色";
  }
  const urlTheme = new URLSearchParams(window.location.search).get("theme");
  const savedTheme = (urlTheme === "light" || urlTheme === "dark") ? urlTheme :
    (localStorage.getItem("ach_theme") ||
    (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  applyTheme(savedTheme);
  themeBtn.onclick = () => applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");

  // ── 状态管理 ──
  const state = {
    q: "",
    status: "all",
    urgentOnly: false,
    type: "all",
    region: "all",
    source: "all",
    tag: null,
    prizeOnly: false,
    highPrizeOnly: false,
    favOnly: false,
    sort: "deadline",
    view: "cards",
    visibleCount: PAGE_SIZE
  };

  const favs = new Set(JSON.parse(localStorage.getItem("ach_favs") || "[]"));
  function saveFavs() {
    localStorage.setItem("ach_favs", JSON.stringify(Array.from(favs)));
    document.getElementById("fav-count").textContent = String(favs.size);
  }
  document.getElementById("fav-count").textContent = String(favs.size);

  let calCursor = new Date(TODAY.getFullYear(), TODAY.getMonth(), 1);
  let lastCalByDay = {};

  // ── 报头信息与 KPI ──
  const weekdays = ["日", "一", "二", "三", "四", "五", "六"];
  document.getElementById("today-line").textContent =
    `${TODAY.getFullYear()} 年 ${TODAY.getMonth() + 1} 月 ${TODAY.getDate()} 日 · 星期${weekdays[TODAY.getDay()]}`;
  document.getElementById("updated-line").textContent =
    `最近同步：${DATA.updated || "今日"} · 共收录 ${comps.length} 场活跃赛事`;

  const activeSourcesCount = (DATA.sources || []).filter((s) => s.count > 0).length || (DATA.sources || []).length;
  document.getElementById("meta-sources-hint").textContent = `${activeSourcesCount} 个国内外平台活跃同步`;
  document.getElementById("sources-btn-label").textContent = `数据源 (${(DATA.sources || []).length})`;

  const openCount = comps.filter((c) => c._status === "open").length;
  const urgentCount = comps.filter((c) => c._urgent).length;
  const prizeCount = comps.filter((c) => c.prize).length;
  const highPrizeCount = comps.filter((c) => c._prize >= 50000).length;

  function renderKPIs() {
    const kpis = [
      { id: "all", num: comps.length, label: "收录活跃赛事", cls: "", active: state.status === "all" && !state.urgentOnly && !state.prizeOnly && !state.highPrizeOnly },
      { id: "open", num: openCount, label: "开放报名中", cls: "open", active: state.status === "open" && !state.urgentOnly },
      { id: "urgent", num: urgentCount, label: "7 天内急截", cls: "hot", active: state.urgentOnly },
      { id: "prize", num: prizeCount, label: `现金奖池 (≥5万 ${highPrizeCount} 场)`, cls: "prize", active: state.prizeOnly || state.highPrizeOnly }
    ];
    document.getElementById("stats").innerHTML = kpis.map((k) =>
      `<button type="button" class="kpi-card ${k.cls}${k.active ? " active" : ""}" data-kpi="${k.id}">` +
      `<span class="kpi-num">${k.num}</span><span class="kpi-label">${k.label}</span></button>`
    ).join("");
  }

  document.getElementById("stats").onclick = (ev) => {
    const btn = ev.target.closest("[data-kpi]");
    if (!btn) return;
    const k = btn.dataset.kpi;
    state.urgentOnly = false;
    if (k === "all") {
      resetAllFilters();
      return;
    } else if (k === "open") {
      state.status = state.status === "open" ? "all" : "open";
    } else if (k === "urgent") {
      state.urgentOnly = true;
      state.status = "all";
    } else if (k === "prize") {
      state.prizeOnly = !state.prizeOnly;
      state.highPrizeOnly = false;
    }
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };

  // ── 筛选器初始化 ──
  function renderChips(el, items, key) {
    el.innerHTML = items.map((it) =>
      `<button type="button" class="chip${it.value === state[key] ? " active" : ""}" data-value="${esc(it.value)}">` +
      `${esc(it.label)}${it.count != null ? `<span class="chip-n">${it.count}</span>` : ""}</button>`
    ).join("");
    el.onclick = (ev) => {
      const b = ev.target.closest(".chip");
      if (!b) return;
      state[key] = b.dataset.value;
      if (key === "status") state.urgentOnly = false;
      state.visibleCount = PAGE_SIZE;
      syncFilterUI();
      render();
    };
  }

  const statusItems = [{ value: "all", label: "全部" }].concat(
    ["open", "upcoming", "running", "closed", "ended"].map((k) => ({ value: k, label: STATUS[k].label }))
  );

  const typeCounts = {};
  comps.forEach((c) => { typeCounts[c.type] = (typeCounts[c.type] || 0) + 1; });
  const typeItems = [{ value: "all", label: "全部" }].concat(
    Object.keys(typeCounts)
      .sort((a, b) => typeCounts[b] - typeCounts[a])
      .slice(0, 6)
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
  comps.forEach((c) => {
    (c.sources || []).forEach((s) => {
      sourceCounts[s.name] = (sourceCounts[s.name] || 0) + 1;
    });
  });
  const sourceSelect = document.getElementById("source-select");
  Object.keys(sourceCounts)
    .sort((a, b) => sourceCounts[b] - sourceCounts[a])
    .forEach((name) => {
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
  searchClear.onclick = () => {
    searchInput.value = "";
    state.q = "";
    searchClear.hidden = true;
    syncFilterUI();
    render();
  };

  document.getElementById("prize-toggle").onclick = () => {
    state.prizeOnly = !state.prizeOnly;
    if (!state.prizeOnly) state.highPrizeOnly = false;
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };
  document.getElementById("highprize-toggle").onclick = () => {
    state.highPrizeOnly = !state.highPrizeOnly;
    if (state.highPrizeOnly) state.prizeOnly = true;
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };
  document.getElementById("fav-toggle").onclick = () => {
    state.favOnly = !state.favOnly;
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  };

  const activeTagBtn = document.getElementById("active-tag");
  function setTag(tag) {
    state.tag = tag;
    state.visibleCount = PAGE_SIZE;
    syncFilterUI();
    render();
  }
  activeTagBtn.onclick = () => setTag(null);

  function hasActiveFilters() {
    return Boolean(
      state.q || state.status !== "all" || state.urgentOnly || state.type !== "all" ||
      state.region !== "all" || state.source !== "all" || state.tag ||
      state.prizeOnly || state.highPrizeOnly || state.favOnly
    );
  }

  function resetAllFilters() {
    state.q = "";
    state.status = "all";
    state.urgentOnly = false;
    state.type = "all";
    state.region = "all";
    state.source = "all";
    state.tag = null;
    state.prizeOnly = false;
    state.highPrizeOnly = false;
    state.favOnly = false;
    state.visibleCount = PAGE_SIZE;
    searchInput.value = "";
    searchClear.hidden = true;
    sourceSelect.value = "all";
    syncFilterUI();
    render();
  }
  document.getElementById("reset-filters").onclick = resetAllFilters;
  document.getElementById("empty-reset").onclick = resetAllFilters;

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
    renderChips(document.getElementById("status-chips"), statusItems, "status");
    renderChips(document.getElementById("type-chips"), typeItems, "type");
    renderChips(document.getElementById("region-chips"), regionItems, "region");
    document.getElementById("prize-toggle").classList.toggle("active", state.prizeOnly && !state.highPrizeOnly);
    document.getElementById("highprize-toggle").classList.toggle("active", state.highPrizeOnly);
    document.getElementById("fav-toggle").classList.toggle("active", state.favOnly);
    sourceSelect.value = state.source;
    activeTagBtn.hidden = !state.tag;
    if (state.tag) activeTagBtn.textContent = `标签：${state.tag} ✕`;
    document.getElementById("reset-filters").hidden = !hasActiveFilters();
  }

  // ── 过滤与排序 ──
  function getFiltered() {
    return comps.filter((c) => {
      if (state.favOnly && !favs.has(c.id)) return false;
      if (state.urgentOnly && !c._urgent) return false;
      if (state.status !== "all" && c._status !== state.status) return false;
      if (state.type !== "all" && c.type !== state.type) return false;
      if (state.region === "国内" || state.region === "国际") {
        if (c._region !== state.region) return false;
      } else if (state.region === "线上") {
        if (c._mode !== "线上") return false;
      } else if (state.region === "线下") {
        if (c._mode === "线上") return false;
      }
      if (state.source !== "all") {
        const hit = (c.sources || []).some((s) => s.name === state.source);
        if (!hit) return false;
      }
      if (state.highPrizeOnly && c._prize < 50000) return false;
      else if (state.prizeOnly && !c.prize) return false;
      if (state.tag && !(c.tags || []).includes(state.tag) && c.city !== state.tag) return false;
      if (state.q) {
        const hay = [
          c.name, c.organizer, (c.tags || []).join(" "), c.city, c.prize,
          c.description, c.type, c._sourceName
        ].join(" ").toLowerCase();
        if (!hay.includes(state.q)) return false;
      }
      return true;
    }).sort((a, b) => {
      if (state.sort === "name") return a.name.localeCompare(b.name, "zh");
      if (state.sort === "prize") return (b._prize - a._prize) || ((a.deadline || a.end || "9999").localeCompare(b.deadline || b.end || "9999"));
      if (state.sort === "start") return (b.start || "0000").localeCompare(a.start || "0000");
      const d = STATUS[a._status].order - STATUS[b._status].order;
      if (d) return d;
      return (a.deadline || a.end || "9999").localeCompare(b.deadline || b.end || "9999");
    });
  }

  // ── 展示组件 ──
  function badgeHTML(c) {
    if (c._urgent) {
      const txt = c._days === 0 ? "今天截止" : `${c._days} 天后截止`;
      return `<span class="badge urgent">急 · ${txt}</span>`;
    }
    return `<span class="badge ${c._status}">${STATUS[c._status].label}</span>`;
  }

  function countdownHTML(c) {
    if (c._status === "open" && c._days !== null && c._days >= 0) {
      return `<span class="countdown${c._days > 30 ? " far" : ""}">D-${c._days}</span>`;
    }
    if (c._endDays !== null && c._endDays >= 0 && c._status !== "upcoming" && c._status !== "ended") {
      return `<span class="countdown far">结束 D-${c._endDays}</span>`;
    }
    return "";
  }

  function dateLine(c) {
    const tail = c.deadline ? `报名截止 ${fmtDate(c.deadline)}` : c.end ? `结束 ${fmtDate(c.end)}` : "日期待定";
    return c.start ? `${fmtDate(c.start)} → ${tail}` : tail;
  }

  function tagBtn(t) {
    return `<button type="button" class="tag" data-tag="${esc(t)}">${esc(t)}</button>`;
  }

  function cardHTML(c, isSpotlight) {
    const sCls = c._urgent ? "s-urgent" : `s-${c._status}`;
    const isFav = favs.has(c.id);
    const modeLabel = c._mode === "线上" ? "线上" : (c.city || c._mode);
    return (
      `<article class="card ${sCls}${isSpotlight ? " spotlight" : ""}" data-id="${esc(c.id)}">` +
        `<div class="card-top">` +
          `<div class="card-top-left">${badgeHTML(c)}<span class="badge-source">${esc(c._sourceName)}</span></div>` +
          `<div class="card-top-right">${countdownHTML(c)}` +
            `<button type="button" class="fav-btn${isFav ? " on" : ""}" data-fav="${esc(c.id)}" title="${isFav ? "取消收藏" : "收藏赛事"}">${isFav ? "★" : "☆"}</button>` +
          `</div>` +
        `</div>` +
        `<h3 class="card-name" title="${esc(c.name)}">${esc(c.name)}</h3>` +
        `<div class="card-meta-row">` +
          `<span class="card-org">${c.organizer ? `主办：${esc(c.organizer)}` : esc(c.type)}</span>` +
          `<span class="card-region">${esc(c._region)} · ${esc(modeLabel)}</span>` +
        `</div>` +
        (c.prize
          ? `<div class="card-prize-box" title="${esc(c.prize)}"><span>💰</span><span class="card-prize-text">${esc(c.prize)}</span></div>`
          : "") +
        `<div class="card-tags">${tagBtn(c.type)}${(c.tags || []).filter((t) => t !== c.type && t !== c._sourceName).slice(0, 3).map(tagBtn).join("")}</div>` +
        `<div class="card-footer">` +
          `<span>${dateLine(c)}</span>` +
          (c.official_url
            ? `<a class="card-go" href="${esc(c.official_url)}" target="_blank" rel="noopener" data-stop="1">直达 ↗</a>`
            : "") +
        `</div>` +
      `</article>`
    );
  }

  function tableRowHTML(c) {
    const isFav = favs.has(c.id);
    return (
      `<tr data-id="${esc(c.id)}">` +
        `<td><div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">${badgeHTML(c)}${countdownHTML(c)}</div></td>` +
        `<td><div class="tbl-title">${esc(c.name)}</div><div class="tbl-org">${esc(c.organizer || "见官方页面")}</div></td>` +
        `<td><span class="badge-source">${esc(c.type)}</span> <span style="font-size:12px;color:var(--ink-faint)">${esc(c._region)} · ${esc(c._mode)}</span></td>` +
        `<td><div class="tbl-prize" title="${esc(c.prize || "")}">${c.prize ? esc(c.prize) : '<span style="color:var(--ink-faint);font-weight:400">见官网</span>'}</div></td>` +
        `<td class="tbl-mono">${c.deadline ? `止 ${fmtDate(c.deadline)}` : c.end ? `终 ${fmtDate(c.end)}` : "待定"}</td>` +
        `<td><span class="badge-source">${esc(c._sourceName)}</span></td>` +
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

    // 高额奖池 / 重点推荐区（仅在卡片视图且无复杂筛选时展示前 3 场）
    const spotlightSec = document.getElementById("spotlight-section");
    if (isCards && !hasActiveFilters()) {
      const picks = list
        .filter((c) => (c.featured || c._prize >= 100000) && c._status !== "ended" && c._status !== "closed")
        .sort((a, b) => (Number(!!b.featured) - Number(!!a.featured)) || (b._prize - a._prize))
        .slice(0, 3);
      spotlightSec.hidden = !picks.length;
      document.getElementById("spotlight-grid").innerHTML = picks.map((c) => cardHTML(c, true)).join("");
    } else {
      spotlightSec.hidden = true;
    }

    if (isCards) {
      const slice = list.slice(0, state.visibleCount);
      document.getElementById("card-grid").innerHTML = slice.map((c) => cardHTML(c, false)).join("");
      document.getElementById("list-count").textContent = `共 ${list.length} 场`;
      document.getElementById("filter-summary").textContent = hasActiveFilters()
        ? `已从 ${comps.length} 场中筛选出 ${list.length} 场`
        : "按状态与临近截止智能排序";
      document.getElementById("empty").hidden = list.length > 0;
      const moreWrap = document.getElementById("load-more-wrap");
      moreWrap.hidden = list.length <= state.visibleCount;
      if (!moreWrap.hidden) {
        document.getElementById("load-more-btn").textContent =
          `加载更多（剩余 ${list.length - state.visibleCount} 场）`;
      }
    } else if (isTable) {
      document.getElementById("table-count").textContent = `共 ${list.length} 场`;
      document.getElementById("table-body").innerHTML = list.length
        ? list.map(tableRowHTML).join("")
        : `<tr><td colspan="7" style="text-align:center;padding:42px;color:var(--ink-faint)">没有符合条件的赛事</td></tr>`;
    } else if (isCal) {
      renderCalendar(list);
    }
  }

  document.getElementById("load-more-btn").onclick = () => {
    state.visibleCount += PAGE_SIZE;
    render();
  };

  // ── 日历渲染 ──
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
        const mark = { deadline: ["止 ", "（报名截止）"], end: ["终 ", "（比赛结束）"], start: ["始 ", "（开赛）"] }[x.kind];
        const cls = x.kind === "start" ? " start-mark" : x.kind === "end" ? " end-mark" : "";
        html += `<button type="button" class="cal-item${cls}" data-id="${esc(x.c.id)}" title="${esc(x.c.name)}${mark[1]}">${mark[0]}${esc(x.c.name)}</button>`;
      });
      if (ordered.length > 3) {
        html += `<button type="button" class="cal-more" data-day="${iso}">+${ordered.length - 3} 场全部 ›</button>`;
      }
      html += `</div>`;
    }
    document.getElementById("cal-grid").innerHTML = html;
  }

  document.getElementById("cal-prev").onclick = () => { calCursor.setMonth(calCursor.getMonth() - 1); render(); };
  document.getElementById("cal-next").onclick = () => { calCursor.setMonth(calCursor.getMonth() + 1); render(); };
  document.getElementById("cal-today").onclick = () => { calCursor = new Date(TODAY.getFullYear(), TODAY.getMonth(), 1); render(); };

  // ── .ics 日历导出 ──
  function downloadICS(c) {
    const targetDate = (c.deadline || c.end || c.start || DATA.updated || "2026-12-31").replace(/-/g, "");
    const nextDayDate = new Date((c.deadline || c.end || c.start) + "T00:00:00");
    nextDayDate.setDate(nextDayDate.getDate() + 1);
    const dtEnd = nextDayDate.toISOString().slice(0, 10).replace(/-/g, "");
    const label = c.deadline ? "报名截止" : c.end ? "比赛结束" : "开赛";
    const summary = `[AI赛事${label}] ${c.name}`;
    const desc = [
      c.organizer ? `主办方: ${c.organizer}` : "",
      c.prize ? `奖金: ${c.prize}` : "",
      c.official_url ? `官方链接: ${c.official_url}` : ""
    ].filter(Boolean).join("\\n");
    const ics = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//AI Contest Hub//ZH",
      "BEGIN:VEVENT",
      `UID:${c.id}@ai-contest-hub`,
      `DTSTART;VALUE=DATE:${targetDate}`,
      `DTEND;VALUE=DATE:${dtEnd}`,
      `SUMMARY:${summary.replace(/[\r\n,;]/g, " ")}`,
      `DESCRIPTION:${desc.replace(/[\r\n]/g, " ")}`,
      c.official_url ? `URL:${c.official_url}` : "",
      "END:VEVENT",
      "END:VCALENDAR"
    ].filter(Boolean).join("\r\n");

    const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${c.id}.ics`;
    a.click();
    URL.revokeObjectURL(a.href);
    showToast("已导出日历文件 (.ics)");
  }

  // ── Toast ──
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
    const infoCells = [
      { k: "状态与倒计时", v: `${badgeHTML(c)} ${countdownHTML(c)}` },
      { k: "主办方", v: esc(c.organizer || "见官方页面") },
      { k: "奖金池", v: c.prize ? esc(c.prize) : "见官方页面", cls: c.prize ? "prize-v" : "" },
      { k: "赛道 / 地区 / 形式", v: `${esc(c.type)} · ${esc(c._region)} · ${esc(c._mode)}${c.city && c.city !== "线上" ? ` (${esc(c.city)})` : ""}` },
      { k: "报名截止", v: c.deadline ? fmtDate(c.deadline) : "以官方页面为准", cls: "mono" },
      { k: "赛程周期", v: `${fmtDate(c.start)} → ${fmtDate(c.end || c.deadline)}`, cls: "mono" }
    ];
    if (c.participants) {
      infoCells.push({ k: "参与热度", v: `${Number(c.participants).toLocaleString()} 人/队已关注或报名` });
    }
    if (c.tags && c.tags.length) {
      infoCells.push({ k: "标签", v: c.tags.map(tagBtn).join(" "), full: true });
    }

    document.getElementById("modal-body").innerHTML =
      `<h3 id="modal-title">${esc(c.name)}</h3>` +
      `<div class="modal-info-grid">` +
        infoCells.map((x) =>
          `<div class="info-cell${x.full ? " full" : ""}"><span class="info-k">${x.k}</span><span class="info-v ${x.cls || ""}">${x.v}</span></div>`
        ).join("") +
      `</div>` +
      (c.detail ? `<div class="modal-md">${mdToHtml(c.detail)}</div>`
        : c.description ? `<p class="modal-desc">${esc(c.description)}</p>` : "") +
      `<div class="modal-actions">` +
        (c.official_url ? `<a class="btn primary" href="${esc(c.official_url)}" target="_blank" rel="noopener">前往官方页面 ↗</a>` : "") +
        `<button type="button" class="btn" id="modal-ics">📅 导出日历 (.ics)</button>` +
        `<button type="button" class="btn" id="modal-copy">📋 复制分享</button>` +
        `<button type="button" class="btn" id="modal-fav">${isFav ? "★ 已收藏" : "☆ 收藏"}</button>` +
        (c.sources || []).map((s) =>
          `<a class="btn" href="${esc(s.url)}" target="_blank" rel="noopener">来源：${esc(s.name)} ↗</a>`
        ).join("") +
      `</div>`;

    document.getElementById("modal-ics").onclick = () => downloadICS(c);
    document.getElementById("modal-copy").onclick = () => {
      const text = [
        `【${c.name}】`,
        c.organizer ? `主办方：${c.organizer}` : "",
        c.prize ? `奖金池：${c.prize}` : "",
        `类型：${c.type} · ${c._region} · ${c._mode}`,
        `日期：${dateLine(c)}`,
        c.official_url ? `链接：${c.official_url}` : ""
      ].filter(Boolean).join("\n");
      navigator.clipboard.writeText(text).then(() => showToast("已复制赛事详情到剪贴板"));
    };
    document.getElementById("modal-fav").onclick = () => {
      favs.has(c.id) ? favs.delete(c.id) : favs.add(c.id);
      saveFavs();
      render();
      openModal(c);
    };

    modal.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function openDayModal(iso) {
    closeAllModals();
    const items = lastCalByDay[iso] || [];
    const marks = { deadline: "报名截止", end: "比赛结束", start: "开赛" };
    document.getElementById("day-modal-body").innerHTML =
      `<h3>${fmtDate(iso)} 全部赛事 (${items.length})</h3>` +
      `<div class="day-list">` +
        items.map((x) =>
          `<button type="button" class="day-list-item" data-id="${esc(x.c.id)}">` +
            `<div><strong>${esc(x.c.name)}</strong><div style="font-size:12px;color:var(--ink-faint)">${esc(x.c.organizer || x.c._sourceName)}${x.c.prize ? ` · ${esc(x.c.prize)}` : ""}</div></div>` +
            `<span class="badge ${x.kind === "deadline" ? "urgent" : "upcoming"}">${marks[x.kind]}</span>` +
          `</button>`
        ).join("") +
      `</div>`;
    dayModal.hidden = false;
    document.body.style.overflow = "hidden";
  }

  // 数据源面板
  document.getElementById("sources-btn").onclick = () => {
    closeAllModals();
    const list = DATA.sources || [];
    document.getElementById("sources-list").innerHTML = list.map((s) =>
      `<button type="button" class="source-row" data-pick-source="${esc(s.name)}">` +
        `<div><div class="source-name">${esc(s.name)}</div><div class="source-date">更新 ${esc(s.updated || DATA.updated)}</div></div>` +
        `<span class="source-cnt">${s.count}</span>` +
      `</button>`
    ).join("");
    sourcesModal.hidden = false;
    document.body.style.overflow = "hidden";
  };

  // 全局事件代理
  document.body.addEventListener("click", (ev) => {
    if (ev.target.closest("[data-stop]")) return;

    const pickSrc = ev.target.closest("[data-pick-source]");
    if (pickSrc) {
      const name = pickSrc.dataset.pickSource;
      closeAllModals();
      if (sourceCounts[name]) {
        state.source = name;
        state.visibleCount = PAGE_SIZE;
        syncFilterUI();
        render();
        showToast(`已筛选数据源：${name}`);
      } else {
        showToast(`${name} 当前无进行中赛事`);
      }
      return;
    }

    const dayBtn = ev.target.closest("[data-day]");
    if (dayBtn) {
      openDayModal(dayBtn.dataset.day);
      return;
    }

    const tag = ev.target.closest("[data-tag]");
    if (tag) {
      closeAllModals();
      setTag(tag.dataset.tag === state.tag ? null : tag.dataset.tag);
      return;
    }

    const fav = ev.target.closest(".fav-btn");
    if (fav) {
      const id = fav.dataset.fav;
      favs.has(id) ? favs.delete(id) : favs.add(id);
      saveFavs();
      render();
      showToast(favs.has(id) ? "已加入收藏" : "已取消收藏");
      return;
    }

    const el = ev.target.closest("[data-id]");
    if (el) {
      const c = comps.find((x) => x.id === el.dataset.id);
      if (c) openModal(c);
    }
  });

  document.getElementById("modal-close").onclick = closeAllModals;
  document.getElementById("sources-modal-close").onclick = closeAllModals;
  document.getElementById("day-modal-close").onclick = closeAllModals;
  [modal, sourcesModal, dayModal].forEach((m) => {
    m.onclick = (ev) => { if (ev.target === m) closeAllModals(); };
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") closeAllModals();
    if (ev.key === "/" && document.activeElement !== searchInput && !ev.metaKey && !ev.ctrlKey) {
      ev.preventDefault();
      searchInput.focus();
    }
  });

  // 回到顶部
  const backTop = document.getElementById("back-top");
  window.addEventListener("scroll", () => { backTop.hidden = window.scrollY < 450; }, { passive: true });
  backTop.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });

  syncFilterUI();
  render();
})();
