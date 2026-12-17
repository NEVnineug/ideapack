/* IdeaPack — UI behaviour (no dependencies) */
(function () {
  "use strict";
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var CFG = window.IDEAPACK_CONFIG || {};
  var root = (function () { var l = $('link[rel="stylesheet"][href*="assets/css/main.css"]'); return l ? l.getAttribute("href").split("assets/")[0] : "./"; })();

  /* ---------- UTM capture (attribution for leads) ---------- */
  try {
    var qs = new URLSearchParams(location.search), utm = {};
    ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "gclid"].forEach(function (k) { if (qs.get(k)) utm[k] = qs.get(k); });
    if (Object.keys(utm).length) sessionStorage.setItem("ip_utm", JSON.stringify(utm));
    if (!sessionStorage.getItem("ip_landing")) sessionStorage.setItem("ip_landing", location.pathname);
  } catch (e) {}

  /* ---------- header: dropdown + mobile menu ---------- */
  var body = document.body;
  $$("[data-dd]").forEach(function (dd) {
    var btn = $("button", dd), t;
    function open(v) { dd.classList.toggle("open", v); btn.setAttribute("aria-expanded", v); }
    btn.addEventListener("click", function () { open(!dd.classList.contains("open")); });
    dd.addEventListener("mouseenter", function () { if (matchMedia("(hover:hover)").matches) { clearTimeout(t); open(true); } });
    dd.addEventListener("mouseleave", function () { if (matchMedia("(hover:hover)").matches) t = setTimeout(function () { open(false); }, 160); });
    document.addEventListener("click", function (e) { if (!dd.contains(e.target)) open(false); });
    dd.addEventListener("keydown", function (e) { if (e.key === "Escape") { open(false); btn.focus(); } });
  });
  var burger = $(".burger");
  function setMenu(v) { body.classList.toggle("menu-open", v); if (burger) burger.setAttribute("aria-expanded", v); }
  if (burger) burger.addEventListener("click", function () { setMenu(!body.classList.contains("menu-open")); });
  $$("[data-acc]").forEach(function (b) {
    b.addEventListener("click", function () {
      var el = document.getElementById(b.getAttribute("data-acc")), v = b.getAttribute("aria-expanded") !== "true";
      b.setAttribute("aria-expanded", v); el.classList.toggle("open", v);
    });
  });
  $$(".mnav a").forEach(function (a) { a.addEventListener("click", function () { setMenu(false); }); });

  /* ---------- mobile action bar: show after hero ---------- */
  var mbar = $("#mbar");
  function onScroll() { if (mbar) mbar.classList.toggle("on", scrollY > 240); }
  addEventListener("scroll", onScroll, { passive: true }); onScroll();

  /* ---------- reveal on scroll ---------- */
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.06 });
    $$(".reveal").forEach(function (el) { io.observe(el); });
  } else { $$(".reveal").forEach(function (el) { el.classList.add("in"); }); }

  /* ---------- overlays (modal / drawer) with focus handling ---------- */
  var lastFocus = null;
  function openLayer(el) {
    if (!el) return;
    lastFocus = document.activeElement; setMenu(false);
    el.classList.add("open"); el.setAttribute("aria-hidden", "false"); body.style.overflow = "hidden";
    setTimeout(function () { var f = $("input:not(.hp),button.x,select,textarea", el); if (f) f.focus({ preventScroll: true }); }, 60);
  }
  function closeLayer(el) {
    el.classList.remove("open"); el.setAttribute("aria-hidden", "true");
    if (!$(".modal.open,.drawer.open")) body.style.overflow = "";
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }
  $$("[data-open]").forEach(function (b) {
    b.addEventListener("click", function (e) { e.preventDefault(); openLayer(document.getElementById("modal-" + b.getAttribute("data-open"))); });
  });
  $$("[data-open-drawer]").forEach(function (b) { b.addEventListener("click", function () { hideToast(); openLayer($("#drawer")); }); });
  $$(".modal,.drawer").forEach(function (m) {
    $$("[data-close]", m).forEach(function (c) { c.addEventListener("click", function () { closeLayer(m); }); });
    m.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeLayer(m);
      if (e.key === "Tab") {
        var f = $$('a[href],button:not([disabled]),input:not(.hp):not([type=hidden]),select,textarea', m).filter(function (x) { return x.offsetParent !== null; });
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      }
    });
  });

  /* ---------- request list (quote cart) ---------- */
  var KEY = "ip_request_v1";
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } }
  function save(a) { try { localStorage.setItem(KEY, JSON.stringify(a)); } catch (e) {} render(); }
  var items = load();
  function fmt(n) { return (Math.round(n * 100) / 100).toLocaleString("uk-UA", { maximumFractionDigits: 2 }) + " грн"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function glyph(it) {
    var c = String(it.c || "#f1efe8").split("|");
    return '<svg viewBox="0 0 160 160" style="--c:' + esc(c[0]) + (c[1] ? ";--c2:" + esc(c[1]) : "") + (it.pt ? ";--pat:url(#" + esc(it.pt) + ")" : "") + '" aria-hidden="true"><use href="#g-' + esc(it.g) + '"/></svg>';
  }
  function render() {
    var n = items.length;
    $$("[data-req-count]").forEach(function (el) { el.textContent = n; el.classList.toggle("on", n > 0); });
    $$("[data-add]").forEach(function (b) {
      var d = JSON.parse(b.getAttribute("data-add")), inn = items.some(function (it) { return it.id === d.id; });
      b.classList.toggle("in", inn); $("span", b).textContent = inn ? "У заявці" : "В заявку";
    });
    var list = $("[data-req-list]"); if (!list) return;
    var sent = !!$("[data-req-full] form.sent");
    $("[data-req-empty]").hidden = n > 0 || sent; $("[data-req-full]").hidden = n === 0 && !sent;
    $(".rtotal").hidden = $(".rnote").hidden = n === 0;
    list.innerHTML = items.map(function (it) {
      return '<li class="ritem" data-id="' + esc(it.id) + '"><span class="ritem__fig" style="--bg:' + esc(it.bg) + '">' + glyph(it) + '</span>' +
        '<span><b>' + esc(it.t) + '</b><small>' + esc(it.d) + (it.p != null ? " · " + fmt(it.p) + " / " + esc(it.u) : "") + '</small></span>' +
        '<span class="ritem__ctl"><span class="qty"><button type="button" data-q="-1" aria-label="Менше">−</button><input type="number" min="1" value="' + it.q + '" aria-label="Кількість, ' + esc(it.u) + '"><button type="button" data-q="1" aria-label="Більше">+</button></span><button type="button" class="rm" data-rm>Видалити</button></span></li>';
    }).join("");
    var total = items.reduce(function (s, it) { return s + (it.p || 0) * it.q; }, 0);
    $("[data-req-total]").textContent = fmt(total);
  }
  function setQty(id, q) { items.forEach(function (it) { if (it.id === id) it.q = Math.max(1, Math.min(99999, q | 0 || 1)); }); save(items); }
  document.addEventListener("click", function (e) {
    var add = e.target.closest("[data-add]");
    if (add) {
      var d = JSON.parse(add.getAttribute("data-add")), ex = items.filter(function (it) { return it.id === d.id; })[0];
      if (ex) { openLayer($("#drawer")); return; }
      d.q = 1; items.push(d); save(items);
      var rb = $(".req-btn"); if (rb) { rb.classList.remove("bump"); void rb.offsetWidth; rb.classList.add("bump"); }
      toast("Додано до заявки: " + d.t);
      track("add_to_request", { item: d.t });
      return;
    }
    var li = e.target.closest(".ritem"); if (!li) return;
    var id = li.getAttribute("data-id");
    if (e.target.closest("[data-rm]")) { items = items.filter(function (it) { return it.id !== id; }); save(items); return; }
    var qb = e.target.closest("[data-q]");
    if (qb) { var cur = items.filter(function (it) { return it.id === id; })[0]; setQty(id, cur.q + (+qb.getAttribute("data-q"))); }
  });
  document.addEventListener("change", function (e) { var li = e.target.closest(".ritem"); if (li && e.target.matches("input")) setQty(li.getAttribute("data-id"), +e.target.value); });
  addEventListener("storage", function (e) { if (e.key === KEY) { items = load(); render(); } });
  render();

  var toastEl = $("#toast"), tt;
  function toast(msg) { if (!toastEl) return; $("[data-toast-text]", toastEl).textContent = msg; toastEl.classList.add("on"); clearTimeout(tt); tt = setTimeout(hideToast, 3800); }
  function hideToast() { if (toastEl) toastEl.classList.remove("on"); }

  /* ---------- catalog filter ---------- */
  var filter = $("[data-filter]");
  if (filter) {
    var grid = $("[data-grid]"), cards = $$(".pc", grid), cnt = $("[data-count]"), nores = $("[data-nores]");
    var plural = function (n) { var m10 = n % 10, m100 = n % 100; return m10 === 1 && m100 !== 11 ? "позиція" : m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20) ? "позиції" : "позицій"; };
    filter.addEventListener("input", function () {
      var q = filter.value.trim().toLowerCase().replace(/[x×]/g, "х").split(/\s+/).filter(Boolean), shown = 0;
      cards.forEach(function (c) { var s = c.getAttribute("data-s"), ok = q.every(function (w) { return s.indexOf(w) > -1; }); c.hidden = !ok; if (ok) shown++; });
      cnt.textContent = shown + " " + plural(shown); nores.style.display = shown ? "none" : "block";
    });
  }
  $$("[data-clamp-btn]").forEach(function (b) {
    var box = b.previousElementSibling;
    if (box.scrollHeight <= box.clientHeight + 10) { box.classList.add("open"); b.hidden = true; return; }
    b.addEventListener("click", function () { box.classList.add("open"); b.hidden = true; });
  });

  /* ---------- map (loaded on demand) ---------- */
  $$("[data-map-load]").forEach(function (b) {
    b.addEventListener("click", function () {
      var m = b.closest("[data-map]");
      m.innerHTML = '<iframe title="IdeaPack на мапі" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="https://www.google.com/maps?q=' + encodeURIComponent("Одеса, проспект Князя Володимира Великого 82А") + '&z=16&output=embed"></iframe>';
    });
  });

  /* ---------- forms ---------- */
  function normPhone(v) {
    var d = String(v || "").replace(/\D/g, "");
    if (d.length === 10 && d[0] === "0") return "+38" + d;
    if (d.length === 12 && d.indexOf("380") === 0) return "+" + d;
    if (d.length === 11 && d.indexOf("80") === 0) return "+3" + d;
    return null;
  }
  function setErr(inp, msg) {
    if (!inp) return;
    inp.setAttribute("aria-invalid", msg ? "true" : "false");
    var f = inp.closest(".field"), e = f && $(".ferr", f); if (e) e.textContent = msg || "";
  }
  function track(ev, data) { try { (window.dataLayer = window.dataLayer || []).push(Object.assign({ event: ev }, data || {})); if (window.fbq && ev === "lead_submit") window.fbq("track", "Lead"); } catch (e) {} }

  function deliver(payload) {
    if (CFG.leadEndpoint) {
      return fetch(CFG.leadEndpoint, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(payload), mode: "cors" })
        .then(function (r) { if (!r.ok && r.type !== "opaque") throw new Error("HTTP " + r.status); });
    }
    // Fallback until a webhook is configured: prefilled email to the manager.
    var f = payload.fields, lines = ["Нова заявка з сайту IdeaPack (" + payload.type + ")", ""];
    Object.keys(f).forEach(function (k) { if (f[k]) lines.push(k + ": " + f[k]); });
    if (payload.items && payload.items.length) { lines.push("", "Товари:"); payload.items.forEach(function (it) { lines.push("— " + it.name + " × " + it.qty + " " + it.unit + (it.price != null ? " (" + it.price + " грн)" : "")); }); }
    lines.push("", "Сторінка: " + payload.page);
    if (payload.utm) lines.push("UTM: " + JSON.stringify(payload.utm));
    location.href = "mailto:" + (CFG.fallbackEmail || "") + "?subject=" + encodeURIComponent("Заявка з сайту: " + (f["Телефон"] || "")) + "&body=" + encodeURIComponent(lines.join("\n"));
    return Promise.resolve();
  }

  var LABELS = { name: "Ім'я", phone: "Телефон", product: "Що потрібно", print: "Друк", qty: "Тираж", contact: "Зв'язок", comment: "Коментар" };
  $$("form[data-lead]").forEach(function (form) {
    var kind = form.getAttribute("data-lead");
    $$("input[required]", form).forEach(function (i) { i.addEventListener("input", function () { if (i.getAttribute("aria-invalid") === "true") setErr(i, ""); }); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (form.website && form.website.value) return; // honeypot
      var ok = true, phoneInp = form.phone, nameInp = form.name, phone = normPhone(phoneInp.value), msg = $("[data-qmsg]", form.parentNode);
      if (!phone) { ok = false; setErr(phoneInp, "Вкажіть номер у форматі 0XX XXX XX XX"); }
      if (nameInp && !nameInp.value.trim()) { ok = false; setErr(nameInp, "Як до вас звертатися?"); }
      if (!ok) {
        if (kind === "callback" && msg) { msg.textContent = "Перевірте номер: 10 цифр, наприклад 093 701 01 17"; msg.className = "qform-msg err"; }
        var bad = $('[aria-invalid="true"]', form); if (bad) bad.focus(); return;
      }
      var fields = {};
      ["name", "phone", "product", "print", "qty", "contact", "comment"].forEach(function (k) {
        var el = form.elements[k]; if (!el) return; var v = el.value; if (k === "phone") v = phone; if (v) fields[LABELS[k]] = String(v).trim();
      });
      var utm = null; try { utm = JSON.parse(sessionStorage.getItem("ip_utm") || "null"); } catch (er) {}
      var payload = { type: { callback: "Швидкий дзвінок", calc: "Розрахунок замовлення", order: "Заявка з каталогу" }[kind] || kind, page: location.href, title: document.title, createdAt: new Date().toISOString(), landing: sessionStorage.getItem("ip_landing"), utm: utm, fields: fields };
      if (kind === "order") payload.items = items.map(function (it) { return { id: it.id, name: it.t + " — " + it.d, qty: it.q, unit: it.u, price: it.p }; });
      var btn = $('button[type="submit"]', form); btn.disabled = true;
      deliver(payload).then(function () {
        track("lead_submit", { form: kind });
        if (CFG.thankYouRedirect) { location.href = root + "dyakuyemo/"; return; }
        if (kind === "callback") {
          if (msg) { msg.textContent = "Дякуємо! Передзвонимо найближчим часом у робочий час."; msg.className = "qform-msg ok"; }
          form.reset();
        } else { form.classList.add("sent"); if (kind === "order") { items = []; save(items); } }
      }).catch(function () {
        var t = "Не вдалося надіслати. Зателефонуйте нам: 093 701 01 17";
        if (msg) { msg.textContent = t; msg.className = "qform-msg err"; } else alert(t);
      }).then(function () { btn.disabled = false; });
    });
  });
})();
