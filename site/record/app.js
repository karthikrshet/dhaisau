import { FORM, NOT_REVIEWED, REGIONS, REVIEWED, WORDS } from './words.js';
import { RATE, problem, wav, zip } from './sound.js';

const CONTACT = 'kartikrshet@gmail.com';
const main = document.getElementById('main');
const query = new URLSearchParams(location.search);
let ui = WORDS[query.get('ui')] ? query.get('ui') : 'en';
let step = consent;
let redraw = true;
const state = { answers: {}, prompts: [], at: 0, clips: new Map(), code: code() };

/** Make an element. Text is always set as text, never as HTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key in node && key !== 'list') node[key] = value; else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null));
  return node;
}

function code() {
  const letters = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // 32 letters, none that look alike
  return [...crypto.getRandomValues(new Uint8Array(8))].map((n) => letters[n % 32]).join('');
}

function show(...nodes) {
  main.replaceChildren(el('div', { className: 'wrap' }, ...nodes.filter((n) => n !== null)));
  document.documentElement.lang = ui;
  for (const b of document.querySelectorAll('#tongues button')) b.setAttribute('aria-pressed', String(b.dataset.ui === ui));
}

for (const b of document.querySelectorAll('#tongues button')) {
  b.onclick = () => { if (redraw) { ui = b.dataset.ui; step(); } };
}

function consent() {
  const t = WORDS[ui], had = state.answers;
  const tick = (name, text, required) => el('label', { className: 'tick' },
    el('input', { type: 'checkbox', name, required, checked: had[name] === true }), el('span', {}, text));
  const pick = (name, label, options, start) => el('label', { className: 'field' }, el('span', {}, label),
    el('select', { name, required: true }, el('option', { value: '' }, ''), ...options.map(([value, text]) =>
      el('option', { value, selected: (had[name] ?? start) === value }, text))));
  const known = ['hi', 'kn'].includes(query.get('lang')) ? query.get('lang') : ({ hi: 'hi', kn: 'kn' })[ui];
  const form = el('form', {},
    el('fieldset', {}, tick('adult', t.must[0], true), tick('record', t.must[1], true)),
    el('fieldset', { className: 'soft' }, el('p', {}, t.mayTitle), ...Object.entries(t.may).map(([k, text]) => tick(k, text, false))),
    el('h2', {}, t.about),
    el('div', { className: 'grid' },
      pick('language', t.language, [['hi', 'हिन्दी'], ['kn', 'ಕನ್ನಡ']], known),
      pick('region', t.region, REGIONS.map((r) => [r, r])),
      pick('age', t.age, ['18-25', '26-40', '41-60', '61+'].map((a) => [a, a])),
      pick('place', t.place, Object.entries(t.places))),
    el('button', { className: 'big', type: 'submit' }, t.begin));
  form.onchange = () => { state.answers = read(form); };
  form.onsubmit = (event) => { event.preventDefault(); state.answers = read(form); start(form.querySelector('button')); };
  show(el('h1', {}, t.title), el('p', { className: 'lead' }, t.lead),
    REVIEWED[ui] ? null : el('div', { className: 'note' }, el('p', {}, NOT_REVIEWED[ui]), el('p', { lang: 'en' }, 'This translation has not been checked by a native speaker yet. Where it differs, the English text counts.')),
    el('dl', { className: 'facts' }, ...t.facts.flatMap(([a, b]) => [el('dt', {}, a), el('dd', {}, b)]),
      el('dt', {}, t.contact), el('dd', {}, el('a', { href: `mailto:${CONTACT}` }, CONTACT))), form);
}

const read = (form) => Object.fromEntries([...form.elements].filter((i) => i.name).map((i) => [i.name, i.type === 'checkbox' ? i.checked : i.value]));

let recorder = null, stream = null;

async function start(button) {
  const t = WORDS[ui];
  button.disabled = true;
  button.textContent = t.wait;
  const language = state.answers.language;
  // Without a number in the link, pick a sheet at random. A link such as ?lang=kn&sheet=7 gives everyone a different one.
  const wanted = Number(query.get('sheet'));
  state.seed = Number.isInteger(wanted) && wanted > 0 ? wanted : 1 + crypto.getRandomValues(new Uint8Array(1))[0] % 60;
  try {
    const reply = await fetch(`sheets/${language}-${state.seed}.json`);
    if (!reply.ok) throw new Error('sheet');
    state.prompts = await reply.json();
  } catch { return stuck(t.sheet, button, t.begin); }
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: true } });
  } catch { return stuck(t.mic, button, t.begin); }
  window.onbeforeunload = (event) => { if (state.clips.size && !state.saved) event.preventDefault(); };
  step = reading;
  reading();
}

function stuck(text, button, label) {
  button.disabled = false;
  button.textContent = label;
  document.querySelector('.alert')?.remove();
  button.before(el('p', { className: 'alert', role: 'alert' }, text));
}

function reading(message = null) {
  const t = WORDS[ui], prompt = state.prompts[state.at], clip = state.clips.get(prompt.id);
  const go = el('button', { className: 'dot', type: 'button', id: 'go' }, clip ? t.again : t.record);
  const next = el('button', { className: clip ? 'big' : 'quiet', type: 'button', id: 'next' }, clip ? t.next : t.skip);
  go.onclick = () => (recorder ? recorder.stop() : record(prompt, go, next));
  next.onclick = () => {
    state.at++;
    if (state.at < state.prompts.length) reading(); else { step = finish; finish(); }
  };
  show(el('div', { className: 'progress' }, el('progress', { max: state.prompts.length, value: state.at }),
    el('span', {}, `${state.at + 1} ${t.of} ${state.prompts.length}`)),
  el('p', { className: 'hint' }, t.say), el('p', { className: 'prompt', lang: state.answers.language }, prompt.text),
  message && el('p', { className: 'alert', role: 'alert' }, message),
  clip ? el('audio', { controls: true, src: clip.url }) : null,
  el('div', { className: 'controls' }, go, next), el('p', { className: 'hint' }, t.leave));
  (clip ? next : go).focus();
}

function record(prompt, go, next) {
  const t = WORDS[ui], pieces = [];
  redraw = false;
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (event) => pieces.push(event.data);
  recorder.onstop = async () => {
    recorder = null;
    go.disabled = true;
    go.textContent = t.wait;
    let trouble = 'short';
    try {
      const samples = await plain(new Blob(pieces, { type: pieces[0]?.type }));
      trouble = problem(samples);
      if (!trouble) {
        const data = wav(samples), old = state.clips.get(prompt.id);
        if (old) URL.revokeObjectURL(old.url);
        state.clips.set(prompt.id, { data, url: URL.createObjectURL(new Blob([data], { type: 'audio/wav' })) });
      }
    } catch { /* nothing usable was recorded: ask for it again */ }
    redraw = true;
    reading(trouble && t[trouble]);
  };
  recorder.start();
  setTimeout(() => recorder?.stop(), 20_000);
  go.textContent = t.stop;
  go.classList.add('live');
  next.disabled = true;
}

