// Execute the real component source. Only React hooks, native views, video and
// transport are simulated; no native runtime or new test dependency is needed.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

const source = fs.readFileSync(path.join(__dirname, '../screens/ReviewScreen.tsx'), 'utf8');
const compiled = ts.transpileModule(source, {
  compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS },
}).outputText;

function fixture(revision = 0, outcome = 'unknown') {
  return {
    id: 'fixture', revision,
    automatic: { events: [], summary: { makes: 0, candidates: 1, unknown: 1 }, timebase: { duration_seconds: 10 } },
    review: { events: [{ id: 'event', contact_seconds: 1, outcome }], complete: false },
  };
}

function mount() {
  const states = [], dependencies = [], requests = [];
  let index = 0, effectIndex = 0, effects = [], tree;
  const hooks = {
    useState(initial) {
      const i = index++;
      if (!(i in states)) states[i] = initial;
      return [states[i], value => { states[i] = typeof value === 'function' ? value(states[i]) : value; }];
    },
    useEffect(fn, deps) {
      const i = effectIndex++;
      if (!dependencies[i] || deps.some((v, j) => v !== dependencies[i][j])) {
        dependencies[i] = deps;
        effects.push(fn);
      }
    },
  };
  const jsx = (type, props) => ({ type, props });
  const modules = {
    react: hooks,
    'react/jsx-runtime': { jsx, jsxs: jsx },
    'react-native': Object.fromEntries(['ActivityIndicator', 'Button', 'ScrollView', 'Switch', 'Text', 'TextInput', 'View'].map(name => [name, name])),
    'expo-video': { useVideoPlayer: () => ({ currentTime: 0, replaceAsync: async () => {}, addListener: () => ({ remove() {} }), play() {} }), VideoView: 'VideoView' },
    '../api': {
      auth: () => ({}), base: () => 'http://fixture',
      request: (connection, url, options) => new Promise((resolve, reject) => requests.push({ url, options, resolve, reject })),
    },
  };
  modules['react-native'].StyleSheet = { create: value => value };
  const mod = { exports: {} };
  vm.runInNewContext(compiled, { require: name => {
    assert(name in modules, `Unexpected import: ${name}`);
    return modules[name];
  }, module: mod, exports: mod.exports });
  function render() {
    index = 0; effectIndex = 0;
    tree = mod.exports.default({ connection: { url: 'http://fixture', token: '' }, id: 'fixture', onBack() {} });
    const pending = effects; effects = [];
    pending.forEach(fn => fn());
    return tree;
  }
  function nodes(value) {
    if (Array.isArray(value)) return value.flatMap(v => nodes(v));
    if (!value || typeof value !== 'object') return [];
    return [value, ...nodes(value.props?.children)];
  }
  function find(type, predicate) {
    const node = nodes(tree).find(node => node.type === type && predicate(node.props));
    assert(node, `Missing ${type}`);
    return node.props;
  }
  const button = title => find('Button', props => typeof title === 'string' ? props.title === title : title.test(props.title));
  const input = label => find('TextInput', props => props.accessibilityLabel === label);
  const toggle = () => find('Switch', () => true);
  function press(title) {
    const props = button(title);
    assert.notEqual(props.disabled, true, `Cannot press disabled ${props.title}`);
    const result = props.onPress(); render(); return result;
  }
  function edit(label, value) {
    const props = input(label);
    assert.notEqual(props.editable, false, `Cannot edit disabled ${label}`);
    props.onChangeText(value); render();
  }
  function setComplete(value) {
    const props = toggle(); assert.notEqual(props.disabled, true);
    props.onValueChange(value); render();
  }
  function assertEditing(allowed) {
    for (const title of ['made', 'missed', 'unknown', 'Remove false positive', 'Add missed attempt']) {
      assert.equal(button(title).disabled === true, !allowed, `${title} enabled=${allowed}`);
    }
    for (const label of ['Timestamp for event', 'New attempt timestamp']) {
      assert.equal(input(label).editable === false, !allowed, `${label} editable=${allowed}`);
    }
    assert.equal(toggle().disabled === true, !allowed, `Completeness enabled=${allowed}`);
    assert.equal(button(/^Save review/).disabled === true, !allowed);
    assert.equal(button('Reload saved review (discard edits)').disabled === true, !allowed);
  }
  async function settle(value, failure = false) {
    const req = requests.at(-1);
    failure ? req.reject(new Error(value)) : req.resolve(value);
    await new Promise(setImmediate); render();
  }
  render(); render(); // Flush the initial load's busy state.
  return { render, requests, button, input, toggle, press, edit, setComplete, assertEditing, settle,
    text: () => nodes(tree).filter(n => n.type === 'Text').map(n => n.props.children).filter(v => typeof v === 'string') };
}

