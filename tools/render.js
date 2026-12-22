// Render the canvas animation frame by frame and pipe it to ffmpeg.
// Usage (dir = a folder under videos/ holding index.html):
//   node tools/render.js <dir> frames <outdir> <t1> <t2> ...   -> PNG stills for preview
//   node tools/render.js <dir> events <out.json>               -> timeline (for the soundtrack)
//   node tools/render.js <dir> video <out.mp4> [fps]           -> silent video
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

(async () => {
  const [dir, mode, out, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('PAGE ERROR', e); process.exitCode = 1; });
  await page.goto('file://' + path.resolve(dir, 'index.html'));
  await page.evaluate(() => window.ready);
  const canvas = await page.$('canvas');

  if (mode === 'events') {
    fs.writeFileSync(out, JSON.stringify(await page.evaluate(() => events()), null, 1));
  } else if (mode === 'frames') {
    fs.mkdirSync(out, { recursive: true });
    for (const t of rest) {
      await page.evaluate(t => render(t), parseFloat(t));
      await canvas.screenshot({ path: path.join(out, `t${String(t).padStart(5, '0')}.png`) });
    }
  } else if (mode === 'video') {
    const fps = parseInt(rest[0] || '30');
    const total = await page.evaluate(() => window.TOTAL);
    const n = Math.round(total * fps);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
      '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => render(t), i / fps);
      const buf = await canvas.screenshot({ type: 'png' });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`frame ${i}/${n}`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
