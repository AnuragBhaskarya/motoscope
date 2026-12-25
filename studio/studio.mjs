#!/usr/bin/env node
// node studio.mjs <new|status|voice|plan|sound|stills|joins|check|approved|tune|render> <video name>. Prints one JSON object. See guide.md.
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
if (!cmd || !name) fail('Use: node studio.mjs <new|status|voice|plan|sound|stills|joins|check|approved|tune|render> <video name>');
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
  const H = path.join(ROOT, 'videos/history.json'), last = (fs.existsSync(H) ? JSON.parse(fs.readFileSync(H, 'utf8')) : []).filter((h) => h.name !== name).slice(-4);
  done({ok: true, video: name, already_used: last, done: steps.filter((s) => s[1]).map((s) => s[0]), next: steps.find((s) => !s[1])?.[0] ?? 'nothing, the video is rendered'});
}

const PY = path.join(ROOT, '.venv/bin/python'), SPEECH = path.join(HERE, '.speech/bin/python');
if (cmd === 'voice') {
  // voice <name> <recording.mp3>: shortens awkward silences and writes the time of every word.
  if (!rest[0]) fail('Give the recording: voice <name> <file.mp3>'); if (!fs.existsSync(SPEECH)) fail('The speech tools are not installed. See "Set up" in README.md.');
  const r = spawnSync(SPEECH, ['-W', 'ignore', path.join(HERE, 'python/voice.py'), path.resolve(rest[0]), DIR], {encoding: 'utf8'}); console.log(r.stdout.trim() || JSON.stringify({ok: false, error: r.stderr.slice(-500)})); process.exit(r.status);
}

