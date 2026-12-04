import { App } from '@modelcontextprotocol/ext-apps';
import { AVATARS } from './avatars.js';

const POLL_MS = 5000;

const snapshotNode = document.getElementById('pulse-snapshot');
const snapshot = snapshotNode ? JSON.parse(snapshotNode.textContent) : null;
const app = snapshot ? null : new App({ name: 'Pulse', version: '1.0.0' }, {});

let state = snapshot;
let selectedProject = null;
let paused = false;
let polling = false;
let pollError = null;
let canSendMessage = false;
let timerId = null;

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function roleKey(raw) {
  const k = String(raw || '').toLowerCase();
  if (k === 'codex') return 'codex';
  if (k === 'opus' || k === 'claude' || k === 'claude-opus') return 'opus';
  if (k === 'uxreview') return 'uxreview';
  if (k === 'deepseek') return 'deepseek';
  return 'gemini';
}

function avatarHtml(role, sizeClass) {
  const k = roleKey(role);
  const src = AVATARS[k] || AVATARS.gemini || '';
  const label = { codex: 'Codex', gemini: 'Gemini', opus: 'Claude', deepseek: 'DeepSeek', uxreview: '体验验收' }[k];
  return `<div class="avatar-circle ${sizeClass}" title="${label}"><img src="${src}" alt="${label}" class="crop-${k}" /></div>`;
}

function formatClock(iso) {
  if (!iso) return '--:--:--';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '--:--:--';
  return d.toLocaleTimeString('zh-CN', { hour12: false });
}

function relativeTime(ms) {
  if (!ms) return '';
  if (snapshot) return formatClock(ms);
  const diff = Math.max(0, Math.floor((Date.now() - ms) / 1000));
  if (diff < 60) return `${diff}秒前`;
  if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`;
  return `${Math.floor(diff / 86400)}天前`;
}

function stageSegmentStyle(st) {
  const w = Number(st.weight) || 25;
  const p = Math.max(0, Math.min(100, Number(st.progress) || 0));
  if (st.status === 'done') {
    return `width:${w}%;background:#C8FF2E;color:#090C06;`;
  }
  if (st.status === 'active') {
    return `width:${w}%;background:linear-gradient(90deg,#FF2D55 0%,#FF2D55 ${p}%,#8F1530 ${p}%,#8F1530 100%);color:#FFFFFF;`;
  }
  if (st.status === 'concurrent_paused') {
    return `width:${w}%;background:linear-gradient(90deg,#3D5B14 0%,#3D5B14 ${p}%,#242A21 ${p}%,#242A21 100%);color:#E6F7C3;`;
  }
  return `width:${w}%;background:#1C201A;color:#8A9684;`;
}

function computePointerPos(stages, targetStatus) {
  let acc = 0;
  for (const st of stages) {
    const w = Number(st.weight) || 0;
    if (st.status === targetStatus) {
      const p = Math.max(0, Math.min(100, Number(st.progress) || 0));
      return acc + (w * p) / 100;
    }
    acc += w;
  }
  return null;
}

function renderBuildTelemetry(telemetry) {
  const chips = [];
  const dev = telemetry?.device;
  if (dev) {
    chips.push(
      `<span class="t-chip ${dev.online ? 't-device-on' : 't-device-off'}"><span class="dot ${dev.online ? 'dot-cyan pulse' : 'dot-red'}"></span>设备 ${esc(dev.detail)}</span>`
    );
  }
  const build = telemetry?.build;
  if (build?.steps) {
    for (const s of build.steps) {
      const cls = s.state === 'done' ? 't-done' : s.state === 'running' ? 't-running' : s.state === 'failed' ? 't-failed' : 't-pending';
      const mark = s.state === 'done' ? '✓' : s.state === 'running' ? '●' : s.state === 'failed' ? '✕' : '·';
      chips.push(`<span class="t-chip ${cls}">${mark} ${esc(s.label)} ${esc(s.detail)}</span>`);
    }
  }
  for (const wt of telemetry?.worktrees || []) {
    chips.push(
      `<span class="t-chip ${wt.clean ? 't-done' : 't-running'}">${esc(wt.label)} ${esc(wt.head)} ${wt.clean == null ? '状态未知' : wt.clean ? '干净' : `改动${wt.dirtyCount}`}</span>`
    );
  }
  if (!chips.length) return '';
  return `<div class="telemetry-strip">${chips.join('')}</div>`;
}

