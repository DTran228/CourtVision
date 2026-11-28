// Run real screen/navigation source with simulated native surfaces and transport.
// This verifies presentation and lifecycle, not native playback or AI accuracy.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

function mount(file, extra = {}, initialProps = {}) {
  const states = [], dependencies = [], cleanups = [], requests = [], media = [];
  let index = 0, effectIndex = 0, pending = [], tree, props = initialProps;
  const player = { currentTime: 0, play() { this.played = true; },
    replaceAsync: async value => { media.push(value); }, addListener: () => ({ remove() {} }) };
  const jsx = (type, props) => ({ type, props });
  const modules = {
    react: {
      useState(value) { const i = index++; if (!(i in states)) states[i] = value;
        return [states[i], value => { states[i] = typeof value === 'function' ? value(states[i]) : value; }]; },
      useEffect(fn, deps) { const i = effectIndex++;
        if (!dependencies[i] || deps.some((v, j) => v !== dependencies[i][j])) {
          dependencies[i] = deps; pending.push(() => { cleanups[i]?.(); cleanups[i] = fn(); });
        }
      },
    },
    'react/jsx-runtime': { jsx, jsxs: jsx },
    'react-native': { ...Object.fromEntries(['ActivityIndicator', 'Button', 'FlatList', 'Text', 'View'].map(n => [n, n])), StyleSheet: { create: v => v } },
    'expo-video': { useVideoPlayer: () => player, VideoView: 'VideoView' },
    '../api': { auth: c => ({ Authorization: `Bearer ${c.token}` }), base: c => c.url,
      request: (connection, url, options) => new Promise((resolve, reject) => requests.push({ connection, url, options, resolve, reject })) },
    ...extra,
  };
  const mod = { exports: {} };
  const compiled = ts.transpileModule(fs.readFileSync(path.join(__dirname, file), 'utf8'), {
    compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS },
  }).outputText;
  vm.runInNewContext(compiled, { require: name => { assert(name in modules, name); return modules[name]; }, module: mod, exports: mod.exports, process: { env: {} } });
  function render(next = props) { props = next; index = effectIndex = 0; tree = mod.exports.default(props);
    const effects = pending; pending = []; effects.forEach(fn => fn()); return tree; }
  function nodes(value) {
    if (Array.isArray(value)) return value.flatMap(nodes);
    if (!value || typeof value !== 'object') return [];
    return [value, ...nodes(value.props?.children), ...nodes(value.props?.ListHeaderComponent),
      ...nodes(value.props?.ListEmptyComponent), ...nodes(value.props?.ListFooterComponent)];
  }
  const all = () => nodes(tree);
  const button = title => { const found = all().find(n => n.type === 'Button' && n.props.title === title); assert(found, title); return found.props; };
  async function settle(value, failure = false, req = requests.at(-1)) {
    failure ? req.reject(new Error(value)) : req.resolve(value);
    await new Promise(setImmediate); render();
  }
  render(); render();
  return { render, requests, media, player, button, settle, tree: () => tree, all,
    text: () => all().filter(n => n.type === 'Text').map(n => n.props.children).flat().join(' ') };
}

const connection = { url: 'http://fixture', token: 'test-only-token' };
const fixture = (events = []) => ({ id: 'one', revision: 9,
  automatic: { events, timebase: { duration_seconds: 20 }, summary: { candidates: events.length, makes: 1, misses: 0, unknown: 0 } },
  review: { complete: true, events: [] }, review_summary: { fg_percent: 100 } });

test('automatic report uses original candidates, never reviewed FG or a required save', async () => {
  let corrected = false;
  const app = mount('../screens/analysis-screen.tsx', {}, { connection, id: 'one', onBack() {}, onReview() { corrected = true; } });
  assert(!app.text().includes('No shot candidates'), 'Loading must not look like a zero-shot result');
  assert.equal(app.media[0].headers.Authorization, 'Bearer test-only-token');
  await app.settle(fixture([{ id: 'event', contact_seconds: 4, outcome: 'made', reason: 'crossing' }]));
  assert(app.text().includes('Final game statistics unavailable'));
  assert(!app.text().includes('100%'));
  assert.equal(app.requests.length, 1);
  assert.equal(app.requests[0].options, undefined, 'Opening analysis must not save a review');
  assert(!app.all().some(n => ['Switch', 'TextInput'].includes(n.type)));
  app.button('Optional corrections').onPress(); assert(corrected);
  const card = app.tree().props.renderItem({ item: { id: 'event', contact_seconds: 4, outcome: 'made', reason: 'crossing' } });
  card.props.children[0].props.onPress();
  assert.equal(app.player.currentTime, 3); assert.equal(app.player.played, true);
});

test('empty candidates explain missing coverage; initial failure can retry', async () => {
  const app = mount('../screens/analysis-screen.tsx', {}, { connection, id: 'one', onBack() {}, onReview() {} });
  await app.settle('401: token required', true);
  assert(app.text().includes('401: token required'));
  assert(!app.text().includes('No shot candidates'));
  app.button('Reload analysis').onPress(); app.render();
  await app.settle(fixture());
  assert(app.text().includes('This does not establish that the video contains no shots'));
});

test('changing session cancels stale responses and uses the new media/auth', async () => {
  const props = { connection, id: 'one', onBack() {}, onReview() {} };
  const app = mount('../screens/analysis-screen.tsx', {}, props);
  const old = app.requests[0];
  app.render({ ...props, id: 'two', connection: { ...connection, token: 'new-test-token' } });
  await app.settle({ ...fixture(), id: 'two' });
  await app.settle(fixture([{ id: 'stale', contact_seconds: 1, outcome: 'made' }]), false, old);
  assert.equal(app.tree().props.data.length, 0, 'Stale previous session must not replace current results');
  assert.equal(app.media.at(-1).headers.Authorization, 'Bearer new-test-token');
  assert(app.media.at(-1).uri.endsWith('/sessions/two/media'));
});

test('upload and history navigate to automatic analysis before optional corrections', () => {
  const app = mount('../App.tsx', {
    'react-native-safe-area-context': { SafeAreaProvider: 'SafeAreaProvider', SafeAreaView: 'SafeAreaView' },
    'expo-status-bar': { StatusBar: 'StatusBar' },
    './screens/HomeScreen': { __esModule: true, default: 'Home' }, './screens/PickVideoScreen': { __esModule: true, default: 'Picker' },
    './screens/ReviewScreen': { __esModule: true, default: 'Review' }, './screens/analysis-screen': { __esModule: true, default: 'Analysis' },
  });
  app.all().find(n => n.type === 'Home').props.onSession('uploaded'); app.render();
  assert(app.all().some(n => n.type === 'Analysis'));
  assert(!app.all().some(n => n.type === 'Review'));
  app.all().find(n => n.type === 'Analysis').props.onReview(); app.render();
  app.all().find(n => n.type === 'Review').props.onBack(); app.render();
  assert(app.all().some(n => n.type === 'Analysis'));
  app.all().find(n => n.type === 'Analysis').props.onBack(); app.render();
  app.all().find(n => n.type === 'Home').props.onContinue(); app.render();
  app.all().find(n => n.type === 'Picker').props.onSession('new-upload'); app.render();
  assert.equal(app.all().find(n => n.type === 'Analysis').props.id, 'new-upload');
});
