// Shared engine for the vertical history shorts (canvas 1080x1920).
const W = 1080, H = 1920;
const cv = document.getElementById('c');
cv.width = W; cv.height = H;
const ctx = cv.getContext('2d');

// ---------- utils ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const eo = t => 1 - Math.pow(1 - clamp(t), 3);
const eio = t => { t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const back = t => { t = clamp(t); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
function rng(seed) { let s = seed % 2147483647; if (s <= 0) s += 2147483646; return () => (s = s * 16807 % 2147483647, (s - 1) / 2147483646); }
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;

const RED = '#ff5555', GOLD = '#ffc94d', BLUE = '#5fb0ff';
const C_BLUE = [80, 160, 255], C_RED = [255, 70, 70], C_GOLD = [255, 200, 80], C_WHITE = [255, 255, 255];

// ---------- text ----------
function fitFont(str, font, size, maxW) {
  let s = size;
  ctx.font = `${s}px ${font}`;
  while (ctx.measureText(str).width > maxW && s > 16) { s -= 2; ctx.font = `${s}px ${font}`; }
  return s;
}
function text(str, x, y, o = {}) {
  const { font = 'Bebas', size = 80, color = '#fff', align = 'center', ls = 0, alpha = 1, glow = 0, glowColor = null, shadow = true, maxW = 980 } = o;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.letterSpacing = ls + 'px';
  fitFont(str, font, size, maxW);
  ctx.textAlign = align; ctx.textBaseline = 'middle';
  if (shadow) { ctx.shadowColor = 'rgba(0,0,0,.9)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 5; }
  ctx.fillStyle = color;
  ctx.fillText(str, x, y);
  if (glow) {
    ctx.shadowOffsetY = 0; ctx.shadowColor = glowColor || color;
    for (const b of [glow, glow / 2]) { ctx.shadowBlur = b; ctx.fillText(str, x, y); }
  }
  ctx.restore();
}
function wrap(str, font, size, maxW) {
  ctx.font = `${size}px ${font}`; ctx.letterSpacing = '1px';
  const words = str.split(' '), lines = [];
  let cur = '';
  for (const w of words) {
    const test = cur ? cur + ' ' + w : w;
    if (ctx.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; } else cur = test;
  }
  if (cur) lines.push(cur);
  return lines;
}
// pop-in caption block (line1 white, line2 colored)
function caption(sc, t) {
  if (!sc.l1) return;
  const y0 = sc.capY || 820;
  const L1 = wrap(sc.l1, 'Bebas', 88, 940), L2 = sc.l2 ? wrap(sc.l2, 'Bebas', 74, 940) : [];
  let y = y0;
  const drawLines = (lines, size, color, t0, lh) => {
    const p = (t - t0) / .32;
    if (p <= 0) { y += lines.length * lh; return; }
    const a = eo(p * 1.4), s = lerp(1.22, 1, back(p));
    for (const ln of lines) {
      ctx.save(); ctx.translate(W / 2, y); ctx.scale(s, s);
      text(ln, 0, 0, { size, color, alpha: a, ls: 1, maxW: 960 });
      ctx.restore();
      y += lh;
    }
  };
  drawLines(L1, 88, '#fff', sc.t1 ?? .12, 86);
  y += 6;
  drawLines(L2, 74, sc.c2 || GOLD, sc.t2 ?? 1.15, 74);
}
const FLAGS = {
  jp(x, y, w, h) { ctx.fillStyle = '#fff'; ctx.fillRect(x, y, w, h); ctx.fillStyle = '#bc002d'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * .3, 0, 7); ctx.fill(); },
  de(x, y, w, h) { ['#111', '#dd1c1c', '#ffce00'].forEach((c, i) => { ctx.fillStyle = c; ctx.fillRect(x, y + i * h / 3, w, h / 3 + 1); }); },
  au(x, y, w, h) {
    ctx.fillStyle = '#012169'; ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w / 2, y + h / 2); ctx.moveTo(x + w / 2, y); ctx.lineTo(x, y + h / 2); ctx.stroke();
    ctx.strokeStyle = '#c8102e'; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(x + w / 4, y); ctx.lineTo(x + w / 4, y + h / 2); ctx.moveTo(x, y + h / 4); ctx.lineTo(x + w / 2, y + h / 4); ctx.stroke();
    ctx.fillStyle = '#fff'; for (const [sx, sy, r] of [[.25, .78, 4], [.75, .25, 2.5], [.62, .5, 2.5], [.85, .48, 2.5], [.75, .82, 3]]) { ctx.beginPath(); ctx.arc(x + sx * w, y + sy * h, r, 0, 7); ctx.fill(); }
  },
};
function flag(kind, x, y, w, h) {
  ctx.save(); ctx.beginPath(); ctx.roundRect(x, y, w, h, 7); ctx.clip();
  FLAGS[kind](x, y, w, h);
  ctx.restore();
  ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.roundRect(x, y, w, h, 7); ctx.stroke();
}
function header(sc, t) {
  const a = eo(t / .3);
  if (sc.head) text(sc.head, W / 2, 232, { font: 'Oswald', size: 34, ls: 6, color: 'rgba(255,255,255,.9)', alpha: a });
  if (sc.who) {
    ctx.save(); ctx.globalAlpha = a;
    flag(sc.flag || window.FLAG || 'de', 70, 280, 58, 40);
    text(sc.who, 146, 302, { size: 50, align: 'left', ls: 2 });
    ctx.restore();
  }
  if (sc.foot) text(sc.foot, W / 2, sc.footY || 1460, { font: 'Oswald', size: 24, ls: 4, color: 'rgba(255,255,255,.55)', alpha: eo((t - .5) / .4) });
}

// ---------- scenery ----------
function sky(stops, horizon = 1300) {
  const g = ctx.createLinearGradient(0, 0, 0, horizon);
  stops.forEach(([o, c]) => g.addColorStop(o, c));
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, horizon + 2);
}
function ground(y = 1300, c1 = '#0e0e13', c2 = '#040405') {
  const g = ctx.createLinearGradient(0, y, 0, H);
  g.addColorStop(0, c1); g.addColorStop(1, c2);
  ctx.fillStyle = g; ctx.fillRect(0, y, W, H - y);
}
function stars(n, seed, maxY, t) {
  const r = rng(seed);
  ctx.save(); ctx.fillStyle = '#fff';
  for (let i = 0; i < n; i++) {
    const x = r() * W, y = r() * maxY, s = r() * 2.2 + .4, ph = r() * 10, b = r();
    ctx.globalAlpha = (.25 + .55 * b) * (.6 + .4 * Math.sin(t * 2.5 + ph));
    ctx.beginPath(); ctx.arc(x, y, s, 0, 7); ctx.fill();
  }
  ctx.restore();
}
function moon(x, y, r) {
  ctx.save(); ctx.shadowColor = 'rgba(255,255,235,.9)'; ctx.shadowBlur = 70;
  ctx.fillStyle = '#fffdf0'; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill(); ctx.restore();
}
function sunDisc(x, y, r) {
  ctx.save();
  const g = ctx.createRadialGradient(x, y, 0, x, y, r * 4);
  g.addColorStop(0, 'rgba(255,190,110,.55)'); g.addColorStop(1, 'rgba(255,150,80,0)');
  ctx.fillStyle = g; ctx.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
  ctx.fillStyle = '#ffd39a'; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  ctx.restore();
}
function hills(y, color, seed, amp = 40) {
  const r = rng(seed);
  ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, y);
  for (let x = 0; x <= W + 60; x += 60) ctx.lineTo(x, y - amp * (.5 + .5 * Math.sin(x * .006 + seed)) - r() * 10);
  ctx.lineTo(W, H); ctx.fill();
}
function cypress(x, y, h) { ctx.beginPath(); ctx.ellipse(x, y - h / 2, h * .12, h / 2, 0, 0, 7); ctx.fill(); }
function bgSunset() {
  sky([[0, '#24194a'], [.45, '#6c3567'], [.78, '#d2604c'], [1, '#f4a04c']]);
  sunDisc(330, 1235, 70);
  hills(1270, '#3b2040', 3, 50);
  ctx.fillStyle = '#25142a'; [120, 160, 860, 905, 950].forEach((x, i) => cypress(x, 1290, 110 + i * 12));
  ground(1290, '#1a0f1d', '#060408');
}
function bgNight(t, seed = 7) {
  sky([[0, '#050918'], [.6, '#101a40'], [1, '#22336a']]);
  stars(120, seed, 1200, t);
  ground(1300, '#0b0d17', '#030306');
}
function bgDark(tint = [20, 20, 26]) {
  sky([[0, '#040405'], [1, rgba(tint, 1)]]);
  ground(1300, '#0d0d11', '#030304');
}
function glowBlob(x, y, r, c, a) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgba(c, a)); g.addColorStop(1, rgba(c, 0));
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
}
function spot(x, c, a, floorY = 1300, topW = 40, botW = 440) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.filter = 'blur(16px)';
  const g = ctx.createLinearGradient(0, 0, 0, floorY);
  g.addColorStop(0, rgba(c, a)); g.addColorStop(1, rgba(c, a * .3));
  ctx.fillStyle = g; ctx.beginPath();
  ctx.moveTo(x - topW, -40); ctx.lineTo(x + topW, -40); ctx.lineTo(x + botW / 2, floorY); ctx.lineTo(x - botW / 2, floorY); ctx.fill();
  ctx.filter = 'blur(10px)';
  ctx.fillStyle = rgba(c, a * .8); ctx.beginPath(); ctx.ellipse(x, floorY + 6, botW / 2, 26, 0, 0, 7); ctx.fill();
  ctx.restore();
}
function neon(y, color, w, alpha = 1) {
  if (w <= 2) return;
  ctx.save(); ctx.globalAlpha = alpha; ctx.lineCap = 'round';
  ctx.strokeStyle = color; ctx.shadowColor = color;
  ctx.shadowBlur = 45; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(W / 2 - w / 2, y); ctx.lineTo(W / 2 + w / 2, y); ctx.stroke();
  ctx.shadowBlur = 14; ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.stroke();
  ctx.restore();
}

