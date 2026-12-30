"""Local handoff review. The authorized coordinator supplies records and selects fresh recipients."""
import json
import os
import re
import time
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from handoff_queue import digest, encode, load, lock, physical, write
from windows import identity

ROLES = ("reverse", "blackbox")
ACTIONS = ("launch", "collect", "start", "note", "prepare", "receive", "supplement", "decide", "finish", "status")


class LateEvidence(ValueError):
    """Archive an accepted correction while keeping the original review frozen."""


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(data, *names):
    check(isinstance(data, dict), "object required")
    check(all(isinstance(data.get(k), str) and data[k].strip() for k in names),
          "expected nonempty text: " + ", ".join(names))
    return {key: data[key] for key in names}


def questions(topic_names):
    # Reviewers receive the observable challenge and its normal control only.
    bank = load(Path(__file__).with_name("review_cases.json"))
    check(isinstance(topic_names, list) and all(isinstance(t, str) for t in topic_names),
          "topics must be an array of strings")
    # Older callers still supply topics. They no longer narrow the system pass.
    check(set(topic_names) <= {q["topic"] for q in bank}, "unknown review topic")
    return [dict(id=q["id"], revision="1", input=q["input"], criterion=q["criterion"])
            for q in bank]


def update(records, rows):
    check(isinstance(rows, list), "rows must be an array")
    for row in rows:
        source = fields(row, "source")["source"]
        prior = records.setdefault(source, {})
        for k, v in row.items():
            if v is None or v == "":
                continue
            check(k not in prior or prior[k] == v, "changed record: keep a separate source")
            prior[k] = v


def reconcile(records):
    pending, linked = [], []
    for source, row in records.items():
        if row.get("retired_reason"):
            fields(row, "retired_reason")
            continue
        required = ("quote", "response", "response_source")
        if row.get("kind") == "review":
            required = ("evidence",)
        use = row.get("use", {})
        check(isinstance(use, dict), "invalid use")
        changed = row.get("later_correction_source")
        if changed:
            fields(row, "later_correction_source")
        if row.get("later_correction"):
            fields(row, "later_correction")
        if (not all(isinstance(row.get(k), str) and row[k].strip() for k in required)
                or bool(changed) != bool(row.get("later_correction"))
                or (changed and use.get("reviewed_correction") != changed)
                or use.get("approved") is not True):
            pending.append(source)
            continue
        question = fields(use.get("question"), "id", "revision", "input", "criterion")
        if question not in linked:
            linked.append(question)
    return pending, linked


def active_job(s, role):
    if role == "project":
        check("blackbox" in s["answers"], "system review required")
    check(role in s.get("jobs", {}), "no matching assignment")
    return s.get("supplements", {}).get(role) or s["jobs"][role]


