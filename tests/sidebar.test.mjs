import fs from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';

const moduleURL = text => 'data:text/javascript;base64,' + Buffer.from(text).toString('base64');
const presentation = fs.readFileSync(new URL('../lib/presentation.js', import.meta.url), 'utf8');
const presentationURL = moduleURL(presentation);
const { presentedPanes, sessionName, tabLabel, storedObject, storedArray, wheelCommand, childStatus, visibleAgents, activeRow } = await import(presentationURL);
const details = fs.readFileSync(new URL('../lib/details.js', import.meta.url), 'utf8');
const { tabGroups, panelLabel, focusPanel } = await import(moduleURL(details.replace('"./presentation.js"', JSON.stringify(presentationURL))));

test('agent and detail helpers share session name rules', () => {
  const agent = { address: 't1b', terminal: 't1b', program: { key: 'claude', name: 'Claude Code', agent: true } };
  for (const title of ['', '1', '3', 't1b', 'Claude Code', 'claude', '~/project', '/work/project', 'user@host']) {
    assert.equal(sessionName({ named: false, name: '1' }, { ...agent, title }), '', title);
  }
  assert.equal(sessionName(null, { ...agent, title: 'Refinar layout' }), 'Refinar layout');
  assert.equal(sessionName({ named: true, name: 'Manual' }, agent), 'Manual');
  assert.equal(sessionName({ named: true, name: '123' }, agent), '123');
  assert.equal(sessionName(null, { ...agent, title: '✨ Renomeada' }), '✨ Renomeada');
});

test('native program-named tabs follow the conversation; manual and pane names survive', () => {
  const agent = { pane: 'a', terminal: 't1', tab: 'tab', title: '[ . ] [session] Name',
                  program: { name: 'Claude Code', key: 'claude', agent: true } };
  const auto = { id: 'tab', named: true, name: 'Claude Code' };
  assert.equal(tabLabel(auto, [agent]), '[session] Name');
  assert.equal(sessionName(auto, agent), '[session] Name');
  assert.equal(tabLabel({ ...auto, name: 'Manual' }, [agent]), 'Manual');
  assert.equal(panelLabel({ ...agent, name: 'Review' }, auto, 2), 'Review');
  assert.equal(sessionName(null, { ...agent, pane_name: 'Review' }), 'Review');
  assert.equal(panelLabel(agent, auto, 1), '[session] Name');
  assert.equal(sessionName(null, { ...agent, title: '✋ [session] Name' }), '[session] Name');
});

test('damaged saved preferences fall back without losing the view', () => {
  for (const value of ['broken{', 'null', 'true', '42']) {
    const storage = { getItem: () => value };
    assert.deepEqual(storedObject(storage, 'state'), {});
    assert.deepEqual(storedArray(storage, 'state'), []);
  }
  assert.deepEqual(storedArray({ getItem: () => '["t1",42,null]' }, 'pins'), ['t1']);
  assert.deepEqual(storedObject({ getItem: () => '{"x":1}' }, 'state'), { x: 1 });
});

test('a smooth touchpad gesture is accumulated and rate limited; wheel notches stay discrete', () => {
  const state = { acc: 0, steps: 0, at: 0, last: 0 };
  for (let i = 0; i < 9; i++) assert.equal(wheelCommand(state, { delta: { y: 2 } }, 1000 + i), null);
  assert.equal(wheelCommand(state, { delta: { y: 2 } }, 1009), 'tab.prev');
  assert.equal(wheelCommand(state, { delta: { y: 60 } }, 1010), null);
  assert.equal(wheelCommand(state, { delta: { y: 1 } }, 1110), 'tab.prev');
  assert.equal(wheelCommand(state, { delta: { y: -20 }, touch_phase: 'started' }, 1500), 'tab.next');
  assert.equal(wheelCommand(state, { delta_lines: { y: 1 } }, 1501), 'tab.prev');
  assert.equal(wheelCommand(state, { delta: { y: 0 } }, 1502), null);
});

