#!/usr/bin/env node
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { registerAppResource, registerAppTool, RESOURCE_MIME_TYPE } from '@modelcontextprotocol/ext-apps/server';
import { z } from 'zod';
import { collectLiveSnapshot, loadRawState, saveRawState } from './collector.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const HTML_PATH = process.env.FOUR_AGENT_MONITOR_HTML || join(__dirname, '..', 'ui', 'dist', 'monitor.html');
const APP_URI = 'ui://four-agent-monitor/monitor.html';

const server = new McpServer({
  name: 'four-agent-monitor',
  version: '1.0.0',
});

// UI HTML resource — read dynamically on each view open so UI updates load without server rebuild.
registerAppResource(
  server,
  'Pulse',
  APP_URI,
  {
    mimeType: RESOURCE_MIME_TYPE,
    description: 'Pulse 常驻实时看板（支持多阶段并发全览与 5 秒自动刷新）',
  },
  async () => {
    const html = readFileSync(HTML_PATH, 'utf8');
    return {
      contents: [
        {
          uri: APP_URI,
          mimeType: RESOURCE_MIME_TYPE,
          text: html,
          _meta: { ui: { prefersBorder: false } },
        },
      ],
    };
  },
);

// Primary entrypoint tool — opens in the right aux pane ("+" menu or agent call) and global left sidebar!
registerAppTool(
  server,
  'open_monitor',
  {
    title: 'Pulse',
    description: '打开或刷新 Pulse 常驻实时看板（右侧边栏 / 左侧全局视图），无遮挡展示多阶段并发进度、四方状态与已配置的本机构建与设备信息。',
    inputSchema: {
      project: z.string().optional().describe('可选项目 ID'),
    },
    _meta: {
      ui: { resourceUri: APP_URI },
      'com.google.antigravity/ui': {
        entrypoints: [
          { type: 'aux_pane', title: 'Pulse' },
          { type: 'global', title: 'Pulse' },
        ],
      },
    },
  },
  async (args = {}) => {
    const snap = await collectLiveSnapshot(args?.project);
    const p = snap.project;
    const activeLines = (p.stages || [])
      .filter((s) => s.status === 'active' || s.status === 'concurrent_paused')
      .map((s) => `${s.shortName} ${s.progress}%（${s.waitingOn || s.status}）`)
      .join(' ｜ ');
    const buildSummary = snap.telemetry?.build
      ? `构建 ${snap.telemetry.build.title}: ${snap.telemetry.build.steps.map((st) => `${st.label}=${st.detail}`).join(', ')}`
      : '';
    return {
      content: [
        {
          type: 'text',
          text: `已刷新 Pulse（${p.title} · 整体 ${p.overallProgress}%）：${activeLines}${buildSummary ? ' ｜ ' + buildSummary : ''}`,
        },
      ],
      structuredContent: snap,
    };
  },
);

// App-only live polling tool (hidden from model, called every 5s by the UI via app.callServerTool).
registerAppTool(
  server,
  'get_monitor_state',
  {
    title: '拉取 Pulse 实时状态',
    description: '仅限 Pulse UI 自动轮询调用，返回最新状态与本机实时遥测。',
    inputSchema: {
      project: z.string().optional(),
    },
    _meta: {
      ui: { visibility: ['app'] },
    },
  },
  async (args = {}) => {
    const snap = await collectLiveSnapshot(args?.project);
    return {
      content: [{ type: 'text', text: 'ok' }],
      structuredContent: snap,
    };
  },
);

// Model-callable state updater — lets Gemini or any coordinator update human-readable goals/stages cleanly in place.
server.registerTool(
  'update_monitor_state',
  {
    title: '更新 Pulse 状态',
    description: '更新指定项目的总进度、并发阶段详情、四方分工状态、遗留问题与「接下来干什么」行动条，Pulse 常驻面板会在 5 秒内自动刷新显示。',
    inputSchema: {
      project: z.string().optional().describe('可选项目 ID'),
      patch: z.record(z.string(), z.unknown()).describe('要合并进该项目的字段（如 overallProgress, currentProgress, currentGoal, method, stages, openIssues, roles, nextSteps）'),
    },
  },
  async ({ project, patch }) => {
    const raw = loadRawState();
    const id = project || raw.defaultProject || 'demo';
    raw.projects = raw.projects || {};
    raw.projects[id] = { ...(raw.projects[id] || { id, title: id }), ...patch };
    raw.updatedAt = new Date().toISOString();
    saveRawState(raw);
    const snap = await collectLiveSnapshot(id);
    return {
      content: [
        {
          type: 'text',
          text: `已更新 Pulse 状态（${id} · 整体 ${snap.project.overallProgress}%），常驻面板将在 5 秒内自动刷新。`,
        },
      ],
      structuredContent: snap,
    };
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