def handle(state, owner, action, data):
    scope = fields(data, "task", "stage", "round")
    key = json.dumps(list(scope.values()), ensure_ascii=False)
    records = state["history"].setdefault(json.dumps([scope["task"], scope["stage"]]), {})
    stages = state["stages"]
    if action == "start":
        check(data.get("authorized") is True, "authorized formal assignment required")
        brief = fields(data, "author", "original", "goal", "idea", "instruction")
        topics = data.get("topics", [])
        questions(topics)
        if key not in stages:
            stages[key] = dict(owner=owner, brief=brief, topics=topics, answers={},
                               slots={r: str(uuid4()) for r in (*ROLES, "project")})
        check(stages[key]["brief"] == brief and stages[key]["topics"] == topics,
              "scope changed: use a new round")
    check(key in stages, "start the assignment first")
    s = stages[key]
    check(s["owner"] == owner, "different coordinator")
    if action in ("start", "prepare", "note", "finish"):
        update(records, data.get("rows", []))
    # Preserve the evidence used for this review, including incomplete corrections.
    if action == "start" and "jobs" not in s:
        s["checked"] = data.get("checked") is True
    pending, linked = reconcile(records)
    evidence = digest(json.dumps([linked, {k: records[k] for k in pending}], sort_keys=True))
    changed = "jobs" in s and s.get("evidence") != evidence
    if action == "prepare":
        info = fields(data, "version", "candidate", "limits")
        info.update(goal=s["brief"]["goal"], stage=scope["stage"])
        if data.get("share_intent") is True:
            info.update(fields(s["brief"], "original", "idea"))
        windows = fields(data.get("windows"), *ROLES)
        unavailable = {owner, s["brief"]["author"]}
        for other in stages.values():
            if other is not s:
                unavailable.update(other.get("windows", {}).values())
        check(len(set(windows.values())) == 2 and unavailable.isdisjoint(windows.values()),
              "two fresh independent recipients required")
        # A retry must preserve the previously issued questions and instructions.
        issued = s.get("jobs", {}).get("blackbox")
        system = issued["questions"] if issued else questions(s["topics"])
        items = {q["id"]: q for q in system}
        for q in linked:
            check(items.setdefault(q["id"], q) == q, "question or criterion mismatch")
        local = [q for q in linked if q not in system]
        jobs = {role: dict(info, recipient=windows[role], request=s["slots"][role], role=role)
                for role in ROLES}
        jobs["reverse"]["brief"] = (
            "Independently challenge a design assumption against the user's goal. Trace a reachable "
            "counterexample through existing protections to the actual consequence. Check a normal control. "
            "Distinguish the observed problem from its proposed cause. Could existing capabilities "
            "fulfill the original design more simply without shifting the cost elsewhere? "
            "Give evidence or label the hypothesis and say what would disprove it. Weigh harm with and "
            "without a change. If the plan holds, say why. Otherwise offer an alternative as a proposal.")
        jobs["blackbox"].update(layer="system", questions=system, brief=(
            "Check every system question against its stated criterion. For each ID compare expected and "
            "observed outcomes, give evidence, a normal control and gaps. Explain inapplicable items. "
            "Show how the check would catch a known error. Keep suggestions separate. Submit this pass on its own."))
        if local:
            jobs["project"] = dict(info, recipient=windows["blackbox"], role="project",
                                   layer="project", request=s["slots"]["project"],
                                   questions=local, brief=(
                "Check these project cases and normal controls against the same version and agreed outcomes. Keep fixes separate from criteria. "
                "Keep the first report intact. Identify each result and any missing evidence."))
        context = data.get("review_context", {})
        check(isinstance(context, dict) and all(
            role in ROLES and isinstance(text, str) and text.strip() for role, text in context.items()
        ), "review_context accepts nonempty text for blackbox or reverse")
        for name, job in jobs.items():
            role = "blackbox" if name == "project" else name
            if role in context:
                job["review_context"] = context[role]
            job["brief"] += (
                " Form your own judgment from the authorized originals, observations and dependencies. "
                "Do not seek answer keys or other verdicts. State what you could not verify if evidence is missing. "
                "Start with the intended outcome, beyond the current code. Within your role, assess how "
                "the architecture preserves the design intent with clear, cohesive responsibilities, "
                "or walk through what a user actually experiences. Trace relevant upstream conditions, "
                "decisions, safeguards and fallbacks to the downstream result as far as your evidence allows. "
                "Separate predictions from observations and flag gaps. For a design, check the author's chosen "
                "path from input to outcome in concrete steps, code or pseudocode. Flag a missing step instead "
                "of assuming it works. Distinguish required constraints from optional methods. "
                "For each confirmed issue, inspect the actual implementation or proposed design path. Recommend a feasible change at a specific point, explain its tradeoff and how to verify the user outcome. If evidence is missing, name the next concrete check. Leave room for better solutions. "
                "Cite the request ID and version. Use the exact version as the reply summary "
                "and put the report in the reply body.")
        if data.get("share_intent") is True:
            for name, job in jobs.items():
                if job.get("questions"):
                    job["brief"] += (" Write one plain line per question. Start each line with the exact ID "
                                     "in square brackets followed by a space and your finding. No tables.")
        if issued:
            for name, job in jobs.items():
                if name in s["jobs"]:
                    job["brief"] = s["jobs"][name]["brief"]
        if changed and data.get("rows"):
            check(s["windows"] == windows and all(s["jobs"]["reverse"][k] == v for k, v in info.items()),
                  "delivery changed: check version and record corrections separately")
            raise LateEvidence("late evidence saved: review the affected work in a new round")
        check(not changed and s.get("jobs", jobs) == jobs, "frozen delivery changed: use a new round")
        s.setdefault("windows", windows)
        if "jobs" not in s:
            s.update(jobs=jobs, checked=data.get("checked") is True, pending_at_send=pending, evidence=evidence)
    if action == "supplement":
        check(not changed, "evidence changed: use a new round")
        role = fields(data, "role", "rejected_reply")["role"]
        current = active_job(s, role)
        check(role not in s["answers"], "answer already sealed")
        if "routes" in s:
            check(s.get("rejected", {}).get(role) == data["rejected_reply"],
                  "use the rejected reply ID returned for this role by collect")
        if "corrects" in current:
            check(current["rejected_reply"] == data["rejected_reply"], "manual review required")
        else:
            current = dict(current, corrects=current["request"], request=str(uuid4()),
                           rejected_reply=data["rejected_reply"])
            if reason := s.get("feedback", {}).get(role):
                current["brief"] += " Correction: " + reason
            s.setdefault("supplements", {})[role] = current
        return dict(next_job=current)
    if action == "receive":
        receipt = fields(data, "role", "sender", "request", "version", "text")
        role = receipt["role"]
        job = active_job(s, role)
        check(job and job["recipient"] == receipt["sender"]
              and all(job[k] == receipt[k] for k in ("request", "version")), "wrong receipt")
        check(s["answers"].setdefault(role, receipt["text"]) == receipt["text"],
              "original answer sealed")
    jobs = s.get("jobs", {})
    missing = [r for r in (jobs or ROLES) if r not in s["answers"]]
    if action == "finish" and changed and data.get("rows"):
        fields(data, "decision", "verification")
        raise LateEvidence("late evidence saved: review the affected work in a new round")
    if action in ("decide", "finish"):
        check(not missing, "missing review")
        check(not changed, "evidence changed: use a new round for the affected work")
    if action == "decide":
        packet = fields(s["jobs"]["reverse"], "goal", "version", "limits", "candidate", "stage")
        packet["answers"] = list(s["answers"].values())
        packet["review_roles"] = list(s["answers"])
        packet.update(pending_count=len(pending), checked=s["checked"],
                      project_count=len(jobs.get("project", {}).get("questions", [])))
        packet.update(fields(s["brief"], "original", "idea", "instruction"))
        packet["request"] = (
            "Keep approved project checks in scope even when you stage the retest. "
            "This is a proposal. Claim a recorded decision only after a successful finish receipt. "
            "If evidence changes, save it and reopen review before deciding. "
            "Before reporting success, match each claim to the latest complete evidence for the requested version and conditions. Keep gaps open and check the next action after a correction. "
            "State which review finding changed your next action, or why the evidence supports keeping it. "
            "Check the actual roles and proposals against current instructions and corrections. Preserve "
            "the user outcome and required constraints. Accept sound alternatives to suggestions. "
            "When diagnosing a problem, separate observations from explanations. What evidence would "
            "overturn the diagnosis? Check whether existing capabilities can meet the design intent "
            "more simply. Trace how feedback corrects the deviation and verify the end-to-end effect. "
            "For a design, verify the chosen implementation against the intended architecture or user "
            "experience. If only the concept is clear, request the missing steps, code or pseudocode "
            "from the designer and leave approval pending. Compare keeping the plan, a local alternative "
            "that relaxes an assumption and a broader change under identical inputs. Weigh total user "
            "cost and safety. Keep a sound plan when justified. For changes, name the affected part and how. "
            "Trace a successful input through the final selection to what the user receives and how often. "
            "Specify an independent baseline and a deliberate known fault the same check must catch. "
            "Protect normal behavior and distinguish existing defects from regressions. "
            "Give an executable retest and state what is still unverified.")
        if data.get("release_questions") is True:
            packet["reviewed_conditions"] = jobs["blackbox"]["questions"] + jobs.get("project", {}).get("questions", [])
        return packet
    if action == "finish":
        result = fields(data, "decision", "verification")
        check(s.setdefault("closure", result) == result, "original decision sealed")
    response = dict(pending=pending, linked=len(linked), missing=missing, evidence_changed=changed,
                    checked=s["checked"], recorded="closure" in s, prepared="jobs" in s)
    if action == "prepare":
        response["jobs"] = {r: active_job(s, r) for r in ROLES if r in missing}
    if not changed and "project" in jobs and "project" in missing and "blackbox" not in missing:
        response["next_job"] = active_job(s, "project")
    if jobs:
        response["project_count"] = len(jobs.get("project", {}).get("questions", []))
    if action == "status" and "closure" in s:
        response["closure"] = s["closure"]
    return response