/** Any recording the browser makes, as 16 kHz mono samples. */
async function plain(blob) {
  const context = new OfflineAudioContext(1, 1, RATE);
  const sound = await context.decodeAudioData(await blob.arrayBuffer());
  const mix = new OfflineAudioContext(1, Math.max(1, Math.round(sound.duration * RATE)), RATE);
  const source = mix.createBufferSource();
  source.buffer = sound;
  source.connect(mix.destination);
  source.start();
  return (await mix.startRendering()).getChannelData(0);
}

function finish() {
  stream?.getTracks().forEach((track) => track.stop());
  const t = WORDS[ui], a = state.answers;
  if (!state.clips.size) return show(el('h1', {}, t.doneTitle), el('p', { className: 'lead' }, t.none));
  const clips = [...state.clips].map(([prompt, clip], n) => ({ prompt, file: `${String(n + 1).padStart(3, '0')}.wav`, data: clip.data }));
  const session = {
    format: 1,
    sheet: { language: a.language, seed: state.seed, size: state.prompts.length },
    speaker: { code: state.code, language: a.language, region: a.region, age: a.age, place: a.place },
    consent: { form: FORM, shown: ui, adult: a.adult, record: a.record, publish: a.publish, services: a.services, train: a.train, date: new Date().toISOString().slice(0, 10) },
    clips: clips.map(({ prompt, file }) => ({ prompt, file })),
  };
  const pack = zip([['session.json', new TextEncoder().encode(JSON.stringify(session, null, 1))], ...clips.map((c) => [c.file, c.data])]);
  const file = new File([pack], `dhaisau-${state.code}.zip`, { type: 'application/zip' });
  const save = el('a', { className: 'big', href: URL.createObjectURL(file), download: file.name, id: 'save', onclick: () => { state.saved = true; } }, t.save);
  const share = navigator.canShare?.({ files: [file] })
    ? el('button', { className: 'quiet', type: 'button', onclick: () => navigator.share({ files: [file] }).then(() => { state.saved = true; }, () => {}) }, t.share) : null;
  show(el('h1', {}, t.doneTitle), el('p', { className: 'lead' }, t.done), el('p', { className: 'code' }, state.code),
    el('p', {}, t.send), el('div', { className: 'controls' }, save, share),
    el('p', { className: 'hint' }, `${t.contact}: ${CONTACT}`));
}

consent();
