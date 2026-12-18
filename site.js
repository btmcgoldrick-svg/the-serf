(function () {
  var root = document.documentElement;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var zd = 1, zm = 1;
  var FRAME_W = {{FRAME_W}}, FRAME_H = {{FRAME_H}};

  /* Scale each canvas to the window, more modestly than Readymag did (desktop by the smaller of width
     and height, phone capped), and hand the spare width to the layout as --sxd / --sxm */
  function zoom() {
    var w = root.clientWidth || innerWidth, h = innerHeight;
    zd = Math.min(w / 1024, Math.max(0.62, Math.min(w / 1240, h / 1080, 1.1)));
    zm = Math.min(w / 320, 1.12);
    root.style.setProperty('--zd', zd);
    root.style.setProperty('--zm', zm);
    root.style.setProperty('--sxd', Math.max(0, w / zd - 1024) + 'px');
    root.style.setProperty('--sxm', Math.max(0, w / zm - 320) + 'px');
    /* Issue 1's framed viewer: desktop shrinks to fit the window height, phone spans the width */
    var vhd = h / zd;
    root.style.setProperty('--vhd', vhd);
    root.style.setProperty('--vhm', h / zm);
    root.style.setProperty('--fsd', Math.min(1, Math.max(0.45, (vhd - 250) / FRAME_H)));
    root.style.setProperty('--fsm', (w / zm - 12) / FRAME_W);
    tick();
  }

  var EASE = {
    'linear': function (t) { return t; },
    'ease-in': function (t) { return t * t; },
    'ease-out': function (t) { return 1 - (1 - t) * (1 - t); },
    'ease-both': function (t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  };
  var CSS_EASE = { 'ease-out': 'ease-out', 'ease-in': 'ease-in', 'ease-both': 'ease-in-out', 'linear': 'linear' };

  function isPhone(el) { return !!el.closest('.pg-m, .fx-m'); }

  /* Load animations (e.g. the slowly swinging flowers) */
  document.querySelectorAll('[data-load]').forEach(function (el) {
    if (reduce) return;
    var list; try { list = JSON.parse(el.getAttribute('data-load')); } catch (e) { return; }
    list.forEach(function (s) {
      var from = {}, to = {};
      if (s.use_rotate) { from.rotate = (s.from_rotate || 0) + 'deg'; to.rotate = (s.rotate || 0) + 'deg'; }
      if (s.use_opacity) { from.opacity = (s.from_opacity || 0) / 100; to.opacity = (s.opacity == null ? 100 : s.opacity) / 100; }
      if (s.use_scale) { from.scale = String((s.from_scale || 100) / 100); to.scale = String((s.scale || 100) / 100); }
      if (s.use_move) { from.translate = '0px 0px'; to.translate = (s.dx || 0) + 'px ' + (s.dy || 0) + 'px'; }
      var loop = s.loop === 'swing' || s.loop === 'repeat';
      el.animate([from, to], {
        duration: (s.duration || 0.5) * 1000, delay: (s.delay || 0) * 1000,
        easing: CSS_EASE[s.acceleration] || 'ease', fill: 'both',
        iterations: loop ? Infinity : 1, direction: s.loop === 'swing' ? 'alternate' : 'normal'
      });
    });
  });

  /* Scroll animations: progress follows the page scroll (the Behind the Scenes gallery and colour fades) */
  var scrollers = [];
  document.querySelectorAll('[data-scroll]').forEach(function (el) {
    var list; try { list = JSON.parse(el.getAttribute('data-scroll')); } catch (e) { return; }
    scrollers.push({ el: el, list: list, phone: isPhone(el) });
  });
  function tick() {
    scrollers.forEach(function (o) {
      var z = o.phone ? zm : zd;
      var vh = innerHeight / z, sy = (window.scrollY || 0) / z;
      var tx = 0, ty = 0, op = null;
      o.list.forEach(function (s) {
        var line = s.start_point === 'top' ? 0 : s.start_point === 'center' ? vh / 2 : vh;
        var start = (s.fixed ? 0 : Math.max(0, s.y - line)) + (s.start_offset || 0);
        var speed = s.speed || 1;
        var dist = s.use_move ? Math.max(Math.abs(s.dx || 0), Math.abs(s.dy || 0)) / speed : 200 / speed;
        var p = Math.min(1, Math.max(0, (sy - start) / (dist || 1)));
        if (reduce) p = p > 0 ? 1 : 0;
        var e = (EASE[s.acceleration] || EASE.linear)(p);
        if (s.use_move) { tx += (s.dx || 0) * e; ty += (s.dy || 0) * e; }
        if (s.use_opacity) {
          var a = (s.from_opacity == null ? 100 : s.from_opacity), b = (s.opacity == null ? 100 : s.opacity);
          op = (a + (b - a) * p) / 100;
        }
      });
      o.el.style.translate = tx || ty ? tx + 'px ' + ty + 'px' : '';
      if (op !== null) o.el.style.opacity = op;
    });
  }
  /* Embeds that should take their content's height (the sign-up form), so they centre truly */
  document.querySelectorAll('.autoh iframe').forEach(function (f) {
    var box = f.parentNode;
    function fit() {
      try {
        var d = f.contentDocument, b = d && d.body;
        if (!b) return;
        var hgt = 0;                          /* bottom of the lowest visible element in the frame */
        Array.prototype.forEach.call(b.querySelectorAll('*'), function (el) {
          var r = el.getBoundingClientRect();
          if (r.height && r.width) hgt = Math.max(hgt, r.bottom);
        });
        hgt = Math.ceil(hgt);
        if (hgt > 40) box.style.height = hgt + 'px';
      } catch (e) {}
    }
    f.addEventListener('load', function () {
      fit();
      try { new ResizeObserver(fit).observe(f.contentDocument.body); } catch (e) { setInterval(fit, 800); }
    });
  });

  /* Flower menu */
  var fm = document.querySelector('.fmenu');
  if (fm) {
    var tog = fm.querySelector('.fm-tog');
    var setOpen = function (open) {
      fm.classList.toggle('open', open);
      tog.setAttribute('aria-expanded', open ? 'true' : 'false');
      fm.querySelectorAll('.fm-item').forEach(function (a) { a.tabIndex = open ? 0 : -1; });
    };
    tog.addEventListener('click', function () { setOpen(!fm.classList.contains('open')); });
    addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
    document.addEventListener('click', function (e) { if (!fm.contains(e.target)) setOpen(false); });
  }

  zoom();
  addEventListener('resize', zoom);
  addEventListener('scroll', tick, { passive: true });
})();
