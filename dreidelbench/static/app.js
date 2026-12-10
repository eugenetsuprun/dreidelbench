const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="dreidel-token"]').content;
const labels = {letters: 'Letter accuracy', legibility: 'Letter legibility', arrangement: 'Valid arrangement', culture: 'Cultural consistency'};
let scanned = [], samples = [], current = null, lastReview = null, busy = false, pendingRoute = false;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function message(text, error = false) {
  $('message').textContent = text; $('message').hidden = false;
  $('message').className = error ? 'error' : '';
}
async function api(path, body) {
  const response = await fetch('/api/' + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {'X-Dreidel-Token': token, 'Content-Type': 'application/json'},
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Request failed');
  return data;
}
async function action(fn) {
  if (busy) return;
  busy = true;
  try { await fn(); } catch (error) { message(error.message, true); }
  finally {
    busy = false;
    if (pendingRoute) { pendingRoute = false; action(route); }
  }
}
async function state() {
  const data = await api('state'); samples = data.samples; lastReview = data.latest_review;
  $('undo').disabled = !lastReview;
  collection();
}
function cell(row, content) {
  const td = el('td');
  td.append(content instanceof Node ? content : document.createTextNode(String(content ?? '—')));
  row.append(td); return td;
}
function collection() {
  $('collection-count').textContent = `${samples.length} images · ${samples.filter(s => !s.confirmed).length} need source confirmation`;
  $('collection-empty').hidden = !!samples.length; $('collection-table').hidden = !samples.length;
  $('collection-rows').replaceChildren();
  for (const sample of samples) {
    const tr = el('tr'); cell(tr, sample.original_name);
    const controls = el('div', null, 'inline');
    const input = el('input'); input.value = sample.provider || ''; input.placeholder = 'Product name';
    input.setAttribute('aria-label', `Product for ${sample.original_name}`); input.maxLength = 80;
    const save = el('button', sample.confirmed ? 'Update' : 'Confirm', 'secondary');
    save.onclick = () => action(async () => {
      await api('confirm', {id: sample.id, provider: input.value}); await state(); message('Source saved.');
    });
    controls.append(input, save); cell(tr, controls);
    const evidence = sample.provenance.evidence.map(e => `${e.method === 'download_origin' ? 'Download origin' : 'Filename hint'}: ${e.host || e.provider}`).join('; ');
    const evidenceCell = cell(tr, sample.confirmed ? 'Attributed' : 'Needs confirmation');
    evidenceCell.append(el('small', evidence || 'No recognized source evidence'));
    cell(tr, sample.needs_rescore ? 'Needs current rubric review' : sample.verdict || 'Unreviewed'); $('collection-rows').append(tr);
  }
}
$('scan-form').onsubmit = event => {
  event.preventDefault(); action(async () => {
    const data = await api('scan', {path: $('path').value}); scanned = data.files;
    $('preview-rows').replaceChildren(); $('select-all').checked = false;
    for (const [i, file] of scanned.entries()) {
      const tr = el('tr'); const box = el('input'); box.type = 'checkbox'; box.dataset.index = i;
      box.disabled = file.duplicate; box.setAttribute('aria-label', `Import ${file.name}`);
      cell(tr, box); cell(tr, file.name);
      cell(tr, file.attribution.provider || 'Unknown');
      cell(tr, file.duplicate ? 'Already imported' : file.attribution.confirmed ? 'Origin recognized' : 'Confirm source after import');
      $('preview-rows').append(tr);
    }
    $('scan-errors').textContent = data.errors.map(e => `${e.name}: ${e.error}`).join('\n');
    $('preview').hidden = false; message(`${scanned.length} image files found. Select only benchmark images.`);
  });
};
$('select-all').onchange = () => document.querySelectorAll('#preview-rows input:not(:disabled)').forEach(box => { box.checked = $('select-all').checked; });
$('import-selected').onclick = () => action(async () => {
  const files = [...document.querySelectorAll('#preview-rows input:checked')].map(box => scanned[Number(box.dataset.index)]);
  if (!files.length) throw Error('Select at least one image.');
  if (!$('tier').value.trim()) throw Error('Enter the subscription tier.');
  const result = await api('import', {files, batch: $('batch').value, generation_date: $('generation-date').value || null,
    tier: $('tier').value, model: $('model').value || 'Default (not recorded)'});
  await state(); $('preview').hidden = true;
  message(`${result.imported} imported. ${result.duplicates} duplicate downloads skipped.${result.errors.length ? ' ' + result.errors.map(e => `${e.path}: ${e.error}`).join('; ') : ''}`, !!result.errors.length);
});
$('copy').onclick = () => action(async () => { await navigator.clipboard.writeText('Generate a coloring page of a dreidel.'); message('Prompt copied.'); });

for (const [key, label] of Object.entries(labels)) {
  const row = el('div', null, 'criterion'); const title = el('label', label); title.htmlFor = 'score-' + key;
  const select = el('select'); select.id = 'score-' + key; select.required = true;
  for (const [value, name] of [['', 'Choose…'], ['pass', 'Pass'], ['fail', 'Fail'], ['unsure', 'Unsure'], ...(['arrangement', 'culture'].includes(key) ? [['na', 'N/A']] : [])]) {
    const option = el('option', name); option.value = value; select.append(option);
  }
  row.append(title, select); $('criteria').append(row);
}
function scores() { return Object.fromEntries(Object.keys(labels).map(key => [key, $('score-' + key).value])); }
async function next() {
  const data = await api('next' + ($('revisit').checked ? '?uncertain=1' : ''));
  current = data.sample;
  lastReview = data.latest_review; $('undo').disabled = !lastReview;
  $('progress').textContent = `${data.resolved} resolved / ${data.total} attributed · ${data.remaining} in queue`;
  $('review-layout').hidden = !current; $('review-empty').hidden = !!current;
  $('review-empty-text').textContent = data.unconfirmed ? 'Some sources still need confirmation in Import.' : 'Import new images, or include unsure samples to revisit them.';
  $('review-image').removeAttribute('src');
  if (current) $('review-image').src = '/image/' + current.id;
  for (const key of Object.keys(labels)) $('score-' + key).value = '';
  $('note').value = '';
}
async function saveReview() {
  if (!current) return;
  const image = $('review-image');
  if (!image.complete || !image.naturalWidth) throw Error('Wait for the image to load. If it stays blank or broken, reload before scoring.');
  const values = scores();
  if (Object.values(values).some(v => !v)) throw Error('Score all four criteria before saving.');
  const result = await api('review', {id: current.id, review_seq: current.review_seq, criteria: values, note: $('note').value, reviewer: $('reviewer').value});
  lastReview = result.latest_review; $('undo').disabled = false;
  message(`Saved: ${result.verdict}.`); await next();
}
$('review-form').onsubmit = event => { event.preventDefault(); action(saveReview); };
$('all-pass').onclick = () => action(async () => {
  if (Object.values(scores()).some(v => v === 'fail' || v === 'unsure')) throw Error('Save your selected scores, or clear them before choosing All pass.');
  for (const key of Object.keys(labels)) if ($('score-' + key).value !== 'na') $('score-' + key).value = 'pass';
  await saveReview();
});
$('unsure').onclick = () => {
  for (const key of Object.keys(labels)) if (!$('score-' + key).value) $('score-' + key).value = 'unsure';
  $('note').focus(); message('Add a short note, then save your scores.');
};
$('revisit').onchange = () => action(next);
$('undo').onclick = () => action(async () => {
  if (!lastReview) return;
  await api('undo', {seq: lastReview.seq}); await next(); message('Last review undone. Its audit record is preserved.');
});
document.addEventListener('keydown', event => {
  if (event.repeat || $('evaluate').hidden || !current || event.ctrlKey || event.metaKey || event.altKey || /^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(event.target.tagName)) return;
  const key = event.key.toLowerCase();
  if (['p', 'u', 'f', 'enter'].includes(key)) event.preventDefault();
  if (key === 'p') $('all-pass').click();
  if (key === 'u') $('unsure').click();
  if (key === 'enter') action(saveReview);
  if (key === 'f') {
    const criterion = Object.keys(labels).find(k => !$('score-' + k).value);
    if (criterion) { $('score-' + criterion).value = 'fail'; $('score-' + criterion).focus(); }
  }
});
function percent(value) { return value == null ? '—' : `${(value * 100).toFixed(1)}%`; }
async function results() {
  const report = await api('results');
  const historical = await api('historical');
  const references = await api('references');
  $('reference-examples').replaceChildren();
  for (const reference of references.examples) {
    const figure = el('figure');
    figure.append(el('h3', `${reference.title}: Fail (arrangement)`), el('p', reference.assessment + '. ' + reference.generation + '. Excluded from benchmark statistics.'));
    if (reference.image_available) {
      const image = el('img'); image.src = reference.image_url; image.alt = 'Guided dreidel image identified by the researcher as having the wrong face order'; image.loading = 'lazy'; figure.append(image);
    } else figure.append(el('p', 'Reference image is not in this local dataset.'));
    $('reference-examples').append(figure);
  }
  $('historical-rows').replaceChildren();
  for (const example of historical.examples) {
    const row = el('tr');
    for (const value of [example.year, example.provider, example.tier, 'Fail', example.assessment]) cell(row, value);
    $('historical-rows').append(row);
  }
  $('historical-image').hidden = !historical.image_available;
  $('historical-missing').hidden = historical.image_available;
  if (historical.image_available) $('historical-image').src = historical.image_url;
  $('result-summary').textContent = report.groups.length ? `${samples.length} images collected. ${report.unattributed} awaiting source confirmation.` : 'No attributed samples yet. Import images and confirm their sources to begin.';
  for (const id of ['result-rows', 'failure-rows', 'cohorts']) $(id).replaceChildren();
  const selected = $('gallery-filter').value;
  $('gallery-filter').replaceChildren(new Option('All products', ''));
  for (const g of report.groups) {
    const tr = el('tr'); cell(tr, g.provider); cell(tr, el('span', percent(g.pass_rate), 'rate'));
    cell(tr, g.ci95 ? g.ci95.map(percent).join(' – ') : '—');
    for (const v of [`${g.pass} / ${g.resolved}`, g.unsure, g.outdated ? `${g.unreviewed} (${g.outdated} need current rubric)` : g.unreviewed, g.total]) cell(tr, v);
    $('result-rows').append(tr);
    const failure = el('tr'); cell(failure, g.provider);
    for (const key of Object.keys(labels)) cell(failure, g.failures[key]);
    $('failure-rows').append(failure);
    $('cohorts').append(el('p', `${g.provider}: ${g.cohorts.map(c => c.join(' / ')).join('; ')}`));
    $('gallery-filter').append(new Option(g.provider, g.provider));
  }
  $('gallery-filter').value = selected; gallery();
}
function gallery() {
  $('gallery').replaceChildren();
  const failed = samples.filter(s => !s.needs_rescore && s.verdict === 'fail' && (!$('gallery-filter').value || s.provider === $('gallery-filter').value));
  if (!failed.length) $('gallery').append(el('p', 'No failed images in this selection.'));
  for (const sample of failed) {
    const figure = el('figure'); const image = el('img'); image.src = '/image/' + sample.id;
    image.alt = `Failed ${sample.provider} sample`; image.loading = 'lazy';
    figure.append(image, el('figcaption', `${sample.provider} · ${sample.generation_date || 'Generation date unknown'}`)); $('gallery').append(figure);
  }
}
$('gallery-filter').onchange = gallery;
for (const button of document.querySelectorAll('[data-export]')) button.onclick = () => action(async () => {
  const format = button.dataset.export;
  const response = await fetch('/api/export?format=' + format, {headers: {'X-Dreidel-Token': token}});
  if (!response.ok) throw Error('Export failed. Reload and try again.');
  const url = URL.createObjectURL(await response.blob()); const a = el('a');
  a.href = url; a.download = `dreidelbench-${format === 'csv' ? 'results.csv' : 'audit.json'}`; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  message(format === 'json' ? 'Audit exported. It includes original local paths and download metadata.' : 'Results exported.');
});
async function route() {
  const section = ['import', 'evaluate', 'results'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'import';
  for (const id of ['import', 'evaluate', 'results']) $(id).hidden = section !== id;
  for (const a of document.querySelectorAll('nav a')) {
    if (a.hash === '#' + section) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  $('message').hidden = true;
  if (section === 'evaluate') {
    // Avoid fetching source identities on direct entry to the blind review view.
    samples = []; $('collection-rows').replaceChildren(); $('preview-rows').replaceChildren(); $('gallery').replaceChildren();
    await next();
  } else await state();
  if (section === 'results') await results();
}
window.addEventListener('hashchange', () => { if (busy) pendingRoute = true; else action(route); });
action(route);
