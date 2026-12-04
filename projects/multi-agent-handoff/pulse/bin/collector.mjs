import { homedir } from 'node:os';
import { execFile } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync, renameSync, mkdirSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

const AGENT_COLLAB_DIR = process.env.AGENT_COLLAB_DIR || join(homedir(), 'Documents', 'AgentCollab');
export const STATE_FILE = process.env.FOUR_AGENT_MONITOR_STATE || join(AGENT_COLLAB_DIR, 'monitor-state.json');

const ENRICHED_ENV = {
  ...process.env,
  PATH: `/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:${process.env.PATH || ''}`,
};

async function safeExec(cmd, args, timeoutMs = 1800) {
  try {
    const { stdout } = await execFileAsync(cmd, args, {
      timeout: timeoutMs,
      maxBuffer: 2 * 1024 * 1024,
      env: ENRICHED_ENV,
    });
    return { ok: true, stdout: stdout.trim() };
  } catch (err) {
    return { ok: false, stdout: String(err?.stdout || '').trim(), error: String(err?.message || err) };
  }
}

function safeReadText(filePath, maxBytes = 64 * 1024) {
  try {
    const st = statSync(filePath);
    const raw = readFileSync(filePath, 'utf8');
    return st.size > maxBytes ? raw.slice(0, maxBytes) : raw;
  } catch {
    return null;
  }
}

export function loadRawState() {
  try {
    const text = readFileSync(STATE_FILE, 'utf8');
    return JSON.parse(text);
  } catch {
    return { version: 1, defaultProject: null, updatedAt: new Date().toISOString(), projects: {} };
  }
}

export function saveRawState(nextState) {
  mkdirSync(dirname(STATE_FILE), { recursive: true });
  const tmp = `${STATE_FILE}.tmp.${process.pid}`;
  writeFileSync(tmp, JSON.stringify(nextState, null, 2) + '\n', 'utf8');
  renameSync(tmp, STATE_FILE);
}

function discoverRegistryProjects(stateProjects) {
  const list = [];
  const seen = new Set();
  for (const [id, proj] of Object.entries(stateProjects || {})) {
    seen.add(id);
    list.push({ id, title: proj.title || id, hasRichState: true });
  }
  const regPath = join(AGENT_COLLAB_DIR, 'REGISTRY.json');
  const raw = safeReadText(regPath);
  if (raw) {
    try {
      const reg = JSON.parse(raw);
      const entries = Array.isArray(reg) ? reg : (reg.projects || Object.values(reg));
      if (Array.isArray(entries)) {
        for (const item of entries) {
          const id = item?.project || item?.id || item?.name;
          if (id && !seen.has(id)) {
            seen.add(id);
            list.push({ id, title: item?.title || id, hasRichState: false });
          }
        }
      } else if (reg && typeof reg === 'object') {
        for (const id of Object.keys(reg)) {
          if (!seen.has(id) && existsSync(join(AGENT_COLLAB_DIR, id, 'PROJECT.json'))) {
            seen.add(id);
            list.push({ id, title: id, hasRichState: false });
          }
        }
      }
    } catch {
      // ignore malformed registry
    }
  }
  return list;
}

function collectBusActivity(collabDir) {
  if (!collabDir || !existsSync(collabDir)) return { recentMessages: [], pendingTopics: [] };
  const topicsDir = join(collabDir, 'topics');
  const messages = [];
  if (existsSync(topicsDir)) {
    let topicNames = [];
    try { topicNames = readdirSync(topicsDir); } catch { topicNames = []; }
    for (const topic of topicNames) {
      const msgDir = join(topicsDir, topic, 'messages');
      if (!existsSync(msgDir)) continue;
      let files = [];
      try { files = readdirSync(msgDir).filter((f) => f.endsWith('.md')); } catch { continue; }
      for (const f of files) {
        const full = join(msgDir, f);
        try {
          const st = statSync(full);
          messages.push({ file: full, name: f, topic, mtimeMs: st.mtimeMs });
        } catch {
          // ignore
        }
      }
    }
  }
  messages.sort((a, b) => b.mtimeMs - a.mtimeMs);
  const recentMessages = messages.slice(0, 6).map((m) => {
    const text = safeReadText(m.file, 4096) || '';
    const from = (text.match(/^from:\s*"?([^"\n]+)"?/m) || [])[1] || '';
    const to = (text.match(/^to:\s*"?([^"\n]+)"?/m) || [])[1] || '';
    const kind = (text.match(/^kind:\s*"?([^"\n]+)"?/m) || [])[1] || '';
    const createdAt = (text.match(/^created_at:\s*"?([^"\n]+)"?/m) || [])[1] || new Date(m.mtimeMs).toISOString();
    // First non-empty line after frontmatter
    const body = text.replace(/^---[\s\S]*?---\s*/, '');
    const firstLine = (body.split('\n').map((l) => l.trim()).find((l) => l && !l.startsWith('#'))
      || body.split('\n').map((l) => l.trim()).find(Boolean) || '').replace(/^#+\s*/, '').slice(0, 110);
    return {
      topic: m.topic,
      file: m.name,
      from,
      to,
      kind,
      createdAt,
      mtimeMs: m.mtimeMs,
      summary: firstLine,
    };
  });

  // Parse pending items from BOARD.md
  const boardText = safeReadText(join(collabDir, 'BOARD.md')) || '';
  const pendingTopics = [];
  for (const line of boardText.split('\n')) {
    if (!line.startsWith('| [')) continue;
    const cols = line.split('|').map((c) => c.trim()).filter(Boolean);
    if (cols.length >= 3 && cols[2] && cols[2] !== '—') {
      const topicMatch = cols[0].match(/\[([^\]]+)\]/);
      pendingTopics.push({ topic: topicMatch ? topicMatch[1] : cols[0], pending: cols[2] });
    }
  }

  return { recentMessages, pendingTopics };
}

