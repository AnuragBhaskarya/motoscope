#!/usr/bin/env node
// node studio.mjs <new|status|voice|plan|sound|stills|joins|check|render> <video name>. Prints one JSON object. See guide.md.
import {execFileSync, spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(HERE);
const [cmd, name, ...rest] = process.argv.slice(2);
const done = (o, code = 0) => { console.log(JSON.stringify(o, null, 1)); process.exit(code); };
const fail = (error, more = {}) => done({ok: false, error, ...more}, 1);
if (!cmd || !name) fail('Use: node studio.mjs <new|status|voice|plan|sound|stills|joins|check|render> <video name>');
if (!/^[a-z0-9][a-z0-9-]*$/.test(name)) fail('A video name uses only small letters, numbers and dashes.');
const DIR = path.join(ROOT, 'videos', name), at = (...p) => path.join(DIR, ...p);
const read = (f) => JSON.parse(fs.readFileSync(at(f), 'utf8'));
const VERSION = /VERSION = '([^']+)'/.exec(fs.readFileSync(path.join(HERE, 'src/theme.ts'), 'utf8'))[1];

if (cmd === 'new') {
  if (fs.existsSync(DIR)) fail(`videos/${name} already exists. Nothing was changed.`);
  for (const d of ['assets/clips', 'assets/pictures', 'assets/audio', 'bikes', 'scenes', 'review', 'out']) fs.mkdirSync(at(d), {recursive: true});
  fs.writeFileSync(at('brief.md'), `# ${name}\n\n- Viewer:\n- Promise:\n- Bikes and market:\n- Length and shape:\n`);
  fs.writeFileSync(at('facts.json'), JSON.stringify({bike: '', year: null, market: '', checked: '', sources: {}, facts: {}}, null, 2));
  fs.writeFileSync(at('scenes/index.tsx'), "// Scenes made only for this video. One that works in a second video moves to studio/src/templates.\nexport const custom: Record<string, any> = {};\n");
  done({ok: true, folder: DIR, next: 'Fill in brief.md with the user.'});
}
if (!fs.existsSync(DIR)) fail(`There is no videos/${name}. Make it with: node studio.mjs new ${name}`);

if (cmd === 'status') {
  const has = (f) => fs.existsSync(at(f)), steps = [['brief', has('brief.md') && /Viewer: \S/.test(fs.readFileSync(at('brief.md'), 'utf8'))], ['facts', has('facts.json') && Object.keys(read('facts.json').facts).length > 0], ['script', has('script.md')],
    ['voice', has('assets/audio/timing.json')], ['assets', fs.readdirSync(at('assets/clips')).length + fs.readdirSync(at('assets/pictures')).length > 0], ['plan', has('plan.json')], ['storyboard', has('review/storyboard.jpg')], ['video', has('out/video.mp4')]];
  done({ok: true, video: name, done: steps.filter((s) => s[1]).map((s) => s[0]), next: steps.find((s) => !s[1])?.[0] ?? 'nothing, the video is rendered'});
}

const PY = path.join(ROOT, '.venv/bin/python'), SPEECH = path.join(HERE, '.speech/bin/python');
if (cmd === 'voice') {
  // voice <name> <recording.mp3>: shortens awkward silences and writes the time of every word.
  if (!rest[0]) fail('Give the recording: voice <name> <file.mp3>'); if (!fs.existsSync(SPEECH)) fail('The speech tools are not installed. See "Set up" in README.md.');
  const r = spawnSync(SPEECH, ['-W', 'ignore', path.join(HERE, 'python/voice.py'), path.resolve(rest[0]), DIR], {encoding: 'utf8'}); console.log(r.stdout.trim() || JSON.stringify({ok: false, error: r.stderr.slice(-500)})); process.exit(r.status);
}

