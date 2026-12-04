# 启动规则的使用方法

这些文件是现行启动规则中工程条款的脱敏转述。团队共同条款见 [team.md](team.md)。选用对应项目规则时保留已有规则和项目要求，确认角色与权限后再合并。

## 各模型的个人工作原则与本地规则

这里是四份个人配置的脱敏版，保留各自的工作方法、核验习惯和授权边界。

- Codex · [AGENTS.md](personal/codex/AGENTS.md)
- Claude Code · [CLAUDE.md](personal/claude/CLAUDE.md)
- Gemini · Antigravity · [engineering-habits.md](personal/gemini/engineering-habits.md)
- DeepSeek Harness · [AGENTS.md](personal/deepseek/AGENTS.md)

## 启动规则加载方式

| 模型与客户端 | 规则 | 加载方式 |
| --- | --- | --- |
| OpenAI 模型 · Codex | [AGENTS.md](codex/AGENTS.md) | 用项目的 `AGENTS.md` 承载并在项目目录开启会话 |
| Claude Opus · Claude Code | [CLAUDE.md](claude/CLAUDE.md) | 用项目的 `CLAUDE.md` 承载并从该目录启动 Claude Code |
| Gemini · Antigravity | [始终启用的规则](gemini/engineering.md) | 在 Antigravity 的项目 Rules 新建或导入，选择始终启用 |
| DeepSeek 模型 · DeepSeek Harness | [AGENTS.md](deepseek/AGENTS.md) | 现行配置由 DeepSeek Harness 的用户规则 `~/.dsh/AGENTS.md` 载入，先在测试账户合并并打开指定项目会话 |

共享总线另有可选 [four-agent-handoff Skill](../relay/skill/SKILL.md)。它描述发件、读件、回信和窗口规则。单个模型专属规则和团队共同条款可独立阅读与使用。
