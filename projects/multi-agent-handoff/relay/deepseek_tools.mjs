// DSH's shared stdio transport omits the invoking window. Resolve identity at tool execution.
import { spawnSync } from 'node:child_process';

export const name = 'four-agent-handoff';
export const inject = ['tools', 'workingDirectory', 'sessionTitle'];
export function apply(ctx, config) {
  const { python, server, scope, title } = config;
  const args = ['-B', server, ...(scope ? ['--scope', scope] : [])];
  const defs = spawnSync(python, [...args, '--tools'], {encoding: 'utf8'});
  if (defs.status !== 0) throw new Error('Could not load project collaboration tools');
  const allowed = [];
  for (const spec of JSON.parse(defs.stdout)) {
    const name = 'mcp__four_agent_handoff__' + spec.name;
    allowed.push(name);
    ctx.tools.register({
      name, description: spec.description, parameters: spec.inputSchema,
      output: { schema: {type: 'string'}, render: (_, s) => [{type: 'text', text: s}] },
      async execute(arguments_, exec) {
        if (!exec.agent) throw new Error('Missing native DSH caller');
        const cwd = await ctx.workingDirectory.ensure(exec.agent, exec.signal);
        const session = exec.agent.session.header.id;
        const request = {jsonrpc:'2.0', id:1, method:'tools/call', params:{name:spec.name, arguments:arguments_}};
        const child = spawnSync(python, args, {cwd, env:{...process.env, DSH_SESSION_ID:session},
          input:JSON.stringify(request)+'\n', encoding:'utf8', maxBuffer:16*1024*1024});
        if (child.status !== 0) throw new Error('Project collaboration tool failed');
        const answer = JSON.parse(child.stdout).result;
        const text = answer.content[0].text;
        if (answer.isError) throw new Error(text);
        return text;
      }
    });
  }
  if (scope || title) ctx.on('agent/created', async ({agent}) => {
    if (scope && config.discuss) agent.ctx.tools.restrict({allow:allowed});
    if (title) await ctx.sessionTitle.rename(agent.session, title);
  }, {global:true});
  ctx.reflect.provide('relayWindowTools', true);
}
