const $ = id => document.getElementById(id);
// All chat text goes in through textContent, so a message can never become markup.
function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...kids.filter(k => k != null));
  return n;
}
const inr = n => '₹' + n.toLocaleString('en-IN');
const day = d => new Date(d + 'T00:00').toLocaleDateString('en-IN', {day: 'numeric', month: 'short'});
const READERS = {
  gemini: {name: 'Gemini', company: 'Google', keys: 'https://aistudio.google.com/apikey'},
  claude: {name: 'Claude', company: 'Anthropic', keys: 'https://platform.claude.com/settings/keys'},
  gpt: {name: 'GPT', company: 'OpenAI', keys: 'https://platform.openai.com/api-keys'},
};
const VERSION = '5';
const OLD = 'Faisla was updated but the old copy is still running. Stop it in the terminal with Ctrl+C, start it again and refresh this page.';
// Keys live only here, in this tab's memory. Refreshing or closing the page forgets them.
const mine = {};
function reader() {
  const id = $('reader').value, r = READERS[id], got = mine[id];
  $('byok').hidden = !r;
  $('ask').hidden = !!got; $('have').hidden = !got;
  if (!r) return $('where').textContent = 'Everything stays on this computer. Rules miss jokes and unusual wording.';
  $('getkey').href = r.keys;
  if (got) {
    $('model').replaceChildren(...got.models.map(m => new Option(m, m, false, m === got.model)));
    $('where').textContent = `Names, phone numbers and emails are replaced before the messages go to ${r.company}. ${r.company} may charge your key.`;
  } else {
    $('where').textContent = `Your ${r.name} key stays in this tab and goes only to ${r.company}. Refresh the page and it is gone.`;
  }
}

let R;
const name = p => R.members[p] || p;
function bubble(c, old) {
  const m = R.messages.find(m => m.id === c.claim.message_id);
  return el('div', {}, el('div', {className: 'bubble' + (old ? ' old' : '')}, el('b', {textContent: m.sender + (old ? ' (earlier)' : '')}), m.text));
}
function say(c) {
  const k = c.claim;
  if (k.kind === 'budget' || k.kind === 'cost') return inr(k.amount);
  if (k.kind === 'want') return 'Yes';
  if (k.kind === 'veto') return 'No';
  const s = k.start && k.end ? (k.start === k.end ? day(k.start) : day(k.start) + ' to ' + day(k.end))
    : k.start ? 'from ' + day(k.start) : 'until ' + day(k.end);
  return k.kind === 'unavailable' ? 'not ' + s : s;
}
function cell(facts, cols, old = []) {
  const td = el('td');
  if (!facts.length) { td.append(el('span', {className: 'none', textContent: 'No answer yet'})); return td; }
  facts.forEach(c => {
    // Repeating or confirming the same answer is not a change.
    const changed = old.filter(o => say(o) !== say(c));
    const b = el('button', {className: 'fact', textContent: say(c)});
    b.setAttribute('aria-expanded', 'false');
    b.onclick = () => {
      const row = td.parentElement, next = row.nextElementSibling;
      const was = b.getAttribute('aria-expanded') === 'true';
      row.querySelectorAll('.fact').forEach(x => x.setAttribute('aria-expanded', 'false'));
      if (next?.dataset.proof) next.remove();
      if (was) return;
      b.setAttribute('aria-expanded', 'true');
      const proof = el('tr', {}, el('td', {colSpan: cols}, bubble(c), ...old.map(o => bubble(o, true))));
      proof.dataset.proof = 1;
      row.after(proof);
    };
    td.append(el('div', {}, b, c.second_hand ? el('span', {className: 'note', textContent: 'Said by someone else'}) : null,
      changed.length ? el('span', {className: 'note', textContent: 'Changed from ' + changed.map(say).join(', ')}) : null));
  });
  return td;
}
const table = (heads, rows) => el('div', {className: 'wrap'}, el('table', {}, el('thead', {}, el('tr', {}, ...heads.map(h => el('th', {textContent: h})))), el('tbody', {}, ...rows)));

