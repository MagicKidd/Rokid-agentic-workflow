// The running desktop host owns collaboration turns for its sessions.
import { chmod, lstat, mkdir, readFile, unlink, watch } from 'node:fs/promises';
import { createConnection, createServer } from 'node:net';
import { join } from 'node:path';

export const name = 'four-agent-desktop-windows';
export const inject = ['workspaceRegistry', 'sessionController', 'workingDirectory', 'tools'];
const readOnlyTools = ['read', 'reply', 'list', 'glob', 'grep', 'source']
  .map(name => 'mcp__four_agent_handoff__' + name);
const uuid = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const messageId = new RegExp('^' + uuid + '$');
const sessionId = new RegExp('^session-' + uuid + '$');
const read = async path => JSON.parse(await readFile(path, 'utf8'));

function idleAfterPrompt(ctx, agent, signal) {
  let sawRun = agent.status !== 'idle';
  let dispose = () => {};
  const done = new Promise((resolve, reject) => {
    const onAbort = () => reject(signal.reason);
    const onStatus = ctx.on('agent/status', ({agent: current, status}) => {
      if (current !== agent) return;
      if (status !== 'idle') sawRun = true;
      else if (sawRun) resolve();
    }, {global: true});
    const onDispose = ctx.on('agent/disposed', ({agent: current}) => {
      if (current === agent) reject(new Error('DSH disposed the addressed session'));
    }, {global: true});
    signal.addEventListener('abort', onAbort, {once: true});
    dispose = () => {
      onStatus();
      onDispose();
      signal.removeEventListener('abort', onAbort);
    };
  });
  // Disposal or host shutdown can arrive before prompt() returns.
  void done.catch(() => {});
  return {done, dispose};
}

export async function deliverDesktop(ctx, root, request, signal) {
  signal.throwIfAborted();
  const {id, project, mode, session, cwd, content} = request;
  if (!messageId.test(id) || !sessionId.test(session)
      || !/^[a-z0-9_-]{1,100}$/.test(project)
      || !['work', 'discuss'].includes(mode)
      || typeof content !== 'string' || !content.trim()) {
    throw new Error('Invalid DSH Desktop relay request');
  }
  const registry = await read(join(root, 'REGISTRY.json'));
  const base = registry[project]?.collab_dir;
  if (!base) throw new Error('Unknown project');
  const [marker, info] = await Promise.all([
    read(join(base, '.turns', session)),
    read(join(base, 'PROJECT.json')),
  ]);
  if (marker.id !== id || marker.mode !== mode || marker.session !== session
      || !info.windows.some(w => w.role === 'deepseek' && w.session_id === session && w.client_cwd === cwd)) {
    throw new Error('Request is not the active addressed DSH collaboration turn');
  }
  const {agent, error} = await ctx.sessionController.resolveAgent(session);
  if (error) throw error;
  if (await ctx.workingDirectory.ensure(agent, signal) !== cwd) {
    throw new Error('Native DSH session moved out of its registered working directory');
  }
  if (agent.status !== 'idle' || agent.inbox.nextTurn.length) {
    return {status: 'busy', reason: 'DSH Desktop session is busy; retry when idle'};
  }
  const release = mode === 'discuss' ? agent.ctx.tools.restrict({allow: readOnlyTools}) : undefined;
  const run = idleAfterPrompt(ctx, agent, signal);
  try {
    const result = await ctx.sessionController.prompt({
      requestId: id, sessionId: session, mode: 'queue', content: [{type: 'text', text: content}],
    }, signal);
    if (!result.accepted) throw new Error('DSH Desktop did not accept the native prompt');
    // For a replay, the DSH request ID can already be committed and the agent idle.
    if (agent.status !== 'idle') await run.done;
    return {status: 'completed', reason: 'DSH Desktop native turn completed'};
  } finally {
    run.dispose();
    release?.();
  }
}

async function socketServer(ctx, root, signal) {
  const dir = join(root, '.services');
  await mkdir(dir, {recursive: true, mode: 0o700});
  const path = join(dir, 'deepseek-desktop.sock');
  const previous = await lstat(path).catch(error => {
    if (error.code !== 'ENOENT') throw error;
  });
  if (previous) {
    if (!previous.isSocket()) throw new Error('Unexpected file at DSH Desktop relay socket path');
    const live = await new Promise((resolve, reject) => {
      const peer = createConnection(path);
      peer.once('connect', () => { peer.destroy(); resolve(true); });
      peer.once('error', error => {
        if (['ENOENT', 'ECONNREFUSED'].includes(error.code)) resolve(false);
        else reject(error);
      });
    });
    if (live) return;
    await unlink(path).catch(error => { if (error.code !== 'ENOENT') throw error; });
  }
  const running = new Set();
  const server = createServer(client => {
    let line = '';
    client.setEncoding('utf8');
    client.on('error', () => {});
    const handle = async () => {
      let request;
      let owns = false;
      try {
        request = JSON.parse(line);
        if (running.has(request.session)) {
          client.end(JSON.stringify({id: request.id, session: request.session, status: 'busy',
            reason: 'DSH Desktop delivery is already running'}) + '\n');
          return;
        }
        running.add(request.session);
        owns = true;
        const result = await deliverDesktop(ctx, root, request, signal);
        client.end(JSON.stringify({id: request.id, session: request.session, ...result}) + '\n');
      } catch (error) {
        client.end(JSON.stringify({id: request?.id, session: request?.session,
          status: 'uncertain', reason: String(error)}) + '\n');
      } finally {
        if (owns) running.delete(request.session);
      }
    };
    client.on('data', function onData(part) {
      line += part;
      if (line.length > 8192) return client.destroy();
      if (!line.includes('\n')) return;
      client.off('data', onData);
      void handle();
    });
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(path, resolve);
  });
  const close = () => server.close();
  if (signal.aborted) close();
  else signal.addEventListener('abort', close, {once: true});
  await chmod(path, 0o600);
}

export function apply(ctx, {root}) {
  const stop = new AbortController();
  const watching = new Set();
  const warn = error => ctx.logger.warn(String(error));
  const onChanges = async (folder, file, update) => {
    if (watching.has(folder)) return;
    watching.add(folder);
    try {
      for await (const event of watch(folder, {signal: stop.signal})) {
        if (event.filename === file) await update().catch(warn);
      }
    } catch (error) {
      if (!stop.signal.aborted) warn(error);
    } finally {
      watching.delete(folder);
    }
  };
  async function refresh() {
    const projects = await read(join(root, 'REGISTRY.json'));
    for (const {collab_dir} of Object.values(projects)) {
      const attach = async () => {
        const project = await read(join(collab_dir, 'PROJECT.json'));
        for (const window of project.windows.filter(w => w.role === 'deepseek')) {
          const workspace = await ctx.workspaceRegistry.resolveByPath(window.client_cwd);
          if (workspace && !workspace.sessionIds.includes(window.session_id)) {
            await workspace.attachSession(window.session_id);
          }
        }
      };
      void onChanges(collab_dir, 'PROJECT.json', attach);
      await attach().catch(warn);
    }
  }
  ctx.effect(() => {
    void onChanges(root, 'REGISTRY.json', refresh);
    void refresh().catch(warn);
    void socketServer(ctx, root, stop.signal).catch(warn);
    return () => stop.abort();
  }, 'four-agent-handoff.desktop-workspaces');
}