// ---------- turn plan.json into exact seconds, true numbers and real files ----------
const COMMON = new Set('the and for you your that what with its this from more than but not was has have per'.split(' ')); // words that give nothing away
const MAX_SCENE = 7.5; // seconds. Longer in one place and people leave
const problems = [], raw = read('plan.json'), facts = read('facts.json').facts, lines = read(raw.timing).lines;
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const cue = (c) => {
  const snap = (t) => Math.round(t * raw.fps) / raw.fps; // whole frames, so a cut can never fall between two shots
  if (typeof c === 'number') return snap(c);
  const m = /^(\d+)(?::(.+?))?([+-]\d*\.?\d+)?$/.exec(c), l = m && lines.find((x) => x.line === +m[1]);
  if (!l) { problems.push(`Cue "${c}" does not match a script line.`); return 0; }
  const w = m[2] ? l.words.find((x) => norm(x.w) === norm(m[2])) : null;
  if (m[2] && !w) problems.push(`Cue "${c}": line ${l.line} has no word "${m[2]}".`);
  return snap((w ? w.s : l.start) + (m[3] ? +m[3] : 0));
};
const tool = (t) => { try { return JSON.parse(execFileSync(path.join(ROOT, '.venv/bin', t), ['library', '--limit', '500', ...(t === 'clipfinder' ? ['--full'] : [])], {stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 1 << 26})); } catch { return {}; } };
const libs = {clip: tool('clipfinder').clips ?? [], pic: tool('picfinder').pics ?? tool('picfinder').pictures ?? []}, used = {};
const index = fs.existsSync(at('assets/index.json')) ? read('assets/index.json') : {}; // library id -> file in this video
const asset = (s) => { const m = /^(clip|pic):(\w+)$/.exec(s); if (!m) return s;
  const r = libs[m[1]].find((x) => (x.clip ?? x.pic ?? x.id) === m[2]), f = index[s];
  if (!r) problems.push(`${s} is not in the ${m[1]} library, so its source is unknown.`);
  if (!f) { problems.push(`${s} is not in assets/index.json.`); return s; }
  if (!fs.existsSync(at(f))) problems.push(`${s}: its file is missing. Fetch it again with "get".`);
  if (r) used[s] = {file: f, title: r.title, channel: r.channel, source: r.source ?? r.page, start: r.start, license: r.license ?? 'none, belongs to its maker'};
  return f; };
const walk = (v, key = '') => {
  if (Array.isArray(v)) return v.map((x) => walk(x, key));
  if (v && typeof v === 'object') {
    if (v.fact) { const f = facts[v.fact]; if (!f) { problems.push(`There is no fact "${v.fact}".`); return 0; } if (!f.sources?.length) problems.push(`Fact "${v.fact}" has no source.`); return v.as === 'value' ? f.value : {value: f.value, unit: f.unit}; }
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x, k)]));
  }
  if (/^(at|start|until|sweep|show)$|At$/.test(key)) return cue(v);
  if (key === 'src' && typeof v === 'string') return asset(v);
  if (typeof v === 'string' && !/^(id|template|focus|on|type|origin|to)$/.test(key)) for (const n of v.match(/\d[\d,.]*\d|\d/g) ?? [])
    if (!Object.values(facts).some((f) => [f.value].flat(3).some((x) => Math.abs(x - +n.replace(/,/g, '')) < 1e-9)) && !(`${read('facts.json').bike}`.split(/\D+/).includes(n))) problems.push(`Text "${v}" shows ${n}, which is not in facts.json.`);
  return v;
};
const scenes = raw.scenes.map((s) => walk(s)).map((s, i, a) => ({...s, end: a[i + 1]?.start ?? cue(raw.duration)}));
// A joined picture is on screen a little before its cue. "show" is that moment.
const early = (x, start) => cue(start - (x.join && x.join.type !== 'wipe' ? x.join.dur : 0));
for (const s of scenes) { s.show = early(s, s.start); (s.props.shots ?? []).forEach((x, i, all) => { if (i === 0) { x.at = s.start; x.join = s.template === 'Footage' && s.join?.type === 'wipe' ? s.join : undefined; x.show = s.show; } else x.show = early(x, x.at); x.until ??= all[i + 1]?.at ?? s.end; }); }
scenes.forEach((s, i) => { if (s.end - s.start < 0.4) problems.push(`Scene "${s.id}" lasts only ${(s.end - s.start).toFixed(2)} s.`);
  if (s.end - s.start > MAX_SCENE && !s.long) problems.push(`Scene "${s.id}" lasts ${(s.end - s.start).toFixed(1)} s. Split it, or change to another picture, so nobody looks at one thing for more than ${MAX_SCENE} s. ("long": "reason" allows an exception.)`);
  if (i && s.template !== 'Footage' && s.template === scenes[i - 1].template) problems.push(`Scenes "${scenes[i - 1].id}" and "${s.id}" use the same template in a row.`); });