// ---------- characters & props ----------
function person(x, y, h, o = {}) {
  const { walk = 0, stride = .35, lean = 0, armUp = 0, point = 0, headTilt = 0, face = 1, rim = 'rgba(255,255,255,.6)', fill = '#07070a', alpha = 1, cross = 0 } = o;
  const u = h / 100;
  const legA = Math.sin(walk) * stride, armA = -legA * .9;
  const paint = m => m === 's' ? ctx.stroke() : ctx.fill();
  const rr = (X, Y, w, hh, r, m) => { ctx.beginPath(); ctx.roundRect(X, Y, w, hh, r); paint(m); };
  const draw = m => {
    ctx.save(); ctx.rotate(lean);
    for (const s of [1, -1]) {
      ctx.save(); ctx.translate(0, -48 * u); ctx.rotate(legA * s);
      rr(-4.5 * u, 0, 9 * u, 47 * u, 4 * u, m); rr(-4.5 * u, 43 * u, 14 * u, 6 * u, 3 * u, m);
      ctx.restore();
    }
    rr(-9 * u, -85 * u, 18 * u, 42 * u, 8 * u, m);
    for (let i = 0; i < 2; i++) {
      ctx.save(); ctx.translate(0, -80 * u);
      let a = (i ? -armA : armA);
      if (i === 0) { a = lerp(a, -2.75, armUp); a = lerp(a, -1.7, point); }
      if (cross) a = lerp(a, i ? -.9 : -1.2, cross);
      ctx.rotate(a); rr(-3.5 * u, 0, 7 * u, 37 * u, 3.5 * u, m);
      ctx.restore();
    }
    ctx.save(); ctx.translate(0, -86 * u); ctx.rotate(headTilt);
    ctx.beginPath(); ctx.arc(1.5 * u, -9.5 * u, 9 * u, 0, 7); paint(m);
    ctx.restore();
    ctx.restore();
  };
  ctx.save(); ctx.globalAlpha *= alpha; ctx.translate(x, y); ctx.scale(face, 1);
  ctx.strokeStyle = rim; ctx.lineWidth = 5; ctx.lineJoin = 'round'; draw('s');
  ctx.fillStyle = fill; draw('f');
  ctx.restore();
}
function shoe(x, y, s, o = {}) {
  const { upper = '#f3f3f3', accent = '#2563eb', sole = '#e6e6e6', laces = '#222', spikes = false, flip = false, glow = null, rot = 0 } = o;
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(flip ? -s : s, s);
  if (glow) { ctx.shadowColor = glow; ctx.shadowBlur = 60; }
  ctx.fillStyle = upper; ctx.beginPath();
  ctx.moveTo(-198, -30); ctx.lineTo(-196, -100); ctx.quadraticCurveTo(-190, -150, -140, -150); ctx.lineTo(-70, -146);
  ctx.quadraticCurveTo(-40, -140, -20, -118); ctx.lineTo(90, -80); ctx.quadraticCurveTo(170, -66, 196, -30); ctx.closePath(); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = sole; ctx.beginPath();
  ctx.moveTo(-202, -34); ctx.lineTo(185, -34); ctx.quadraticCurveTo(214, -30, 207, -10); ctx.quadraticCurveTo(201, 0, 180, 0);
  ctx.lineTo(-190, 0); ctx.quadraticCurveTo(-207, 0, -205, -17); ctx.closePath(); ctx.fill();
  ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(-200, -12, 405, 5);
  ctx.fillStyle = accent; ctx.beginPath();
  ctx.moveTo(-198, -34); ctx.lineTo(-196, -100); ctx.quadraticCurveTo(-190, -150, -150, -150); ctx.lineTo(-138, -150);
  ctx.quadraticCurveTo(-152, -90, -118, -34); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.moveTo(118, -71); ctx.quadraticCurveTo(176, -62, 196, -34); ctx.lineTo(106, -34); ctx.quadraticCurveTo(96, -56, 118, -71); ctx.fill();
  ctx.fillStyle = 'rgba(0,0,0,.4)'; ctx.beginPath(); ctx.ellipse(-104, -146, 38, 7, 0, 0, 7); ctx.fill();
  ctx.strokeStyle = laces; ctx.lineWidth = 7; ctx.lineCap = 'round';
  for (let i = 0; i < 5; i++) {
    const px = -38 + i * 26, py = -122 + i * 9.5;
    ctx.beginPath(); ctx.moveTo(px - 8, py - 5); ctx.lineTo(px + 12, py + 7); ctx.stroke();
  }
  ctx.setLineDash([6, 8]); ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(0,0,0,.3)';
  ctx.beginPath(); ctx.moveTo(-190, -42); ctx.lineTo(180, -42); ctx.stroke(); ctx.setLineDash([]);
  if (spikes) { ctx.fillStyle = '#bbb'; for (let i = -150; i <= 150; i += 60) { ctx.beginPath(); ctx.moveTo(i - 8, 0); ctx.lineTo(i, 16); ctx.lineTo(i + 8, 0); ctx.fill(); } }
  ctx.restore();
}
const SHOE_ADI = { upper: '#f2f4f8', accent: '#2563eb', sole: '#e3e6ec', laces: '#1b2a4a' };
const SHOE_RUDI = { upper: '#17171b', accent: '#e11d2e', sole: '#efefef', laces: '#f5f5f5' };

