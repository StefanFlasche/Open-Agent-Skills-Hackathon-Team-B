(function () {
  'use strict';
  var bar = document.querySelector('.tabbar');
  if (!bar) { return; }
  var tabs = Array.prototype.slice.call(bar.querySelectorAll('[role=tab]'));
  function panel(key) { return document.getElementById('tab-' + key); }

  // A product that keeps its own page (the dashboard) is held as text and opened in a frame on first use.
  function load(p) {
    var src = p.querySelector('script[type="application/json"]');
    if (!src || p.querySelector('iframe')) { return; }
    var frame = document.createElement('iframe');
    frame.title = p.getAttribute('aria-label');
    frame.srcdoc = JSON.parse(src.textContent);
    // Links to a section inside the framed page: scroll there. Left to the browser, such a link can open this whole file in the frame.
    frame.addEventListener('load', function () {
      var doc = frame.contentDocument;
      doc.addEventListener('click', function (e) {
        var a = e.target.closest ? e.target.closest('a[href^="#"]') : null;
        if (!a) { return; }
        e.preventDefault();
        var el = doc.getElementById(a.getAttribute('href').slice(1));
        if (el) { el.scrollIntoView(); }
      });
    });
    p.appendChild(frame);
  }
  function show(key, keepPlace) {
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-tab') === key;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      panel(t.getAttribute('data-tab')).hidden = !on;
      if (on && t.scrollIntoView) { t.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }  // narrow screens: keep the chosen tab in view
    });
    load(panel(key));
    document.documentElement.setAttribute('data-tab', key);
    if (!keepPlace) {
      try { history.replaceState(null, '', '#' + key); } catch (e) { /* not available for every kind of address */ }
      window.scrollTo(0, 0);
    }
  }
  // #dashboard opens that tab; #time opens the tab that holds the section.
  function fromHash() {
    var h = decodeURIComponent(location.hash.slice(1));
    if (!h) { return false; }
    if (panel(h) && bar.querySelector('[data-tab="' + h + '"]')) { show(h, true); window.scrollTo(0, 0); return true; }
    var el = document.getElementById(h);
    var p = el && el.closest ? el.closest('.tabpanel') : null;
    if (p && p.hidden) { show(p.getAttribute('data-tab'), true); el.scrollIntoView(); }
    return !!p;
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { show(t.getAttribute('data-tab')); });
    t.addEventListener('keydown', function (e) {
      var step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!step) { return; }
      var next = tabs[(i + step + tabs.length) % tabs.length];
      next.focus();
      show(next.getAttribute('data-tab'));
    });
  });
  var print = bar.querySelector('.tab-print');
  if (print) {
    print.addEventListener('click', function () {
      var frame = panel(document.documentElement.getAttribute('data-tab')).querySelector('iframe');
      if (frame) { frame.contentWindow.focus(); frame.contentWindow.print(); } else { window.print(); }
    });
  }
  if (!fromHash()) { show(tabs[0].getAttribute('data-tab'), true); }
  window.addEventListener('hashchange', fromHash);
}());