// Clips are rebuilt once with evenly spaced frames, at the length and speed the plan asks for.
const jobs = [], smooth = at('assets/clips/smooth'); fs.mkdirSync(smooth, {recursive: true});
for (const s of scenes) for (const x of s.props.shots ?? []) if (/\.(mp4|mov|webm)$/.test(x.src) && fs.existsSync(at(x.src))) {
  const still = x.still !== undefined, o = {from: x.from ?? 0, frames: Math.round((x.until - x.show) * raw.fps) + 1, fps: raw.fps, rate: x.rate ?? 1};
  const key = createHash('sha1').update(x.src + JSON.stringify(still ? x.still : o) + fs.readFileSync(path.join(HERE, 'python/retime.py'))).digest('hex').slice(0, 10), out = path.join(smooth, `${path.basename(x.src).split('-')[0]}-${key}.${still ? 'png' : 'mp4'}`);
  if (!fs.existsSync(out)) jobs.push({scene: s.id, src: at(x.src), out, args: still ? null : JSON.stringify(o), still: x.still});
  x.src = path.relative(DIR, out);
}
if (!problems.length) { const run = (j) => new Promise((ok) => { const p = j.args ? spawn(PY, [path.join(HERE, 'python/retime.py'), j.src, j.out, j.args]) : spawn('ffmpeg', ['-v', 'error', '-y', '-ss', String(j.still), '-i', j.src, '-frames:v', '1', j.out]);
    let o = ''; p.stdout.on('data', (d) => o += d); p.stderr.on('data', (d) => o += d); p.on('close', () => { if (!fs.existsSync(j.out)) { let m = o; try { m = JSON.parse(o).error; } catch {} problems.push(`Scene "${j.scene}": ${path.basename(j.src)} ${m.slice(0, 200)}`); } ok(); }); });
  const q = [...jobs]; await Promise.all([0, 1, 2].map(async () => { for (let j; (j = q.shift());) await run(j); })); }
