# project_status

The client-ready status of a project, computed rather than remembered.

A services team running dozens of projects reports status by asking people how it is going.
That produces a green report and a late delivery. The same export, read properly, says which
tasks are overdue, which are waiting on something that is itself late, which have no owner,
and which dependencies form a loop so nothing can start at all.

## Run it

```bash
python3 project_status.py project.json
python3 project_status.py --selftest
```

Input shape:

```json
{"as_of": "2026-12-30",
 "tasks": [{"id": "t2", "title": "API", "owner": "ravi", "status": "blocked",
            "due": "2026-12-20", "blocked_by": ["t1"]}]}
```

## What it reports

- counts a client can read in one line: total, done, overdue, blocked, and how many have no
  owner
- a task that is overdue against the as-of date and not done
- a task marked done while something it depends on is not done, which is the status that
  looks best and lies hardest
- a task due before the thing it waits on is due, so the plan cannot be met as written
- a task blocked by something that is not in the plan at all
- a task marked blocked with no blocker and no reason recorded
- a dependency loop, printed as the chain that closes it
- a task with no owner, which is the quietest way for work to stop

## Limits

It reads the plan, not the effort: a task can be on time in the file and late in reality, and
estimates are not modelled. It is meant to replace the status meeting's guesswork with the
plan's own arithmetic, not to replace the person who knows why something slipped.

Python 3 standard library only.

Deepak Adhikari - https://deepak-ai369.github.io
