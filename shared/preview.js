// preview.js: live player for a page that sets window.studio. Does nothing while a script is filming (?shoot=1).
// space: play or stop, arrows: one frame (shift: ten), ?t=2.5 starts there, stopped
while (!window.studio) await new Promise(r => setTimeout(r, 30));      // the page may still be loading its words
const s = window.studio, stage = document.getElementById('stage');
stage.style.cssText += `;position:absolute;left:0;top:0;width:${s.width}px;height:${s.height}px;transform-origin:0 0;overflow:hidden`; document.body.style.cssText += ';margin:0;overflow:hidden;background:#1b1b1b';
if (!new URLSearchParams(location.search).has('shoot')) { await s.ready; const q = new URLSearchParams(location.search), n = Math.round(s.duration * s.fps); let play = !q.has('t'), t = +q.get('t') || 0, was = null, busy = false;
  const fit = () => { const k = Math.min(innerWidth / s.width, innerHeight / s.height); stage.style.transform = `translate(${(innerWidth - s.width * k) / 2}px,0) scale(${k})`; }; addEventListener('resize', fit); fit();
  addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (e.key === ' ') { play = !play; was = null; } if (d) { play = false; t = Math.min(n - 1, Math.max(0, Math.round(t * s.fps) + d * (e.shiftKey ? 10 : 1))) / s.fps; } if (d || e.key === ' ') e.preventDefault(); });
  requestAnimationFrame(async function tick(now) { if (play) { if (was !== null) t = (t + (now - was) / 1000) % s.duration; was = now; } await s.seek(t); requestAnimationFrame(tick); }); }