function render() {
  const root = document.getElementById('root');
  if (!state || !state.project) {
    root.innerHTML = `<div class="app-shell"><div class="panel panel-top"><div class="goal-title">正在连接 Pulse…</div></div></div>`;
    return;
  }

  const p = state.project;
  const telemetry = state.telemetry || {};
  const stages = Array.isArray(p.stages) ? p.stages : [];
  const overallPct = Math.max(0, Math.min(100, Number(p.overallProgress) || 0));
  const currentPct = Math.max(0, Math.min(100, Number(p.currentProgress) || 0));
  const outerOffset = (251.33 * (1 - overallPct / 100)).toFixed(2);
  const innerOffset = (157.08 * (1 - currentPct / 100)).toFixed(2);

  const activePtr = computePointerPos(stages, 'active');
  const pausedPtr = computePointerPos(stages, 'concurrent_paused');

  // Show concurrent lanes for ALL active + concurrent_paused stages (and done/pending compactly if needed)
  const concurrentStages = stages.filter((s) => s.status === 'active' || s.status === 'concurrent_paused');
  const rightTracks = concurrentStages.length ? concurrentStages.slice(0, 2) : stages.slice(0, 2);

  const projTabsHtml = (snapshot ? [] : state.projects || [])
    .map(
      (pr) =>
        `<button class="proj-pill ${pr.id === state.activeProjectId ? 'active' : ''}" data-proj="${esc(pr.id)}">${esc(pr.title)}</button>`
    )
    .join('');

  const liveBadgeCls = pollError ? 'live-badge error' : paused ? 'live-badge paused' : 'live-badge';
  const liveBadgeText = snapshot ? '历史快照' : pollError
    ? `重连中 · ${formatClock(state.polledAt)}`
    : paused
      ? `已暂停 · ${formatClock(state.polledAt)}`
      : `LIVE 5s · ${formatClock(state.polledAt)}`;

  const stageBarHtml = stages.length
    ? `
      <div class="stage-bar-wrap">
        <div class="stage-pointers">
          ${
            activePtr !== null
              ? `<div class="stage-pointer" style="left:${activePtr.toFixed(1)}%"><svg width="12" height="10" viewBox="0 0 12 10" fill="#FF2D55"><path d="M6 10L0 0h12L6 10z"/></svg></div>`
              : ''
          }
          ${
            pausedPtr !== null
              ? `<div class="stage-pointer" style="left:${pausedPtr.toFixed(1)}%"><svg width="12" height="10" viewBox="0 0 12 10" fill="#C8FF2E"><path d="M6 10L0 0h12L6 10z"/></svg></div>`
              : ''
          }
        </div>
        <div class="stage-bar">
          ${stages
            .map(
              (st) =>
                `<div class="stage-seg" style="${stageSegmentStyle(st)}" title="${esc(st.name)} ${st.progress}%">${esc(st.shortName)}${
                  (st.status === 'active' || st.status === 'concurrent_paused') && !String(st.shortName || '').includes('%') ? ` ${st.progress}%` : ''
                }</div>`
            )
            .join('')}
        </div>
      </div>`
    : '';

  const lanesHtml = concurrentStages.length
    ? `
      <div class="concurrent-grid">
        ${concurrentStages
          .map((st) => {
            const isActive = st.status === 'active';
            const fillColor = isActive ? '#FF2D55' : '#C8FF2E';
            const badgeHtml = isActive
              ? `<span class="tag tag-red">主攻冲刺</span>`
              : `<span class="tag tag-paused">并发刹停等合流</span>`;
            const pctColor = isActive ? '#FF3B5C' : '#C8FF2E';
            return `
              <div class="lane-card ${isActive ? 'lane-active' : 'lane-paused'}">
                <div class="lane-head">
                  <div class="lane-title-wrap">
                    <span class="dot ${isActive ? 'dot-red pulse' : 'dot-green'}"></span>
                    <span class="lane-title">${esc(st.name)}</span>
                    ${badgeHtml}
                  </div>
                  <div class="lane-pct" style="color:${pctColor}">${st.progress}%</div>
                </div>
                <div class="lane-track">
                  <div class="lane-fill" style="width:${st.progress}%;background:${fillColor};"></div>
                </div>
                <div class="lane-summary">${esc(st.summary)}</div>
                <div class="lane-wait"><strong>在等谁 / 门禁：</strong>${esc(st.waitingOn)}</div>
                ${st.provenance ? `<div class="lane-meta">${esc(st.provenance)}</div>` : ''}
              </div>`;
          })
          .join('')}
      </div>`
    : '';

  const issuesHtml = (p.openIssues || []).length
    ? `
      <div class="issues-bar">
        <div class="issues-title">遗留问题</div>
        <div class="issues-list">
          ${p.openIssues.map((it) => `<div>• ${esc(it)}</div>`).join('')}
        </div>
      </div>`
    : '';

  const coord = p.coordinator || { role: 'gemini', task: '全局统筹', subtask: '控节奏', provenance: '桌面 · Gemini · 默认', status: '在线' };
  const roles = Array.isArray(p.roles) ? p.roles : [];

  const rolesHtml = roles
    .map((r) => {
      const k = roleKey(r.role);
      return `
        <div class="role-pill role-${k}">
          <div class="role-pill-left">
            ${avatarHtml(k, 'role-avatar')}
            <div class="role-copy">
              <div class="role-task">${esc(r.task)}</div>
              <div class="role-prov">${esc(r.provenance)}</div>
            </div>
          </div>
          <span class="role-status st-${k}">${esc(r.status)}</span>
        </div>`;
    })
    .join('');

  const rightTracksHtml = rightTracks
    .map((tr, idx) => {
      const isA = idx === 0;
      const color = isA ? '#FF3B5C' : '#C8FF2E';
      return `
        <div class="track-mini ${isA ? 'track-mini-a' : 'track-mini-b'}">
          <div class="track-mini-head">
            <span style="color:${color}">${esc(tr.shortName)} · ${tr.progress}%</span>
            <span class="dot ${isA ? 'dot-red pulse' : 'dot-green'}"></span>
          </div>
          <div class="track-mini-body">${esc(tr.waitingOn || tr.summary)}</div>
          ${tr.provenance ? `<div class="track-mini-prov" style="color:${color};opacity:0.85">${esc(tr.provenance)}</div>` : ''}
        </div>`;
    })
    .join('');

  const nextStepsHtml = (p.nextSteps || [])
    .map((ns, idx) => {
      const tagCls = ns.tone === 'red' ? 'tag-red' : ns.tone === 'yellow' ? 'tag-yellow' : 'tag-dark';
      const provColor = ns.tone === 'red' ? '#C8FF2E' : ns.tone === 'yellow' ? '#FFE600' : '#A9B7A2';
      return `
        <div class="next-card next-card-${idx % 3}">
          <div class="next-card-top">
            <span class="tag ${tagCls}">${esc(ns.step)}</span>
            ${avatarHtml(ns.ownerRole, 'mini-avatar')}
          </div>
          <div class="next-action">${esc(ns.action)}</div>
          <div class="next-prov" style="color:${provColor}">${esc(ns.provenance)}</div>
        </div>`;
    })
    .join('');

  const recentMsgs = (telemetry?.bus?.recentMessages || []).slice(0, 4);
  const busFeedHtml = recentMsgs.length
    ? `
      <div class="bus-feed">
        <div class="bus-feed-head">
          <span>${snapshot ? '历史协作事件（脱敏转述）' : '本机协作最新动态（每 5 秒自动扫描磁盘）'}</span>
</div>
        ${recentMsgs
          .map(
            (m) => `
            <div class="bus-item">
              <span class="bus-time">${esc(relativeTime(m.mtimeMs))}</span>
              <span class="bus-route">${avatarHtml(m.from, 'tiny-avatar')}→${avatarHtml(m.to, 'tiny-avatar')}</span>
              <span class="bus-text">${esc(m.summary)}</span>
            </div>`
          )
          .join('')}
      </div>`
    : '';

  root.innerHTML = `
    <div class="app-shell">
      <div class="topbar">
        <div class="proj-tabs">${snapshot ? `<strong>${esc(p.title)}</strong>` : projTabsHtml}</div>
        <div class="topbar-controls">
          <span class="${liveBadgeCls}">
            <span class="dot ${pollError ? 'dot-red' : paused || snapshot ? 'dot-yellow' : 'dot-green pulse'}"></span>
            ${esc(liveBadgeText)}
          </span>
          ${snapshot ? '' : `
          <button class="ctrl-btn" id="btn-pause">${paused ? '继续刷新' : '暂停'}</button>
          <button class="ctrl-btn accent" id="btn-refresh">立即刷新</button>`}
          ${canSendMessage ? '<button class="ctrl-btn" id="btn-nudge">让Gemini巡检</button>' : ''}
        </div>
      </div>

      <!-- ZONE 1: UNIFIED OVERVIEW + FULL MULTI-CONCURRENCY LANES -->
      <section class="panel panel-top">
        <div class="overview-head">
          <div class="rings-block">
            <svg class="rings-svg" viewBox="0 0 104 104" fill="none">
              <defs>
                <linearGradient id="ringOuter" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#D8FF3B"/>
                  <stop offset="100%" stop-color="#5CE61E"/>
                </linearGradient>
                <linearGradient id="ringInner" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#FF2D55"/>
                  <stop offset="100%" stop-color="#FF5238"/>
                </linearGradient>
                <filter id="ring-glow" x="-25%" y="-25%" width="150%" height="150%">
                  <feGaussianBlur stdDeviation="2.2" result="b"/>
                  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
                </filter>
              </defs>
              <circle cx="52" cy="52" r="40" stroke="rgba(200,255,46,0.18)" stroke-width="11"/>
              <circle cx="52" cy="52" r="40" stroke="url(#ringOuter)" stroke-width="11" stroke-linecap="round"
                      stroke-dasharray="251.33" stroke-dashoffset="${outerOffset}"
                      transform="rotate(-90 52 52)" filter="url(#ring-glow)"/>
              <circle cx="52" cy="52" r="25" stroke="rgba(255,45,85,0.22)" stroke-width="11"/>
              <circle cx="52" cy="52" r="25" stroke="url(#ringInner)" stroke-width="11" stroke-linecap="round"
                      stroke-dasharray="157.08" stroke-dashoffset="${innerOffset}"
                      transform="rotate(-90 52 52)" filter="url(#ring-glow)"/>
            </svg>
            <div class="rings-metrics">
              <div>
                <div class="metric-label" style="color:#C8FF2E">整体进度</div>
                <div class="metric-val">${overallPct}%</div>
              </div>
              <div>
                <div class="metric-label" style="color:#FF3B5C">${esc(p.currentStageLabel || '当前进度')}</div>
                <div class="metric-val">${currentPct}%</div>
              </div>
            </div>
          </div>

          <div class="goal-block">
            <div class="goal-row">
              <span class="tag tag-green">整体目标</span>
              <span class="goal-title">${esc(p.overallGoal)}</span>
            </div>
            ${stageBarHtml}
            <div class="goal-row">
              <span class="tag tag-red">当前目标</span>
              <span class="goal-current">${esc(p.currentGoal)}</span>
            </div>
            <div class="goal-method">方法：${esc(p.method)}</div>
          </div>
        </div>

        ${lanesHtml}
        ${renderBuildTelemetry(telemetry)}
        ${issuesHtml}
      </section>

      <!-- ZONE 2: RESPONSIVE ANIMATED FOUR-AGENT TOPOLOGY (ZERO CLIPPING) -->
      <section class="panel panel-flow">
        <div class="flow-desktop">
          <div class="hub-card role-gemini">
            <div class="hub-left">
              ${avatarHtml(coord.role, 'hub-avatar')}
              <div>
                <div class="hub-title">${esc(coord.task)}</div>
                <div class="hub-sub">${esc(coord.subtask)}</div>
                <div class="hub-prov">${esc(coord.provenance)}</div>
              </div>
            </div>
          </div>

          <!-- Wide-screen left glowing Bezier beams -->
          <svg class="connector-svg" viewBox="0 0 46 268" fill="none">
            <defs>
              <filter id="ng1" x="-40%" y="-20%" width="180%" height="140%">
                <feGaussianBlur stdDeviation="2.6" result="b"/>
                <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
              </filter>
            </defs>
            <path d="M0 134 C24 134, 22 32, 46 32" stroke="rgba(200,255,46,0.22)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 134 C24 134, 22 32, 46 32" stroke="#C8FF2E" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam"/>
            <path d="M0 134 C24 134, 22 100, 46 100" stroke="rgba(255,230,0,0.22)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 134 C24 134, 22 100, 46 100" stroke="#FFE600" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam-2"/>
            <path d="M0 134 C24 134, 22 168, 46 168" stroke="rgba(255,255,255,0.24)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 134 C24 134, 22 168, 46 168" stroke="#FFFFFF" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam"/>
            <path d="M0 134 C24 134, 22 236, 46 236" stroke="rgba(0,212,255,0.20)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 134 C24 134, 22 236, 46 236" stroke="#00D4FF" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam-2"/>
          </svg>

          <!-- Narrow-pane vertical animated energy beam -->
          <div class="v-beam-wrap">
            <svg width="200" height="26" viewBox="0 0 200 26" fill="none">
              <path d="M100 0 C100 14, 30 10, 30 26" stroke="rgba(200,255,46,0.28)" stroke-width="3.2"/>
              <path d="M100 0 C100 14, 30 10, 30 26" stroke="#C8FF2E" stroke-width="3.2" class="flow-beam"/>
              <path d="M100 0 C100 14, 78 10, 78 26" stroke="rgba(255,230,0,0.28)" stroke-width="3.2"/>
              <path d="M100 0 C100 14, 78 10, 78 26" stroke="#FFE600" stroke-width="3.2" class="flow-beam-2"/>
              <path d="M100 0 C100 14, 122 10, 122 26" stroke="rgba(255,255,255,0.28)" stroke-width="3.2"/>
              <path d="M100 0 C100 14, 122 10, 122 26" stroke="#FFFFFF" stroke-width="3.2" class="flow-beam"/>
              <path d="M100 0 C100 14, 170 10, 170 26" stroke="rgba(0,212,255,0.28)" stroke-width="3.2"/>
              <path d="M100 0 C100 14, 170 10, 170 26" stroke="#00D4FF" stroke-width="3.2" class="flow-beam-2"/>
            </svg>
          </div>

          <div class="roles-col">${rolesHtml}</div>

          <!-- Wide-screen right glowing Bezier beams into concurrent tracks -->
          <svg class="connector-svg" viewBox="0 0 46 268" fill="none">
            <path d="M0 32 C24 32, 22 78, 46 78" stroke="rgba(200,255,46,0.25)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 32 C24 32, 22 78, 46 78" stroke="#C8FF2E" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam-2"/>
            <path d="M0 32 C26 32, 20 190, 46 190" stroke="rgba(200,255,46,0.18)" stroke-width="3.2" stroke-linecap="round"/>
            <path d="M0 32 C26 32, 20 190, 46 190" stroke="#C8FF2E" stroke-width="3.2" stroke-linecap="round" filter="url(#ng1)" class="flow-beam"/>
            <path d="M0 100 C24 100, 22 78, 46 78" stroke="rgba(255,230,0,0.26)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 100 C24 100, 22 78, 46 78" stroke="#FFE600" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam"/>
            <path d="M0 100 C24 100, 22 190, 46 190" stroke="rgba(255,230,0,0.22)" stroke-width="3.2" stroke-linecap="round"/>
            <path d="M0 100 C24 100, 22 190, 46 190" stroke="#FFE600" stroke-width="3.2" stroke-linecap="round" filter="url(#ng1)" class="flow-beam-2"/>
            <path d="M0 168 C26 168, 20 78, 46 78" stroke="rgba(255,255,255,0.22)" stroke-width="3.2" stroke-linecap="round"/>
            <path d="M0 168 C26 168, 20 78, 46 78" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" filter="url(#ng1)" class="flow-beam-2"/>
            <path d="M0 168 C24 168, 22 190, 46 190" stroke="rgba(255,255,255,0.24)" stroke-width="3.4" stroke-linecap="round"/>
            <path d="M0 168 C24 168, 22 190, 46 190" stroke="#FFFFFF" stroke-width="3.4" stroke-linecap="round" filter="url(#ng1)" class="flow-beam"/>
          </svg>

          <!-- Narrow-pane vertical animated energy beam into concurrent cards -->
          <div class="v-beam-wrap">
            <svg width="200" height="26" viewBox="0 0 200 26" fill="none">
              <path d="M60 0 C60 14, 52 12, 52 26" stroke="rgba(255,45,85,0.32)" stroke-width="3.2"/>
              <path d="M60 0 C60 14, 52 12, 52 26" stroke="#FF2D55" stroke-width="3.2" class="flow-beam"/>
              <path d="M140 0 C140 14, 148 12, 148 26" stroke="rgba(200,255,46,0.32)" stroke-width="3.2"/>
              <path d="M140 0 C140 14, 148 12, 148 26" stroke="#C8FF2E" stroke-width="3.2" class="flow-beam-2"/>
            </svg>
          </div>

          <div class="tracks-col">${rightTracksHtml}</div>
        </div>
      </section>

      <!-- ZONE 3: INDEPENDENT NEXT-STEPS MODULE + LIVE BUS FEED -->
      <section class="panel panel-next">
        <div class="next-head">
          <div class="goal-row">
            <span class="tag tag-green">接下来干什么</span>
            <span class="goal-current">${snapshot ? '历史阶段的后续任务' : '常驻面板每 5 秒同步进展'}</span>
          </div>
          <span style="font-size:11px;font-weight:700;color:#95A38E">按序推进</span>
        </div>
        ${nextStepsHtml ? `<div class="next-grid">${nextStepsHtml}</div>` : ''}
        ${busFeedHtml}
      </section>
    </div>
  `;

  // Wire controls
  root.querySelectorAll('[data-proj]').forEach((btn) => {
    btn.addEventListener('click', () => {
      selectedProject = btn.getAttribute('data-proj');
      pollNow();
    });
  });

  const pauseBtn = document.getElementById('btn-pause');
  if (pauseBtn) {
    pauseBtn.addEventListener('click', () => {
      paused = !paused;
      render();
    });
  }

  const refreshBtn = document.getElementById('btn-refresh');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', () => pollNow());
  }

  const nudgeBtn = document.getElementById('btn-nudge');
  if (nudgeBtn && canSendMessage) {
    nudgeBtn.addEventListener('click', async () => {
      try {
        await app.sendMessage({
          role: 'user',
          content: [{ type: 'text', text: `请立刻巡检一下 ${state.activeProjectId} 的最新进度并同步更新监控面板` }],
        });
      } catch {
        // ignore if unsupported on surface
      }
    });
  }
}