if (raw.style !== VERSION) problems.push(`The plan was made for style ${raw.style}; the studio is at ${VERSION}.`);
// Every bike is measured in the same units: its wheelbase is 600 wide, whatever the size of the picture.
const bikes = {}; let unit = 1;
for (const id of [...(raw.bikes ?? []).filter((x) => x !== raw.bike), raw.bike]) { // the main bike comes last, so "unit" is its scale
  const own = read(`bikes/${id}.json`); unit = 600 / (own.points.front_axle[0] - own.points.rear_axle[0]); const sc = (p) => p.map((n) => Math.round(n * unit * 100) / 100);
  bikes[id] = {id, wheelbase_in: own.wheelbase_in, size: sc(own.size), points: Object.fromEntries(Object.entries(own.points).map(([k, p]) => [k, sc(p)]))};
  if (own.picture) asset(own.picture); else problems.push(`bikes/${id}.json has no "picture" id, so its source is unknown.`);
  if (!fs.existsSync(at(`bikes/${id}/bike.png`))) problems.push(`Bike "${id}" has no layers. Run: studio/python/prep_bike.py videos/${name} ${id}`);
}
const rig = bikes[raw.bike];
if (raw.music?.file && !raw.music.license) problems.push('The music has no "license". Write down why this video may use it.');
if (raw.music?.file && !fs.existsSync(at(raw.music.file))) problems.push(`There is no music file ${raw.music.file}.`);
// Enlarging a picture too far shows its pixels. 1.4 screen pixels per picture pixel is the limit.
for (const s of scenes) for (const c of s.camera ?? []) if (c.zoom * unit > 1.4) problems.push(`Scene "${s.id}": camera zoom ${c.zoom} enlarges the bike picture ${(c.zoom * unit).toFixed(1)}x. Use ${(1.4 / unit).toFixed(1)} or less, or cut to real footage of the part.`);
for (const s of scenes) for (const x of s.props.shots ?? []) if (/\.(png|jpe?g|webp)$/.test(x.src) && fs.existsSync(at(x.src))) { const w = +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=width', '-of', 'csv=p=0', at(x.src)], {encoding: 'utf8'}).trim(), k = 1920 * Math.max(...(x.zoom ?? [1.09])) / w; if (k > 1.4) problems.push(`Scene "${s.id}": ${path.basename(x.src)} is ${w} px wide and would be enlarged ${k.toFixed(1)}x.`); }
// A bike picture that is already on screen must not jump. An instant pose has to happen while the stage is hidden.
for (const s of scenes.slice(1)) for (const c of s.camera ?? []) if (c.dur === 0 && c.at > s.show) problems.push(`Scene "${s.id}": the instant camera pose at ${c.at.toFixed(2)} comes after the scene is already showing (${s.show.toFixed(2)}).`);
const plan = {fps: raw.fps, duration: cue(raw.duration), bikes, audio: raw.audio && fs.existsSync(at(raw.audio)) ? raw.audio : undefined, rig, scenes, ...(raw.music ? {music: walk(raw.music)} : {})};
fs.mkdirSync(at('review'), {recursive: true});
fs.writeFileSync(at('review/resolved.json'), JSON.stringify(plan, null, 1));
fs.writeFileSync(at('assets/sources.json'), JSON.stringify(used, null, 1));
if (cmd === 'plan') done({ok: !problems.length, problems, scenes: scenes.map((s) => `${s.start.toFixed(2)}-${s.end.toFixed(2)} ${s.id} (${s.template})`)}, problems.length ? 1 : 0);
if (problems.length) fail('The plan has problems. Fix them first.', {problems});
const sound = () => { const r = spawnSync(PY, [path.join(HERE, 'python/sound.py'), DIR], {encoding: 'utf8'}); if (r.status) fail(`The sound could not be made: ${r.stderr.slice(-500)}`); return JSON.parse(r.stdout); };
if (cmd === 'sound') done(sound());
if (cmd === 'render' && raw.audio === 'assets/audio/mix.wav' && !rest.some((x) => x.startsWith('only:'))) { const s = sound(); if (s.warnings.length) console.error(s.warnings.join('\n')); plan.audio = raw.audio; } // sound always follows the picture

// ---------- Remotion ----------
// Remotion copies the whole video folder on every run and leaves it in /tmp, which is memory on many computers. Use the disk and clear it.
// The path stays short because Chrome refuses long ones.
const TMP = fs.existsSync('/var/tmp') ? '/var/tmp' : os.tmpdir(), mine = path.join(TMP, `motoscope-${process.pid}`); fs.mkdirSync(mine, {recursive: true});
for (const d of fs.readdirSync(TMP)) { const m = /^motoscope-(\d+)$/.exec(d); if (m) try { process.kill(+m[1], 0); } catch (e) { if (e.code === 'ESRCH') fs.rmSync(path.join(TMP, d), {recursive: true, force: true}); } }
process.env.TMPDIR = mine; process.on('exit', () => fs.rmSync(mine, {recursive: true, force: true})); for (const x of ['SIGINT', 'SIGTERM']) process.on(x, () => process.exit(1));
process.on('uncaughtException', (e) => fail(e.message.slice(0, 600), {frame: e.frame ?? null}));
const {bundle} = await import('@remotion/bundler');
const {selectComposition, renderFrames, renderMedia, renderStill, openBrowser} = await import('@remotion/renderer');
const browserExecutable = ['/usr/bin/google-chrome-stable', '/usr/bin/chromium'].find((p) => fs.existsSync(p)) ?? null;
const serveUrl = await bundle({entryPoint: path.join(HERE, 'src/index.tsx'), publicDir: DIR, webpackOverride: (c) => ({...c, resolve: {...c.resolve,
  modules: [path.join(HERE, 'node_modules'), 'node_modules'], alias: {...c.resolve?.alias, '@video': DIR, '@studio': path.join(HERE, 'src')}}})});
const inputProps = {plan, probe: cmd !== 'render'}, common = {serveUrl, inputProps, browserExecutable, chromeMode: 'chrome-for-testing', logLevel: 'error', timeoutInMilliseconds: 90000};
if (browserExecutable) delete common.chromeMode;
const composition = await selectComposition({...common, id: 'Video'}), total = composition.durationInFrames;

if (cmd === 'stills') {
  // Chosen moments only: stills <name> 1.5 8 12.2
  const puppeteerInstance = await openBrowser('chrome', {browserExecutable, logLevel: 'error'}), files = [], secs = rest.map(Number), queue = [...secs]; fs.mkdirSync(at('review/stills'), {recursive: true});
  const work = async () => { for (let t; (t = queue.shift()) !== undefined;) { const output = at(`review/stills/${t.toFixed(2)}.jpg`); await renderStill({...common, puppeteerInstance, composition, frame: Math.min(total - 1, Math.round(t * plan.fps)), output, imageFormat: 'jpeg', jpegQuality: 88, scale: 1}); files.push(output); } };
  await Promise.all([work(), work(), work()]); await puppeteerInstance.close({silent: true}); done({ok: true, files: files.sort()});
}
if (cmd === 'joins') {
  // Every frame around each change of picture, small. Much faster than a render: joins <name>, or joins <name> 11.4 for one.
  const dir = path.join(HERE, '.cache', `joins-${name}`), F = (t) => Math.round(t * plan.fps); fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  const all = [...new Set(scenes.flatMap((x, i) => [...(i ? [F(x.start)] : []), ...(x.props.shots ?? []).slice(1).map((y) => F(y.at))]))].sort((a, b) => a - b);
  const pick = rest.length ? rest.map((r) => all.find((j) => Math.abs(j / plan.fps - +r) < 0.15) ?? F(+r)) : all, puppeteerInstance = await openBrowser('chrome', {browserExecutable, logLevel: 'error'});
  for (const j of pick) { const range = [Math.max(0, j - 16), Math.min(total - 1, j + 7)];
    await renderFrames({...common, puppeteerInstance, inputProps: {plan, probe: false}, composition, outputDir: null, imageFormat: 'jpeg', jpegQuality: 85, scale: 0.25, concurrency: 3, frameRange: range, onStart: () => {}, onFrameUpdate: () => {}, muted: true,
      onFrameBuffer: (b, f) => fs.writeFileSync(path.join(dir, `${String(j).padStart(5, '0')}-${f}.jpg`), b)}); }
  await puppeteerInstance.close({silent: true});
  const r = spawnSync(PY, [path.join(HERE, 'python/joins.py'), dir, at('review/joins.jpg'), String(plan.fps), ...pick.map(String)], {encoding: 'utf8'}); if (r.status) fail(r.stderr.slice(-600));
  const o = JSON.parse(r.stdout); done(o, o.ok ? 0 : 1);
}
if (cmd === 'check') {
  // A picture every third of a second, with the position of every text box.
  const every = +(rest[0] ?? 10), dir = at('review/frames'), found = new Map(), size = new Map(), seen = new Map(); fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  await renderFrames({...common, composition, outputDir: dir, imageFormat: 'jpeg', jpegQuality: 80, scale: 1 / 3, concurrency: 3, everyNthFrame: every, onStart: () => {}, onFrameUpdate: () => {}, muted: true,
    onBrowserLog: (l) => { if (!l.text.startsWith('PROBE')) { if (l.type === 'error') found.set(l.text, 1); return; } const {f, boxes} = JSON.parse(l.text.slice(5)), t = (f / plan.fps).toFixed(1);
      for (const x of boxes) if (x.o > 0.35 && !x.hidden && !x.off && x.w > 0) { const k = x.says ?? x.text; if (!seen.has(k)) seen.set(k, f / plan.fps); }
      const b = boxes.filter((x) => x.text && x.o > 0.5 && !x.hidden && x.w > 0); const add = (k) => found.set(k, [...(found.get(k) ?? []), t]);
      for (const x of b) { x.y += x.h * 0.12; x.h *= 0.76; const s = Math.round(x.size); if (s < 27) add(`"${x.text}" is only ${s}px high`); if (x.x < 36 || x.y < 36 || x.x + x.w > 1884 || x.y + x.h > 1044) { const k = `edge ${x.text}`, last = size.get(k); size.set(k, [x.x, x.y, f]); if (last && f - last[2] <= every && Math.hypot(last[0] - x.x, last[1] - x.y) < 60) add(`"${x.text}" is outside the safe area`); }
        const v = size.get(x.text) ?? []; v.push(f); size.set(x.text, v); }
      b.forEach((p, i) => b.slice(i + 1).forEach((q) => { const w = Math.min(p.x + p.w, q.x + q.w) - Math.max(p.x, q.x), h = Math.min(p.y + p.h, q.y + q.h) - Math.max(p.y, q.y); if (w > 6 && h > 6) add(`"${p.text}" and "${q.text}" overlap`); })); }});
  for (const [text, fr] of size) { if (text.startsWith('edge ')) continue; const secs = (Math.max(...fr) - Math.min(...fr) + every) / plan.fps, need = Math.min(0.8, 0.35 + 0.12 * text.split(' ').length); if (secs < need) found.set(`"${text}" is on screen for only about ${secs.toFixed(1)} s`, 1); }
  // No spoilers: a name, number or thing may not be on screen before the voice says it. Words that are never said are left to the eye.
  const said = new Map(); for (const l of lines) for (const w of l.words) { const k = norm(w.w); if (k.length > 2 || /\d/.test(k)) if (!said.has(k)) said.set(k, w.s); }
  for (const [text, t] of seen) for (let last = -9, ws = text.split(/[\s/]+/), i = 0; i < ws.length; i++) { const w = ws[i], k = norm(w), s = said.get(k); if (s === undefined || COMMON.has(k)) continue; const phrase = t >= last - 0.4 && s - last < 1.5; last = s; if (t < s - 0.4 && !phrase) found.set(`Spoiler: "${text}" shows at ${t.toFixed(1)} s, but "${w}" is first said at ${s.toFixed(1)} s`, 1); }
  const files = fs.readdirSync(dir).sort(); files.forEach((f, i) => fs.renameSync(path.join(dir, f), path.join(dir, `tmp${String(i).padStart(4, '0')}.jpg`)));
  const cols = 6, st = files.length; spawnSync('ffmpeg', ['-v', 'error', '-y', '-framerate', '1', '-i', path.join(dir, 'tmp%04d.jpg'), '-vf', `scale=320:-2,drawtext=text='%{eif\\:t*${every}/${plan.fps}\\:d}.%{eif\\:mod(t*${every}*10/${plan.fps}\\,10)\\:d}s':fontcolor=yellow:box=1:boxcolor=black:fontsize=15:x=3:y=3,tile=${cols}x${Math.ceil(st / cols)}`, '-frames:v', '1', at('review/storyboard.jpg')], {stdio: 'inherit'});
  const issues = [...found].map(([k, v]) => Array.isArray(v) ? `${k} at ${v[0]}${v.length > 1 ? `-${v[v.length - 1]}` : ''} s` : k);
  fs.writeFileSync(at('review/check.json'), JSON.stringify({checked: new Date().toISOString(), issues}, null, 1));
  done({ok: !issues.length, issues, storyboard: at('review/storyboard.jpg')}, issues.length ? 1 : 0);
}

if (cmd === 'render') {
  // One file per scene. A scene is rendered again only when its code, inputs or neighbours change.
  const cache = path.join(HERE, '.cache', name); fs.mkdirSync(cache, {recursive: true}); fs.mkdirSync(at('out'), {recursive: true});
  const code = createHash('sha1'), add = (d) => fs.readdirSync(d, {withFileTypes: true}).sort((a, b) => a.name < b.name ? -1 : 1).forEach((e) => e.isDirectory() ? add(path.join(d, e.name)) : code.update(fs.readFileSync(path.join(d, e.name))));
  add(path.join(HERE, 'src')); add(path.join(HERE, 'assets')); add(at('scenes')); add(at('bikes')); const codeHash = code.digest('hex');
  // Fast frames get motion blur. `render <name> draft` leaves it out, which takes about half the time.
  const draft = rest.includes('draft'), only = rest.find((r) => r.startsWith('only:'))?.slice(5), blurCode = fs.readFileSync(path.join(HERE, 'python/blur.py')), puppeteerInstance = await openBrowser('chrome', {browserExecutable, logLevel: 'error'}); let blurred = 0;
  const parts = [], made = []; const F = (t) => Math.round(t * plan.fps), t0 = Date.now();
  for (const [i, s] of scenes.entries()) {
    const key = createHash('sha1').update(codeHash + (draft ? 'draft' : blurCode) + JSON.stringify(scenes.slice(Math.max(0, i - 1), i + 2)) + JSON.stringify(bikes) + JSON.stringify(scenes.flatMap((x) => x.camera ?? []).filter((c) => c.at < s.end))).digest('hex').slice(0, 12), file = path.join(cache, `${s.id}-${key}.mp4`);
    parts.push(file); if (fs.existsSync(file) || (only && s.id !== only)) continue;
    const plain = file + '.plain.mp4', first = F(s.start);
    await renderMedia({...common, puppeteerInstance, composition, codec: 'h264', crf: draft ? 17 : 9, x264Preset: 'veryfast', pixelFormat: 'yuv420p', muted: true, imageFormat: 'jpeg', jpegQuality: 92, concurrency: 3, frameRange: [first, Math.min(total, F(s.end)) - 1], outputLocation: plain});
    const jobs = draft ? [] : JSON.parse(execFileSync(PY, [path.join(HERE, 'python/blur.py'), 'find', plain, String(first)], {encoding: 'utf8', maxBuffer: 1 << 26}));
    if (draft) fs.renameSync(plain, file); else {
      const dir = path.join(mine, `blur-${s.id}`), list = path.join(dir, 'moments.json'), times = jobs.flatMap((j) => j.times); fs.mkdirSync(dir, {recursive: true}); fs.writeFileSync(list, JSON.stringify(jobs));
      if (times.length) { const props = {plan, times}, between = await selectComposition({...common, puppeteerInstance, inputProps: props, id: 'Between'});
        await renderFrames({...common, puppeteerInstance, inputProps: props, composition: between, frameRange: [0, times.length - 1], outputDir: null, imageFormat: 'jpeg', jpegQuality: 93, concurrency: 3, onStart: () => {}, onFrameUpdate: () => {}, muted: true, onFrameBuffer: (b, f) => fs.writeFileSync(path.join(dir, `${f}.jpg`), b)}); }
      const m = spawnSync(PY, [path.join(HERE, 'python/blur.py'), 'mix', plain, list, dir, file + '.part.mp4'], {encoding: 'utf8'}); if (m.status) fail(`Motion blur failed in "${s.id}": ${m.stderr.slice(-400)}`);
      fs.renameSync(file + '.part.mp4', file); fs.rmSync(plain); fs.rmSync(dir, {recursive: true}); blurred += jobs.length;
    }
    made.push(s.id); console.error(`${s.id} done, ${Math.round((Date.now() - t0) / 1000)} s`);
  }
  await puppeteerInstance.close({silent: true}); if (only) done({ok: true, scene: parts[scenes.findIndex((s) => s.id === only)], frames_with_motion_blur: blurred, seconds: Math.round((Date.now() - t0) / 1000)});
  for (const f of fs.readdirSync(cache)) if (f.endsWith('.mp4') && !parts.includes(path.join(cache, f))) fs.rmSync(path.join(cache, f));
  // Rebuilt clips the plan no longer uses can always be made again, so they go.
  const kept = new Set(scenes.flatMap((x) => (x.props.shots ?? []).map((y) => path.basename(y.src)))); for (const f of fs.readdirSync(smooth)) if (!kept.has(f)) fs.rmSync(path.join(smooth, f));
  const list = path.join(cache, 'list.txt'); fs.writeFileSync(list, parts.map((p) => `file '${p.replaceAll("'", "'\\''")}'`).join('\n'));
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, ...(plan.audio ? ['-i', at(plan.audio), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k'] : []), '-c:v', 'copy', '-movflags', '+faststart', at('out/video.mp4')], {encoding: 'utf8'});
  if (r.status) fail(`ffmpeg could not join the scenes: ${r.stderr}`);
  done({ok: true, file: at('out/video.mp4'), rendered: made, reused: parts.length - made.length, frames_with_motion_blur: blurred, seconds: Math.round((Date.now() - t0) / 1000)});
}
fail(`Unknown command "${cmd}".`);