def stage_for(state, scope):
    return state["stages"][json.dumps(list(scope.values()), ensure_ascii=False)]


def destinations(bus, project, windows, role):
    entries = load(bus.base(project) / "PROJECT.json")["windows"]
    targets = {}
    for name, sid in windows.items():
        matches = [w["role"] for w in entries if w["session_id"] == sid]
        check(len(matches) == 1 and matches[0] not in (role, "deepseek"),
              "bind an eligible independent reviewer for " + name)
        targets[name] = matches[0]
    return targets


def advance(bus, project, role, owner, state, path, action, data, cwd):
    """One durable assignment. Replays use the same addressed request IDs."""
    scope = fields(data, "task", "stage", "round")
    if action == "launch":
        check(data.get("checked") is True, "check for corrections before launch")
        handle(state, owner, "start", data)
        s = stage_for(state, scope)
        check("jobs" not in s or "routes" in s, "manual review already prepared")
        handle(state, owner, "prepare", dict(data, share_intent=True))
        routes = destinations(bus, project, s["windows"], role)
        check(s.setdefault("routes", routes) == routes, "recipient changed")
        write(path, encode(state))  # Persist identities before the first queue operation.
    status = handle(state, owner, "status", scope)
    s = stage_for(state, scope)
    check("routes" in s, "launch the authorized assignment first")
    check(not status["evidence_changed"], "corrections saved: launch a fresh round")
    check(s["routes"] == destinations(bus, project, s["windows"], role), "recipient changed")
    topic = "review-" + s["slots"]["blackbox"]
    messages = {m["id"]: m for m in bus.snapshot(bus.base(project)) if m["topic"] == topic}
    replies = {m["in_reply_to"]: m for m in messages.values() if m["kind"] == "reply"}
    delivery, read, issues, wake = {}, [], {}, {}
    for name in (*ROLES, "project"):
        if name not in s["jobs"] or (name == "project" and "blackbox" not in s["answers"]):
            continue
        job = active_job(s, name)
        rid, sid = job["request"], job["recipient"]
        delivery[name] = rid
        if name in s["answers"]:
            read.append(name)
            continue
        target = s["routes"]["blackbox" if name == "project" else name]
        body = encode(job).strip()
        sent = messages.get(rid)
        if sent is None:
            sent = bus.send(role, owner, cwd, target, body, project=project,
                            topic=topic, key=rid, to_session=sid, mode="discuss", review_return=True)
        check(sent["source"]["session_id"] == owner and sent["target"]["session_id"] == sid
              and sent["to"] == target and sent["mode"] == "discuss"
              and sent["intent"]["body"] == digest(body), "review delivery mismatch")
        wake[name] = bus.status(sent)["wake"]
        if not bus.has_read_receipt(sent, sid):
            continue
        read.append(name)
        reply = replies.get(rid)
        if not reply:
            continue
        check(reply["source"]["session_id"] == sid and reply["from"] == target
              and reply["target"]["session_id"] == owner and reply["to"] == role,
              "wrong reply window")
        raw = bus.read(reply["id"], role, owner, cwd)
        version, _, text = raw.partition("\n")
        text = text.strip()
        missing = [q["id"] for q in job.get("questions", [])
                   if not re.search(r"(?m)^[ \t]*(?:[-*] )?\[" + re.escape(q["id"])
                                    + r"\][ \t]+\S", text)]
        if reply["declined"] or version != job["version"] or not text or missing:
            if reply["declined"]:
                reason = "review declined: read the reply and supply missing evidence in a fresh round"
            elif version != job["version"]:
                reason = "Use the exact version as the summary and resend the complete report."
            elif not text:
                reason = "The report body was empty. Resend the complete report."
            else:
                reason = ("Resend the full report. Start each missing line with [ID], a space "
                          "and a finding. Missing or unreadable IDs: " + ", ".join(missing))
            if s.setdefault("rejected", {}).get(name) != reply["id"]:
                s["rejected"][name] = reply["id"]
                s.setdefault("feedback", {})[name] = reason
                write(path, encode(state))
            issues[name] = dict(rejected_reply=reply["id"], missing_ids=missing, reason=reason)
            continue
        handle(state, owner, "receive", dict(scope, role=name, request=rid,
                                            sender=sid, version=version, text=text))
        write(path, encode(state))
    result = handle(state, owner, "status", scope)
    result.pop("next_job", None)
    result.update(delivery=delivery, wake=wake, read=read, received=list(s["answers"]), issues=issues)
    return result