test('kept children retain done, are not duplicated and native pinned entries remain visible', () => {
  const parent = { address: 't1' }, child = { address: 't2', status: 'done' };
  const all = [{ address: 't2', parent: 't1', state: 'live' }];
  assert.equal(childStatus(child, new Map([['t2', 'done']])), 'done');
  assert.equal(childStatus(child, new Map()), 'idle');
  assert.deepEqual(visibleAgents([parent, child], all, false), [parent]);
  assert.deepEqual(visibleAgents([parent, { ...child, pinned: true }], all, false), [parent, { ...child, pinned: true }]);
  assert.deepEqual(visibleAgents([parent, child], all, true), [parent, child]);
});

test('active-space scrolling falls back to its card when its details are folded', () => {
  const space = { id: 'space', tabs: [{ id: 'tab', active: true }] };
  const rows = [{ key: 'card-space' }, { key: 'details-tab' }];
  assert.equal(activeRow(rows, space, true), 1);
  assert.equal(activeRow(rows, space, false), 0);
  assert.equal(activeRow(rows.slice(0, 1), space, true), 0);
  assert.equal(activeRow([{ key: 'tree-space' }], space, true), 0);
  assert.equal(activeRow([], space, true), -1);
});

test('panels retain real tab boundaries, split order and remote ids', () => {
  const space = { tabs: [{ id: 'a' }, { id: 'b' }, { id: 'remote/c' }] };
  const panels = [
    { pane: 'shell', tab: 'a' }, { pane: 'agent', tab: 'a' },
    { pane: 'other', tab: 'b' }, { pane: 'remote/p', tab: 'remote/c' },
    { pane: 'elsewhere', tab: 'unrelated' },
  ];
  assert.deepEqual(tabGroups(space, panels).map(g => g.panes.map(p => p.pane)),
                   [['shell', 'agent'], ['other'], ['remote/p']]);
  assert.deepEqual(tabGroups({ tabs: [] }, panels), []);
});

test('detail labels use session names, program fallback and mod names', () => {
  const shell = { terminal: 't1', title: 'old title', program: { name: 'bash', shell: true } };
  const agent = { terminal: 't2', title: 'Refinar layout', program: { name: 'Codex', agent: true } };
  assert.equal(panelLabel(shell, {}, 2), 'bash');
  assert.equal(panelLabel(agent, {}, 2), 'Refinar layout');
  assert.equal(panelLabel({ ...agent, title: 't2' }, {}, 2), 'Codex');
  assert.equal(panelLabel(agent, { named: true, name: 'Manual' }, 1), 'Manual');
  assert.equal(panelLabel({ terminal: null, title: 'Files' }, {}, 1), 'Files');
});

test('navigation focuses the chosen panel and reveals a zoomed composition', () => {
  const pane = { pane: 'agent', tab: 'a' };
  const calls = [];
  focusPanel(pane, [{ pane: 'shell', tab: 'a', zoomed: true }, pane], (...args) => calls.push(args));
  assert.deepEqual(calls, [['pane.zoom', { pane: 'shell' }], ['pane.focus', { pane: 'agent' }]]);
});

test('legacy recovered agent labels require a fresh verified identity and preserve native programs', () => {
  const bash = { terminal: 't1', tab: 'tab', title: 'Recovered conversation', program: { key: 'bash', name: 'bash', shell: true } };
  const program = { key: 'claude', name: 'Claude Code', agent: true, shell: false, icon: 'icons/claude.svg' };
  const identities = { t1: { program, expires: 2000 } };
  const [presented] = presentedPanes([bash], identities, 1000);
  assert.equal(presented.program, program);
  assert.equal(tabLabel({ id: 'tab' }, [presented]), 'Recovered conversation');
  assert.equal(bash.program.shell, true);
  assert.equal(presentedPanes([bash], identities, 2000)[0], bash);
  assert.equal(presentedPanes([bash], {}, 1000)[0], bash);
  const editor = { ...bash, program: { key: 'vim', name: 'Vim' } };
  assert.equal(presentedPanes([editor], identities, 1000)[0], editor);
  const remote = { ...bash, terminal: 'remote/t1' };
  assert.equal(presentedPanes([remote], { 'remote/t1': identities.t1 }, 1000)[0], remote);
});
