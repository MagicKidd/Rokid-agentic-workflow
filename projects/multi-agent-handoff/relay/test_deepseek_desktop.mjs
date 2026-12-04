import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { createConnection } from 'node:net';
import { join } from 'node:path';
import test from 'node:test';
import { apply, deliverDesktop } from './deepseek_desktop.mjs';

const id = '11111111-aaaa-4111-8111-111111111111';
const session = 'session-22222222-bbbb-4222-8222-222222222222';
const cwd = '/fixture/demo-project';
const request = {id, project: 'demo-project', mode: 'discuss', session, cwd, content: 'fixture relay'};
const write = (path, obj) => writeFile(path, JSON.stringify(obj));

async function fixture(t) {
  const root = await mkdtemp('/tmp/deepseek-relay-test-');
  const base = join(root, 'demo-project');
  await mkdir(join(base, '.turns'), {recursive: true});
  await write(join(root, 'REGISTRY.json'), {'demo-project': {collab_dir: base}});
  await write(join(base, 'PROJECT.json'), {windows: [{role: 'deepseek', session_id: session, client_cwd: cwd}]});
  await write(join(base, '.turns', session), {id, mode: 'discuss', session});
  let attached = false;
  let restricted = false;
  const agent = {status: 'idle', inbox: {nextTurn: []}, ctx: {tools: {
    restrict({allow}) {
      assert.deepEqual(allow.map(n => n.split('__').at(-1)), ['read', 'reply', 'list', 'glob', 'grep', 'source']);
      restricted = true;
      return () => { restricted = false; };
    }
  }}};
  const bus = new EventEmitter();
  let prompts = 0;
  let dispose;
  const ctx = {
    workspaceRegistry: {async resolveByPath(path) {
      assert.equal(path, cwd);
      return {sessionIds: attached ? [session] : [], async attachSession(target) {
        assert.equal(target, session);
        attached = true;
      }};
    }},
    logger: {warn(error) { t.diagnostic(error); }},
    workingDirectory: {async ensure() { return cwd; }},
    effect(fn) { dispose = fn(); },
    on(type, listener) {
      bus.on(type, listener);
      return () => bus.off(type, listener);
    },
    sessionController: {
      async resolveAgent(target) { assert.equal(target, session); return {agent}; },
      async prompt(payload) {
        assert.deepEqual(payload, {requestId: id, sessionId: session,
          mode: 'queue', content: [{type: 'text', text: request.content}]});
        assert.equal(restricted, true);
        prompts++;
        agent.status = 'running';
        bus.emit('agent/status', {agent, status: 'running'});
        setTimeout(() => {
          agent.status = 'idle';
          bus.emit('agent/status', {agent, status: 'idle'});
        }, 25);
        return {accepted: true};
      }
    }
  };
  t.after(async () => {
    dispose?.();
    await rm(root, {recursive: true, force: true});
  });
  return {root, ctx, agent, get attached() {return attached;}, get prompts() {return prompts;},
    get restricted() {return restricted;}};
}

test('native Desktop owns the addressed turn and releases its tool restriction at idle', async t => {
  const rig = await fixture(t);
  const response = await deliverDesktop(rig.ctx, rig.root, request, new AbortController().signal);
  assert.equal(response.status, 'completed');
  assert.equal(rig.prompts, 1);
  assert.equal(rig.restricted, false);
  assert.equal(rig.agent.status, 'idle');
});

test('busy Desktop does not enqueue a second writer; missing scope is rejected', async t => {
  const rig = await fixture(t);
  const signal = new AbortController().signal;
  rig.agent.inbox.nextTurn.push({});
  assert.equal((await deliverDesktop(rig.ctx, rig.root, request, signal)).status, 'busy');
  await assert.rejects(deliverDesktop(rig.ctx, rig.root, {...request, mode: 'work'}, signal), /not the active addressed/);
  assert.equal(rig.prompts, 0);
});

test('Desktop startup groups the window and accepts its exact message via a local socket', async t => {
  const rig = await fixture(t);
  apply(rig.ctx, {root: rig.root});
  let response;
  for (let tries = 0; tries < 20 && !response; tries++) {
    response = await new Promise((resolve, reject) => {
      const client = createConnection(join(rig.root, '.services/deepseek-desktop.sock'));
      let data = '';
      client.setEncoding('utf8');
      client.on('connect', () => client.write(JSON.stringify(request) + '\n'));
      client.on('data', part => { data += part; });
      client.on('end', () => resolve(JSON.parse(data)));
      client.on('error', error => error.code === 'ENOENT' ? resolve() : reject(error));
    });
    if (!response) await new Promise(resolve => setTimeout(resolve, 20));
  }
  assert.deepEqual(response, {id, session, status: 'completed', reason: 'DSH Desktop native turn completed'});
  assert.equal(rig.attached, true);
  assert.equal(rig.prompts, 1);
});