def storage(bus, project):
    # Keep private corrections out of shared messages, repository and client logs.
    return Path.home() / ".local/state/four-agent-handoff" / digest(str(bus.root)) / project


def check_coordinator(bus, project, role, owner):
    turn = bus.active(role, owner)
    managed = os.environ.get("RELAY_MANAGED_TURN")
    if not turn and not managed:
        return
    check(turn and turn["mode"] == "work" and (not managed or turn["id"] == managed),
          "use a coordinator window outside a controlled turn")
    reply = bus.read_turn_reply(turn, project, role, owner)
    check(reply and reply["mode"] == "work", "read the addressed work reply first")


def matches(s, owner, reply):
    return (s["owner"] == owner and "routes" in s
            and reply["topic"] == "review-" + s["slots"]["blackbox"]
            and any(active_job(s, name)["request"] == reply["in_reply_to"]
                    for name in s["jobs"] if name != "project" or "blackbox" in s["answers"]))


def resume_report(bus, reply, role, owner, cwd):
    """Normal owner read. Reuse collection, never manufacture a decision."""
    project = reply["project"]
    base = storage(bus, project)
    path = physical(base / "review.json")
    try:
        check_coordinator(bus, project, role, owner)
        with lock(base / "review.lock"):
            state = load(path)
            for key, s in state["stages"].items():
                if matches(s, owner, reply):
                    break
            else:
                return "No matching active review. Do not advance.\n\n"
            if "closure" in s:
                return "Decision already recorded. Do not repeat the handoff.\n\n"
            scope = dict(zip(("task", "stage", "round"), json.loads(key)))
            status = advance(bus, project, role, owner, state, path, "collect", scope, cwd)
    except (ValueError, OSError) as exc:
        return f"Review paused. Do not advance. {exc}\n\n"
    info = json.dumps(dict(scope=scope, status=status), ensure_ascii=False)
    if status["issues"]:
        action = ("Check the original first. For a format error use review supplement once "
                  "with scope, role and rejected_reply, then review collect. Resolve missing "
                  "evidence separately. Do not release.")
    elif status["missing"]:
        action = "Wait for remaining reports. They return here automatically."
    else:
        action = ("Run agent-handoff review decide with this scope on stdin. Check the evidence, "
                  "then record your decision and verification with review finish. "
                  "Continue only authorized work after a successful receipt.")
    return "Review return (not part of the report)\n" + info + "\n" + action + "\n\n"