function show() {
  const {plan, ledger, rejected, warnings, steps} = R, top = plan.options[0], out = $('out');
  const label = {ready: 'Everyone has agreed', waiting: 'Waiting for answers', blocked: 'Not agreed yet'}[plan.status];
  const line = [top?.name || 'No place yet', plan.window ? day(plan.window.start) + ' to ' + day(plan.window.end) : 'no dates yet', top?.cost ? inr(top.cost) + ' each' : 'cost unknown'].join(', ');
  out.replaceChildren(
    el('section', {className: 'verdict'},
      el('span', {className: 'tag ' + plan.status, textContent: label}),
      el('div', {className: 'plan', textContent: line}),
      plan.problems.length ? el('ul', {}, ...plan.problems.map(p => el('li', {textContent: p}))) : null,
      ...plan.notes.map(n => el('p', {textContent: n})),
      ...warnings.map(w => el('p', {className: 'dim', textContent: w}))),
    el('h2', {textContent: 'What each person said'}),
    table(['Person', 'Budget', 'Dates', top ? top.name + '?' : 'Place'], Object.values(ledger.stands).map(s => {
      const old = k => s.replaced.filter(r => r.claim.kind === k);
      const dates = [s.available, ...s.unavailable].filter(Boolean);
      const view = top && s.options[top.name];
      return el('tr', {}, el('td', {}, el('b', {textContent: name(s.person)})), cell(s.budget ? [s.budget] : [], 4, old('budget')),
        cell(dates, 4, old('available')), cell(view ? [view] : [], 4));
    })));
  if (plan.options.length) out.append(el('h2', {textContent: 'Places'}),
    table(['Place', 'Cost each', 'For', 'Against', 'Over budget for'], plan.options.map(o => el('tr', {},
      el('td', {}, el('b', {textContent: o.name})),
      ledger.costs[o.name] ? cell([ledger.costs[o.name]], 5) : el('td', {textContent: 'Unknown'}),
      ...[o.wants, o.vetoes, o.over_budget].map(l => el('td', {textContent: l.map(name).join(', ') || 'Nobody'}))))));
  const copy = el('button', {textContent: 'Copy message'});
  copy.onclick = async () => { try { await navigator.clipboard.writeText(plan.message); copy.textContent = 'Copied'; } catch { copy.textContent = 'Select the text to copy it'; } };
  out.append(el('h2', {textContent: 'Message for the group'}), el('pre', {textContent: plan.message}), copy,
    el('p', {className: 'dim', textContent: 'Faisla never sends anything.'}));
  if (rejected.length) out.append(el('h2', {textContent: 'Left out because the chat did not support it'}),
    el('ul', {}, ...rejected.map(r => el('li', {textContent: `${name(r.claim.person)}, ${r.claim.kind}: ${r.reason}`}))));
  out.append(el('h2', {textContent: 'How it got here'}), el('ul', {className: 'dim'}, ...steps.map(s => el('li', {textContent: `${s.name}: ${s.detail} (${s.ms} ms)`}))));
}
function fail(t) { $('error').textContent = t; $('error').hidden = !t; }
$('go').onclick = async () => {
  fail('');
  if (!$('chat').value.trim()) return fail('Paste a chat or use the sample first.');
  const id = $('reader').value, got = mine[id];
  if (READERS[id] && !got) { $('key').focus(); return fail(`Add your ${READERS[id].name} key first, or choose the offline rules.`); }
  if (!await current()) return fail(OLD);
  const stop = new AbortController(), began = Date.now();
  const tick = () => { const s = Math.round((Date.now() - began) / 1000); $('go').textContent = s < 2 ? 'Reading…' : `Reading… ${s}s`; };
  $('go').disabled = true; $('stop').hidden = false; $('stop').onclick = () => stop.abort(); tick();
  const timer = setInterval(tick, 1000);
  try {
    const r = await fetch('/api/decide', {method: 'POST', signal: stop.signal, headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({chat: $('chat').value, reader: $('reader').value, key: got?.key || '', model: got?.model || '', nights: +$('nights').value,
        days: +$('days').value, people: +$('people').value || null})});
    const j = await r.json();
    if (!r.ok) throw Error(typeof j.detail === 'string' ? j.detail : 'Check the numbers you entered and the size of the chat.');
    R = j; show();
  } catch (e) { $('out').replaceChildren(); fail(e.name === 'AbortError' ? 'Stopped.' : e.message); }
  clearInterval(timer); $('stop').hidden = true;
  $('go').disabled = false; $('go').textContent = 'Find the decision';
};
$('sample').onclick = async () => { $('chat').value = await (await fetch('/static/sample.txt')).text(); $('people').value = 5; $('go').click(); };
$('file').onchange = async e => { if (e.target.files[0]) $('chat').value = await e.target.files[0].text(); };
$('reader').onchange = () => { fail(''); $('key').value = ''; reader(); };
$('model').onchange = () => { mine[$('reader').value].model = $('model').value; };
$('forget').onclick = () => { delete mine[$('reader').value]; reader(); $('key').focus(); };
$('key').onkeydown = e => { if (e.key === 'Enter') $('use').click(); };
$('use').onclick = async () => {
  const id = $('reader').value, key = $('key').value.trim();
  fail('');
  if (!key) return fail('Paste your key first.');
  $('use').disabled = true; $('use').textContent = 'Checking…';
  try {
    const r = await fetch('/api/models', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({provider: id, key})});
    if (r.status === 404) throw Error(OLD);
    const j = await r.json();
    if (!r.ok) throw Error(j.detail);
    mine[id] = {key, models: j.models, model: j.models[0]};
    $('key').value = '';
  } catch (e) { fail(e.message); }
  $('use').disabled = false; $('use').textContent = 'Use key';
  reader();
};
// Some browsers put typed text and choices back after a refresh or the Back button.
addEventListener('pageshow', e => {
  if (e.persisted) return location.reload();
  $('key').value = ''; $('reader').value = 'rules'; reader();
});
reader();
// An update changes the files, but a server that is already running keeps its old code.
const current = async () => {
  try { return (await (await fetch('/api/status')).json()).version === VERSION; } catch { return true; }
};
current().then(ok => { if (!ok) fail(OLD); });
// Reads the clipboard only when clicked. The browser asks for permission the first time.
$('copied').onclick = async () => {
  let text = '';
  try { text = await navigator.clipboard.readText(); }
  catch { return fail('The browser blocked the clipboard. Click in the box and paste instead.'); }
  if (!/^\[\d{1,2}:\d{2}.*\] .+: /m.test(text)) return fail('No WhatsApp messages are copied. Select several messages in WhatsApp Web and copy them first.');
  $('chat').value = ($('chat').value.trimEnd() + '\n' + text).trimStart();
  $('go').click();
};
// Drop an exported .txt anywhere on the page.
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', async e => {
  e.preventDefault();
  const f = e.dataTransfer.files[0];
  if (f) { $('chat').value = await f.text(); $('go').click(); }
});