function factory(x, y, w, h, o = {}) {
  const { teeth = 5, lit = 1, win = [255, 214, 110], edge = 'rgba(170,195,255,.55)', body = '#121628' } = o;
  const tw = w / teeth;
  ctx.save();
  ctx.fillStyle = body; ctx.strokeStyle = edge; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - h);
  for (let i = 0; i < teeth; i++) { ctx.lineTo(x + i * tw + tw * .78, y - h - h * .4); ctx.lineTo(x + (i + 1) * tw, y - h); }
  ctx.lineTo(x + w, y); ctx.closePath(); ctx.fill(); ctx.stroke();
  if (lit > 0) {
    ctx.shadowColor = rgba(win, 1); ctx.shadowBlur = 30; ctx.fillStyle = rgba(win, .95 * lit);
    for (let i = 0; i < teeth; i++) for (let k = 0; k < 3; k++) {
      ctx.fillRect(x + i * tw + tw * .14 + k * tw * .25, y - h * .62, tw * .2, h * .3);
    }
  }
  ctx.restore();
}
function house(x, y, w, h, win, lit, seed) {
  const r = rng(seed);
  ctx.fillStyle = '#0c0f1e'; ctx.beginPath();
  ctx.moveTo(x, y); ctx.lineTo(x, y - h); ctx.lineTo(x + w / 2, y - h - w * .45); ctx.lineTo(x + w, y - h); ctx.lineTo(x + w, y); ctx.fill();
  ctx.save(); ctx.shadowColor = rgba(win, 1); ctx.shadowBlur = 18;
  for (let i = 0; i < 2; i++) for (let k = 0; k < Math.floor(h / 60); k++) {
    if (r() < .35) continue;
    ctx.fillStyle = rgba(win, .9 * lit);
    ctx.fillRect(x + w * .18 + i * w * .4, y - h + 20 + k * 60, w * .24, 30);
  }
  ctx.restore();
}
function medal(x, y, r, a = 1) {
  ctx.save(); ctx.globalAlpha *= a;
  ctx.fillStyle = '#1d4ed8'; ctx.beginPath(); ctx.moveTo(x - r * .7, y - r * 2.4); ctx.lineTo(x - r * .1, y - r * .6); ctx.lineTo(x - r * .5, y - r * .5); ctx.lineTo(x - r * 1.1, y - r * 2.4); ctx.fill();
  ctx.fillStyle = '#dc2626'; ctx.beginPath(); ctx.moveTo(x + r * .7, y - r * 2.4); ctx.lineTo(x + r * .1, y - r * .6); ctx.lineTo(x + r * .5, y - r * .5); ctx.lineTo(x + r * 1.1, y - r * 2.4); ctx.fill();
  const g = ctx.createRadialGradient(x - r * .3, y - r * .3, r * .1, x, y, r);
  g.addColorStop(0, '#fff3b0'); g.addColorStop(.5, '#f5c542'); g.addColorStop(1, '#b07d12');
  ctx.shadowColor = 'rgba(255,200,80,.8)'; ctx.shadowBlur = 30;
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  ctx.shadowBlur = 0; ctx.strokeStyle = 'rgba(120,80,10,.6)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, r * .72, 0, 7); ctx.stroke();
  ctx.restore();
}
function plane(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.fillStyle = '#05060a';
  ctx.beginPath(); ctx.ellipse(0, 0, 120, 16, 0, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-10, -4); ctx.lineTo(-50, -70); ctx.lineTo(-25, -70); ctx.lineTo(35, -4); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-10, 4); ctx.lineTo(-40, 40); ctx.lineTo(-20, 40); ctx.lineTo(30, 4); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-100, -4); ctx.lineTo(-125, -40); ctx.lineTo(-110, -40); ctx.lineTo(-85, -4); ctx.fill();
  ctx.fillStyle = '#ff3b3b'; ctx.beginPath(); ctx.arc(-50, -68, 4, 0, 7); ctx.fill();
  ctx.restore();
}
function tomb(x, y, name, dates, a = 1) {
  ctx.save(); ctx.globalAlpha *= a;
  const g = ctx.createLinearGradient(0, y - 300, 0, y);
  g.addColorStop(0, '#5b6684'); g.addColorStop(1, '#262c40');
  ctx.fillStyle = g; ctx.shadowColor = 'rgba(150,180,255,.35)'; ctx.shadowBlur = 30;
  ctx.beginPath(); ctx.moveTo(x - 85, y); ctx.lineTo(x - 85, y - 210); ctx.arc(x, y - 210, 85, Math.PI, 0); ctx.lineTo(x + 85, y); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = 'rgba(220,230,255,.7)'; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.moveTo(x, y - 270); ctx.lineTo(x, y - 215); ctx.moveTo(x - 20, y - 250); ctx.lineTo(x + 20, y - 250); ctx.stroke();
  text(name, x, y - 160, { size: 46, color: '#e8eeff', shadow: false, maxW: 150 });
  text(dates, x, y - 110, { font: 'Oswald', size: 22, color: '#c3cbe6', shadow: false, maxW: 150 });
  ctx.restore();
}
function ball(x, y, r, rot) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
  ctx.shadowColor = 'rgba(255,255,255,.6)'; ctx.shadowBlur = 25;
  ctx.fillStyle = '#f7f7f7'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.shadowBlur = 0;
  ctx.fillStyle = '#16161a';
  ctx.beginPath(); for (let i = 0; i < 5; i++) { const a = i * 1.2566 - 1.57; ctx.lineTo(Math.cos(a) * r * .32, Math.sin(a) * r * .32); } ctx.fill();
  for (let k = 0; k < 5; k++) { const a = k * 1.2566 + .63; ctx.beginPath(); ctx.arc(Math.cos(a) * r * .9, Math.sin(a) * r * .9, r * .24, 0, 7); ctx.fill(); }
  ctx.restore();
}
function rays(cx, cy, n, rot, c1, c2) {
  ctx.save(); ctx.fillStyle = c1; ctx.fillRect(0, 0, W, H); ctx.fillStyle = c2;
  for (let i = 0; i < n; i++) {
    const a = rot + i * Math.PI * 2 / n, b = a + Math.PI / n;
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * 3000, cy + Math.sin(a) * 3000); ctx.lineTo(cx + Math.cos(b) * 3000, cy + Math.sin(b) * 3000); ctx.fill();
  }
  ctx.restore();
}
function dashedArrow(x1, y1, x2, y2, color, p, both = false) {
  if (p <= 0) return;
  const xe = lerp(x1, x2, p), ye = lerp(y1, y2, p);
  ctx.save(); ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = 6; ctx.setLineDash([18, 14]);
  ctx.shadowColor = color; ctx.shadowBlur = 20;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(xe, ye); ctx.stroke(); ctx.setLineDash([]);
  const head = (hx, hy, ang) => { ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(hx - Math.cos(ang - .5) * 30, hy - Math.sin(ang - .5) * 30); ctx.lineTo(hx - Math.cos(ang + .5) * 30, hy - Math.sin(ang + .5) * 30); ctx.fill(); };
  const ang = Math.atan2(y2 - y1, x2 - x1);
  if (p > .9) { head(x2, y2, ang); if (both) head(x1, y1, ang + Math.PI); }
  ctx.restore();
}
function sparkleBurst(x, y, t, c, n = 14, seed = 3) {
  if (t < 0 || t > 1) return;
  const r = rng(seed);
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < n; i++) {
    const a = r() * 6.28, sp = 150 + r() * 250, d = eo(t) * sp;
    ctx.fillStyle = rgba(c, 1 - t); ctx.beginPath(); ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, 4 + r() * 4, 0, 7); ctx.fill();
  }
  ctx.restore();
}