function collectBuildReceipt(path) {
  if (typeof path !== 'string' || !path) return null;
  const raw = safeReadText(path);
  if (!raw) return null;
  try {
    const receipt = JSON.parse(raw);
    if (typeof receipt?.title !== 'string' || !Array.isArray(receipt.steps)) return null;
    const states = new Set(['done', 'running', 'failed', 'pending']);
    const steps = receipt.steps.filter((step) => step
      && typeof step.label === 'string' && typeof step.detail === 'string' && states.has(step.state));
    return { title: receipt.title, steps };
  } catch {
    return null;
  }
}

async function collectDeviceStatus(targetSerial) {
  const res = await safeExec('adb', ['devices', '-l'], 1500);
  if (!res.ok) return { online: false, detail: 'adb 未就绪' };
  const lines = res.stdout.split('\n').slice(1).map((l) => l.trim()).filter(Boolean);
  for (const line of lines) {
    const [serial, state] = line.split(/\s+/);
    if (serial === targetSerial) {
      const online = state === 'device';
      return { online, detail: online ? 'USB 在线' : (state || '离线') };
    }
  }
  return { online: false, detail: '未检测到指定设备' };
}

async function collectWorktrees(worktrees = []) {
  const out = [];
  for (const wt of worktrees) {
    if (!wt?.path || !existsSync(wt.path)) continue;
    const [headRes, statusRes] = await Promise.all([
      safeExec('git', ['-C', wt.path, 'rev-parse', '--short', 'HEAD'], 1200),
      safeExec('git', ['-C', wt.path, 'status', '--short'], 1200),
    ]);
    const dirtyLines = statusRes.ok && statusRes.stdout ? statusRes.stdout.split('\n').filter(Boolean) : [];
    out.push({
      label: wt.label || basename(wt.path),
      head: headRes.ok ? headRes.stdout : '?',
      clean: statusRes.ok ? dirtyLines.length === 0 : null,
      dirtyCount: statusRes.ok ? dirtyLines.length : null,
    });
  }
  return out;
}

function buildFallbackProject(projectId) {
  const collabDir = join(AGENT_COLLAB_DIR, projectId);
  const projJson = safeReadText(join(collabDir, 'PROJECT.json'));
  let title = projectId;
  let windowsCount = 0;
  if (projJson) {
    try {
      const parsed = JSON.parse(projJson);
      title = parsed.project || projectId;
      windowsCount = Array.isArray(parsed.windows) ? parsed.windows.length : 0;
    } catch {
      // ignore
    }
  }
  return {
    id: projectId,
    title,
    overallGoal: `已登记协作项目（${windowsCount} 个历史窗口），随时可写入详细阶段进度`,
    overallProgress: 0,
    currentStageLabel: '总线监测',
    currentProgress: 0,
    currentGoal: '当前仅自动采集协作总线实时消息，尚未写入阶段配置',
    method: 'Gemini或任意协作者调用 update_monitor_state 即可点亮完整阶段视图',
    stages: [],
    openIssues: ['暂无自定义遗留问题清单，下方实时展示最新协作总线动态'],
    coordinator: { role: 'gemini', task: '总线监测', subtask: '实时读盘', provenance: '调用方式 · 模型 · 强度待填报', status: '监测中' },
    roles: [
      { role: 'codex', task: '待接入项目阶段配置', provenance: 'Codex · 待核实', status: '待命', tracks: [] },
      { role: 'opus', task: '待接入项目阶段配置', provenance: 'Opus · 待核实', status: '待命', tracks: [] },
      { role: 'uxreview', task: '体验验收分身待命', provenance: '调用方式 · 模型 · 强度待填报', status: '待命', tracks: [] },
      { role: 'deepseek', task: '实习待命（须指定+严审）', provenance: '调用方式 · 模型 · 强度待填报', status: '停派', tracks: [] },
    ],
    nextSteps: [],
    telemetryConfig: { collabDir },
  };
}

export async function collectLiveSnapshot(requestedProject) {
  const rawState = loadRawState();
  const projectsList = discoverRegistryProjects(rawState.projects);
  const activeProjectId = requestedProject || rawState.defaultProject || projectsList[0]?.id || 'demo';
  const baseProject = structuredClone(
    rawState.projects?.[activeProjectId] || buildFallbackProject(activeProjectId)
  );
  const tc = baseProject.telemetryConfig || { collabDir: join(AGENT_COLLAB_DIR, activeProjectId) };

  const [bus, build, device, worktrees] = await Promise.all([
    Promise.resolve(collectBusActivity(tc.collabDir || join(AGENT_COLLAB_DIR, activeProjectId))),
    Promise.resolve(collectBuildReceipt(tc.buildReceipt)),
    typeof tc.androidSerial === 'string' && tc.androidSerial
      ? collectDeviceStatus(tc.androidSerial)
      : Promise.resolve(null),
    collectWorktrees(tc.worktrees || []),
  ]);

  return {
    polledAt: new Date().toISOString(),
    stateUpdatedAt: rawState.updatedAt || null,
    activeProjectId,
    projects: projectsList,
    project: baseProject,
    telemetry: {
      bus,
      build,
      device,
      worktrees,
    },
  };
}
