# One command to get my setup on a new machine

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

`~/Projects/claude-config` installs most of my setup from an 11 Dec snapshot. Known gaps on 16 Dec: it copies an old snapshot of workboy instead of cloning it, leaves out offload's bench results and cases and the usage readings, and the `plan` skill is git-ignored in thoth.

## Questions to answer

1. Do a dry run in a clean container: what breaks or is missing?
2. Compare with common dotfile tools (chezmoi, stow and others). Worth switching?
3. How to sync data that changes daily between devices without conflicts (workboy's data folder, evidence lines, usage readings)?
4. How to move secrets safely (password manager, age, sops)?
5. Windows with WSL and macOS differences.

## Where to look

`claude-config` (`README.md`, `manifest.txt`, `install.sh`, `collect.sh`).

## What to deliver

A gap list with fixes, and a tested install log.

Write it to `../results/60-new-machine-setup-and-sync.md`.
