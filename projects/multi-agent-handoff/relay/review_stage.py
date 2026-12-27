"""Local handoff review. The authorized coordinator supplies records and routes jobs."""
import json
import os
from pathlib import Path
from uuid import uuid4

from handoff_queue import digest, encode, load, lock, physical, write
from windows import identity

ROLES = ("reverse", "blackbox")
ACTIONS = ("start", "note", "prepare", "receive", "supplement", "decide", "finish", "status")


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
            "Independently look for a reachable counterexample. Check existing protections, "
            "the expected result, and a normal control. Report evidence or leave it open.")
        jobs["blackbox"].update(layer="system", questions=system, brief=(
            "Check every system question. For each ID give the result, observable evidence, "
            "a normal control and any gaps. Explain any inapplicable item. Submit this pass on its own."))
        if local:
            jobs["project"] = dict(info, recipient=windows["blackbox"], role="project",
                                   layer="project", request=s["slots"]["project"],
                                   questions=local, brief=(
                "Check these project cases and normal controls against the same version. "
                "Keep the first report intact. Identify each result and any missing evidence."))
        for job in jobs.values():
            job["brief"] += " Include the request ID and the version you actually checked."
        if issued:
            jobs["blackbox"]["brief"] = issued["brief"]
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
        if "corrects" in current:
            check(current["rejected_reply"] == data["rejected_reply"], "manual review required")
        else:
            current = dict(current, corrects=current["request"], request=str(uuid4()),
                           rejected_reply=data["rejected_reply"])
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
        packet["request"] = ("Check which user-visible result each proposed change would affect. "
                             "Keep a working path when the evidence supports it. Identify missing proof.")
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


def run(bus, action, data):
    check(isinstance(data, dict) and action in ACTIONS, "review input must be a JSON object")
    role, owner = identity()
    check(not os.environ.get("RELAY_MANAGED_TURN") and not bus.active(role, owner), "use a coordinator window outside a controlled turn")
    project = bus.locate(Path.cwd(), data.get("project"))
    # Keep private corrections out of shared messages, repository and client logs.
    base = Path.home() / ".local/state/four-agent-handoff" / digest(str(bus.root)) / project
    path = physical(base / "review.json")
    with lock(base / "review.lock"):
        state = load(path) if path.exists() else {"history": {}, "stages": {}}
        try:
            result = handle(state, owner, action, data)
        except LateEvidence:
            write(path, encode(state))
            raise
        if action not in ("decide", "status"):
            write(path, encode(state))
        return result
