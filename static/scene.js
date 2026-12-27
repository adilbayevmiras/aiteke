'use strict';
/* Степь за окном первого экрана. Всё нарисовано кодом: небо, горы, солнце-шанырак, юрта, беркут, ковыль. */
const Scene = (() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  let cv, g, W = 0, H = 0, raf = 0, t0 = 0, mx = 0, my = 0, px = 0, py = 0, io, ro, visible = true;
  let stars = [], grass = [], ridges = [], motes = [];
  const rnd = (seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647)(1731);
  const night = () => document.documentElement.dataset.theme === 'dark';

  /* гребень гор: срединное смещение, один раз при старте */
  function ridge(rough) {
    let p = [rnd(), rnd()];
    for (let i = 0, amp = 1; i < 7; i++, amp *= rough) {
      const n = [];
      for (let k = 0; k < p.length - 1; k++) n.push(p[k], (p[k] + p[k + 1]) / 2 + (rnd() - .5) * amp);
      n.push(p[p.length - 1]); p = n;
    }
    const lo = Math.min(...p), hi = Math.max(...p);
    return p.map(v => (v - lo) / (hi - lo));
  }
  function build() {
    ridges = [ridge(.62), ridge(.56), ridge(.45)];
    stars = Array.from({ length: 220 }, () => ({ x: rnd(), y: rnd() * .62, r: rnd() * 1.3 + .2, f: rnd() * 6.3, s: rnd() * 1.6 + .4 }));
    grass = Array.from({ length: 420 }, () => ({ x: rnd(), d: rnd(), h: rnd(), f: rnd() * 6.3, seed: rnd() < .12 })).sort((a, b) => a.d - b.d);
    motes = Array.from({ length: 46 }, () => ({ x: rnd(), y: rnd(), r: rnd() * 1.8 + .6, v: rnd() * .5 + .2, f: rnd() * 6.3 }));
  }
  function size() {
    const r = cv.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    cv.width = Math.round(W * k); cv.height = Math.round(H * k);
    g.setTransform(k, 0, 0, k, 0, 0);
    if (still.matches) frame(performance.now());
  }
  const grad = (y0, y1, stops) => { const l = g.createLinearGradient(0, y0, 0, y1); stops.forEach(([o, c]) => l.addColorStop(o, c)); return l; };
  const glow = (x, y, r, c0, c1 = 'rgba(0,0,0,0)') => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, c0); q.addColorStop(1, c1); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); };

  function sky(t) {
    const n = night();
    g.fillStyle = grad(0, H, n ? [[0, '#020913'], [.5, '#07203a'], [.78, '#154468'], [1, '#2a6a86']]
      : [[0, '#062544'], [.42, '#0d4a72'], [.68, '#4d86a0'], [.8, '#e9b46a'], [1, '#f6d9a0']]);
    g.fillRect(0, 0, W, H);
    for (const s of stars) {
      const a = (n ? .9 : Math.max(0, .55 - s.y * 1.6)) * (.6 + .4 * Math.sin(t * s.s + s.f));
      if (a <= .02) continue;
      g.fillStyle = `rgba(255,244,214,${a})`;
      g.beginPath(); g.arc(s.x * W + px * 4, s.y * H + py * 3, s.r, 0, 7); g.fill();
    }
    /* падающая звезда раз в 9 секунд */
    const p = (t % 9) / 9;
    if (n && p < .09) {
      const k = p / .09, i = Math.floor(t / 9), x = W * ((i * .37) % 1) + k * 220, y = H * .08 + (i % 3) * 30 + k * 90;
      g.strokeStyle = grad(y - 40, y, [[0, 'rgba(255,240,200,0)'], [1, `rgba(255,240,200,${1 - k})`]]);
      g.lineWidth = 1.4; g.beginPath(); g.moveTo(x - 90, y - 37); g.lineTo(x, y); g.stroke();
    }
  }
  function sun(t) {
    const n = night(), x = W / 2 + px * 10, R = Math.min(W * .19, H * .135, 112);
    const rise = 1 - Math.pow(1 - Math.min(1, t / 2.6), 3);
    const y = H * .765 + (1 - rise) * R * 1.4 + py * 6;
    glow(x, y, R * 3.6, n ? 'rgba(240,196,90,.22)' : 'rgba(255,220,140,.75)');
    g.save(); g.translate(x, y); g.strokeStyle = n ? '#f0c45a' : '#ffe2a0'; g.lineCap = 'round';
    g.save(); g.rotate(t * .045);
    for (let i = 0; i < 48; i++) {
      const long = i % 2 === 0, br = 1 + Math.sin(t * 1.6 + i) * .05;
      g.globalAlpha = long ? .9 : .5; g.lineWidth = long ? 2.2 : 1.2;
      g.rotate(Math.PI / 24); g.beginPath(); g.moveTo(R * 1.18, 0); g.lineTo(R * (long ? 1.7 : 1.42) * br, 0); g.stroke();
    }
    g.restore();
    g.globalAlpha = 1;
    g.fillStyle = n ? 'rgba(6,28,48,.55)' : 'rgba(255,214,128,.35)';
    g.beginPath(); g.arc(0, 0, R, 0, 7); g.fill();
    g.lineWidth = 4; g.beginPath(); g.arc(0, 0, R, 0, 7); g.stroke();
    g.lineWidth = 1; g.beginPath(); g.arc(0, 0, R * 1.09, 0, 7); g.stroke();
    g.lineWidth = 2;
    for (const o of [-.3, 0, .3]) {
      g.beginPath(); g.moveTo(-R * .93, R * o); g.quadraticCurveTo(0, R * (o - .52), R * .93, R * o); g.stroke();
      g.beginPath(); g.moveTo(R * o, -R * .93); g.quadraticCurveTo(R * (o - .52), 0, R * o, R * .93); g.stroke();
    }
    g.restore();
  }
  function mountains() {
    const n = night();
    const cfg = [
      { base: .83, amp: .24, d: 8, top: n ? '#123a5c' : '#5d86a6', bot: n ? '#0d2c48' : '#8aa3b0', snow: true },
      { base: .87, amp: .17, d: 16, top: n ? '#0b2740' : '#2b5877', bot: n ? '#081e33' : '#47708a' },
      { base: .93, amp: .085, d: 28, top: n ? '#061a2b' : '#163c52', bot: n ? '#04121f' : '#1c3f4a' },
    ];
    cfg.forEach((c, i) => {
      const pts = ridges[i], step = (W + 80) / (pts.length - 1), ox = px * c.d - 40, oy = py * c.d * .4;
      const yAt = k => {
        const mid = Math.abs(k / (pts.length - 1) - .5) * 2;           /* перевал по центру: там встаёт солнце */
        return H * c.base - H * c.amp * pts[k] * (.35 + .65 * Math.min(1, mid * 1.5)) + oy;
      };
      const path = () => { g.beginPath(); g.moveTo(-60, H + 20); pts.forEach((_, k) => g.lineTo(ox + k * step, yAt(k))); g.lineTo(W + 60, H + 20); g.closePath(); };
      path(); g.fillStyle = grad(H * (c.base - c.amp), H, [[0, c.top], [1, c.bot]]); g.fill();
      if (c.snow) {                     /* снег лежит шапкой по самим вершинам */
        g.save(); path(); g.clip();
        const limit = H * (c.base - c.amp * .48);
        g.beginPath();
        pts.forEach((_, k) => g.lineTo(ox + k * step, yAt(k) - 2));
        for (let k = pts.length - 1; k >= 0; k--) {
          const top = yAt(k), deep = Math.max(0, limit - top);
          g.lineTo(ox + k * step, top + deep * (.55 + .45 * Math.abs(Math.sin(k * 1.9) * Math.sin(k * .57))));
        }
        g.closePath(); g.fillStyle = n ? 'rgba(196,222,246,.3)' : 'rgba(255,246,232,.85)'; g.fill(); g.restore();
      }
    });
  }
  function yurt(t) {
    const s = Math.min(1.15, Math.max(.6, W / 1000)), x = W * (W < 600 ? .2 : .19) + px * 34, y = H * .93 + py * 12;
    g.save(); g.translate(x, y); g.scale(s, s);
    for (let i = 0; i < 7; i++) {
      const k = (t * .09 + i / 7) % 1;
      g.fillStyle = `rgba(214,228,240,${.2 * (1 - k)})`;
      g.beginPath(); g.arc(Math.sin(k * 5 + i) * 9 + k * 46, -92 - k * 92, 4 + k * 17, 0, 7); g.fill();
    }
    g.fillStyle = night() ? '#c9d6e2' : '#f4ead6';
    g.beginPath(); g.moveTo(-74, 0); g.lineTo(-70, -42); g.bezierCurveTo(-58, -72, -28, -88, -13, -91); g.lineTo(13, -91); g.bezierCurveTo(28, -88, 58, -72, 70, -42); g.lineTo(74, 0); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(8,47,77,.35)'; g.lineWidth = 1;
    for (const k of [-50, -26, 0, 26, 50]) { g.beginPath(); g.moveTo(k * 1.36, -43); g.quadraticCurveTo(k * .9, -72, k * .2, -90); g.stroke(); }
    g.fillStyle = '#0d456b'; g.fillRect(-71, -46, 142, 11);
    g.strokeStyle = '#f0c45a'; g.lineWidth = 1.3; g.beginPath();
    for (let k = -66; k < 66; k += 14) { g.moveTo(k, -40); g.bezierCurveTo(k + 1, -47, k + 9, -46, k + 7, -41); g.moveTo(k + 14, -40); g.bezierCurveTo(k + 13, -47, k + 5, -46, k + 7, -41); }
    g.stroke();
    g.fillStyle = '#0d456b'; g.beginPath(); g.ellipse(0, -92, 15, 5, 0, 0, 7); g.fill(); g.strokeStyle = '#f0c45a'; g.stroke();
    const f = .85 + Math.sin(t * 7) * .06 + Math.sin(t * 13) * .05;
    glow(0, -14, 62, `rgba(255,190,90,${.55 * f})`);
    g.fillStyle = `rgb(255,${Math.round(196 * f)},${Math.round(104 * f)})`;
    g.fillRect(-13, -32, 26, 32);
    g.strokeStyle = '#7a3d12'; g.lineWidth = 2; g.strokeRect(-13, -32, 26, 32); g.beginPath(); g.moveTo(0, -32); g.lineTo(0, 0); g.stroke();
    g.restore();
  }
  function eagle(t) {
    const a = t * .16 + 3.5, x = W * .5 + Math.cos(a) * W * .36 + px * 20, y = H * (W < 600 ? .035 : .09) + Math.sin(a) * H * (W < 600 ? .012 : .035) + py * 10;
    const s = Math.min(1, Math.max(.55, W / 1100)) * (1 + Math.sin(a) * .18);
    const flap = Math.sin(t * 2.6) * Math.max(0, Math.sin(t * .45)) * 13;
    g.save(); g.translate(x, y); g.rotate(Math.cos(a) * .12); g.scale(s * (Math.sin(a) > 0 ? -1 : 1), s);
    g.fillStyle = 'rgba(3,14,24,.88)';
    for (const d of [-1, 1]) {
      g.beginPath(); g.moveTo(0, -3);
      g.quadraticCurveTo(d * 20, -14 - flap, d * 40, -9 - flap);
      g.lineTo(d * 56, -12 - flap * 1.5); g.lineTo(d * 48, -5 - flap);
      g.lineTo(d * 55, -5 - flap * 1.2); g.lineTo(d * 43, -1 - flap * .8);
      g.lineTo(d * 48, 2 - flap * .8); g.quadraticCurveTo(d * 20, 3 - flap * .3, 0, 6); g.fill();
    }
    g.beginPath(); g.ellipse(0, 2, 4.5, 11, 0, 0, 7); g.fill();
    g.beginPath(); g.moveTo(-6, 20); g.lineTo(0, 8); g.lineTo(6, 20); g.quadraticCurveTo(0, 23, -6, 20); g.fill();
    g.beginPath(); g.arc(0, -9, 3.4, 0, 7); g.fill();
    g.restore();
  }
  function steppe(t) {
    const n = night();
    g.fillStyle = grad(H * .9, H, [[0, n ? 'rgba(4,16,27,0)' : 'rgba(22,52,60,0)'], [1, n ? '#030d17' : '#0a2533']]);
    g.fillRect(0, H * .9, W, H * .1);
    g.lineCap = 'round';
    const count = W < 600 ? 190 : grass.length;
    for (let i = 0; i < count; i++) {
      const b = grass[i], x = b.x * W + px * (30 + b.d * 30), y = H * (.945 + b.d * .06), h = 8 + b.h * 26 * (.5 + b.d);
      const sw = Math.sin(t * 1.4 + b.f + b.x * 9) * 5 + Math.sin(t * .5 + b.x * 4) * 4;
      g.strokeStyle = n ? `rgba(${40 + b.d * 30},${80 + b.d * 40},${104 + b.d * 30},.8)` : `rgba(${110 + b.d * 100},${112 + b.d * 70},${70 + b.d * 20},.85)`;
      g.lineWidth = .8 + b.d;
      g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sw * .3, y - h * .6, x + sw, y - h); g.stroke();
      if (b.seed) { g.strokeStyle = n ? 'rgba(200,220,240,.35)' : 'rgba(255,236,196,.7)'; g.lineWidth = .8; g.beginPath(); g.moveTo(x + sw, y - h); g.quadraticCurveTo(x + sw * 2.2, y - h - 7, x + sw * 3 + 9, y - h - 3); g.stroke(); }
    }
    for (const m of motes) {
      const y = (m.y - t * m.v * .018) % 1, yy = (y < 0 ? y + 1 : y) * H * .45 + H * .55;
      g.fillStyle = `rgba(255,214,130,${.22 + .22 * Math.sin(t * 2 + m.f)})`;
      g.beginPath(); g.arc(m.x * W + Math.sin(t * .6 + m.f) * 14, yy, m.r, 0, 7); g.fill();
    }
  }
  function frame(now) {
    const t = still.matches ? 4 : (now - t0) / 1000;
    px += (mx - px) * .05; py += (my - py) * .05;
    sky(t); sun(t); mountains(); eagle(t); yurt(t); steppe(t);
  }
  function loop(now) {
    if (!cv || !cv.isConnected) return stop();
    if (visible && !document.hidden) frame(now);
    raf = requestAnimationFrame(loop);
  }
  function move(e) { mx = (e.clientX / innerWidth - .5) * -1; my = (e.clientY / innerHeight - .5) * -1; }
  function stop() {
    cancelAnimationFrame(raf); raf = 0; io && io.disconnect(); ro && ro.disconnect();
    removeEventListener('pointermove', move); cv = null;
  }
  function start(canvas) {
    stop(); cv = canvas; g = cv.getContext('2d'); if (!g) return;
    if (!ridges.length) build();
    t0 = t0 || performance.now();
    ro = new ResizeObserver(size); ro.observe(cv);
    io = new IntersectionObserver(e => { visible = e[0].isIntersecting; }); io.observe(cv);
    size();
    if (!still.matches) { addEventListener('pointermove', move, { passive: true }); raf = requestAnimationFrame(loop); }
  }
  return { start, stop, redraw: () => { if (cv && still.matches) frame(performance.now()); } };
})();
