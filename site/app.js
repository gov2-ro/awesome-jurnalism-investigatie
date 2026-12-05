// Jurnalism independent: the list page. Vanilla JS, no build step. All paths are relative:
// the site runs under /liste/jurnalism/. All state lives in the URL query (q, sort, view, filtre, p, and one parameter per filter field).
(function () {
  "use strict";

  // [state key, button title, vocabulary field, reader of the item's values]
  const FIELDS = [
    ["categorie", "Categorie", "categorie", (i) => [i.categorie]],
    ["tip", "Temă", "tip", (i) => i.tip],
    ["format", "Format", "format", (i) => i.format],
    ["acoperire", "Acoperire", "acoperire", (i) => [i.acoperire]],
    ["judet", "Județ", "judet", (i) => i.judete],
    ["limba", "Limbă", "limba", (i) => i.limba],
    ["donatii", "Donații", "metoda_donatie", (i) => i.metode_donatii],
  ];
  // Off until the data is refreshed on a schedule (profiler cron, follower counts via ecou).
  const SHOW_ACTIVITY = false;  // latest post: column Activ, sort, card, panel
  const SHOW_FOLLOWERS = false; // follower counts: column Urmăritori, sort, panel
  const SORTS = ["nume", "activitate", "urmaritori", "din"].filter((k) =>
    (k !== "activitate" || SHOW_ACTIVITY) && (k !== "urmaritori" || SHOW_FOLLOWERS));
  const VIEWS = ["compact", "lista", "grila"]; // the first is the default
  const NETWORK = {
    facebook: "Facebook", instagram: "Instagram", youtube: "YouTube", x: "X", tiktok: "TikTok", linkedin: "LinkedIn",
    bluesky: "Bluesky", threads: "Threads", mastodon: "Mastodon", telegram: "Telegram", substack: "Substack",
    patreon: "Patreon", newsletter: "Newsletter",
  };
  // Inline icons (24x24, currentColor). A network without a drawing gets its first letter.
  const ICON = {
    facebook: '<path d="M14 8h2V5h-2.5C11 5 10 6.5 10 8.5V10H8v3h2v6h3v-6h2.2l.4-3H13V8.8c0-.5.2-.8 1-.8z"/>',
    instagram: '<rect x="4" y="4" width="16" height="16" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17" cy="7" r="1.2"/>',
    youtube: '<rect x="3" y="6" width="18" height="12" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 9.5v5l4.5-2.5z"/>',
    x: '<path d="M5 5l14 14M19 5L5 19" fill="none" stroke="currentColor" stroke-width="2.2"/>',
    tiktok: '<path d="M13 4v10.5a3 3 0 1 1-3-3M13 4c.5 2.5 2 4 5 4.2" fill="none" stroke="currentColor" stroke-width="2"/>',
    linkedin: '<rect x="5" y="9" width="3" height="10"/><circle cx="6.5" cy="6" r="1.7"/><path d="M11 9h3v1.5c.6-1 1.7-1.7 3.2-1.7 2.6 0 3.3 1.7 3.3 4V19h-3v-5.3c0-1.2-.3-2-1.5-2s-2 .8-2 2.1V19h-3z"/>',
  };

  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const fold = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "");
  const nf = new Intl.NumberFormat("ro-RO");
  const collator = new Intl.Collator("ro");
  const dateFmt = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

  let data = null;
  let items = [];
  let openDd = ""; // key of the open dropdown
  const state = { q: "", sort: "nume", view: "compact", filtre: "rand", p: "", f: Object.fromEntries(FIELDS.map((f) => [f[0], []])) };
  const narrow = window.matchMedia("(max-width: 719.98px)");
  const sidebar = () => state.filtre === "lateral" && !narrow.matches;

  // ---- State in the URL ----
  // Old slug -> current slug, so that old ?p= links keep working after a rename.
  const SLUG_ALIASES = { drepturisistrambe: "ctrlf" };
  function readUrl() {
    const sp = new URLSearchParams(location.search);
    state.q = sp.get("q") || "";
    state.sort = SORTS.includes(sp.get("sort")) ? sp.get("sort") : "nume";
    state.view = VIEWS.includes(sp.get("view")) ? sp.get("view") : "compact";
    state.filtre = sp.get("filtre") === "lateral" ? "lateral" : "rand";
    state.p = SLUG_ALIASES[sp.get("p")] || sp.get("p") || "";
    for (const [k] of FIELDS) state.f[k] = (sp.get(k) || "").split(",").filter(Boolean);
  }
  function queryString(withPanel) {
    const sp = new URLSearchParams();
    if (state.q) sp.set("q", state.q);
    for (const [k] of FIELDS) if (state.f[k].length) sp.set(k, state.f[k].join(","));
    if (state.sort !== "nume") sp.set("sort", state.sort);
    if (state.view !== "compact") sp.set("view", state.view);
    if (state.filtre !== "rand") sp.set("filtre", state.filtre);
    if (withPanel && state.p) sp.set("p", state.p);
    const s = sp.toString();
    return s ? "?" + s : "";
  }
  function writeUrl(push) {
    const url = location.pathname + queryString(true);
    if (url === location.pathname + location.search) return;
    history[push ? "pushState" : "replaceState"](null, "", url);
  }

  // ---- Filtering ----
  function matches(item, skip) {
    for (const [k, , , read] of FIELDS) {
      if (k === skip || !state.f[k].length) continue;
      const have = read(item);
      if (!state.f[k].some((v) => have.includes(v))) return false;
    }
    if (state.q) {
      const hay = fold([item.nume, item.descriere_scurta, item.descriere, item.editor, item.nota].join(" "));
      if (!fold(state.q).split(/\s+/).filter(Boolean).every((w) => hay.includes(w))) return false;
    }
    return true;
  }
  const lastPost = (i) => i.latest_post || "";
  // The year of the first Wayback capture, or `an_infiintare` when set. 0 when unknown.
  const since = (i) => Number(String(i.an_infiintare || i.first_capture || "").slice(0, 4)) || 0;
  function sorted(list) {
    const out = list.slice();
    const byName = (a, b) => collator.compare(a.nume, b.nume);
    if (state.sort === "activitate") out.sort((a, b) => lastPost(b).localeCompare(lastPost(a)) || byName(a, b));
    else if (state.sort === "urmaritori") out.sort((a, b) => b.urmaritori_total - a.urmaritori_total || byName(a, b));
    else if (state.sort === "din") out.sort((a, b) => (since(a) || 9999) - (since(b) || 9999) || byName(a, b));
    else out.sort(byName);
    return out;
  }
  const anyFilter = () => FIELDS.some(([k]) => state.f[k].length);

  // ---- Text helpers ----
  const label = (field, code) => (data.vocab[field] && data.vocab[field][code]) || code;
  function daysSince(iso) {
    const t = Date.parse(iso + "T00:00:00Z");
    return Number.isNaN(t) ? null : Math.max(0, Math.floor((Date.now() - t) / 86400000));
  }
  function ago(days) {
    const n = (v, one, many) => (v === 1 ? `acum 1 ${one}` : `acum ${v} ${many}`);
    if (days === 0) return "astăzi";
    if (days === 1) return "ieri";
    if (days < 14) return n(days, "zi", "zile");
    if (days < 60) return n(Math.floor(days / 7), "săptămână", "săptămâni");
    if (days < 365) return n(Math.floor(days / 30), "lună", "luni");
    return n(Math.floor(days / 365), "an", "ani");
  }
  function activity(i) {
    if (!i.latest_post) return "";
    const d = daysSince(i.latest_post);
    if (d === null) return "";
    const when = ago(d);
    return d <= 90 ? `activ ${when}` : `ultima postare ${when}`;
  }
  const fmtDate = (iso) => { const t = Date.parse(iso + "T00:00:00Z"); return Number.isNaN(t) ? iso : dateFmt.format(t); };
  function coverage(i) {
    let s = label("acoperire", i.acoperire);
    if (i.judete.length) s += ": " + i.judete.map((c) => label("judet", c)).join(", ");
    return s;
  }
  function statusTag(i) {
    if (i.status === "arhivat") return '<strong class="g2-tag" data-tone="warning">Arhivat</strong>';
    if (i.status === "offline") return '<strong class="g2-tag" data-tone="danger">Offline</strong>';
    return "";
  }

  // ---- Rendering ----
  function icon(net) {
    const body = ICON[net] || `<text x="12" y="16.5" text-anchor="middle" font-size="13" font-weight="700" font-family="Inter, sans-serif" fill="currentColor">${esc((NETWORK[net] || net)[0])}</text>`;
    return `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="currentColor">${body}</svg>`;
  }
  function socialList(i) {
    const links = Object.entries(i.social).filter(([, u]) => safeUrl(u));
    if (!links.length) return "";
    return `<ul class="jl-social jl-above" aria-label="Rețele sociale">${links.map(([n, u]) =>
      `<li><a href="${esc(u)}" aria-label="${esc(i.nume)} pe ${esc(NETWORK[n] || n)}" title="${esc(NETWORK[n] || n)}" target="_blank" rel="noopener">${icon(n)}</a></li>`).join("")}</ul>`;
  }
  // Short forms for the list columns.
  function agoShort(iso) {
    const d = daysSince(iso);
    if (d === null) return "";
    if (d === 0) return "azi";
    if (d < 7) return `${d}z`;
    if (d < 60) return `${Math.floor(d / 7)}săpt`;
    if (d < 365) return `${Math.floor(d / 30)}l`;
    return `${Math.floor(d / 365)}a`;
  }
  function countShort(n) {
    const f = (v) => nf.format(Math.round(v * 10) / 10);
    if (n >= 1e6) return f(n / 1e6) + "M";
    if (n >= 1e4) return Math.round(n / 1e3) + "k";
    if (n >= 1e3) return f(n / 1e3) + "k";
    return String(n);
  }
  function donationShort(u) {
    try { const x = new URL(u); return x.host.replace(/^www\./, "") + x.pathname.replace(/\/$/, ""); } catch (e) { return u; }
  }
  const methodsText = (i) => i.metode_donatii.map((m) => label("metoda_donatie", m)).join(", ");
  function tags(i) {
    const out = []; // the category is the section heading, so the row does not repeat it
    for (const t of i.tip) out.push(label("tip", t));
    if (!(i.format.length === 1 && i.format[0] === "site")) for (const t of i.format) out.push(label("format", t));
    if (i.judete.length) for (const c of i.judete) out.push(label("judet", c));
    // One tag per label, and none that repeats the section heading.
    const seen = new Set([label("categorie", i.categorie)]);
    return out.filter((t) => !seen.has(t) && seen.add(t)).map((t) => `<span class="jl-tag">${esc(t)}</span>`).join("");
  }
  function iconImg(i, px) {
    return i.icon ? `<img class="jl-ico" src="${esc(i.icon)}" alt="" loading="lazy" width="${px}" height="${px}">` : `<span class="jl-ico jl-ico-ph" aria-hidden="true">${esc(i.nume[0])}</span>`;
  }
  function activCell(i) {
    if (!i.latest_post) return "–";
    const d = daysSince(i.latest_post);
    return `<span class="${d > 180 ? "jl-old" : ""}" title="${esc(fmtDate(i.latest_post))}">${esc(agoShort(i.latest_post))}</span>`;
  }
  // Donation: a heart icon (the page URL in its title), then the methods as small text.
  const HEART = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false"><path d="M12 20.5s-7.5-4.6-7.5-10.1A4.4 4.4 0 0 1 12 7.6a4.4 4.4 0 0 1 7.5 2.8c0 5.5-7.5 10.1-7.5 10.1z" fill="currentColor"/></svg>';
  function donation(i, withMethods = true) {
    const url = safeUrl(i.donate_url);
    if (!url) return "";
    const how = methodsText(i);
    return `<a class="jl-don jl-above" href="${esc(url)}" target="_blank" rel="noopener" title="Susține ${esc(i.nume)}${how ? ": " + esc(how) : ""}" aria-label="Susține ${esc(i.nume)}">${HEART}</a>${withMethods && how ? `<span class="jl-small">${esc(how)}</span>` : ""}`;
  }

  // Compact: the list row as a small card; 2 or 3 columns on wide screens.
  function compact(i) {
    const don = donation(i);
    return `<li class="jl-cc jl-row" data-slug="${esc(i.slug)}" tabindex="0">
      <div class="jl-pub">${iconImg(i, 24)}<div class="jl-pub-t">
        <div class="jl-line1"><a class="jl-name jl-above" href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.nume)}</a>${statusTag(i)}<span class="jl-tags">${tags(i)}</span></div>
        ${i.descriere_scurta ? `<div class="jl-desc" title="${esc(i.descriere_scurta)}">${esc(i.descriere_scurta)}</div>` : ""}
        ${socialList(i) || don ? `<div class="jl-ccfoot">${socialList(i)}${don ? `<div class="jl-ccdon">${don}</div>` : ""}</div>` : ""}
      </div></div></li>`;
  }
  function row(i) {
    const url = safeUrl(i.donate_url);
    const how = methodsText(i);
    const nets = Object.entries(i.urmaritori).filter(([, v]) => v.valoare != null);
    const fol = i.urmaritori_total ? `<span title="${esc(nets.map(([n, v]) => `${NETWORK[n] || n}: ${nf.format(v.valoare)} (${fmtDate(v.data)})`).join("\n"))}">${esc(countShort(i.urmaritori_total))}</span>` : "–";
    const din = since(i);
    return `<tr class="jl-row" data-slug="${esc(i.slug)}" tabindex="0">
      <td class="jl-c-pub"><div class="jl-pub">${iconImg(i, 24)}<div class="jl-pub-t">
        <div class="jl-line1"><a class="jl-name jl-above" href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.nume)}</a>${statusTag(i)}<span class="jl-tags">${tags(i)}</span></div>
        ${i.descriere_scurta ? `<div class="jl-desc" title="${esc(i.descriere_scurta)}">${esc(i.descriere_scurta)}</div>` : ""}</div></div></td>
      <td class="jl-c-links">${socialList(i)}</td>
      <td class="jl-c-don">${url ? donation(i) : "–"}</td>
      ${SHOW_ACTIVITY ? `<td class="jl-c-act">${activCell(i)}</td>` : ""}
      ${SHOW_FOLLOWERS ? `<td class="jl-c-fol">${fol}</td>` : ""}
      <td class="jl-c-din" title="Prima arhivare în Wayback Machine sau anul înființării">${din || "–"}</td></tr>`;
  }

  function table(list) {
    return `<table class="jl-table"><tbody>${list.map(row).join("")}</tbody></table>`;
  }

  // Grid: the cover on the left, the text on the right, each about half the card.
  function card(i) {
    const links = socialList(i), don = donation(i, false);
    return `<li><article class="jl-gc jl-row" data-slug="${esc(i.slug)}" tabindex="0" aria-labelledby="t-${esc(i.slug)}">
      <div class="jl-gc-img">${i.og_image ? `<img src="${esc(i.og_image)}" alt="" loading="lazy">` : i.icon ? `<img class="jl-gc-ico" src="${esc(i.icon)}" alt="" loading="lazy" width="48" height="48">` : ""}</div>
      <div class="jl-gc-txt">
        <h2 class="jl-gc-t" id="t-${esc(i.slug)}"><a class="jl-above" href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.nume)}</a>${statusTag(i)}</h2>
        ${i.descriere_scurta ? `<p class="jl-gc-d">${esc(i.descriere_scurta)}</p>` : ""}
        <span class="jl-tags jl-tags-wrap">${tags(i)}</span>
        ${links || don ? `<div class="jl-gc-foot">${links}${don}</div>` : ""}
      </div></article></li>`;
  }



  // Filters. One reader for both layouts: a row of dropdowns and a sidebar of groups.
  function filterModel() {
    const out = [];
    for (const [k, title, field, read] of FIELDS) {
      const counts = {};
      const all = new Set();
      for (const it of items) {
        const vals = new Set(read(it));
        vals.forEach((v) => all.add(v));
        if (matches(it, k)) vals.forEach((v) => { counts[v] = (counts[v] || 0) + 1; });
      }
      if (all.size <= 1 && !state.f[k].length) continue; // a group with one value filters nothing
      const codes = Object.keys(data.vocab[field] || {}).filter((c) => all.has(c) || state.f[k].includes(c));
      if (k === "judet") codes.sort((x, y) => collator.compare(label(field, x), label(field, y)));
      out.push({ k, title, field, codes, counts });
    }
    return out;
  }
  const opts = (g) => g.codes.map((c) => `<label class="jl-opt"><input type="checkbox" data-k="${g.k}:${esc(c)}"${state.f[g.k].includes(c) ? " checked" : ""}${g.counts[c] ? "" : ' class="jl-zero"'}><span>${esc(label(g.field, c))}</span><span class="g2-chip-count">${g.counts[c] || 0}</span></label>`).join("");
  const closedGroups = new Set();
  function renderFilters() {
    const a = document.activeElement;
    const focusKey = a && a.dataset ? (a.dataset.k ? "k:" + a.dataset.k : a.dataset.ddBtn ? "b:" + a.dataset.ddBtn : "") : "";
    const model = filterModel();
    const side = sidebar();
    $("body-wrap").classList.toggle("jl-withside", side);
    $("side").hidden = !side;
    $("filters").hidden = side;
    if (side) {
      $("filters").innerHTML = "";
      $("side").innerHTML = model.map((g) => `<details class="jl-sgroup" data-sg="${g.k}"${closedGroups.has(g.k) ? "" : " open"}><summary>${esc(g.title)}${state.f[g.k].length ? ` <span class="jl-n">${state.f[g.k].length}</span>` : ""}</summary><div class="jl-opts${g.k === "judet" ? " jl-scroll" : ""}">${opts(g)}</div></details>`).join("");
    } else {
      $("side").innerHTML = "";
      $("filters").innerHTML = model.map((g) => {
        const n = state.f[g.k].length;
        return `<div class="jl-dd"><button type="button" class="jl-ddbtn${n ? " jl-on" : ""}" data-dd-btn="${g.k}" aria-expanded="${openDd === g.k}" aria-haspopup="true">${esc(g.title)}${n ? ` <span class="jl-n">${n}</span>` : ""} <span aria-hidden="true">▾</span></button>
          <div class="jl-ddmenu" role="group" aria-label="${esc(g.title)}"${openDd === g.k ? "" : " hidden"}>${opts(g)}</div></div>`;
      }).join("");
      positionMenu();
    }
    if (focusKey) {
      const sel = focusKey[0] === "k" ? `[data-k="${CSS.escape(focusKey.slice(2))}"]` : `[data-dd-btn="${CSS.escape(focusKey.slice(2))}"]`;
      const el = document.querySelector(sel);
      if (el) el.focus();
    }
  }
  function positionMenu() {
    const m = document.querySelector(".jl-ddmenu:not([hidden])");
    if (!m) return;
    m.classList.remove("jl-right");
    if (m.getBoundingClientRect().right > window.innerWidth - 8) m.classList.add("jl-right");
  }
  // Sections by category, in the order of vocabular.csv. The sort applies inside each section.
  function sections(list) {
    const order = (data.order && data.order.categorie) || Object.keys(data.vocab.categorie || {});
    const by = {};
    for (const i of list) (by[i.categorie] = by[i.categorie] || []).push(i);
    return order.filter((k) => by[k]).concat(Object.keys(by).filter((k) => !order.includes(k))).map((k) => [k, by[k]]);
  }
  function renderResults() {
    const list = sorted(items.filter((i) => matches(i)));
    const secs = sections(list);
    $("toc").innerHTML = secs.length > 1 ? secs.map(([k, l]) =>
      `<a href="#cat-${esc(k)}" data-toc="${esc(k)}">${esc(label("categorie", k))} <span class="g2-chip-count">${l.length}</span></a>`).join("") : "";
    $("results").innerHTML = secs.map(([k, l]) => `<section class="jl-sec" id="cat-${esc(k)}" aria-labelledby="sec-${esc(k)}">
      <h2 class="jl-sech" id="sec-${esc(k)}">${esc(label("categorie", k))} <span class="jl-secn">${l.length}</span></h2>
      ${state.view === "grila" ? `<ul class="jl-grid">${l.map(card).join("")}</ul>` : state.view === "lista" ? table(l) : `<ul class="jl-ccgrid">${l.map(compact).join("")}</ul>`}</section>`).join("");
    $("empty").hidden = list.length > 0;
    const filtered = state.q || anyFilter();
    $("status").textContent = `${list.length} ${list.length === 1 ? "publicație" : "publicații"}${filtered ? ` din ${items.length}` : ""}`;
    document.querySelectorAll("[data-reset]").forEach((e) => { if (e.classList.contains("jl-reset")) e.hidden = !filtered; });
  }
  function render() { renderFilters(); renderResults(); }

  // ---- Details panel ----
  function link(url, text) {
    return safeUrl(url) ? `<li><a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a></li>` : "";
  }
  function panelHtml(i) {
    const facts = [];
    const add = (k, v) => { if (v) facts.push(`<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`); };
    add("Categorie", esc(label("categorie", i.categorie)));
    if (i.tip.length) add("Teme și genuri", esc(i.tip.map((t) => label("tip", t)).join(", ")));
    add("Format", esc(i.format.map((t) => label("format", t)).join(", ")));
    add("Acoperire", esc(coverage(i)));
    add("Limbă", esc(i.limba.map((t) => label("limba", t)).join(", ")));
    add("Editor", esc(i.editor));
    add("An înființare", esc(i.an_infiintare));
    if (i.first_capture) add("Prima arhivare în Wayback Machine", `<a href="https://web.archive.org/web/*/${esc(i.url)}" target="_blank" rel="noopener">${esc(fmtDate(i.first_capture))}</a>`);
    if (SHOW_ACTIVITY && i.latest_post) add("Ultima postare găsită", esc(fmtDate(i.latest_post)));
    const links = [link(i.about_url, "Despre"), link(i.team_url, "Echipa"), link(i.donate_url, "Susține" + (i.metode_donatii.length ? " (" + i.metode_donatii.map((m) => label("metoda_donatie", m)).join(", ") + ")" : "")),
      link(i.contact_url, "Contact"), link(i.newsletter_url, "Newsletter"), link(i.rss_url, "RSS")].join("");
    const nets = Object.entries(i.urmaritori).filter(([, v]) => v.valoare != null);
    const followers = SHOW_FOLLOWERS && nets.length ? `<div><h3 class="g2-heading-item">Urmăritori</h3><ul class="jl-linklist">${nets.map(([n, v]) =>
      `<li>${esc(NETWORK[n] || n)}: <span class="g2-mono">${esc(nf.format(v.valoare))}</span> <span class="g2-text-meta">(la ${esc(fmtDate(v.data))})</span></li>`).join("")}</ul></div>` : "";
    const social = Object.entries(i.social).filter(([, u]) => safeUrl(u));
    return `<div class="jl-dialog-top"><div><h2 class="g2-heading-section" id="panel-title">${esc(i.nume)}</h2>
        <p class="jl-meta-row">${statusTag(i)}<span class="g2-text-meta">${SHOW_ACTIVITY ? esc(activity(i)) : ""}</span></p></div>
        <button type="button" class="g2-btn g2-secondary" data-close>Închide</button></div>
      ${i.og_image ? `<img class="jl-og-big" src="${esc(i.og_image)}" alt="" loading="lazy">` : ""}
      ${i.descriere_scurta ? `<p><strong>${esc(i.descriere_scurta)}</strong></p>` : ""}
      ${i.descriere ? `<p>${esc(i.descriere)}</p>` : ""}
      <p><a class="g2-btn" href="${esc(i.url)}" target="_blank" rel="noopener">Deschide ${esc(i.nume)}</a></p>
      <dl class="jl-facts">${facts.join("")}</dl>
      ${links ? `<div><h3 class="g2-heading-item">Pagini</h3><ul class="jl-linklist">${links}</ul></div>` : ""}
      ${social.length ? `<div><h3 class="g2-heading-item">Rețele</h3><ul class="jl-linklist">${social.map(([n, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(NETWORK[n] || n)}</a></li>`).join("")}</ul></div>` : ""}
      ${followers}
      ${i.nota ? `<div class="g2-inset"><p>${esc(i.nota)}</p></div>` : ""}`;
  }
  let opener = null;
  function openPanel(slug, push) {
    const i = items.find((x) => x.slug === slug);
    if (!i) { state.p = ""; writeUrl(false); return; }
    state.p = slug;
    $("panel-body").innerHTML = panelHtml(i);
    document.title = `${i.nume} · Jurnalism independent`;
    if (!$("panel").open) { opener = document.activeElement; $("panel").showModal(); }
    $("panel").scrollTop = 0;
    writeUrl(push);
  }
  function closePanel() {
    if ($("panel").open) $("panel").close();
  }

  // ---- Events ----
  function setDd(key) {
    openDd = openDd === key ? "" : key;
    document.querySelectorAll(".jl-dd").forEach((d) => {
      const b = d.querySelector(".jl-ddbtn");
      const on = b.dataset.ddBtn === openDd;
      b.setAttribute("aria-expanded", String(on));
      d.querySelector(".jl-ddmenu").hidden = !on;
    });
    positionMenu();
  }
  function toggleFilter(kv) {
    const i = kv.indexOf(":");
    const [k, v] = [kv.slice(0, i), kv.slice(i + 1)];
    const cur = state.f[k];
    state.f[k] = cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v];
    writeUrl(false);
    render();
  }
  function setSort(v) {
    state.sort = v; $("sort").value = v;
    writeUrl(false); renderResults();
  }
  function openFromRow(tr) { openPanel(tr.dataset.slug, true); }

  function bind() {
    $("q").addEventListener("input", (e) => { state.q = e.target.value.trim(); writeUrl(false); render(); });
    $("search-form").addEventListener("submit", (e) => e.preventDefault());
    $("sort").addEventListener("change", (e) => setSort(e.target.value));
    document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
      state.view = b.dataset.view; writeUrl(false); syncControls(); renderResults();
    }));
    $("side-toggle").addEventListener("click", () => {
      state.filtre = state.filtre === "lateral" ? "rand" : "lateral"; openDd = ""; writeUrl(false); syncControls(); render();
    });
    narrow.addEventListener("change", () => { syncControls(); render(); });
    for (const id of ["filters", "side"]) {
      $(id).addEventListener("change", (e) => { if (e.target.dataset.k) toggleFilter(e.target.dataset.k); });
    }
    $("filters").addEventListener("click", (e) => {
      const b = e.target.closest("[data-dd-btn]");
      if (b) setDd(b.dataset.ddBtn);
    });
    $("side").addEventListener("toggle", (e) => {
      const g = e.target.dataset && e.target.dataset.sg;
      if (g) e.target.open ? closedGroups.delete(g) : closedGroups.add(g);
    }, true);
    document.addEventListener("click", (e) => { if (openDd && !e.target.closest(".jl-dd")) setDd(openDd); });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && openDd) { const k = openDd; setDd(k); const b = document.querySelector(`[data-dd-btn="${k}"]`); if (b) b.focus(); }
      else if (e.key === "/" && !/^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName) && !$("panel").open) { e.preventDefault(); $("q").focus(); }
    });
    document.addEventListener("click", (e) => {
      const r = e.target.closest("[data-reset]");
      if (!r) return;
      e.preventDefault();
      state.q = ""; state.sort = "nume";
      for (const [k] of FIELDS) state.f[k] = [];
      $("q").value = ""; $("sort").value = "nume"; openDd = "";
      writeUrl(false);
      render();
    });
    $("toc").addEventListener("click", (e) => {
      const a = e.target.closest("a[data-toc]");
      if (!a || e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      const t = document.getElementById("cat-" + a.dataset.toc);
      if (t) t.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    $("results").addEventListener("click", (e) => {
      const h = e.target.closest("button[data-sort]");
      if (h) { setSort(h.dataset.sort); return; }
      const a = e.target.closest("a[data-open]");
      if (a) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
        e.preventDefault();
        openPanel(a.dataset.open, true);
        return;
      }
      const tr = e.target.closest(".jl-row[data-slug]");
      if (tr && !e.target.closest("a, button")) openFromRow(tr);
    });
    $("results").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.matches(".jl-row[data-slug]")) openFromRow(e.target);
    });
    const panel = $("panel");
    panel.addEventListener("click", (e) => { if (e.target === panel || e.target.closest("[data-close]")) closePanel(); });
    panel.addEventListener("close", () => {
      document.title = "Jurnalism independent";
      if (state.p) { state.p = ""; writeUrl(false); }
      if (opener && document.contains(opener)) opener.focus();
    });
    window.addEventListener("popstate", () => {
      readUrl();
      syncControls();
      render();
      if (state.p) openPanel(state.p, false); else closePanel();
    });
  }
  function syncControls() {
    $("q").value = state.q; $("sort").value = state.sort;
    document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === state.view)));
    $("side-toggle").setAttribute("aria-pressed", String(state.filtre === "lateral"));
    $("side-toggle").textContent = state.filtre === "lateral" ? "Filtre pe rând" : "Bară laterală";
  }

  async function init() {
    try {
      const r = await fetch("data.json");
      if (!r.ok) throw new Error(String(r.status));
      data = await r.json();
    } catch (e) {
      $("status").textContent = "Nu am putut încărca lista. Reîncarcă pagina sau descarcă data.json.";
      return;
    }
    items = data.items;
    document.querySelectorAll("#sort option").forEach((o) => { if (!SORTS.includes(o.value)) o.remove(); });
    readUrl();
    syncControls();
    bind();
    render();
    if (state.p) openPanel(state.p, false);
  }
  init();
})();
