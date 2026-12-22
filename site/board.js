const KINDS = ['right', 'unclear', 'missed', 'wrong'];
const LANGUAGES = { hi: 'Hindi', kn: 'Kannada' };
const GROUPS = { plain: 'plain numbers', fraction: 'fraction words', close: 'sound-alikes', mixed: 'mixed with English' };
const place = document.getElementById('results');
const percent = (part, all) => `${Math.round((100 * part) / all)}%`;

function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

function row(tag, cells) {
  return el('tr', '', ...cells.map((c, n) => { const cell = el(tag, '', c); if (tag === 'th' || n === 0) cell.scope = tag === 'th' ? 'col' : 'row'; return cell; }));
}

function model(m) {
  const stack = el('div', 'stack');
  stack.setAttribute('role', 'img');
  stack.setAttribute('aria-label', KINDS.map((k) => `${k} ${percent(m[k], m.clips)}`).join(', '));
  for (const kind of KINDS) {
    if (!m[kind]) continue;
    const part = el('i', kind);
    part.style.flex = m[kind];
    part.title = `${kind}: ${m[kind]} of ${m.clips} (${percent(m[kind], m.clips)})`;
    stack.append(part);
  }
  const box = el('section', 'model', el('h3', '', m.name, el('span', '', `${m.clips} recordings, ${m.speakers} ${m.speakers === 1 ? 'voice' : 'voices'}`)), stack);
  const legend = el('ul', 'legend', ...KINDS.map((k) => el('li', k, `${k} ${percent(m[k], m.clips)}`)));
  if (m.right_range) {
    const [a, b] = m.right_range;
    const span = el('div', 'span');
    span.style.cssText = `--a:${a * 100}%;--b:${b * 100}%`;
    box.append(span, legend, el('p', 'hint', `Right: ${percent(m.right, m.clips)}, and between ${percent(a, 1)} and ${percent(b, 1)} if other people had spoken.`));
  } else box.append(legend, el('p', 'hint', `Right: ${percent(m.right, m.clips)}. Too few voices to give a margin.`));
  const table = el('table', '', el('thead', '', row('th', ['', ...KINDS])), el('tbody', '', ...m.parts.map((p) =>
    row('td', [`${LANGUAGES[p.language]}, ${GROUPS[p.group]}`, ...KINDS.map((k) => `${p[k]} of ${p.clips}`)]))));
  box.append(el('details', '', el('summary', '', 'By language and kind of amount'), el('div', 'scroll', table)));
  return box;
}

function mistake(m) {
  const sound = document.createElement('audio');
  sound.controls = true; sound.preload = 'none'; sound.src = `audio/${m.clip}.wav`;
  const said = el('p', '', `“${m.said}” is ₹${m.expected.toLocaleString('en-IN')}. ${m.name} wrote “${m.transcript}”, which is ₹${Number(m.heard).toLocaleString('en-IN')}.`);
  return el('div', 'model', said, sound);
}

function draw(board) {
  const parts = board.models.map(model);
  if (board.synthetic) parts.unshift(el('div', 'note', el('p', '', el('b', '', 'Practice run with a computer voice. This is not a result.')), el('p', '', 'It shows how the board works. A robot voice says nothing about how these models hear people, so their names are left out.')));
  else if (board.preview) parts.unshift(el('div', 'note', el('p', '', el('b', '', `Early preview: ${board.speakers} voices.`)), el('p', '', 'Too small to compare companies. Models are listed by name, not by rank.')));
  if (board.mistakes.length && !board.synthetic) parts.push(el('details', '', el('summary', '', `Hear the ${board.mistakes.length} wrong amounts`), ...board.mistakes.map(mistake)));
  place.replaceChildren(...parts);
}

async function load(name) {
  const reply = await fetch(name);
  if (!reply.ok) throw new Error(name);
  return reply.json();
}

try { draw(await load('board.json')); } catch {
  const button = el('button', 'quiet', 'Show a practice run');
  button.type = 'button';
  button.onclick = async () => draw(await load('practice.json'));
  place.replaceChildren(el('div', 'note', el('p', '', el('b', '', 'No results yet.')), el('p', '', 'The test is built. It needs recordings from real people before any model can be judged.')), el('div', 'controls', button));
}
