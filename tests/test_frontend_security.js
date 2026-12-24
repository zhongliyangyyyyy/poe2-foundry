// Optional frontend regression test: node tests/test_frontend_security.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const source = fs.readFileSync(path.join(__dirname, '../web_ui.html'), 'utf8');
function section(start, end) {
  const first = source.indexOf(start);
  const last = source.indexOf(end, first + start.length);
  assert(first >= 0 && last > first);
  return source.slice(first, last);
}

const renderMarkdown = new Function(
  section('function escHtml(', 'function renderModelSelect(') +
  section('function linkifyEntitiesInHtml(', 'function appendMessage(') +
  '\nreturn renderMarkdown;'
)();

const hostile = renderMarkdown('![test" onerror="window.audit=1](/unique-images/fixture.webp)', [], [], [], []);
assert(hostile.includes('alt="test&quot; onerror=&quot;window.audit=1"'));
assert(!hostile.includes('onerror="window.audit=1"'), 'The model must not create an executable event attribute');
assert(!renderMarkdown('![external](https://foreign.invalid/a.png)', [], [], [], []).includes('<img'));
assert(!renderMarkdown('![traversal](/unique-images/../fixture.webp)', [], [], [], []).includes('<img'));
assert(renderMarkdown('<script>window.audit=2</script>', [], [], [], []).includes('&lt;script&gt;'));

const state = new Function(
  `const providerKeys = new Map();
   let ACTIVE_PROVIDER = 'custom', activeKeyUrl = '';
   const elUrl = { value: 'https://provider.example/v1' }, elKey = {value: ''};
   const getProvider = () => null;` +
  section('function normalizeUrl(', 'function loadCustomProviders(') +
  section('function providerUrl(', 'function activeProviderInfo(') +
  '\nreturn {elUrl, elKey, loadActiveKey, storeActiveKey, apiKeyForRequest, keyFor};'
)();
state.loadActiveKey();
state.elKey.value = 'fixture-only-secret';
state.storeActiveKey();
assert.equal(state.apiKeyForRequest(), 'fixture-only-secret');
state.elUrl.value = 'https://different.example/v1';
assert.equal(state.apiKeyForRequest(), '');
state.storeActiveKey();
assert.equal(state.keyFor('custom', 'https://different.example/v1'), '');
state.loadActiveKey();
assert.equal(state.elKey.value, '');
state.elUrl.value = 'https://provider.example/V1';
assert.equal(state.keyFor('custom'), '', 'Provider path casing is part of the binding');
state.elUrl.value = 'https://provider.example/v1/';
state.loadActiveKey();
assert.equal(state.apiKeyForRequest(), 'fixture-only-secret');

const stored = new Map([
  ['poe2_provider_keys', '{"custom":"fixture-only-secret"}'],
  ['poe2_api_key', 'fixture-only-secret'],
  ['p2f.vision.old', '{"apiKey":"fixture-only-secret","model":"mock"}'],
]);
const localStorage = Object.fromEntries(stored);
Object.defineProperties(localStorage, {
  removeItem: {value: name => delete localStorage[name]},
  getItem: {value: name => localStorage[name]},
  setItem: {value: (name, value) => { localStorage[name] = value; }},
});
new Function('localStorage', section('function clearLegacyCredentials(', 'function providerUrl('))(localStorage);
assert.equal(localStorage.poe2_api_key, undefined);
assert.equal(localStorage.poe2_provider_keys, undefined);
assert.deepEqual(JSON.parse(localStorage['p2f.vision.old']), {model:'mock'});
console.log('Frontend credential isolation, legacy cleanup and Markdown escaping tests passed.');