// ---------- turn plan.json into exact seconds, true numbers and real files ----------
const COMMON = new Set('the and for you your that what with its this from more than but not was has have per'.split(' ')); // words that give nothing away
const ON_STAGE = new Set([...['index', 'data', 'motion', 'stage', 'map'].map((f) => fs.readFileSync(path.join(HERE, `src/templates/${f}.tsx`), 'utf8')).join('\n').matchAll(/const (\w+): Template = \{on: 'stage'/g)].map((m) => m[1]));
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
// Outlined parts of a bike in stage units: middle x, y, width, height.
const partBoxes = (own) => { const u = 600 / (own.points.front_axle[0] - own.points.rear_axle[0]); return Object.fromEntries(Object.entries({engine: own.engine_mask, ...own.part_masks}).filter(([, m]) => m).map(([k, m]) => { const X = m.map((p) => p[0]), Y = m.map((p) => p[1]), a = Math.min(...X), b = Math.max(...X), c = Math.min(...Y), d = Math.max(...Y); return [k, [(a + b) / 2, (c + d) / 2, b - a, d - c].map((n) => Math.round(n * u * 100) / 100)]; })); };
// Some stage scenes find their own camera and light, so the plan need not. Anything written in the plan wins.
scenes.forEach((s, i) => { const next = scenes[i + 1], cut = i === 0 || (s.join && !ON_STAGE.has(scenes[i - 1].template)), first = cut ? {dur: 0, at: cue(s.show - 0.1)} : {};
  if (s.template === 'Parts') { const own = JSON.parse(fs.readFileSync(at(`bikes/${raw.bike}.json`), 'utf8')), all = own.points, boxes = partBoxes(own); for (const p of s.props.parts) if (p.alone && !boxes[p.part]) problems.push(`Scene "${s.id}": "${p.part}" has no outline, so it cannot stand alone. Outlined: ${Object.keys(boxes).join(', ')}. Add it to "part_masks" in bikes/${raw.bike}.json and run prep_bike.py, or leave out "alone".`); else if (p.alone && !fs.existsSync(at(`bikes/${raw.bike}/${p.part === 'engine' ? 'engine' : `part-${p.part}`}.png`))) problems.push(`The part "${p.part}" has no picture yet. Run: studio/python/prep_bike.py videos/${name} ${raw.bike}`); else if (!all[p.part]) problems.push(`Scene "${s.id}": the bike has no point "${p.part}". It has: ${Object.keys(all).join(', ')}.`);
    s.camera ??= [...(cut ? [{focus: 'ground', zoom: 1.2, on: [960, 935], ...first}] : []), ...s.props.parts.map((p) => { const b = p.alone && boxes[p.part]; return b ? {at: cue(p.at - 0.45), focus: [b[0], b[1]], zoom: p.zoom ?? Math.min(1.9, 1200 / b[2]), on: b[2] > 450 ? [960, 730] : p.side === 'left' ? [1260, 600] : [640, 600], dur: 0.95} : ({at: cue(p.at - 0.45), focus: p.part, zoom: p.zoom ?? 1.7, on: p.side === 'left' ? [1240, 590] : [680, 590], dur: 0.95}); })]; s.props.light ??= [{at: cue(s.show - 0.1), bike: 1, room: 0.85, rim: 0.3, dur: cut ? 0 : 0.5}]; }
  if (s.template === 'Suspense') { s.camera ??= [{focus: 'ground', zoom: 1.0, on: [1300, 950], push: 0.018, at: cue(s.show - 0.1), dur: cut ? 0 : 1.1}]; s.props.light ??= [{at: cue(s.show - 0.1), bike: 0.05, room: 0.1, rim: 1, dur: cut ? 0 : 0.5}, {at: s.props.lampAt, bike: 0.2, room: 0.2, rim: 1, dur: 0.4}];
    if (next && ON_STAGE.has(next.template) && !next.props.light) next.props.light = [{at: cue(next.start - 0.05), bike: 1, room: 1, rim: 0.3, dur: 0.35}]; } });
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
  bikes[id] = {id, wheelbase_in: own.wheelbase_in, size: sc(own.size), points: Object.fromEntries(Object.entries(own.points).map(([k, p]) => [k, sc(p)])), parts: partBoxes(own)};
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
// Same channel, different video. Every finished video is noted in videos/history.json, and a plan that repeats one is sent back.
const HISTORY = path.join(ROOT, 'videos/history.json'), past = (fs.existsSync(HISTORY) ? JSON.parse(fs.readFileSync(HISTORY, 'utf8')) : []).filter((h) => h.name !== name), CORE = new Set(['Footage', 'Reveal', 'Engine', 'Measure', 'Parts', 'Suspense', 'BigBehind', 'Bars', 'Curve', 'HonestPart', 'Price', 'PhotoDepth']);
const shape = {name, opening: scenes.slice(0, 3).map((s) => s.template).join(' > '), ending: scenes.slice(-2).map((s) => s.template).join(' > '), signature: [...new Set(scenes.map((s) => s.template))].filter((t) => !CORE.has(t))}, repeats = [];
if (!raw.may_repeat) { for (const h of past.slice(-4)) { if (h.opening === shape.opening) repeats.push(`It opens exactly like "${h.name}" (${h.opening}). Choose another way in.`); if (h.ending === shape.ending) repeats.push(`It ends exactly like "${h.name}" (${h.ending}).`); }
  const last = past.at(-1), both = last ? shape.signature.filter((t) => last.signature.includes(t)) : []; if (both.length > 2) repeats.push(`It uses ${both.length} of the special scenes from the last video: ${both.join(', ')}. Keep two at most and find another way to show the rest.`);
  const often = {}; for (const s of scenes) if (!CORE.has(s.template)) (often[s.template] ??= []).push(s.id); for (const [t, ids] of Object.entries(often)) if (ids.length > 1 && (scenes.at(-1).end < 240 || ids.length > Math.ceil(scenes.at(-1).end / 240))) repeats.push(`The special scene ${t} appears ${ids.length} times: ${ids.join(', ')}.`); }
problems.push(...repeats.map((r) => `Repetition: ${r} ("may_repeat": "reason" in the plan allows it.)`));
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
const {selectComposition, renderFrames, renderMedia, renderStill, openBrowser, ensureBrowser} = await import('@remotion/renderer');
// Every computer is different. `tune` measures what is fastest here and keeps it in .cache/machine.json; until then these are safe guesses.
const MAC = process.platform === 'darwin', GB = os.totalmem() / 2 ** 30, CORES = os.availableParallelism(), MACHINE = path.join(HERE, '.cache/machine.json');
const machine = {gl: MAC ? 'angle' : 'angle-egl', tabs: Math.max(1, Math.min(6, CORES - 1, Math.floor(GB / 2.4))), ...(fs.existsSync(MACHINE) ? JSON.parse(fs.readFileSync(MACHINE, 'utf8')) : {})};
// Linux uses the Chrome that is installed. A Mac, or MOTOSCOPE_BROWSER=download, uses the one Remotion downloads, so an update of Chrome never changes a video.
const wanted = process.env.MOTOSCOPE_BROWSER, browserExecutable = wanted === 'download' ? null : wanted ?? (MAC ? null : ['/usr/bin/google-chrome-stable', '/usr/bin/chromium'].find((p) => fs.existsSync(p)) ?? null);
const chrome = {browserExecutable, logLevel: 'error', ...(browserExecutable ? {} : {chromeMode: 'chrome-for-testing'})}, open = (gl = machine.gl) => openBrowser('chrome', {...chrome, chromiumOptions: gl ? {gl} : {}});
if (!browserExecutable) await ensureBrowser({logLevel: 'error', chromeMode: 'chrome-for-testing'});
if (MAC) spawn('caffeinate', ['-i', '-w', String(process.pid)], {stdio: 'ignore'}).on('error', () => {}); // a Mac must not fall asleep in the middle of a render
/** Free memory in MB. */
const free = () => { if (MAC) { const m = /free percentage:\s*(\d+)/.exec(spawnSync('memory_pressure', ['-Q'], {encoding: 'utf8'}).stdout ?? ''); return m ? GB * 1024 * m[1] / 100 : 4000; }
  const m = fs.existsSync('/proc/meminfo') && /MemAvailable:\s+(\d+)/.exec(fs.readFileSync('/proc/meminfo', 'utf8')); return m ? m[1] / 1024 : 4000; };
const tabsNow = () => { const f = free(); return f < 1800 ? Math.min(2, machine.tabs) : Math.max(1, Math.min(machine.tabs, Math.floor(f / 550))); };
const serveUrl = await bundle({entryPoint: path.join(HERE, 'src/index.tsx'), publicDir: DIR, webpackOverride: (c) => ({...c, resolve: {...c.resolve,
  modules: [path.join(HERE, 'node_modules'), 'node_modules'], alias: {...c.resolve?.alias, '@video': DIR, '@studio': path.join(HERE, 'src')}}})});
const inputProps = {plan, probe: cmd !== 'render'}, common = {serveUrl, inputProps, ...chrome, timeoutInMilliseconds: 90000};
const composition = await selectComposition({...common, id: 'Video'}), total = composition.durationInFrames;

if (cmd === 'tune') {
  // Draws the same pictures in several ways and keeps the fastest. Close other programs first.
  const N = 10, times = Array.from({length: N * 4}, (_, i) => Math.floor((i + 0.5) / (N * 4) * total)), props = {plan: {...plan, audio: undefined}, times, cols: 2, rows: 2}, tried = [];
  const time = async (gl, tabs) => { let b, size = 0; try { b = await open(gl); const c = {...common, puppeteerInstance: b, inputProps: props}, composition = await selectComposition({...c, id: 'Sheet'}), run = () => renderFrames({...c, composition, frameRange: [0, N - 1], outputDir: null, imageFormat: 'jpeg', jpegQuality: 95, concurrency: tabs, onStart: () => {}, onFrameUpdate: () => {}, muted: true, onFrameBuffer: (x) => { size += x.length; }});
      if (!tried.length) await run(); size = 0; const z = Date.now(); await run(); const r = {gl, tabs, ms_per_frame: Math.round((Date.now() - z) / N / 4), kb: Math.round(size / 1024)}; tried.push(r); console.error(JSON.stringify(r)); return r;
    } catch (e) { const r = {gl, tabs, ms_per_frame: 1e9, error: e.message.slice(0, 160)}; tried.push(r); return r; } finally { await b?.close({silent: true}); } };
  let best = await time(MAC ? 'angle' : 'angle-egl', Math.min(3, CORES)); const other = await time(null, best.tabs); if (other.ms_per_frame < best.ms_per_frame * 0.95) best = other;
  if (best.error) fail(`The browser could not draw: ${best.error}`, {tried});
  for (const tabs of [4, 5, 6, 8, 10]) { if (tabs > CORES || tabs * 550 > free()) break; const r = await time(best.gl, tabs); if (r.ms_per_frame < best.ms_per_frame * 0.96) best = r; else if (r.ms_per_frame > best.ms_per_frame * 1.05) break; }
  const odd = tried.filter((r) => r.kb && Math.abs(r.kb / best.kb - 1) > 0.05); // pictures of a different size are not the same pictures
  fs.mkdirSync(path.dirname(MACHINE), {recursive: true}); fs.writeFileSync(MACHINE, JSON.stringify({gl: best.gl, tabs: best.tabs}, null, 1));
  done({ok: true, computer: {system: `${process.platform} ${process.arch}`, cores: CORES, memory_GB: Math.round(GB)}, best, tried, ...(odd.length ? {warning: 'Some settings drew different pictures. Run `approved`.', odd} : {})});
}
if (cmd === 'stills') {
  // Chosen moments only: stills <name> 1.5 8 12.2
  const puppeteerInstance = await open(), files = [], secs = rest.map(Number), queue = [...secs]; fs.mkdirSync(at('review/stills'), {recursive: true});
  const work = async () => { for (let t; (t = queue.shift()) !== undefined;) { const output = at(`review/stills/${t.toFixed(2)}.jpg`); await renderStill({...common, puppeteerInstance, composition, frame: Math.min(total - 1, Math.round(t * plan.fps)), output, imageFormat: 'jpeg', jpegQuality: 88, scale: 1}); files.push(output); } };
  await Promise.all([work(), work(), work()]); await puppeteerInstance.close({silent: true}); done({ok: true, files: files.sort()});
}
if (cmd === 'approved') {
  // Guards the look the user approved: one picture from every scene of an approved video, compared with the saved one. `approved <name> save` keeps the present look, only after the user has approved it.
  const dir = path.join(HERE, 'approved', name), tmp = path.join(mine, 'approved'), save = rest[0] === 'save'; fs.mkdirSync(tmp, {recursive: true}); if (!save && !fs.existsSync(dir)) fail(`There are no approved pictures of "${name}".`); if (save) fs.mkdirSync(dir, {recursive: true});
  const times = scenes.map((s) => Math.round((s.start + 0.7 * (s.end - s.start)) * plan.fps)), props = {plan: {...plan, audio: undefined}, times, cols: 2, rows: 2}, puppeteerInstance = await open();
  await renderFrames({...common, puppeteerInstance, inputProps: props, composition: await selectComposition({...common, puppeteerInstance, inputProps: props, id: 'Sheet'}), frameRange: [0, Math.ceil(times.length / 4) - 1], outputDir: null, imageFormat: 'jpeg', jpegQuality: 92, scale: 1 / 3, concurrency: 2, onStart: () => {}, onFrameUpdate: () => {}, muted: true, onFrameBuffer: (b, f) => fs.writeFileSync(path.join(tmp, `${f}.jpg`), b)});
  await puppeteerInstance.close({silent: true}); const r = spawnSync(PY, [path.join(HERE, 'python/approved.py'), tmp, dir, save ? 'save' : 'compare', at('review/approved.jpg'), ...scenes.map((s) => s.id)], {encoding: 'utf8'}); if (r.status) fail(r.stderr.slice(-400)); const o = JSON.parse(r.stdout); done(o, o.ok ? 0 : 1);
}
if (cmd === 'joins') {
  // Every frame around each change of picture, small. Much faster than a render: joins <name>, or joins <name> 11.4 for one.
  const dir = path.join(HERE, '.cache', `joins-${name}`), F = (t) => Math.round(t * plan.fps); fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  const all = [...new Set(scenes.flatMap((x, i) => [...(i ? [F(x.start)] : []), ...(x.props.shots ?? []).slice(1).map((y) => F(y.at))]))].sort((a, b) => a - b);
  const pick = rest.length ? rest.map((r) => all.find((j) => Math.abs(j / plan.fps - +r) < 0.15) ?? F(+r)) : all, puppeteerInstance = await open();
  for (const j of pick) { const range = [Math.max(0, j - 16), Math.min(total - 1, j + 7)];
    await renderFrames({...common, puppeteerInstance, inputProps: {plan, probe: false}, composition, outputDir: null, imageFormat: 'jpeg', jpegQuality: 85, scale: 0.25, concurrency: 3, frameRange: range, onStart: () => {}, onFrameUpdate: () => {}, muted: true,
      onFrameBuffer: (b, f) => fs.writeFileSync(path.join(dir, `${String(j).padStart(5, '0')}-${f}.jpg`), b)}); }
  await puppeteerInstance.close({silent: true});
  const r = spawnSync(PY, [path.join(HERE, 'python/joins.py'), dir, at('review/joins.jpg'), String(plan.fps), ...pick.map(String)], {encoding: 'utf8'}); if (r.status) fail(r.stderr.slice(-600));
  const o = JSON.parse(r.stdout); done(o, o.ok ? 0 : 1);
}
if (cmd === 'check') {
  // A picture every third of a second, with the position of every text box.
  const every = +(rest[0] ?? 10), dir = at('review/frames'), found = new Map(), size = new Map(), seen = new Map(), sight = new Map(); fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  await renderFrames({...common, composition, outputDir: dir, imageFormat: 'jpeg', jpegQuality: 80, scale: 1 / 3, concurrency: 3, everyNthFrame: every, onStart: () => {}, onFrameUpdate: () => {}, muted: true,
    onBrowserLog: (l) => { if (!l.text.startsWith('PROBE')) { if (l.type === 'error') found.set(l.text, 1); return; } const {f, boxes, bike} = JSON.parse(l.text.slice(5)); sight.set(f, {boxes: boxes.filter((x) => x.o > 0.3 && !x.hidden && !x.off && x.w > 0), bike}); const t = (f / plan.fps).toFixed(1);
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
  spawnSync(PY, [path.join(HERE, 'python/board.py'), dir, String(every / plan.fps), at('review/storyboard.jpg')], {stdio: 'inherit'});
  const issues = [...found].map(([k, v]) => Array.isArray(v) ? `${k} at ${v[0]}${v.length > 1 ? `-${v[v.length - 1]}` : ''} s` : k);
  fs.writeFileSync(at('review/check.json'), JSON.stringify({checked: new Date().toISOString(), issues}, null, 1));
  // Where the eye goes: to what is new and big, else to the bike, else to the middle of the picture. review/eye.jpg draws it.
  fs.writeFileSync(at('review/sight.json'), JSON.stringify({fps: plan.fps, every, scenes: scenes.map((s) => ({id: s.id, template: s.template, start: s.start, end: s.end})), frames: [...sight].sort((a, b) => a[0] - b[0])}));
  const e = spawnSync(PY, [path.join(HERE, 'python/eye.py'), DIR], {encoding: 'utf8'}), eye = e.status ? {error: e.stderr.slice(-300)} : JSON.parse(e.stdout);
  done({ok: !issues.length, issues, eye, storyboard: at('review/storyboard.jpg')}, issues.length ? 1 : 0);
}

if (cmd === 'render') {
  // One file per scene. A scene is rendered again only when its code, inputs or neighbours change.
  const cache = path.join(HERE, '.cache', name); fs.mkdirSync(cache, {recursive: true}); fs.mkdirSync(at('out'), {recursive: true});
  // What a scene depends on: the shared files, plus the file its template is written in and whatever that file imports. Editing one template leaves the others alone.
  const SRC = path.join(HERE, 'src'), text = (f) => fs.readFileSync(f, 'utf8'), files = fs.readdirSync(path.join(SRC, 'templates')).map((f) => path.join(SRC, 'templates', f));
  const follow = (f, got = new Set()) => { if (got.has(f)) return got; got.add(f); if (f.endsWith('templates/index.tsx')) return got; for (const m of text(f).matchAll(/from '(\.[^']+|@studio[^']*)'/g)) { const q = m[1].startsWith('@studio') ? path.join(SRC, m[1].slice(7)) : path.resolve(path.dirname(f), m[1]), hit = [q + '.tsx', q + '.ts', path.join(q, 'index.tsx')].find((x) => fs.existsSync(x)); if (hit && !hit.endsWith('templates/index.tsx')) follow(hit, got); } return got; };
  const own = (t) => files.find((f) => new RegExp(`const ${t}\\b`).test(text(f))) ?? at('scenes/index.tsx'), shared = follow(path.join(SRC, 'Video.tsx')), tree = (d) => fs.readdirSync(d, {recursive: true}).map((f) => path.join(d, f)).filter((f) => fs.statSync(f).isFile());
  const sum = (list) => { const h = createHash('sha1'); for (const f of [...new Set(list)].sort()) h.update(fs.readFileSync(f)); return h.digest('hex'); };
  const base = sum([...shared, path.join(SRC, 'index.tsx'), ...tree(path.join(HERE, 'assets')), ...tree(at('bikes')), path.join(HERE, 'python/blur.py')]), memo = {}, codeOf = (t) => memo[t] ??= sum([...follow(own(t))]), maps = fs.existsSync(at('assets/maps')) ? sum(tree(at('assets/maps'))) : '';
  // Fast frames get motion blur. `render <name> draft` leaves it out.
  const draft = rest.includes('draft'), only = rest.find((r) => r.startsWith('only:'))?.slice(5).split(','), puppeteerInstance = await open(); let blurred = 0;
  const parts = [], made = [], F = (t) => Math.round(t * plan.fps), t0 = Date.now();
  // Clips become pictures, served from here while their scene is drawn.
  const pics = path.join(mine, 'clips'); fs.mkdirSync(pics, {recursive: true}); const {createServer} = await import('node:http');
  const server = createServer((q, r) => { const f = path.join(pics, path.normalize(decodeURIComponent(q.url))); if (!f.startsWith(pics) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, {'content-type': 'image/jpeg', 'access-control-allow-origin': '*', 'cache-control': 'max-age=600'}); fs.createReadStream(f).pipe(r); });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok)); server.unref(); const drawn = {...plan, audio: undefined, frames: `http://127.0.0.1:${server.address().port}`};
  const unpack = async (list) => { const want = new Set(list.flatMap((i) => scenes.slice(Math.max(0, i - 1), i + 2).flatMap((s) => (s.props.shots ?? []).filter((x) => x.src.endsWith('.mp4') && x.show < scenes[i].end + 0.1 && x.until > scenes[i].start - 0.6).map((x) => x.src))));
    for (const d of fs.readdirSync(pics)) if (![...want].some((x) => path.basename(x) === d)) fs.rmSync(path.join(pics, d), {recursive: true});
    const q = [...want].filter((x) => !fs.existsSync(path.join(pics, path.basename(x)))), one = (x) => new Promise((ok) => { const d = path.join(pics, path.basename(x)); fs.mkdirSync(d); spawn('ffmpeg', ['-v', 'error', '-threads', '2', '-i', at(x), '-qmin', '1', '-q:v', '2', path.join(d, '%d.jpg')], {stdio: 'inherit'}).on('close', () => { const n = fs.readdirSync(d).length; if (!n) fail(`The clip ${x} could not be unpacked.`); for (let k = 1; k <= 3; k++) fs.copyFileSync(path.join(d, `${n}.jpg`), path.join(d, `${n + k}.jpg`)); ok(); }); });
    await Promise.all([0, 1].map(async () => { for (let x; (x = q.shift());) await one(x); })); };
  const sheets = async (times, dir) => { fs.mkdirSync(dir, {recursive: true}); if (!times.length) return; const props = {plan: drawn, times, cols: 2, rows: 2}, comp = await selectComposition({...common, puppeteerInstance, inputProps: props, id: 'Sheet'});
    await renderFrames({...common, puppeteerInstance, inputProps: props, composition: comp, frameRange: [0, Math.ceil(times.length / 4) - 1], outputDir: null, imageFormat: 'jpeg', jpegQuality: 95, concurrency: tabsNow(), onStart: () => {}, onFrameUpdate: () => {}, muted: true, onFrameBuffer: (b, f) => fs.writeFileSync(path.join(dir, `${f}.jpg`), b)}); };
  const py = (...a) => new Promise((ok) => { const p = spawn(PY, [path.join(HERE, 'python/blur.py'), ...a.map(String)]); let o = '', e = ''; p.stdout.on('data', (d) => o += d); p.stderr.on('data', (d) => e += d); p.on('close', (c) => c ? fail(`Motion blur failed: ${e.slice(-400)}`) : ok(o)); });
  const lap = process.env.TIMES ? ((z) => (w) => { console.error('   ', w, Date.now() - z, 'ms'); z = Date.now(); })(Date.now()) : () => {};
  const todo = []; for (const [i, s] of scenes.entries()) {
    const near = scenes.slice(Math.max(0, i - 1), i + 2), key = createHash('sha1').update(base + (draft ? 'draft' : '') + near.map((x) => codeOf(x.template)).join() + (near.some((x) => x.props.map) || s.template === 'DotColumns' ? maps : '') + JSON.stringify(near) + JSON.stringify(bikes) + JSON.stringify(scenes.flatMap((x) => x.camera ?? []).filter((c) => c.at < s.end)) + JSON.stringify(scenes.flatMap((x) => [x.props.light ?? [], x.props.sweep ?? []]).flat().filter((c) => (c.at ?? c) < s.end))).digest('hex').slice(0, 12), file = path.join(cache, `${s.id}-${key}.mp4`);
    parts.push(file); if (fs.existsSync(file) || (only && !only.includes(s.id))) continue;
    todo.push({i, s, file, first: F(s.start), n: Math.min(total, F(s.end)) - F(s.start), dir: path.join(mine, `scene-${s.id}`)}); }
  // Scenes are drawn a few at a time, because starting a round costs seconds. While one group is drawn, the group before it is put together.
  const groups = []; for (const x of todo) { const g = groups.at(-1); if (g && g.reduce((n, y) => n + y.n, 0) + x.n <= 420) g.push(x); else groups.push([x]); }
  const all = todo.reduce((n, x) => n + x.n, 0); let mixing = Promise.resolve(), count = 0;
  const cut = async (g, sub, lists) => { const pad = lists.map((l) => [...l, ...Array((4 - l.length % 4) % 4).fill(l.at(-1))]), dir = path.join(mine, `group-${sub}`); await sheets(pad.flat(), dir); let k = 0; g.forEach((x, j) => { const to = path.join(x.dir, sub); fs.mkdirSync(to, {recursive: true}); for (let m = 0; m < pad[j].length / 4; m++) fs.renameSync(path.join(dir, `${k++}.jpg`), path.join(to, `${m}.jpg`)); }); };
  for (const g of groups) {
    await unpack(g.map((x) => x.i)); lap('clips');
    await cut(g, 'plain', g.map((x) => Array.from({length: x.n}, (_, k) => x.first + k))); lap(`${g.reduce((n, x) => n + x.n, 0)} frames`);
    const jobs = draft ? g.map(() => []) : await Promise.all(g.map((x) => py('find', path.join(x.dir, 'plain'), x.n, x.first).then(JSON.parse))); g.forEach((x, j) => { fs.writeFileSync(path.join(x.dir, 'moments.json'), JSON.stringify(jobs[j])); blurred += jobs[j].length; }); lap('find');
    await cut(g, 'between', jobs.map((q) => q.flatMap((j) => j.times))); lap(`${jobs.flat().flatMap((j) => j.times).length} between`);
    await mixing; lap('waited'); // never more than one group behind, so the disk does not fill
    mixing = (async () => { for (const x of g) { await py('mix', x.dir, x.n, plan.fps, x.file + '.part.mp4'); fs.renameSync(x.file + '.part.mp4', x.file); fs.rmSync(x.dir, {recursive: true}); made.push(x.s.id); count += x.n; const sec = (Date.now() - t0) / 1000; console.error(`${x.s.id} done. ${Math.round(100 * count / all)}%, ${Math.round(sec)} s, about ${Math.round(sec / count * (all - count))} s left`); } })();
  }
  await mixing; lap('mix');
  server.close();
  await puppeteerInstance.close({silent: true}); if (only) done({ok: true, scenes: parts.filter((_, i) => only.includes(scenes[i].id)), frames_with_motion_blur: blurred, seconds: Math.round((Date.now() - t0) / 1000)});
  for (const f of fs.readdirSync(cache)) if (f.endsWith('.mp4') && !parts.includes(path.join(cache, f))) fs.rmSync(path.join(cache, f));
  // Rebuilt clips the plan no longer uses can always be made again, so they go.
  const kept = new Set(scenes.flatMap((x) => (x.props.shots ?? []).map((y) => path.basename(y.src)))); for (const f of fs.readdirSync(smooth)) if (!kept.has(f)) fs.rmSync(path.join(smooth, f));
  const list = path.join(cache, 'list.txt'); fs.writeFileSync(list, parts.map((p) => `file '${p.replaceAll("'", "'\\''")}'`).join('\n'));
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, ...(plan.audio ? ['-i', at(plan.audio), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k'] : []), '-c:v', 'copy', '-movflags', '+faststart', at('out/video.mp4')], {encoding: 'utf8'});
  if (r.status) fail(`ffmpeg could not join the scenes: ${r.stderr}`);
  if (!raw.demo) fs.writeFileSync(HISTORY, JSON.stringify([...past, {...shape, ideas: raw.ideas ?? [], seconds: +plan.duration.toFixed(1), date: new Date().toISOString().slice(0, 10)}], null, 1));
  done({ok: true, file: at('out/video.mp4'), rendered: made, reused: parts.length - made.length, frames_with_motion_blur: blurred, seconds: Math.round((Date.now() - t0) / 1000)});
}
fail(`Unknown command "${cmd}".`);
