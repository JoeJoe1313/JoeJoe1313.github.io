---
Title: Git worktree
Date: 2026-12-01 07:00
Category: Computer Science
Tags: cs, git, version-control, tech-notes
Slug: git-worktrees
Status: published
---

A **worktree** is a directory where Git checks out the files you edit. A normal clone gives you one. Adding a *linked worktree* lets you open a second branch in another directory while you keep working in the first.

## What do worktrees share?

A **branch** is a name that points to a commit and moves forward as you commit on that branch. Linked worktrees share the repository's commits and branch names. Each worktree has its own files, its own staging area (the changes selected for the next commit), and its own `HEAD` (which branch or commit is checked out). [Git worktree documentation](https://git-scm.com/docs/git-worktree)

<figure>
<img src="{static}/images/2026-12-01-git-worktrees/git_worktree_structure.png" width="2720" height="960" class="zoomable zoomable--transparent" alt="One Git repository connects three worktrees: my-app/ on main, my-app-feature/ on feature-login, and my-app-hotfix/ on hotfix-bug.">
<figcaption>Stage a file in <code>my-app-feature/</code> and only that worktree sees the staged change. Commit it, and you can read the commit from any of the three folders with <code>git log feature-login</code>.</figcaption>
</figure>

## How is that different from switching branches?

Suppose you're halfway through building a login form when someone reports a broken RSS feed. You want to fix the feed starting from the version on `main`. Both approaches give the fix its own branch. The difference is what happens to the directory open in your editor.

<figure>
<img src="{static}/images/2026-12-01-git-worktrees/branches_vs_worktrees_comparison.png" width="2720" height="1320" class="zoomable zoomable--transparent" alt="Left: my-app/ checks out one branch at a time. Right: three folders keep main, feature-login, and hotfix-bug checked out simultaneously.">
<figcaption>With a single worktree (left), <code>git switch feature-login</code> changes the files in <code>my-app/</code>. With linked worktrees (right), you open <code>my-app-feature/</code> to work on login and <code>my-app-hotfix/</code> to fix the feed.</figcaption>
</figure>

Uncommitted edits can follow you when you switch branches if they're compatible. If the switch would overwrite them, Git stops. A new worktree created from `main` starts with its committed files, even if you've already staged half the login form elsewhere. [Git switch documentation](https://git-scm.com/docs/git-switch)

## How are worktrees actually useful?

To set up the example, start in `my-app/` with `main` checked out. Create a branch for the login form and open the new `my-app-feature/` folder in your editor.

```bash
git worktree add -b feature-login ../my-app-feature main
```

When the feed bug comes in, run these commands from `my-app/` to give the fix its own folder.

```bash
git worktree add -b hotfix-bug ../my-app-hotfix main
git worktree list
```

`-b hotfix-bug` names the new branch, `../my-app-hotfix` gives it a sibling directory, and `main` supplies its starting commit. Open `my-app-hotfix/` in a second editor window to fix and test the feed. When you return to the login form, the same edits are still staged, ready for your next commit.

The same setup helps with testing and code review.

- **Reproducing a bug.** Run the same failing test on `main` and on the proposed fix. You can compare the failures or outputs while both versions of the code are in front of you.
- **Reviewing a change.** Build a colleague's branch in a second directory while your own build keeps running in the first. Each build can write to its own local output folder, and both checkouts use the Git history you already have on disk.

Once you've committed the fix and the hotfix worktree is clean, run this from `my-app/` to remove it.

```bash
git worktree remove ../my-app-hotfix
```

Git removes the linked directory and keeps the `hotfix-bug` branch available for review or merging. For a quick change of task in a clean checkout, switching branches is enough. An extra worktree pays off when you want both versions on disk at the same time.