def step(bus, action, data):
    check(isinstance(data, dict) and action in ACTIONS, "review input must be a JSON object")
    role, owner = identity()
    project = bus.locate(Path.cwd(), data.get("project"))
    check_coordinator(bus, project, role, owner)
    base = storage(bus, project)
    path = physical(base / "review.json")
    with lock(base / "review.lock"):
        state = load(path) if path.exists() else {"history": {}, "stages": {}}
        try:
            if action in ("launch", "collect"):
                return advance(bus, project, role, owner, state, path, action, data, Path.cwd())
            if action == "receive":
                handle(state, owner, "status", data)
                check("routes" not in stage_for(state, fields(data, "task", "stage", "round")),
                      "use collect for an automatic assignment")
            result = handle(state, owner, action, data)
        except LateEvidence:
            write(path, encode(state))
            raise
        if action not in ("decide", "status"):
            write(path, encode(state))
        return result


def run(bus, action, data):
    """Keep foreground collection bounded. Never sleep under a review or bus lock."""
    wait = data.get("wait_seconds", 0) if isinstance(data, dict) else 0
    check(type(wait) is int and 0 <= wait <= 300, "wait_seconds must be an integer from 0 to 300")
    if not wait or action not in ("launch", "collect"):
        return step(bus, action, data)
    role, owner = identity()
    # A delivered owner turn already has a driver. Let the next reply wake it.
    if bus.active(role, owner) or os.environ.get("RELAY_MANAGED_TURN"):
        return step(bus, action, data)
    base = bus.base(bus.locate(Path.cwd(), data.get("project")))
    # Reuse dispatch's per-window lock. Other windows and ordinary queue writes
    # stay live. A late reply remains queued when this process exits.
    with ExitStack() as held:
        try:
            held.enter_context(lock(base / ".dispatch" / owner, blocking=False))
        except BlockingIOError:
            # Another delivery is in progress. Do one pass without waiting.
            return step(bus, action, data)
        return foreground(bus, action, data, wait)


def foreground(bus, action, data, wait):
    deadline = time.monotonic() + wait
    result = step(bus, action, data)
    while result["missing"] and not result["issues"]:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or any(v in ("uncertain", "isolated") for v in result["wake"].values()):
            break
        time.sleep(min(2, remaining))
        result = step(bus, "collect", data)
    return result
