# Git and GitHub: recommended, not required

Nothing in this kit needs git. But keeping your project in a git repository, with a private copy on GitHub, is the
best habit you can add, and Claude Code is built to work with it.

Why: the project this kit came from went weeks between commits. When it was time to write down what had been
learned, its history had to be pieced together from app-update messages and notes on Home Assistant automations.
Small, regular commits would have been that record for free.

## What it gives you

- **A way back.** Any change can be undone, and you can see exactly what changed between "it worked yesterday" and
  "it's broken today".
- **A record.** Each commit says what was built and why. Six months on, that is how you remember.
- **A second copy.** GitHub holds your code if your computer dies. A Home Assistant backup does not contain your
  apps' code.
- **Room to try things.** A branch lets Claude attempt something risky without touching the working version.
- **One place for everything.** The phone app, the Mac and TV apps, and a mirror of your Home Assistant packages
  and scripts (a `homeassistant/` folder) sit in one repository and change together.

## How to use it

1. Make a **private** repository on GitHub for the project. Private, because the code names your devices and rooms.
2. Ask Claude to commit when a feature works on the device, not before and not days later. A good commit is one
   working step with a message that says why.
3. Push after each commit, so the copy on GitHub is never far behind.
4. For a risky experiment, ask for a branch. Merge it when it works; delete it when it doesn't.
5. Use GitHub issues, or a plain `TODO.md`, to keep track of what you want next across your projects.

## What never goes in

Tokens, passwords, API keys, the MCP URL, `secrets.yaml`, signing keys, the files your apps read their Home Assistant
token from. Keep them in git-ignored files or a password manager, and check before the first push: once a secret is
pushed, treat it as leaked and replace it.

In an Expo app, put new ignore rules in a folder-level `.gitignore` or `.git/info/exclude`, not the root one (the
root file is part of the update fingerprint: `expo-phone-tablet` skill, `ota.md`).

## What Claude does

- Commits and pushes only when asked, and never to someone else's repository.
- Never stashes, resets or checks out over uncommitted work unasked. Why: one stray `git stash` in a project with
  weeks of uncommitted changes shelved all of them mid-task; they were restored, but only because it was noticed at
  once.
- Before the first push of a project, searches the tree for secrets and says what it found.
- Says so when a lot of working, uncommitted work has built up, and suggests a commit.
