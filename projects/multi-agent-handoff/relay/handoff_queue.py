"""Filesystem collaboration bus. Markdown and immutable JSON events are the durable records."""

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import uuid

from windows import (
    ROLES,
    address,
    effort_level,
    label,
    model_name,
    roots_for,
    title_text,
    window,
)

VERSION = "3.1"
DEFAULT_ROOT = Path.home() / "Documents/AgentCollab"


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def physical(path):
    if path.resolve() != path:
        raise ValueError(f"expected a physical path: {path}")
    return path


def write(path, text, *, immutable=False):
    physical(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        "w", dir=path.parent, encoding="utf-8", delete=False
    ) as draft:
        draft.write(text)
        draft.flush()
        os.fsync(draft.fileno())
    tmp = Path(draft.name)
    try:
        if immutable:
            try:
                os.link(tmp, path)
            except FileExistsError:
                if path.read_text(encoding="utf-8") != text:
                    raise ValueError(f"refusing to overwrite {path}")
        else:
            tmp.replace(path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def lock(path, *, blocking=True):
    physical(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        yield stream.fileno()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def original_body(state):
    path = Path(state["path"])
    try:
        raw = physical(path).read_bytes().decode("utf-8")
    except (OSError, ValueError) as exc:
        raise ValueError(f"message original unavailable: {path}") from exc
    if digest(raw) != state["sha256"]:
        raise ValueError(f"message digest mismatch: original changed: {path}")
    header, separator, body = raw.partition("\n---\n")
    if not separator or not header.startswith("---\n"):
        raise ValueError(f"message original has invalid Markdown: {path}")
    # Remove only the envelope when the stored digest confirms the exact text.
    if (body.startswith("\n") and body.endswith("\n")
            and digest(body[1:-1]) == state.get("intent", {}).get("body")):
        return body[1:-1]
    return body.strip()


class Bus:
    def __init__(self, root=DEFAULT_ROOT):
        self.root = Path(root).expanduser().resolve()
        self.registry = self.root / "REGISTRY.json"

    def listing(self):
        return load(physical(self.registry)) if self.registry.exists() else {}

    def configure(self, project, roots):
        name = label(project).lower()
        paths = sorted({str(Path(p).expanduser().resolve(strict=True)) for p in roots})
        if not paths or any(
            not Path(p).is_dir() or Path.home().is_relative_to(p) for p in paths
        ):
            raise ValueError("authorized roots must be specific existing directories")
        base = physical(self.root / name)
        with lock(self.root / ".registry.lock"), lock(base / ".lock"):
            registry = self.listing()
            project_file = base / "PROJECT.json"
            previous = load(project_file) if project_file.exists() else {"windows": []}
            if any(not roots_for(w["client_cwd"], paths) for w in previous["windows"]):
                raise ValueError("a registered window would fall outside the new roots")
            info = {"project": name, "collab_dir": str(base), "authorized_roots": paths}
            write(project_file, encode({**info, "windows": previous["windows"]}))
            registry[name] = info
            write(self.registry, encode(registry))
            self._views(base)

    def locate(self, cwd, project=None):
        registry = self.listing()
        matches = {
            p: max(len(x.parts) for x in hit)
            for p, entry in registry.items()
            if (hit := roots_for(cwd, entry["authorized_roots"]))
        }
        name = label(project).lower() if project else None
        if not matches:
            raise ValueError(f"{cwd} is outside the registered project roots")
        owners = [p for p, n in matches.items() if n == max(matches.values())]
        if (name and name not in owners) or (not name and len(owners) != 1):
            raise ValueError(
                f"directory belongs to {', '.join(owners)}; requested project {name}"
            )
        return name or owners[0]

    def base(self, name):
        info = self.listing().get(label(name).lower())
        if not info:
            raise ValueError("unknown project")
        return physical(Path(info["collab_dir"]))

    def _bind(
        self,
        base,
        role,
        session,
        cwd,
        title,
        default,
        mode=None,
        model=None,
        effort=None,
        assignment=None,
    ):
        if assignment is not None:
            label(assignment)
            default = False
        session = address(role, session)
        if (model is not None or effort is not None) and role not in ("codex", "opus"):
            raise ValueError(
                f"custom model/effort is only supported for codex and opus windows, not {role}"
            )
        if model is not None:
            model = model_name(model)
        if effort is not None:
            effort = effort_level(effort)
        info = load(physical(base / "PROJECT.json"))
        cwd = str(Path(cwd).resolve(strict=True))
        for other, entry in self.listing().items():
            data = (
                info
                if other == info["project"]
                else load(physical(Path(entry["collab_dir"]) / "PROJECT.json"))
            )
            if any(
                w["session_id"] == session
                and (other != info["project"] or w["role"] != role)
                for w in data["windows"]
            ):
                raise ValueError("native window belongs to another project or role")
        members = info["windows"]
        item = next((w for w in members if w["session_id"] == session), None)
        if item and not Path(cwd).is_relative_to(item["client_cwd"]):
            raise ValueError("native window has a different registered client_cwd")
        if not item:
            item = dict(
                role=role,
                session_id=session,
                client_cwd=cwd,
                title=f"{Path(cwd).name} · {role}",
                is_default=False,
                mode="discuss",
            )
            members.append(item)
        if assignment is not None:
            item["assignment"] = assignment
        if title:
            item["title"] = title_text(title)
        if mode:
            if mode not in ("work", "discuss"):
                raise ValueError("invalid mode")
            item["mode"] = mode
        if model is not None:
            item["model"] = model
        if effort is not None:
            item["effort"] = effort
        if default or (not item.get("assignment") and not any(
            w["is_default"] and w["role"] == role for w in members
        )):
            for w in members:
                if w["role"] == role:
                    w["is_default"] = w is item
        item["updated_at"] = stamp()
        write(base / "PROJECT.json", encode(info))
        return dict(item)

    def bind(
        self,
        project,
        role,
        session,
        cwd,
        title,
        default=True,
        mode=None,
        model=None,
        effort=None,
        assignment=None,
    ):
        base = self.base(self.locate(cwd, project))
        with lock(self.root / ".registry.lock"), lock(base / ".lock"):
            return self._bind(
                base,
                role,
                session,
                cwd,
                title,
                default,
                mode,
                model=model,
                effort=effort,
                assignment=assignment,
            )

    def _states(self, base):
        topics = {}
        for path in sorted(base.glob("topics/*/state/[0-9]*.json")):
            folder = path.parent.parent
            recovery = folder / "RECOVERY.md"
            if recovery.exists():
                continue
            try:
                row = load(physical(path))
                if (
                    row["topic"] != folder.name
                    or row["project"] != base.name
                    or row["state_path"] != str(path)
                    or not isinstance(row["number"], int)
                    or not all(
                        k in row
                        for k in ("id", "to", "path", "target", "sha256", "kind")
                    )
                    or not isinstance(row["target"]["session_id"], str)
                ):
                    raise ValueError("state address does not match its file")
            except (OSError, ValueError, KeyError, TypeError) as exc:
                write(
                    recovery,
                    f"# 协作状态待恢复\n\n{path.name} 读取失败：{exc}\n\n保留原有状态文件和讨论视图，暂停该议题的派发。\n",
                    immutable=True,
                )
                topics.pop(folder, None)
            else:
                topics.setdefault(folder, []).append(row)
        return [row for rows in topics.values() for row in rows]

    def events(self, state):
        path = Path(state["state_path"]).with_suffix(".events")
        return [load(physical(p)) for p in sorted(path.glob("*.json"))]

    def event(self, state, kind, **fields):
        path = Path(state["state_path"]).with_suffix(".events")
        sequence = len(self.events(state)) + 1
        write(
            path / f"{sequence:06}-{kind}.json",
            encode(dict(kind=kind, at=stamp(), **fields)),
            immutable=True,
        )

    def retry(self, state):
        path = (
            Path(state["state_path"]).parent.parent
            / ".retry"
            / f"{state['id']}.json"
        )
        if not path.exists():
            return None
        value = load(physical(path))
        if (
            value.get("id") != state["id"]
            or value.get("phase") not in ("retry", "dispatching")
            or not isinstance(value.get("attempt"), int)
            or value["attempt"] < 1
            or not isinstance(value.get("retry_after"), (int, float))
        ):
            raise ValueError("invalid retry state")
        return value

    def set_retry(self, state, **fields):
        path = (
            Path(state["state_path"]).parent.parent
            / ".retry"
            / f"{state['id']}.json"
        )
        write(path, encode({"id": state["id"], **fields}))

    def clear_retry(self, state):
        path = (
            Path(state["state_path"]).parent.parent
            / ".retry"
            / f"{state['id']}.json"
        )
        path.unlink(missing_ok=True)

    def status(self, state):
        events = self.events(state)
        read = any(e["kind"] == "read" for e in events)
        retry = self.retry(state)
        wake = next(
            (
                e["kind"]
                for e in reversed(events)
                if e["kind"]
                in (
                    "dispatching",
                    "sent",
                    "uncertain",
                    "isolated",
                    "fetched",
                    "retry",
                )
            ),
            "queued",
        )
        if wake == "retry":
            wake = "queued"
        if retry and not read:
            wake = "dispatching" if retry["phase"] == "dispatching" else "queued"
        linked = next((e["reply_id"] for e in events if e["kind"] == "replied"), None)
        artifact = state.get("artifact")
        verified = None
        if artifact:
            file = physical(Path(artifact["path"]))
            verified = (
                file.is_file()
                and hashlib.sha256(file.read_bytes()).hexdigest() == artifact["sha256"]
            )
        return {
            **state,
            "artifact_verified": verified,
            "wake": wake,
            "read": read,
            "reply_id": linked,
            "events": events,
            "retry": retry,
        }

    def find(self, key):
        key = str(uuid.UUID(key))
        for name in self.listing():
            base = self.base(name)
            with lock(base / ".lock"):
                self.recover(base)
                match = next((s for s in self._states(base) if s["id"] == key), None)
                if match:
                    return match
        raise ValueError("unknown message ID")

    def recover(self, base):
        journal = physical(base / ".pending.json")
        if not journal.exists():
            return
        tx = load(journal)
        for relative, content in tx["files"].items():
            path = physical(base / relative)
            if not path.is_relative_to(base):
                raise ValueError("invalid journal path")
            write(path, content, immutable=True)
        self._views(base)
        journal.unlink()

    def _views(self, base):
        board = [
            f"# {base.name} 项目协作看板",
            "",
            "| 议题 | 消息 | 待回复 | 待 项目负责人 拍板 |",
            "|---|---:|---|---|",
        ]
        states = self._states(base)
        for marker in sorted(base.glob("topics/*/RECOVERY.md")):
            topic = marker.parent.name
            board.append(
                f"| [{topic}](topics/{topic}/THREAD.md) | 历史记录 | [状态文件待恢复](topics/{topic}/RECOVERY.md) | — |"
            )
        grouped = {}
        for s in states:
            grouped.setdefault(s["topic"], []).append(s)
        for topic, rows in grouped.items():
            folder = base / "topics" / topic
            text = [f"# {base.name} · {topic}", ""]
            pending, decisions = [], []
            changed = None
            for s in sorted(rows, key=lambda row: row["number"]):
                path = Path(s["path"])
                try:
                    body = original_body(s)
                    status = self.status(s)
                except (OSError, ValueError, KeyError, TypeError):
                    changed = s
                    break
                text.extend(
                    [
                        f"## {s['number']:03} · {s['from']} → {s['to']} · R{s['round']}",
                        "",
                        f"[消息原件]({path.relative_to(folder).as_posix()}) · {s['created_at']}",
                        "",
                        body,
                        "",
                    ]
                )
                if s.get("artifact"):
                    text.extend(
                        [
                            f"[产物]({Path(s['artifact']['path']).relative_to(folder).as_posix()}) · SHA-256 `{s['artifact']['sha256']}`",
                            "",
                        ]
                    )
                if s["kind"] == "request" and not status["reply_id"]:
                    target = decisions if s.get("decision") else pending
                    occupancy = (
                        "；桌面窗占位待前台收件" if status["retry"] else ""
                    )
                    target.append(
                        f"{s['number']:03} {s['to']}（{'已读' if status['read'] else '未读'}{occupancy}）"
                    )
            if changed:
                path = Path(changed["path"])
                text = [
                    f"# {base.name} · {topic}",
                    "",
                    "> ⚠️ 原件已变化；为避免展示未经验证的内容，本议题线程视图已停止更新。",
                    "",
                    f"消息 {changed['number']:03}：`{path.relative_to(folder).as_posix()}`",
                    "",
                ]
                write(folder / "THREAD.md", "\n".join(text))
                board.append(
                    f"| [{topic}](topics/{topic}/THREAD.md) | {len(rows)} | 原件已变化 | — |"
                )
                continue
            write(folder / "THREAD.md", "\n".join(text))
            board.append(
                f"| [{topic}](topics/{topic}/THREAD.md) | {len(rows)} | {'、'.join(pending) or '—'} | {'、'.join(decisions) or '—'} |"
            )
        write(base / "BOARD.md", "\n".join(board) + "\n")

    def send(
        self,
        role,
        session,
        cwd,
        to,
        body,
        *,
        project=None,
        topic="general",
        title=None,
        default=False,
        to_session=None,
        mode="discuss",
        model=None,
        effort=None,
        round_no=1,
        reason=None,
        key=None,
        decision=False,
        review_return=False,
    ):
        if to not in ROLES or to == role or mode not in ("work", "discuss"):
            raise ValueError("invalid recipient or mode")
        if (model is not None or effort is not None) and to not in ("codex", "opus"):
            raise ValueError(
                f"custom model/effort is only supported for codex and opus targets, not {to}"
            )
        if model is not None:
            model = model_name(model)
        if effort is not None:
            effort = effort_level(effort)
        name = self.locate(cwd, project)
        label(topic)
        base = self.base(name)
        with lock(self.root / ".registry.lock"), lock(base / ".lock"):
            self.recover(base)
            info = load(base / "PROJECT.json")
            if (base / "topics" / topic / "RECOVERY.md").exists():
                raise ValueError(
                    "topic is isolated: historical state files require recovery"
                )
            if key and not to_session:
                original = next(
                    (r for r in self._states(base) if r["id"] == key and r["to"] == to),
                    None,
                )
                if original:
                    to_session = original["target"]["session_id"]
            target = window(info, to, to_session)
            if model is not None:
                target["model"] = model
            if effort is not None:
                target["effort"] = effort
            source = self._bind(base, role, session, cwd, title, default)
            return self._post(
                base,
                source,
                target,
                body,
                topic,
                mode,
                round_no,
                reason,
                key,
                decision=decision,
                review_return=review_return,
                model=model,
                effort=effort,
            )

    def _post(
        self,
        base,
        source,
        target,
        body,
        topic,
        mode,
        round_no,
        reason,
        key,
        parent=None,
        artifact=None,
        summary=None,
        decision=False,
        decline=False,
        review_return=False,
        model=None,
        effort=None,
    ):
        if not isinstance(body, str) or not body.strip():
            raise ValueError("expected nonempty Markdown")
        key = str(uuid.UUID(key)) if key else str(uuid.uuid4())
        kind = "reply" if parent else "request"
        intent = dict(
            topic=topic,
            mode=mode,
            round=round_no,
            kind=kind,
            source=source["session_id"],
            target=target["session_id"],
            body=digest(body),
            parent=parent["id"] if parent else None,
            summary=summary,
            decision=decision,
            decline=decline,
            reason=reason,
            artifact=[artifact[0], digest(artifact[1])] if artifact else None,
        )
        if model is not None:
            intent["model"] = model
        if effort is not None:
            intent["effort"] = effort
        if review_return:
            intent["review_return"] = True
        all_rows = self._states(base)
        if (base / "topics" / topic / "RECOVERY.md").exists():
            raise ValueError(
                "topic is isolated: historical state files require recovery"
            )
        old = next((s for s in all_rows if s["id"] == key), None)
        if old:
            if old["intent"] != intent:
                raise ValueError(
                    "message ID already has different content or addressing"
                )
            return old
        rows = [s for s in all_rows if s["topic"] == topic]
        if not parent:
            if type(round_no) != int or round_no < 1:
                raise ValueError("invalid round")
            if (
                round_no > 3 or sum(s["kind"] == "request" for s in rows) >= 24
            ) and not (reason or "").strip():
                raise ValueError("topic budget reached; supply --extend-reason")
        number = max((s["number"] for s in rows), default=0) + 1
        prefix = f"{number:03}"
        folder = base / "topics" / label(topic)
        path = folder / "messages" / f"{prefix}-{source['role']}-to-{target['role']}.md"
        meta = dict(
            id=key,
            project=base.name,
            topic=topic,
            number=number,
            kind=kind,
            created_at=stamp(),
            **{"from": source["role"], "to": target["role"], "round": round_no},
            mode=mode,
        )
        if parent:
            meta["in_reply_to"] = parent["id"]
        raw = (
            "---\n"
            + "".join(
                f"{k}: {json.dumps(v,ensure_ascii=False)}\n" for k, v in meta.items()
            )
            + "---\n\n"
            + body
            + "\n"
        )
        state_path = folder / "state" / f"{prefix}.json"
        state = dict(
            **meta,
            intent=intent,
            source=source,
            target=target,
            path=str(path),
            state_path=str(state_path),
            sha256=digest(raw),
            summary=summary,
            decision=decision,
            declined=decline,
            artifact=None,
        )
        files = {path: raw}
        if artifact:
            name, content = artifact
            dest = folder / "artifacts" / f"{prefix}-{name}"
            files[dest] = content
            state["artifact"] = {"path": str(dest), "sha256": digest(content)}
        files[state_path] = encode(state)
        if parent:
            events = Path(parent["state_path"]).with_suffix(".events")
            files[events / f"{len(self.events(parent))+1:06}-replied.json"] = encode(
                dict(kind="replied", at=stamp(), reply_id=key)
            )
        for dest in files:
            physical(dest)
            if dest.exists():
                raise ValueError(f"path already exists: {dest}")
        write(
            base / ".pending.json",
            encode({"files": {str(p.relative_to(base)): v for p, v in files.items()}}),
        )
        self.recover(base)
        return state

    def verify_target(self, s, role, session, cwd):
        if self.locate(cwd, s["project"]) != s["project"] or (role, session) != (
            s["to"],
            s["target"]["session_id"],
        ):
            raise ValueError("message is addressed to another project window")

    def read(self, key, role, session, cwd):
        s = self.find(key)
        self.verify_target(s, role, session, cwd)
        base = self.base(s["project"])
        with lock(base / ".lock"):
            self.recover(base)
            body = original_body(s)
            if not self.status(s)["read"]:
                if self.status(s)["wake"] == "queued":
                    self.event(s, "fetched", session=session)
                self.event(
                    s,
                    "read",
                    session=session,
                    read_token=uuid.uuid4().hex,
                    sha256=s["sha256"],
                )
                self.clear_retry(s)
                self._views(base)
        return body

    def has_read_receipt(self, state, session):
        return any(
            event["kind"] == "read"
            and event.get("session") == session
            and event.get("read_token")
            and event.get("sha256") == state["sha256"]
            for event in self.events(state)
        )

    def read_turn_reply(self, turn, project, role, session):
        if turn["project"] != project or turn.get("kind") == "request":
            return None
        state = self.find(turn["id"])
        if (
            state["kind"] == "reply"
            and state["project"] == project
            and (state["to"], state["target"]["session_id"]) == (role, session)
            and self.has_read_receipt(state, session)
        ):
            return state
        return None

    def reply(
        self,
        key,
        role,
        session,
        cwd,
        summary,
        *,
        body=None,
        artifact=None,
        decline=False,
    ):
        s = self.find(key)
        self.verify_target(s, role, session, cwd)
        if s["kind"] != "request" or not isinstance(summary, str) or not summary.strip():
            raise ValueError("reply requires a request and a nonblank summary")
        base = self.base(s["project"])
        with lock(base / ".lock"):
            self.recover(base)
            if not self.has_read_receipt(s, session):
                raise ValueError(
                    "read the original from its addressed window before replying"
                )
            original_body(s)
            if artifact:
                name, content = artifact
                if (
                    Path(name).name != name
                    or Path(name).suffix != ".md"
                    or not content.strip()
                ):
                    raise ValueError("expected a nonempty Markdown artifact")
            reply_id = str(uuid.uuid5(uuid.UUID(s["id"]), "reply"))
            # Only the original formal review requests a work return.
            resume = s["intent"].get("review_return") is True
            return self._post(
                base,
                s["target"],
                s["source"],
                summary
                + ("\n\n" + body if body and body.strip() != summary.strip() else ""),
                s["topic"],
                "work" if resume else s["mode"],
                s["round"],
                None,
                reply_id,
                s,
                artifact,
                summary,
                decline=decline,
                review_return=resume,
            )

    def snapshot(self, base):
        with lock(base / ".lock"):
            self.recover(base)
            return self._states(base)

    def active(self, role, session):
        for p in self.listing():
            path = self.base(p) / ".turns" / address(role, session)
            if physical(path).is_file():
                return load(path)
        return None
