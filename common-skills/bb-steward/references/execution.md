# Tasks and issue ownership

## Local task template

Use `<topic>-tasks.md` only when an existing plan, tracker or simple route cannot carry the task list. Link it
from the route. Keep one row per task, update in place and link evidence instead of copying work logs.

| ID | Output and acceptance | Owner | Requires | State and evidence |
| --- | --- | --- | --- | --- |
| T1 | Upgrade eligible hosts and verify versions | worker A | inventory | running |
| T2 | Verify agreed coverage across the whole fleet | steward | T1, restored access to affected hosts (I001) | blocked |

After a result, recheck all consumers of that output. Dispatch only when all required inputs are available.
If tasks wait on each other, identify the missing input and obtain support. On takeover inspect unfinished
rows and their prerequisites. Retain completed evidence in the ledger or tracker and local Git.

## Issues

Use the existing authorized tracker when available. Otherwise keep `<topic>-issues/I001.md` beside the local
workbook. Use one source per issue. When publishing or contacting others is outside current authorization,
prepare a local handoff and identify the intended recipient without claiming delivery.

```bash
python3 scripts/steward_issues.py --file <workbook> list
python3 scripts/steward_issues.py --file <workbook> list --all
python3 scripts/steward_issues.py --file <workbook> new 'Upgrade blocked on a subset of hosts'
python3 scripts/steward_issues.py --file <workbook> set I001 transferred --owner 'Infrastructure team'
```

`list` shows active titles, states and owners. Before creating an issue, search `list --all` by topic for
prior dispositions. Fill the generated brief below its three header lines. Record changed facts, the reason
for disposition and any handoff receipt in that file. Commit with related local state. Keep the stable ID
and file even when inactive. Consult `git log -p -- <issue path>` for earlier decisions.

| State | Follow-up |
| --- | --- |
| `discussion` | Surface once. Revisit on a material impact change or user request. Only a blocking user decision needs a to-do. |
| `execution` | Link confirmed work to its tasks, verify the result before closure. |
| `transferred` | Record recipient and handoff. Follow only inputs still needed by the confirmed plan. |
| `deferred` | Record the agreed trigger. Revisit only on that event or user request. For a dated commitment use a scheduled route check. |
| `stopped` | User ended follow-up. No polling, nudges or automatic reopening. |
| `unrelated` | Exclude from this goal. Skip filing entirely if known from the outset. |
| `resolved` | Keep verification evidence. No further reminders. |

Only `discussion` and `execution` are active. For every transition out of user ownership, close the related
user to-do, remove its reminder and update any `Awaiting user` row. Record the disposition of a separate
request as `Excluded` or `Superseded` where applicable. Keep the original delivery requirement `In progress`
while acceptance is unmet. Do not close someone else's tracker item to stop local follow-up.

For example, if another team takes over remediation on affected hosts, continue eligible upgrades. Replace
`waiting on user` with the real dependency on a worker or a scheduled check of upgrade eligibility. Check the
upgrade result only. Do not ask the user for remediation updates. Report a changed delivery impact without
putting the issue back in their queue.
