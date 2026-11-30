// Pull list: samples picked for pulling vials from the drawers later. Kept in this browser
// (localStorage) across pages; a small button bottom right opens the list (/pull/).
// A sample can be added with only some of its vials (those matching a mineral/amount filter at the
// time): PullList.vials(slug) gives those catalogue numbers, or null for all of the sample's vials.
(function () {
  var KEY = 'mnts-pull-list', VKEY = 'mnts-pull-vials', me = document.currentScript, base = (me && me.dataset.base) || '/';
  var fns = [];
  function read() {
    try { var v = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; }
  }
  function readV() {
    try { var v = JSON.parse(localStorage.getItem(VKEY) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch (e) { return {}; }
  }
  var list = read(), only = readV();
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(list)); localStorage.setItem(VKEY, JSON.stringify(only)); } catch (e) {}
    fns.forEach(function (f) { f(list.slice()); });
    badge();
  }
  window.PullList = {
    get: function () { return list.slice(); },
    has: function (slug) { return list.indexOf(slug) !== -1; },
    // vials: optional {slug: [catalogue, ...]}; samples without an entry are added with all their vials.
    // Adding vials to a sample already limited to some vials adds to them; a sample already on with all
    // its vials stays that way.
    add: function (slugs, vials) {
      (Array.isArray(slugs) ? slugs : [slugs]).forEach(function (s) {
        if (!s) return;
        var v = vials && vials[s], isNew = list.indexOf(s) === -1;
        if (isNew) list.push(s);
        if (v && v.length) {
          if (isNew) only[s] = v.slice();
          else if (only[s]) v.forEach(function (c) { if (only[s].indexOf(c) === -1) only[s].push(c); });
        } else delete only[s];
      });
      save();
    },
    remove: function (slugs) { (Array.isArray(slugs) ? slugs : [slugs]).forEach(function (s) { var i = list.indexOf(s); if (i !== -1) list.splice(i, 1); delete only[s]; }); save(); },
    toggle: function (slug, on, vials) { if (on) this.add(slug, vials); else this.remove(slug); },
    vials: function (slug) { return only[slug] ? only[slug].slice() : null; },
    allVials: function (slug) { if (only[slug]) { delete only[slug]; save(); } },
    clear: function () { list = []; only = {}; save(); },
    onChange: function (f) { fns.push(f); }
  };
  window.addEventListener('storage', function (e) { if (e.key === KEY || e.key === VKEY) { list = read(); only = readV(); fns.forEach(function (f) { f(list.slice()); }); badge(); } });

  var btn;
  function badge() {
    if (document.body.dataset.page === 'pull' || document.body.dataset.page === 'ternary') return;
    if (!btn) {
      btn = document.createElement('a');
      btn.className = 'pull-badge';
      btn.href = base + 'pull/';
      document.body.appendChild(btn);
    }
    btn.hidden = !list.length;
    btn.innerHTML = '<span aria-hidden="true">☰</span> Pull list <strong>' + list.length + '</strong> sample' + (list.length === 1 ? '' : 's');
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', badge); else badge();
})();
