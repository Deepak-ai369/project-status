#!/usr/bin/env python3
"""project_status - the client-ready status of a project, computed rather than remembered.

A services team running dozens of projects reports status by asking people how it is
going, which produces a green report and a late delivery. The same export, read properly,
says which tasks are overdue, which are waiting on something that is itself late, which
have no owner, and which dependencies form a loop so nothing can start.

Usage:
    python3 project_status.py project.json
    python3 project_status.py --selftest
"""
import argparse
import json
import sys

DONE = "done"
BLOCKED = "blocked"


def parse_date(text):
    try:
        year, month, day = (int(part) for part in str(text).split("-"))
    except (TypeError, ValueError):
        return None
    return (year, month, day)


def find_cycle(tasks):
    """A dependency loop, printed as the chain that closes it."""
    blocked_by = {task.get("id"): list(task.get("blocked_by") or []) for task in tasks}
    for start in blocked_by:
        seen = []
        stack = [start]
        while stack:
            node = stack.pop()
            if node in seen:
                return " -> ".join(seen[seen.index(node):] + [node])
            seen.append(node)
            stack.extend(blocked_by.get(node, []))
    return None


def audit(project):
    """Everything the report should not be silent about."""
    tasks = project.get("tasks") or []
    as_of = parse_date(project.get("as_of"))
    by_id = {task.get("id"): task for task in tasks}
    problems = []

    for task in tasks:
        label = task.get("id") or "?"
        due = parse_date(task.get("due"))
        status = (task.get("status") or "").lower()
        blockers = task.get("blocked_by") or []

        if not task.get("owner"):
            problems.append("%s has no owner" % label)
        if due is None:
            problems.append("%s has no readable due date" % label)
        elif as_of and due < as_of and status != DONE:
            problems.append("%s is overdue: due %s, still %s"
                            % (label, task.get("due"), status or "unknown"))

        for blocker_id in blockers:
            blocker = by_id.get(blocker_id)
            if blocker is None:
                problems.append("%s is blocked by %s, which is not in the plan" % (label, blocker_id))
                continue
            if status == DONE and (blocker.get("status") or "").lower() != DONE:
                problems.append("%s is marked done but %s is not" % (label, blocker_id))
            blocker_due = parse_date(blocker.get("due"))
            if due and blocker_due and blocker_due > due:
                problems.append("%s is due %s but waits on %s, due %s"
                                % (label, task.get("due"), blocker_id, blocker.get("due")))

        if status == BLOCKED and not blockers and not task.get("blocked_reason"):
            problems.append("%s is blocked with nothing recorded against it" % label)

    cycle = find_cycle(tasks)
    if cycle:
        problems.append("dependency loop: %s" % cycle)

    counts = {"total": len(tasks), "done": 0, "overdue": 0, "blocked": 0, "unowned": 0}
    for task in tasks:
        status = (task.get("status") or "").lower()
        due = parse_date(task.get("due"))
        if status == DONE:
            counts["done"] += 1
        elif as_of and due and due < as_of:
            counts["overdue"] += 1
        if status == BLOCKED:
            counts["blocked"] += 1
        if not task.get("owner"):
            counts["unowned"] += 1

    return {"problems": problems, "counts": counts}


def report(project):
    result = audit(project)
    counts = result["counts"]
    lines = ["%d task(s): %d done, %d overdue, %d blocked, %d without an owner."
             % (counts["total"], counts["done"], counts["overdue"],
                counts["blocked"], counts["unowned"])]
    for problem in result["problems"]:
        lines.append("  %s" % problem)
    return "\n".join(lines)


PROJECT = {
    "as_of": "2026-12-30",
    "tasks": [
        {"id": "t1", "title": "Schema", "owner": "asha", "status": "done", "due": "2026-12-10"},
        {"id": "t2", "title": "API", "owner": "ravi", "status": "blocked", "due": "2026-12-20",
         "blocked_by": ["t1"]},
        {"id": "t3", "title": "Screens", "owner": "", "status": "open", "due": "2026-12-28",
         "blocked_by": ["t2"]},
        {"id": "t4", "title": "UAT", "owner": "asha", "status": "open", "due": "2026-12-15",
         "blocked_by": ["t5"]},
        {"id": "t5", "title": "Fix", "owner": "ravi", "status": "open", "due": "2026-12-18",
         "blocked_by": ["t4"]},
        {"id": "t6", "title": "Docs", "owner": "ravi", "status": "blocked", "due": "2026-12-31"},
        {"id": "t7", "title": "Handover", "owner": "asha", "status": "done", "due": "2026-12-22",
         "blocked_by": ["t2"]},
    ],
}


def selftest():
    result = audit(PROJECT)
    problems = " | ".join(result["problems"])

    assert result["counts"] == {"total": 7, "done": 2, "overdue": 4, "blocked": 2, "unowned": 1}, result["counts"]
    assert "t3 has no owner" in problems, problems
    assert "t2 is overdue: due 2026-12-20, still blocked" in problems, problems
    assert "t7 is marked done but t2 is not" in problems, problems
    assert "t4 is due 2026-12-15 but waits on t5, due 2026-12-18" in problems, problems
    assert "t6 is blocked with nothing recorded against it" in problems, problems
    assert "dependency loop: t4 -> t5 -> t4" in problems, problems

    # A blocker that is not in the plan is its own finding.
    ghost = {"as_of": "2026-12-30", "tasks": [
        {"id": "a", "owner": "x", "status": "open", "due": "2026-12-31", "blocked_by": ["zz"]}]}
    assert "blocked by zz, which is not in the plan" in " ".join(audit(ghost)["problems"])

    text = report(PROJECT)
    assert text.startswith("7 task(s): 2 done, 4 overdue, 2 blocked, 1 without an owner."), text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Report a project's real status from its task export.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
