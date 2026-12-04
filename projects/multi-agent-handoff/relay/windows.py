"""Native window identities and project-directory matching."""

import os
from pathlib import Path
import re
import uuid

ROLES = ("codex", "deepseek", "gemini", "opus")
SESSION_ENV = {
    "codex": "CODEX_THREAD_ID",
    "gemini": "ANTIGRAVITY_CONVERSATION_ID",
    "opus": "CLAUDE_CODE_SESSION_ID",
    "deepseek": "DSH_SESSION_ID",
}


def address(role, value):
    prefix = "session-" if role == "deepseek" else ""
    if role not in ROLES or not isinstance(value, str) or not value.startswith(prefix):
        raise ValueError("expected a native session ID for " + role)
    return prefix + str(uuid.UUID(value[len(prefix) :]))


def identity(role=None):
    found = [
        (r, address(r, os.environ[k]))
        for r, k in SESSION_ENV.items()
        if os.environ.get(k)
    ]
    if role:
        found = [entry for entry in found if entry[0] == role]
    if len(found) != 1:
        raise ValueError(
            "run this command in the native project window for the requested role"
        )
    return found[0]


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value):
        raise ValueError(
            "expected a project or topic name containing letters, digits, _ or -"
        )
    return value


def title_text(title):
    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title) > 160
        or not title.isprintable()
    ):
        raise ValueError("a readable window title is required")
    return title.strip()


def model_name(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9._:/-]{1,100}", value
    ):
        raise ValueError("expected a valid model identifier")
    return value


def effort_level(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", value):
        raise ValueError("expected a valid reasoning effort level")
    return value


def roots_for(cwd, roots):
    path = Path(cwd).resolve(strict=True)
    return [Path(root) for root in roots if path.is_relative_to(root)]


def window(project, role, session=None):
    for item in project["windows"]:
        if item["role"] == role and (
            item["session_id"] == session if session else item["is_default"]
        ):
            return dict(item)
    raise ValueError(
        f"{project['project']} has no matching {role} window; open the project and bind it"
    )
