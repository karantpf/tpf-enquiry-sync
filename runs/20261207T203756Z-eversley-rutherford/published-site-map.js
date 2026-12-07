/* =======================================================================
   THE PROPERTY FACTORY — interactive site-map (buyer widget)
   Embed once per page:
     <div id="tpf-site-map" data-dev="DEVELOPMENT-SLUG"></div>
     <script src="https://YOUR-SITE.netlify.app/site-map.js" defer></script>

   Layout: full-bleed aerial with floating overlays — availability pill
   (top-left) and a collapsible "Homes" panel (top-right) that holds the
   unit list and the Wolfbrook-style detail card. Reads the published feed
   from Supabase (sitemap-live:<slug>); falls back to a static Netlify file.
   ======================================================================= */
(function () {
  "use strict";

  var DEFAULT_BASE = "https://peaceful-muffin-f3a40f.netlify.app";
  function scriptBase() {
    try {
      var sc = document.currentScript;
      if (!sc) { var ss = document.querySelectorAll('script[src*="site-map.js"]'); sc = ss[ss.length - 1]; }
      if (sc && sc.src) return new URL(sc.src).origin;
    } catch (e) {}
    return DEFAULT_BASE;
  }
  var BASE = String(window.TPF_BASE || scriptBase()).replace(/\/+$/, "");
  var SB_URL = "https://bemjihhwddgnzoecgbhi.supabase.co";
  var SB_KEY = "[REDACTED_PUBLIC_MAP_READ_KEY]";

  var mount = document.getElementById("tpf-site-map");
  if (!mount) return;
  var DEV = (mount.getAttribute("data-dev") || window.TPF_DEV || "").trim();
  /* When no published map exists for this listing, hide the widget — and, if
     data-hide-target is set to a CSS selector, hide that wrapping element too
     (e.g. the whole "Availability & Price List" section). Searches ancestors
     first, then the document. */
  var HIDE_SEL = (mount.getAttribute("data-hide-target") || "").trim();
  function hideWidget() {
    var t = mount;
    if (HIDE_SEL) { try { t = mount.closest(HIDE_SEL) || document.querySelector(HIDE_SEL) || mount; } catch (e) { t = mount; } }
    if (t) t.style.display = "none";
  }

  /* Header (development name + location) is hidden on the TPF site, where the
     page already shows it, but shown on standalone links and developer sites.
     Override with data-header="show" / data-header="hide" on the embed div. */
  var headerAttr = (mount.getAttribute("data-header") || "").toLowerCase();
  var hostIsTPF = /thepropertyfactory/i.test(location.hostname);
  var SHOW_HEADER = (headerAttr === "show" || headerAttr === "on") ? true
    : (headerAttr === "hide" || headerAttr === "off") ? false : !hostIsTPF;

  /* ---------------- styles ---------------- */
  function loadFont() {
    if (document.getElementById("tpf-sm-font")) return;
    var f = document.createElement("link"); f.id = "tpf-sm-font"; f.rel = "stylesheet";
    f.href = "https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap";
    document.head.appendChild(f);
  }
  if (!document.getElementById("tpf-sm-style")) {
    var s = document.createElement("style"); s.id = "tpf-sm-style";
    s.textContent = [
      "#tpf-site-map *{box-sizing:border-box}",
      "#tpf-site-map{--navy:#0E2240;--blue:#1C5FBF;--green:#22C55E;--gold:#F5A623;--red:#E5484D;--slate:#64748b;--line:#e6eaf0;font-family:'Manrope',system-ui,-apple-system,sans-serif;color:var(--navy);max-width:1180px;margin:0 auto}",
      "#tpf-site-map .tpfsm-head{margin-bottom:12px}",
      "#tpf-site-map .tpfsm-eyebrow{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--blue)}",
      "#tpf-site-map .tpfsm-title{font-size:24px;font-weight:800;margin:3px 0 2px;line-height:1.15}",
      "#tpf-site-map .tpfsm-loc{font-size:14px;color:var(--slate);font-weight:500}",
      "#tpf-site-map .tpfsm-tabs{display:flex;gap:6px;margin:0 0 10px;flex-wrap:wrap}",
      "#tpf-site-map .tpfsm-tab{border:1px solid var(--line);background:#fff;color:var(--slate);font:inherit;font-size:13px;font-weight:700;padding:7px 14px;border-radius:999px;cursor:pointer}",
      "#tpf-site-map .tpfsm-tab.on{background:var(--navy);color:#fff;border-color:var(--navy)}",
      "#tpf-site-map .tpfsm-wrap{position:relative}",
      "#tpf-site-map .tpfsm-stage{position:relative;border-radius:16px;overflow:hidden;background:#eef1f5;border:1px solid var(--line);min-height:320px}",
      "#tpf-site-map .tpfsm-loadovl{position:absolute;inset:0;z-index:6;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;border-radius:16px;background:linear-gradient(110deg,#eef1f5 30%,#f6f8fb 50%,#eef1f5 70%);background-size:220% 100%;animation:tpfsm-shim 1.4s linear infinite}",
      "#tpf-site-map .tpfsm-wrap:not(.loading) .tpfsm-loadovl{display:none}",
      "#tpf-site-map .tpfsm-wrap.loading .tpfsm-avpill,#tpf-site-map .tpfsm-wrap.loading .tpfsm-homesbtn{display:none}",
      "@keyframes tpfsm-shim{0%{background-position:220% 0}100%{background-position:-220% 0}}",
      "#tpf-site-map .tpfsm-spin{width:34px;height:34px;border:3px solid #d7dee8;border-top-color:var(--navy);border-radius:50%;animation:tpfsm-rot .8s linear infinite}",
      "@keyframes tpfsm-rot{to{transform:rotate(360deg)}}",
      "#tpf-site-map .tpfsm-loadtxt{font-size:13px;font-weight:700;color:var(--slate);font-family:'Manrope',system-ui,sans-serif}",
      "#tpf-site-map .tpfsm-canvas{position:relative;width:100%;transform-origin:0 0;transition:transform .4s cubic-bezier(.4,0,.2,1)}",
      "#tpf-site-map .tpfsm-img{display:block;width:100%;height:auto}",
      "#tpf-site-map .tpfsm-svg{position:absolute;inset:0;width:100%;height:100%}",
      "#tpf-site-map .tpfsm-msg{padding:64px 24px;text-align:center;color:var(--slate);font-weight:600;font-size:14px}",
      "#tpf-site-map .tpfsm-lot{stroke:#fff;stroke-width:.15;stroke-linejoin:round;cursor:pointer;transition:filter .15s,stroke-width .12s}",
      "#tpf-site-map .tpfsm-lot.available{fill:rgba(34,197,94,.55)}",
      "#tpf-site-map .tpfsm-lot.under-contract{fill:rgba(245,166,35,.62)}",
      "#tpf-site-map .tpfsm-lot.reserved{fill:rgba(100,116,139,.55)}",
      "#tpf-site-map .tpfsm-lot.sold{fill:rgba(229,72,77,.58)}",
      "#tpf-site-map .tpfsm-lot.unmatched{fill:rgba(148,163,184,.42)}",
      "#tpf-site-map .tpfsm-lot:hover{filter:brightness(1.08)}",
      "#tpf-site-map .tpfsm-lot.hl{stroke-width:.42;filter:drop-shadow(0 0 4px rgba(255,255,255,.95)) brightness(1.05)}",
      /* availability pill — floats top-left on the image */
      "#tpf-site-map .tpfsm-avpill{position:absolute;top:14px;left:14px;z-index:2;display:inline-flex;align-items:center;gap:8px;background:rgba(14,34,64,.92);color:#fff;font-weight:700;font-size:13px;padding:8px 14px;border-radius:999px;box-shadow:0 4px 14px rgba(14,34,64,.25)}",
      "#tpf-site-map .tpfsm-avpill .d{width:9px;height:9px;border-radius:50%;background:var(--green)}",
      /* Homes toggle button — floats top-right */
      "#tpf-site-map .tpfsm-homesbtn{position:absolute;top:14px;right:14px;z-index:3;display:inline-flex;align-items:center;gap:8px;background:#fff;color:var(--navy);font:inherit;font-size:13px;font-weight:800;padding:9px 15px;border:none;border-radius:999px;box-shadow:0 4px 14px rgba(14,34,64,.22);cursor:pointer}",
      "#tpf-site-map .tpfsm-homesbtn svg{width:17px;height:17px}",
      "#tpf-site-map .tpfsm-homesbtn:hover{background:#f6f8fb}",
      /* floating panel (list + detail) */
      "#tpf-site-map .tpfsm-panel{position:absolute;top:14px;right:14px;z-index:5;width:336px;max-width:calc(100% - 28px);max-height:calc(100% - 28px);background:#fff;border-radius:16px;box-shadow:0 18px 50px rgba(14,34,64,.32);display:flex;flex-direction:column;overflow:hidden;opacity:0;transform:translateY(-6px);pointer-events:none;transition:opacity .16s,transform .16s;text-align:left}",
      "#tpf-site-map .tpfsm-detail,#tpf-site-map .tpfsm-c2num,#tpf-site-map .tpfsm-c2typ,#tpf-site-map .tpfsm-c2rows,#tpf-site-map .tpfsm-c2msg{text-align:left}",
      "#tpf-site-map .tpfsm-panel.open{opacity:1;transform:none;pointer-events:auto}",
      "@keyframes tpfsm-cardin{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}",
      "#tpf-site-map .tpfsm-anim{animation:tpfsm-cardin .26s cubic-bezier(.4,0,.2,1)}",
      "#tpf-site-map #panList,#tpf-site-map #panDetail{display:none;flex:1 1 auto;min-height:0;flex-direction:column;overflow:hidden}",
      "#tpf-site-map #panList.on,#tpf-site-map #panDetail.on{display:flex}",
      "#tpf-site-map .tpfsm-backdrop{display:none}",
      "#tpf-site-map .tpfsm-grab{display:none}",
      "@media(max-width:700px){",
      "#tpf-site-map .tpfsm-panel{position:fixed;top:auto;left:0;right:0;bottom:0;width:auto;max-width:none;max-height:82vh;border-radius:18px 18px 0 0;transform:translateY(18px);z-index:2147483000;box-shadow:0 -12px 44px rgba(14,34,64,.30)}",
      "#tpf-site-map .tpfsm-backdrop.on{display:block;position:fixed;inset:0;background:rgba(14,34,64,.45);z-index:2147482999}",
      "#tpf-site-map .tpfsm-grab{display:block;width:38px;height:4px;border-radius:99px;background:#cdd5e0;margin:9px auto 0}",
      "#tpf-site-map .tpfsm-pantop{padding:8px 14px 10px}",
      "#tpf-site-map .tpfsm-detail{padding:0 16px calc(16px + env(safe-area-inset-bottom))}",
      "#tpf-site-map .tpfsm-c2num{font-size:19px}",
      "#tpf-site-map .tpfsm-c2typ{font-size:12px}",
      "#tpf-site-map .tpfsm-c2row{padding:9px 2px;gap:11px}",
      "#tpf-site-map .tpfsm-c2lab{font-size:13px}",
      "#tpf-site-map .tpfsm-c2val{font-size:13px}",
      "#tpf-site-map .tpfsm-c2row.price .tpfsm-c2val{font-size:16px}",
      "#tpf-site-map .tpfsm-c2msg{font-size:12px;padding:10px 12px;margin-top:12px}",
      "#tpf-site-map .tpfsm-c2act{margin-top:14px}",
      "#tpf-site-map .tpfsm-c2btn{padding:13px;font-size:14px}",
      "#tpf-site-map .tpfsm-row{padding:12px 10px}",
      "#tpf-site-map .tpfsm-rname{font-size:15px}",
      "#tpf-site-map .tpfsm-avpill{font-size:12px;padding:6px 11px;top:10px;left:10px}",
      "#tpf-site-map .tpfsm-homesbtn{font-size:13px;padding:9px 14px;top:10px;right:10px}",
      "#tpf-site-map .tpfsm-c2pill{font-size:10px}",
      "}",
      "#tpf-site-map .tpfsm-pantop{display:flex;align-items:center;justify-content:space-between;padding:13px 14px 11px;flex:none}",
      "#tpf-site-map .tpfsm-pantop strong{font-size:14px;font-weight:800}",
      "#tpf-site-map .tpfsm-back{border:none;background:none;font:inherit;font-size:13px;font-weight:700;color:var(--slate);cursor:pointer;padding:0;display:inline-flex;align-items:center;gap:5px}",
      "#tpf-site-map .tpfsm-back:hover{color:var(--navy)}",
      "#tpf-site-map .tpfsm-x{border:none;background:none;font-size:21px;line-height:1;color:#9aa6b5;cursor:pointer;width:28px;height:28px;border-radius:8px}",
      "#tpf-site-map .tpfsm-x:hover{background:#f1f4f8;color:var(--navy)}",
      "#tpf-site-map .tpfsm-fil{display:flex;gap:6px;padding:0 14px 11px;flex:none}",
      "#tpf-site-map .tpfsm-fil button{flex:1;border:1px solid var(--line);background:#fff;color:var(--slate);font:inherit;font-size:12px;font-weight:700;padding:7px;border-radius:8px;cursor:pointer}",
      "#tpf-site-map .tpfsm-fil button.on{background:var(--navy);color:#fff;border-color:var(--navy)}",
      "#tpf-site-map .tpfsm-list{overflow-y:auto;-webkit-overflow-scrolling:touch;padding:0 8px 8px;min-height:0;flex:1 1 auto}",
      /* list rows: explicit left alignment + fixed right column, so host-page
         text-align rules (Webflow sections are often centred) can't skew them */
      "#tpf-site-map .tpfsm-row{display:flex;align-items:center;gap:11px;padding:10px;border-radius:10px;cursor:pointer;transition:background .12s;text-align:left}",
      "#tpf-site-map .tpfsm-row:hover{background:#f5f7fa}",
      "#tpf-site-map .tpfsm-row.on{background:#eef3fb;box-shadow:inset 0 0 0 1px #cfe0fb}",
      "#tpf-site-map .tpfsm-rdot{width:10px;height:10px;border-radius:50%;flex:none}",
      "#tpf-site-map .tpfsm-rmain{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:1px}",
      "#tpf-site-map .tpfsm-rname{display:block;font-weight:800;font-size:14px;line-height:1.2;text-align:left;font-variant-numeric:tabular-nums}",
      "#tpf-site-map .tpfsm-rmeta{display:block;font-size:12px;color:var(--slate);font-weight:600;text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}",
      "#tpf-site-map .tpfsm-rprice{flex:none;min-width:112px;font-weight:800;font-size:13px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}",
      "#tpf-site-map .tpfsm-rgroup{padding:12px 10px 4px;font-size:11px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#9aa6b5;text-align:left}",
      "#tpf-site-map .tpfsm-rgroup:first-child{padding-top:4px}",
      /* detail card (inside panel) */
      "#tpf-site-map .tpfsm-detail{overflow-y:auto;-webkit-overflow-scrolling:touch;padding:0 18px 18px;min-height:0;flex:1 1 auto}",
      "#tpf-site-map .tpfsm-c2pill{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:3px 10px;border-radius:999px;margin-bottom:10px}",
      "#tpf-site-map .tpfsm-c2num{font-size:22px;font-weight:800;letter-spacing:-.01em;line-height:1.1}",
      "#tpf-site-map .tpfsm-c2typ{font-size:13px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#9aa6b5;margin-top:3px}",
      "#tpf-site-map .tpfsm-c2gal{display:inline-block;margin-top:9px;font-size:13px;font-weight:800;color:var(--navy);text-decoration:underline;cursor:pointer}",
      "#tpf-site-map .tpfsm-c2rows{margin-top:14px;border-top:1px solid #eef1f5}",
      "#tpf-site-map .tpfsm-c2row{display:flex;align-items:center;gap:13px;padding:11px 2px;border-bottom:1px solid #eef1f5}",
      "#tpf-site-map .tpfsm-c2ic{width:20px;height:20px;color:#9aa6b5;flex:none}.tpfsm-c2ic svg{width:20px;height:20px;display:block}",
      "#tpf-site-map .tpfsm-c2lab{flex:none;width:112px;font-size:14px;color:#64748b;font-weight:600;white-space:nowrap}",
      "#tpf-site-map .tpfsm-c2val{font-size:14px;font-weight:700;color:var(--navy)}",
      "#tpf-site-map .tpfsm-c2row.price .tpfsm-c2lab{color:var(--navy);font-weight:800}",
      "#tpf-site-map .tpfsm-c2row.price .tpfsm-c2val{font-size:18px;font-weight:800}",
      "#tpf-site-map .tpfsm-c2msg{margin-top:14px;font-size:13px;color:#5a6b80;line-height:1.5;background:#f7f9fb;border-radius:10px;padding:11px 13px}",
      "#tpf-site-map .tpfsm-c2act{display:flex;flex-direction:column;gap:10px;margin-top:18px}",
      "#tpf-site-map .tpfsm-c2btn{width:100%;text-align:center;font:inherit;font-size:14px;font-weight:800;padding:13px 16px;border-radius:999px;cursor:pointer;text-decoration:none;border:2px solid var(--navy);transition:filter .12s,background .12s}",
      "#tpf-site-map .tpfsm-c2btn.fill{background:var(--navy);color:#fff}",
      "#tpf-site-map .tpfsm-c2btn.fill:hover{background:#16335c}",
      "#tpf-site-map .tpfsm-c2btn.outline{background:#fff;color:var(--navy)}",
      "#tpf-site-map .tpfsm-c2btn.outline:hover{background:#f3f6fb}",
      "#tpf-site-map .tpfsm-c2btn.state{border:none;cursor:default;pointer-events:none;letter-spacing:.03em;text-transform:uppercase;font-size:13px}",
      "#tpf-site-map .tpfsm-c2btn.hide{display:none}",
      /* legend (below image) */
      "#tpf-site-map .tpfsm-legend{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-top:11px;font-size:12px;color:var(--slate);font-weight:600}",
      "#tpf-site-map .tpfsm-legitems{display:flex;gap:16px;flex-wrap:wrap}",
      "#tpf-site-map .tpfsm-legitems span{display:inline-flex;align-items:center;gap:6px}",
      "#tpf-site-map .tpfsm-legitems i{width:12px;height:12px;border-radius:3px;border:1.5px solid #fff;box-shadow:0 0 0 1px var(--line)}",
      "#tpf-site-map .tpfsm-hint{color:#9aa6b5}"
    ].join("");
    document.head.appendChild(s);
  }

  /* ---------------- helpers ---------------- */
  var SVGNS = "http://www.w3.org/2000/svg";
  function $(id) { return document.getElementById(id); }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function money(n) { if (n == null || n === "") return null; return "$" + Number(n).toLocaleString("en-NZ", { maximumFractionDigits: 0 }); }
  function area(n) { if (n == null || n === "") return null; return Math.round(Number(n)) + "m\u00B2"; }
  function resolveImg(src) { if (!src) return ""; return /^https?:/i.test(src) ? src : (BASE + "/sitemaps/" + src); }
  function natSort(a, b) { var na = parseFloat(a), nb = parseFloat(b); if (!isNaN(na) && !isNaN(nb) && na !== nb) return na - nb; return String(a).localeCompare(String(b), undefined, { numeric: true }); }

  /* Unit keys may carry a stage prefix for multi-stage developments where unit
     numbers repeat: "S1 - 1", "S1.5 - 3", "S2 - 25". The key is what Airtable,
     the feed and the traced polygons all agree on; buyers see the parts. */
  var STAGE_WORDS = { "1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five", "6": "Six" };
  function parseKey(key) {
    var m = /^\s*S\s*(\d+(?:\.\d+)?)\s*[-–—:]\s*(.+?)\s*$/i.exec(String(key == null ? "" : key));
    if (!m) return { key: key, unit: String(key), stage: null, stageNum: null };
    var n = m[1];
    return { key: key, unit: m[2], stage: "Stage " + (STAGE_WORDS[n] || n), stageNum: parseFloat(n) };
  }
  function unitName(key) { var p = parseKey(key); return "Unit " + p.unit; }
  function keySort(a, b) {
    var pa = parseKey(a), pb = parseKey(b);
    if (pa.stageNum !== pb.stageNum) { if (pa.stageNum == null) return 1; if (pb.stageNum == null) return -1; return pa.stageNum - pb.stageNum; }
    return natSort(pa.unit, pb.unit);
  }

  var STAT = {
    "available": { label: "Available", dot: "#16a34a", soft: "rgba(34,197,94,.14)" },
    "under-contract": { label: "Under contract", dot: "#b9791a", soft: "rgba(245,166,35,.16)" },
    "reserved": { label: "Reserved", dot: "#64748b", soft: "rgba(100,116,139,.14)" },
    "sold": { label: "Sold", dot: "#dc2626", soft: "rgba(229,72,77,.14)" },
    "unmatched": { label: "\u2014", dot: "#94a3b8", soft: "rgba(148,163,184,.14)" }
  };
  var ICON_LIST = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/></svg>';
  var ICONS = {
    beds: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17V7M3 12h13a4 4 0 0 1 4 4v1M3 17h18M7 12V9.5a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1V12"/></svg>',
    baths: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12V6.6A2.6 2.6 0 0 1 8.8 5.4M3 12h18v2a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4z"/><path d="M7 18l-1 2M18 18l1 2"/></svg>',
    parking: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 13l1.6-4.2A2 2 0 0 1 8.5 7.5h7a2 2 0 0 1 1.9 1.3L19 13v4h-2.4v-1.5h-9.2V17H5z"/><circle cx="8" cy="15" r="1"/><circle cx="16" cy="15" r="1"/></svg>',
    internal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M8 8H6v2M16 8h2v2M8 16H6v-2M16 16h2v-2"/></svg>',
    land: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/></svg>',
    price: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h7l9 9-7 7-9-9z"/><circle cx="8.5" cy="9.5" r="1.3"/></svg>'
  };

  /* ---------------- state ---------------- */
  var UNITS = {}, VIEWS = {}, DEVMETA = {}, INFO_PACK = null, DOC_OK = false;
  var view = null, CUR_ELS = {}, HL_EL = null, LOCK = null, sideFilter = "all";

  /* ---------------- markup ---------------- */
  mount.innerHTML =
    '<div class="tpfsm-head" id="tpfsmHead" style="display:none"><div class="tpfsm-eyebrow">The Property Factory</div><div class="tpfsm-title" id="devName"></div><div class="tpfsm-loc" id="devLoc"></div></div>'
    + '<div class="tpfsm-tabs" id="viewTabs" style="display:none"></div>'
    + '<div class="tpfsm-wrap loading" id="wrap">'
    + '<div class="tpfsm-stage" id="stage"></div>'
    + '<div class="tpfsm-loadovl"><div class="tpfsm-spin"></div><div class="tpfsm-loadtxt">Loading site map\u2026</div></div>'
    + '<div class="tpfsm-avpill" id="avPill"><span class="d"></span><span id="avText"></span></div>'
    + '<button class="tpfsm-homesbtn" id="homesBtn">' + ICON_LIST + '<span>Homes</span></button>'
    + '<div class="tpfsm-backdrop" id="tpfsmBackdrop"></div>'
    + '<aside class="tpfsm-panel" id="panel">'
    + '<div class="tpfsm-grab"></div>'
    + '<div id="panList" class="on">'
    + '<div class="tpfsm-pantop"><strong>Homes in this development</strong><button class="tpfsm-x" id="lX" aria-label="Close">\u00D7</button></div>'
    + '<div class="tpfsm-fil"><button id="filAll" class="on">All</button><button id="filAv">Available</button></div>'
    + '<div class="tpfsm-list" id="unitList"></div>'
    + '</div>'
    + '<div id="panDetail">'
    + '<div class="tpfsm-pantop"><button class="tpfsm-back" id="mBack">\u2190 All homes</button><button class="tpfsm-x" id="dX" aria-label="Close">\u00D7</button></div>'
    + '<div class="tpfsm-detail">'
    + '<span class="tpfsm-c2pill" id="mPill" style="display:none"></span>'
    + '<div class="tpfsm-c2num" id="mLot"></div>'
    + '<div class="tpfsm-c2typ" id="mTyp" style="display:none"></div>'
    + '<a class="tpfsm-c2gal" id="mGal" style="display:none" target="_blank" rel="noopener">Gallery</a>'
    + '<div class="tpfsm-c2rows" id="mRows"></div>'
    + '<div class="tpfsm-c2msg" id="mMsg" style="display:none"></div>'
    + '<div class="tpfsm-c2act"><a class="tpfsm-c2btn fill" id="mEnq">Inquire</a><a class="tpfsm-c2btn outline" id="mBroch" target="_blank" rel="noopener">Download Info Pack</a></div>'
    + '</div></div>'
    + '</aside>'
    + '</div>'
    + '<div class="tpfsm-legend"><span class="tpfsm-legitems" id="legendItems"></span><span class="tpfsm-hint">Tap a home for details</span></div>';

  /* ---------------- lead gate (reuses the page's existing modal) ---------------- */
  function gateAvailable() { return !!document.querySelector('[data-remodal-id="details"], [data-remodal-target="details"]'); }
  function infoFilledRecently() { try { var t = localStorage.getItem("user-download-form"); return !!t && (Date.now() - Number(t) < 48 * 3600 * 1000); } catch (e) { return false; } }
  function openSharedGate() {
    var trig = document.querySelector('[data-remodal-target="details"]');
    if (trig) { trig.click(); return true; }
    try { if (window.jQuery) { var m = window.jQuery('[data-remodal-id="details"]'); if (m && m.remodal) { m.remodal().open(); return true; } } } catch (e) { }
    return false;
  }
  function requestInfoPack(label, ev) {
    if (ev) ev.preventDefault();
    if (gateAvailable() && !infoFilledRecently()) {
      if (openSharedGate()) { hidePanel(); return; }   // form is showing — hide our card so they don't stack
    }
    if (INFO_PACK) window.open(INFO_PACK, "_blank", "noopener");   // 48h rule or no form — download direct, keep the card
  }

  /* ---------------- views / rendering ---------------- */
  function activeViews() { return Object.keys(VIEWS).filter(function (k) { return VIEWS[k] && (VIEWS[k].image || (VIEWS[k].polygons && Object.keys(VIEWS[k].polygons).length)); }); }
  function tracedLabels() { var seen = {}; Object.keys(VIEWS).forEach(function (v) { var p = VIEWS[v].polygons || {}; Object.keys(p).forEach(function (l) { seen[l] = 1; }); }); return Object.keys(seen); }
  function viewOf(label) { var ks = activeViews(); for (var i = 0; i < ks.length; i++) { if (VIEWS[ks[i]].polygons && VIEWS[ks[i]].polygons[label]) return ks[i]; } return view; }
  /* keep the buyer on the aerial they're looking at if the unit is traced there; otherwise jump to a view that has it */
  function viewForLabel(label) { return (VIEWS[view] && VIEWS[view].polygons && VIEWS[view].polygons[label]) ? view : viewOf(label); }
  function totalCount() { return DEVMETA.totalUnits != null ? DEVMETA.totalUnits : Object.keys(UNITS).length; }
  function availableCount() { if (DEVMETA.counts && DEVMETA.counts.available != null) return DEVMETA.counts.available; var n = 0; for (var k in UNITS) if (UNITS[k].status === "available") n++; return n; }

  function buildViewTabs() {
    var t = $("viewTabs"), keys = activeViews();
    if (keys.length < 2) { t.style.display = "none"; return; }
    t.style.display = "flex";
    t.innerHTML = keys.map(function (k) { return '<button class="tpfsm-tab" data-v="' + esc(k) + '">' + esc(VIEWS[k].label || k) + "</button>"; }).join("");
    Array.prototype.forEach.call(t.querySelectorAll(".tpfsm-tab"), function (b) { b.addEventListener("click", function () { setView(b.getAttribute("data-v")); }); });
  }
  function buildLegend() {
    var present = {}; tracedLabels().forEach(function (l) { present[(UNITS[l] && UNITS[l].status) || "unmatched"] = 1; });
    var order = ["available", "under-contract", "reserved", "sold"];
    $("legendItems").innerHTML = order.filter(function (x) { return present[x]; }).map(function (x) { return '<span><i style="background:' + STAT[x].dot + '"></i>' + STAT[x].label + "</span>"; }).join("");
  }
  function doneLoading() { var w = $("wrap"); if (w) w.classList.remove("loading"); }
  function setView(key) {
    view = key;
    Array.prototype.forEach.call(document.querySelectorAll("#tpf-site-map .tpfsm-tab"), function (tb) { tb.classList.toggle("on", tb.getAttribute("data-v") === key); });
    var v = VIEWS[key], src = v && v.image ? resolveImg(v.image) : "";
    $("stage").innerHTML = '<div class="tpfsm-canvas" id="tpfsmCanvas">'
      + (src ? '<img class="tpfsm-img" id="tpfsmImg" loading="lazy" decoding="async" alt="Site map" src="' + esc(src) + '">' : '<div class="tpfsm-msg">Aerial image not set for this view.</div>')
      + '<svg class="tpfsm-svg" id="tpfsmSvg" viewBox="0 0 100 100" preserveAspectRatio="none"></svg></div>';
    var im = $("tpfsmImg");
    if (im) { if (im.complete) doneLoading(); else { im.onload = doneLoading; im.onerror = doneLoading; } } else doneLoading();
    render();
  }
  function render() {
    var svg = $("tpfsmSvg"); if (!svg) return; svg.innerHTML = ""; CUR_ELS = {}; HL_EL = null;
    var polys = (VIEWS[view] && VIEWS[view].polygons) || {};
    Object.keys(polys).forEach(function (label) {
      var st = (UNITS[label] && UNITS[label].status) || "unmatched";
      var pl = document.createElementNS(SVGNS, "polygon");
      pl.setAttribute("points", polys[label].map(function (p) { return p.join(","); }).join(" "));
      pl.setAttribute("class", "tpfsm-lot " + st);
      pl.setAttribute("data-u", label);
      pl.addEventListener("click", function () { focusUnit(label); });
      pl.addEventListener("mouseenter", function () { applyHL(label); });
      pl.addEventListener("mouseleave", function () { applyHL(LOCK); });
      svg.appendChild(pl); CUR_ELS[label] = pl;
    });
    if (LOCK) applyHL(LOCK);
  }
  function applyHL(label) {
    if (HL_EL) { HL_EL.classList.remove("hl"); HL_EL = null; }
    if (label && CUR_ELS[label]) { CUR_ELS[label].classList.add("hl"); HL_EL = CUR_ELS[label]; }
    var list = $("unitList"); if (list) Array.prototype.forEach.call(list.querySelectorAll(".tpfsm-row"), function (r) { r.classList.toggle("on", r.getAttribute("data-u") === label); });
  }

  /* ---------------- panel (list + detail) ---------------- */
  function showPanel() { $("panel").classList.add("open"); $("homesBtn").style.display = "none"; var b = $("tpfsmBackdrop"); if (b) b.classList.add("on"); if (isMobile()) document.documentElement.style.overflow = "hidden"; }
  function hidePanel() { $("panel").classList.remove("open"); $("homesBtn").style.display = ""; var b = $("tpfsmBackdrop"); if (b) b.classList.remove("on"); document.documentElement.style.overflow = ""; LOCK = null; applyHL(null); resetZoom(); }
  function setMode(m) { var l = $("panList"), d = $("panDetail"); if (m === "list") { l.classList.add("on"); d.classList.remove("on"); } else { d.classList.add("on"); l.classList.remove("on"); } l.style.display = ""; d.style.display = ""; }
  function openList() { setMode("list"); renderList(); showPanel(); resetZoom(); }
  function replayDetailAnim() { var d = $("panDetail"); if (!d) return; d.classList.remove("tpfsm-anim"); void d.offsetWidth; d.classList.add("tpfsm-anim"); }
  function openDetail(label) { fillDetail(label); setMode("detail"); showPanel(); replayDetailAnim(); }
  function focusUnit(label) {
    var v = viewForLabel(label); LOCK = label;
    if (v && v !== view) setView(v);
    applyHL(label); openDetail(label); zoomToUnit(label);
  }
  function isMobile() { return !!(window.matchMedia && window.matchMedia("(max-width:700px)").matches); }
  function bboxOf(label) {
    var v = viewForLabel(label), pts = VIEWS[v] && VIEWS[v].polygons && VIEWS[v].polygons[label];
    if (!pts || !pts.length) return null;
    var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
    return { minX: Math.min.apply(null, xs), maxX: Math.max.apply(null, xs), minY: Math.min.apply(null, ys), maxY: Math.max.apply(null, ys) };
  }
  function zoomToUnit(label) {
    var c = $("tpfsmCanvas"), stage = $("stage"); if (!c || !stage) return;
    if (!isMobile()) { resetZoom(); return; }
    var bb = bboxOf(label); if (!bb) { resetZoom(); return; }
    var W = stage.clientWidth, H = stage.clientHeight; if (!W || !H) return;
    var cx = (bb.minX + bb.maxX) / 2 / 100 * W, cy = (bb.minY + bb.maxY) / 2 / 100 * H;
    var uw = (bb.maxX - bb.minX) / 100 * W;
    var Z = Math.max(1.8, Math.min(3, (W * 0.55) / Math.max(uw, 1)));   // unit ~half the width, clamped 1.8–3x
    var sx = W * 0.5, sy = H * 0.2;                                      // place it in the top band, above the sheet
    var tx = sx - cx * Z, ty = sy - cy * Z;
    tx = Math.max(W - W * Z, Math.min(0, tx)); ty = Math.max(H - H * Z, Math.min(0, ty));
    c.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + Z + ")";
  }
  function resetZoom() { var c = $("tpfsmCanvas"); if (c) c.style.transform = ""; }

  function renderList() {
    var list = $("unitList"); if (!list) return;
    var labels = tracedLabels().sort(keySort);
    if (sideFilter === "available") labels = labels.filter(function (l) { return (UNITS[l] && UNITS[l].status) === "available"; });
    if (!labels.length) { list.innerHTML = '<div style="padding:20px;text-align:center;color:#94a3b8;font-size:13px;font-weight:600">No ' + (sideFilter === "available" ? "available " : "") + "homes to show yet.</div>"; return; }
    /* group headers only when the keys actually carry stages */
    var staged = labels.some(function (l) { return parseKey(l).stage; }), lastStage = null, html = "";
    labels.forEach(function (l) {
      var p = parseKey(l), d = UNITS[l] || {}, st = d.status || "unmatched", meta = [];
      if (staged && p.stage !== lastStage) { html += '<div class="tpfsm-rgroup">' + esc(p.stage || "Other") + "</div>"; lastStage = p.stage; }
      if (d.beds != null) meta.push(d.beds + " bed"); if (d.baths != null) meta.push(d.baths + " bath");
      var right = st === "available" ? (d.price != null ? money(d.price) : "Enquire") : STAT[st].label;
      var rcol = st === "available" ? "#0E2240" : STAT[st].dot;
      html += '<div class="tpfsm-row" data-u="' + esc(l) + '">'
        + '<span class="tpfsm-rdot" style="background:' + STAT[st].dot + '"></span>'
        + '<span class="tpfsm-rmain"><span class="tpfsm-rname">' + esc(unitName(l)) + '</span><span class="tpfsm-rmeta">' + (meta.join(" \u00B7 ") || "&nbsp;") + "</span></span>"
        + '<span class="tpfsm-rprice" style="color:' + rcol + '">' + esc(right) + "</span>"
        + "</div>";
    });
    list.innerHTML = html;
    Array.prototype.forEach.call(list.querySelectorAll(".tpfsm-row"), function (r) {
      var l = r.getAttribute("data-u");
      r.addEventListener("click", function () { focusUnit(l); });
      r.addEventListener("mouseenter", function () { applyHL(l); });
      r.addEventListener("mouseleave", function () { applyHL(LOCK); });
    });
    if (LOCK) applyHL(LOCK);
  }

  function row(icon, label, val, cls) { if (val == null || val === "") return ""; return '<div class="tpfsm-c2row ' + (cls || "") + '"><span class="tpfsm-c2ic">' + ICONS[icon] + '</span><span class="tpfsm-c2lab">' + label + '</span><span class="tpfsm-c2val">' + esc(val) + "</span></div>"; }
  function fillDetail(label) {
    var d = UNITS[label] || { status: "unmatched" }, st = d.status || "unmatched";
    var pk = parseKey(label);
    $("mLot").textContent = unitName(label);
    var pill = $("mPill"); pill.textContent = STAT[st].label; pill.style.display = st === "unmatched" ? "none" : "inline-block";
    pill.style.background = STAT[st].soft; pill.style.color = STAT[st].dot;
    var typ = $("mTyp"), typTxt = [pk.stage, d.typology].filter(Boolean).join(" · ");
    if (typTxt) { typ.textContent = typTxt; typ.style.display = "block"; } else typ.style.display = "none";
    var gal = $("mGal"); if (d.gallery) { gal.href = d.gallery; gal.style.display = "inline-block"; } else gal.style.display = "none";
    $("mRows").innerHTML = row("beds", "Bedrooms", d.beds) + row("baths", "Bathrooms", d.baths)
      + row("parking", "Parking", d.parkingLabel != null ? d.parkingLabel : (d.parking != null ? d.parking : null))
      + row("internal", "Internal area", area(d.internal)) + row("land", "Land size", area(d.land))
      + row("price", "Price", money(d.price), "price");
    var msg = $("mMsg"), m = st === "sold" ? "This home has been sold \u2014 talk to us about the remaining homes in this development."
      : st === "under-contract" ? "This home is under contract. Register your interest in case it becomes available."
        : st === "reserved" ? "This home is reserved. Register your interest in case it becomes available."
          : (!$("mRows").innerHTML ? "Pricing and specifications are available on enquiry." : "");
    msg.textContent = m; msg.style.display = m ? "block" : "none";
    var broch = $("mBroch"), showB = !!INFO_PACK || gateAvailable();
    if (showB) { broch.href = INFO_PACK || "#"; broch.onclick = function (ev) { requestInfoPack(label, ev); }; broch.classList.remove("hide"); } else broch.classList.add("hide");
    var enq = $("mEnq");
    if (st === "available") {
      enq.className = "tpfsm-c2btn fill";
      enq.style.background = ""; enq.style.color = "";
      enq.textContent = "Enquire";
      enq.href = "#get-in-touch";                              // jump to the listing's "Let's Get in Touch" section
      enq.onclick = function () { hidePanel(); };              // close the map panel so the form is visible
    } else {
      enq.className = "tpfsm-c2btn state";
      enq.textContent = st === "sold" ? "Sold out" : st === "under-contract" ? "Under contract" : st === "reserved" ? "Reserved" : "Unavailable";
      enq.removeAttribute("href"); enq.onclick = null;
      enq.style.background = STAT[st].soft; enq.style.color = STAT[st].dot;
    }
  }

  /* ---------------- boot ---------------- */
  function stageMessage(t) { doneLoading(); var st = $("stage"); if (st) st.innerHTML = '<div class="tpfsm-msg">' + esc(t) + "</div>"; }
  function applyFeed(doc) {
    DOC_OK = !!(doc && doc.units && doc.views && doc.development);
    if (!DOC_OK) return;
    UNITS = doc.units; VIEWS = doc.views; DEVMETA = doc.development; INFO_PACK = doc.development.infoPack || null;
  }
  function start() {
    if (SHOW_HEADER) { $("devName").textContent = DEVMETA.name || ""; $("devLoc").textContent = DEVMETA.location || ""; $("tpfsmHead").style.display = ""; }
    $("avText").textContent = availableCount() + " of " + totalCount() + " available";
    buildViewTabs(); buildLegend();
    var avs = activeViews();
    if (avs.length) setView(avs[0]); else stageMessage("Site map is being prepared for this development.");
    renderList();
    $("homesBtn").addEventListener("click", openList);
    $("mBack").addEventListener("click", function () { setMode("list"); renderList(); resetZoom(); });
    $("lX").addEventListener("click", hidePanel);
    $("dX").addEventListener("click", hidePanel);
    $("tpfsmBackdrop").addEventListener("click", hidePanel);
    $("stage").addEventListener("click", function (e) {
      var onLot = e.target && e.target.classList && e.target.classList.contains("tpfsm-lot");
      if (!onLot && $("panel").classList.contains("open")) hidePanel();   // click off a unit closes the card
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && $("panel").classList.contains("open")) hidePanel(); });
    window.addEventListener("resize", function () { if (LOCK && $("panDetail").classList.contains("on") && $("panel").classList.contains("open")) zoomToUnit(LOCK); else resetZoom(); });
    $("filAll").addEventListener("click", function () { sideFilter = "all"; this.classList.add("on"); $("filAv").classList.remove("on"); renderList(); });
    $("filAv").addEventListener("click", function () { sideFilter = "available"; this.classList.add("on"); $("filAll").classList.remove("on"); renderList(); });
  }

  function fromSupabase() {
    var url = SB_URL + "/rest/v1/kv?select=value&key=eq." + encodeURIComponent("sitemap-live:" + DEV);
    return fetch(url, { headers: { apikey: SB_KEY, Authorization: "Bearer " + SB_KEY }, cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("sb " + r.status); return r.json(); })
      .then(function (rows) { if (!rows || !rows.length) throw new Error("no live feed"); return JSON.parse(rows[0].value); });
  }
  function fromNetlify() {
    return fetch(BASE + "/sitemaps/" + DEV + ".json", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("feed " + r.status); return r.json(); });
  }

  /* Lazy init: nothing is fetched (feed, aerial, font) until the map nears the
     viewport, so the rest of the listing page loads first and the map streams in
     after — with a clean loading screen in the meantime. */
  var INITED = false;
  function init() {
    if (INITED) return; INITED = true;
    loadFont();
    try { var pc = document.createElement("link"); pc.rel = "preconnect"; pc.href = SB_URL; pc.crossOrigin = "anonymous"; document.head.appendChild(pc); } catch (e) {}
    if (!DEV) { hideWidget(); return; }
    fromSupabase()
      .catch(function () { return fromNetlify(); })
      .then(function (doc) { applyFeed(doc); if (DOC_OK) start(); else hideWidget(); })
      .catch(function () { hideWidget(); });
  }
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) { if (entries[i].isIntersecting) { io.disconnect(); init(); break; } }
    }, { rootMargin: "600px 0px" });
    io.observe(mount);
  } else { init(); }
})();