async function pollNow() {
  if (polling) return;
  polling = true;
  try {
    const res = await app.callServerTool({
      name: 'get_monitor_state',
      arguments: selectedProject ? { project: selectedProject } : {},
    });
    if (res?.structuredContent) {
      state = res.structuredContent;
      if (!selectedProject && state.activeProjectId) selectedProject = state.activeProjectId;
      pollError = null;
      render();
    }
  } catch (err) {
    pollError = String(err?.message || err);
    render();
  } finally {
    polling = false;
  }
}

function startPolling() {
  if (timerId) clearInterval(timerId);
  timerId = setInterval(() => {
    if (!paused && !document.hidden) pollNow();
  }, POLL_MS);
}

// Register handlers before connecting to the MCP Apps host.
if (app) {
  app.ontoolinput = ({ arguments: args }) => {
    if (args?.project) selectedProject = args.project;
  };

  app.ontoolresult = (result) => {
    if (result?.structuredContent) {
      state = result.structuredContent;
      if (!selectedProject && state.activeProjectId) selectedProject = state.activeProjectId;
      pollError = null;
      render();
    }
  };

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && !paused) pollNow();
  });
}

render();

if (app) (async () => {
  try {
    await app.connect();
    const caps = app.getHostCapabilities() || {};
    canSendMessage = Boolean(caps.message);
    if (!state) await pollNow();
    else render();
    startPolling();
  } catch (err) {
    pollError = String(err?.message || err);
    render();
  }
})();