async function loaded() {
  const app = mount();
  assert.equal(app.requests.length, 1);
  assert.equal(app.button('Reload saved review (discard edits)').disabled, true);
  await app.settle(fixture());
  app.assertEditing(true);
  return app;
}

test('delayed save locks all review mutations and unlocks after accepting the saved revision', async () => {
  const app = await loaded();
  app.press('made');
  const saving = app.press(/^Save review/);
  const sent = JSON.parse(app.requests.at(-1).options.body);
  assert.equal(sent.events[0].outcome, 'made');
  assert.equal(sent.expected_revision, 0);
  app.assertEditing(false);
  assert(app.text().includes('Unsaved changes'));
  await app.settle({ ...fixture(1, 'made') }); await saving;
  app.assertEditing(true);
  assert(app.text().includes('Review saved / loaded'));
  app.press('missed');
  assert(app.button(/^Watch .*missed$/));
  assert(app.text().includes('Unsaved changes'));
});

test('delayed reload locks mutations until the loaded review is accepted', async () => {
  const app = await loaded();
  app.press('made'); app.edit('Timestamp for event', '2'); app.setComplete(true);
  const loading = app.press('Reload saved review (discard edits)');
  app.assertEditing(false);
  await app.settle(fixture(2, 'missed')); await loading;
  app.assertEditing(true);
  assert.equal(app.input('Timestamp for event').value, '1');
  assert.equal(app.toggle().value, false);
  assert(app.button(/^Watch .*missed$/));
  assert(app.text().includes('Review saved / loaded'));
});

test('failed save preserves corrections and incomplete timestamp drafts for retry', async () => {
  const app = await loaded();
  app.press('made'); app.edit('Timestamp for event', '2'); app.setComplete(true);
  const saving = app.press(/^Save review/);
  app.assertEditing(false);
  await app.settle('HTTP 409', true); await saving;
  app.assertEditing(true);
  assert.equal(app.input('Timestamp for event').value, '2');
  assert.equal(app.toggle().value, true);
  assert(app.text().includes('Unsaved changes'));
  assert(app.text().some(text => text.includes('HTTP 409')));
  app.edit('Timestamp for event', '');
  const count = app.requests.length;
  await app.press(/^Save review/);
  assert.equal(app.requests.length, count, 'Invalid timestamp must not send a request');
  assert.equal(app.input('Timestamp for event').value, '');
  app.edit('Timestamp for event', '3');
  const retry = app.press(/^Save review/);
  const sent = JSON.parse(app.requests.at(-1).options.body);
  assert.equal(sent.events[0].contact_seconds, 3);
  assert.equal(sent.events[0].outcome, 'made');
  assert.equal(sent.complete, true);
  await app.settle({ ...fixture(1, 'made'), review: { events: sent.events, complete: true } }); await retry;
  app.assertEditing(true);
});

test('failed reload preserves unsaved edits and enables add/remove controls again', async () => {
  const app = await loaded();
  app.press('missed');
  const loading = app.press('Reload saved review (discard edits)');
  app.assertEditing(false);
  await app.settle('Offline', true); await loading;
  app.assertEditing(true);
  assert(app.button(/^Watch .*missed$/));
  assert(app.text().includes('Unsaved changes'));
  app.press('Remove false positive');
  app.edit('New attempt timestamp', '4'); app.press('Add missed attempt');
  assert(app.button('Watch 4.00 s · unknown'));
});

test('failed initial load can be retried', async () => {
  const app = mount();
  await app.settle('Offline', true);
  assert.notEqual(app.button('Reload saved review (discard edits)').disabled, true);
  const loading = app.press('Reload saved review (discard edits)');
  await app.settle(fixture()); await loading;
  app.assertEditing(true);
});