// ---------- timeline ----------
let TL, TOTAL;
function start(SCENES) {
let acc = 0;
TL = SCENES.map(s => { const o = { s, start: acc }; acc += s.dur; return o; });
TOTAL = acc;
window.TOTAL = TOTAL;
window.ready = boot();
}

function events() {
  const ev = [];
  TL.forEach(({ s, start }, i) => {
    ev.push({ type: 'cut', t: start, i });
    if (s.l1) ev.push({ type: 'pop', t: start + (s.t1 ?? .12) });
    if (s.l2) ev.push({ type: 'pop2', t: start + (s.t2 ?? 1.15) });
    if (s.impact) ev.push({ type: 'impact', t: start + s.impact });
    if (s.breakdown) ev.push({ type: 'breakdown', t: start, d: s.dur });
    if (s.muffle) ev.push({ type: 'muffle', t: start, d: s.dur });
  });
  return { total: TOTAL, bpm: window.BPM || 100, events: ev, scenes: TL.map(x => ({ start: x.start, dur: x.s.dur, l1: x.s.l1, l2: x.s.l2 })) };
}

function render(T) {
  T = Math.min(T, TOTAL - 1e-3);
  let k = TL.length - 1;
  for (let i = 0; i < TL.length; i++) if (T < TL[i].start + TL[i].s.dur) { k = i; break; }
  const { s, start } = TL[k], t = T - start;
  ctx.save();
  ctx.clearRect(0, 0, W, H);
  // camera: cut punch-in + slow push
  const z = 1 + .035 * (t / s.dur) + .06 * (1 - eo(t / .25));
  ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  s.draw(t);
  ctx.restore();
  // vignette
  const vg = ctx.createRadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1250);
  vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,.55)');
  ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
  header(s, t);
  caption(s, t);
  // cut flash
  const f = 1 - t / .12;
  if (f > 0 && k > 0) { ctx.fillStyle = `rgba(255,255,255,${.18 * f})`; ctx.fillRect(0, 0, W, H); }
  // global fade in/out
  const fo = Math.max(clamp(1 - T / .25), clamp((T - (TOTAL - .6)) / .6));
  if (fo > 0) { ctx.fillStyle = `rgba(0,0,0,${fo})`; ctx.fillRect(0, 0, W, H); }
}

async function boot() {
  await document.fonts.load('80px Bebas'); await document.fonts.load('700 30px Oswald');
  await document.fonts.ready;
  const q = new URLSearchParams(location.search);
  render(parseFloat(q.get('t') || '2'));
  return true;
}
