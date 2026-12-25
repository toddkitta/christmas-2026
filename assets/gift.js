// Shared helpers for every gift page: confetti, reveal, sound, checklists.
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

function confetti(colors, n = 140) {
  if (calm) return;
  const c = document.createElement('canvas');
  c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:99';
  c.setAttribute('aria-hidden', 'true');
  document.body.append(c);
  const x = c.getContext('2d'), W = c.width = innerWidth, H = c.height = innerHeight;
  const bits = Array.from({ length: n }, () => ({
    x: W / 2 + (Math.random() - .5) * W * .3, y: H * .45, vx: (Math.random() - .5) * 15, vy: -Math.random() * 16 - 4,
    s: 5 + Math.random() * 7, r: Math.random() * 6, vr: (Math.random() - .5) * .3, c: colors[Math.random() * colors.length | 0]
  }));
  let t = 0;
  (function tick() {
    x.clearRect(0, 0, W, H);
    for (const b of bits) {
      b.vy += .32; b.vx *= .99; b.x += b.vx; b.y += b.vy; b.r += b.vr;
      x.save(); x.translate(b.x, b.y); x.rotate(b.r); x.fillStyle = b.c; x.fillRect(-b.s / 2, -b.s / 3, b.s, b.s * .66); x.restore();
    }
    if (++t < 220) requestAnimationFrame(tick); else c.remove();
  })();
}

// Swap the cover for the gift.
function openGift(colors, delay = 0) {
  setTimeout(() => {
    document.getElementById('cover').hidden = true;
    const g = document.getElementById('gift');
    g.hidden = false; scrollTo(0, 0);
    const h = g.querySelector('h1'); h.tabIndex = -1; h.focus({ preventScroll: true });
    confetti(colors);
  }, calm ? 0 : delay);
}

let ac;
function audio() { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); } catch (e) {} return ac; }
// One plucked guitar string (Karplus-Strong).
function pluck(freq, when = 0, vol = .25) {
  const a = audio(); if (!a) return;
  const sr = a.sampleRate, len = sr * 2.4 | 0, p = Math.round(sr / freq), buf = a.createBuffer(1, len, sr), d = buf.getChannelData(0);
  for (let i = 0; i < p; i++) d[i] = Math.random() * 2 - 1;
  for (let i = p; i < len; i++) d[i] = .4985 * (d[i - p] + d[i - p + 1 > i - 1 ? i - 1 : i - p + 1]);
  const s = a.createBufferSource(), g = a.createGain(); s.buffer = buf; g.gain.value = vol;
  s.connect(g).connect(a.destination); s.start(a.currentTime + when);
}
function tone(f0, f1, dur, type = 'sine', vol = .08, when = 0) {
  const a = audio(); if (!a) return;
  const o = a.createOscillator(), g = a.createGain(), t = a.currentTime + when;
  o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
  o.connect(g).connect(a.destination); o.start(t); o.stop(t + dur);
}

// Checkboxes that remember themselves on this device.
function remember(key) {
  document.querySelectorAll('input[type=checkbox]').forEach((b, i) => {
    const k = key + i;
    try { b.checked = localStorage.getItem(k) === '1'; } catch (e) {}
    b.addEventListener('change', () => { try { localStorage.setItem(k, b.checked ? '1' : '0'); } catch (e) {} });
  });
}
