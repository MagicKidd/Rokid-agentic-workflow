"""Paged, read-only source access for an addressed assessment."""

from fnmatch import fnmatch
import os
from pathlib import Path
from itertools import islice


def allowed(path, roots, hidden):
    # samefile also handles case-insensitive macOS volumes.
    ancestors = (path, *path.parents)
    return (
        not path.is_symlink()
        and path.resolve() == path
        and not any(
            p.exists() and p.samefile(h)
            for h in hidden
            if h.exists()
            for p in ancestors
        )
        and any(p.exists() and p.samefile(r) for r in roots for p in ancestors)
    )


def inspect_source(bus, state, action, file, query="", offset=0, limit=200):
    from handoff_queue import load

    roots = [
        Path(p)
        for p in load(bus.base(state["project"]) / "PROJECT.json")["authorized_roots"]
    ]
    cwd = Path(state["target"]["client_cwd"])
    path = cwd / file
    hidden = [bus.root]  # All relay state is accessed through scoped read/reply.
    if state["round"] == 1:
        hidden.extend(r / "discussion" for r in roots)
    if state["round"] > 1:
        topic = bus.base(state["project"]) / "topics" / state["topic"]
        shared = [topic / "messages", topic / "artifacts"]
        if any(path.is_relative_to(r) for r in shared):
            roots, hidden = [r for r in shared if r.is_dir()], []
    if not allowed(path, roots, hidden):
        raise ValueError(
            "path outside authorized sources or hidden for the blind round"
        )
    if (
        type(offset) != int
        or offset < 0
        or type(limit) != int
        or not 1 <= limit <= 1000
    ):
        raise ValueError("invalid page")
    if action == "source":
        if not path.is_file():
            raise ValueError("expected a regular source file")
        with path.open(encoding="utf-8", errors="replace") as stream:
            return "".join(islice(stream, offset, offset + limit))
    if action not in ("list", "glob", "grep") or not path.is_dir():
        raise ValueError("expected a source directory")

    def matches():
        for folder, dirs, files in os.walk(path, followlinks=False):
            here = Path(folder)
            dirs[:] = sorted(
                d for d in dirs if d != ".git" and allowed(here / d, roots, hidden)
            )
            for name in sorted(dirs + files if action == "list" else files):
                item = here / name
                if not allowed(item, roots, hidden):
                    continue
                if action == "list" or (
                    action == "glob"
                    and (
                        fnmatch(name, query)
                        or fnmatch(str(item.relative_to(path)), query)
                    )
                ):
                    yield str(item)
                elif action == "grep" and item.is_file():
                    try:
                        with item.open(encoding="utf-8") as stream:
                            for n, line in enumerate(stream, 1):
                                if query in line:
                                    yield f"{item}:{n}: {line.rstrip()}"
                    except (UnicodeError, PermissionError):
                        continue
            if action == "list":
                break

    return "\n".join(islice(matches(), offset, offset + limit))
