# Backups: set this up before anything else

A custom front end makes Home Assistant matter more, not less: every app reads it, so when it's down, everything is
down. Automatic backups that leave the machine are the first thing to have working, before any change in this kit.

Why: in the setup this kit came from, Home Assistant stopped working for no clear reason four or five times. Each
time, a recent backup in Google Drive put the whole house back, automations and all. Without it, each of those would
have been a rebuild from memory.

## The starting copy

Before the first change this kit makes, take a full backup by hand and confirm it is in Google Drive. Write down its
date. That is the starting copy: whatever happens while you build, the house can be put back exactly as it was. This
is the first setup step and it is required, not a suggestion.

## What to run

**Home Assistant Google Drive Backup** (a community add-on; add its repository
`https://github.com/sabeechen/hassio-google-drive-backup` in the add-on store, install, and sign in to Google from its
web page). It makes a Home Assistant backup on a schedule, uploads it to your Google Drive, and deletes the oldest
ones in both places so neither fills up.

Settings that worked here:

| Setting | Value | Why |
| --- | --- | --- |
| How often | every day | a day is the most you lose |
| Kept in Home Assistant | 4 | enough to restore fast without filling the disk |
| Kept in Google Drive | 60 | two months back, for a problem you notice late |

It needs the Supervisor (Home Assistant OS or Supervised). Home Assistant's own automatic backups (Settings > System >
Backups, to Home Assistant Cloud or a network share) are an alternative; they weren't used here. Whichever you pick,
the rule is the same: **automatic, daily, off the machine, and restored at least once.**

## Rules

1. **Off the machine, always.** A backup on the same disk or the same server as Home Assistant fails with it. When
   HA is a VM on a home server, the server's pool is "the same machine".
2. **Protect it and keep the key somewhere else.** A backup holds every token, password and secret in Home
   Assistant. Set a backup password (or use HA's encryption key) and store it in a password manager, not in HA:
   without it a protected backup can't be opened, and you won't have HA to look it up in.
3. **Watch it.** The add-on publishes `binary_sensor.backups_stale` and `sensor.backup_state` (last backup, next
   backup, how many are in each place). Alert when backups go stale, and show the last backup's age in the apps'
   Settings. A backup job that quietly stopped months ago is the usual way this fails.
4. **Restore one before you need to.** Download a backup from Drive and confirm it opens, or restore it onto a spare
   VM. Know the path: on a fresh install, the first-run screen offers to restore from a backup file; or install the
   add-on first, sign in to Google and restore from its page.
5. **Take a full backup by hand before risky work**: a Home Assistant or OS upgrade, removing an integration or
   add-on, a restart you're unsure of, the cleanup in `trimming-home-assistant.md`. This is on top of the per-file
   `.bak` copies this skill makes before each YAML change; those undo one edit, a backup undoes a bad day.
6. **Never delete backups to free space, and never change the backup add-on's settings, without the owner saying
   so.**

## What a Home Assistant backup doesn't cover

- **Your apps' code.** That's the git repository. Commit and push it.
- **Services on the home server** (the face and package service, the camera relay): their code is in the repo, but
  their data folders (known faces, labeled pictures) need their own copy (`server-services` skill,
  `deploy-truenas.md`).
- **Camera recordings**, which live on the recorder.
- **Accounts outside HA**: developer accounts, signing keys, push credentials. Keep those in a password manager.

## What Claude does

- Before a session that changes Home Assistant, read `sensor.backup_state` (or list backups over MCP) and say how
  old the newest backup is. If it's more than a day old or backups are stale, stop and say so first.
- Before the risky work in rule 5, ask for a fresh full backup and wait until it has uploaded.
- When HA won't start or an upgrade went wrong, say "restore the last backup" early, with its date, instead of
  hours of repair on a broken install. Then find the cause on the restored system.
