# Two-agent Git collaboration

- Local agent: owns its existing implementation branch (recommended develop/assignment-completion), all simulator/ANN/EA code, tests, CI, experiment data and measured results.
- Remote review agent: owns review/submission-preparation and docs/submission/ until handoff; prepares report framework, traceability and independent review. It does not change main or the local implementation branch.
- Local agent is the integration owner. Do not force-push, reset other work, or run two agents against the same checkout.

At the next clean checkpoint, local agent:
```sh
git status --short --branch
git remote -v
git fetch origin --prune
git branch -vv
git log --oneline --left-right HEAD...origin/review/submission-preparation
# Commit/test current work before integrating; use the actual development branch.
git merge --no-ff origin/review/submission-preparation
git push -u origin HEAD
```

If currently on main, create a development branch preserving current changes before integration. If existing work is on a different development branch, keep it and report its name. If the merge conflicts, preserve both streams, resolve deliberately, test and report; never use blanket ours/theirs or destructive cleanup. Do not merge into main without user approval.

After integration, the local agent owns filling measured sections of the report; coordinate any later remote report edits on a separate review branch or PR based on the latest pushed implementation commit. For every checkpoint provide branch, SHA, changed files, CI, results and unresolved blockers. Before each new edit, fetch remote changes and inspect the relevant diff.

The review agent does not monitor continuously or access the workstation. Review is initiated in chat and uses pushed source, data and reproducible evidence. Local execution must not wait for a review response.
