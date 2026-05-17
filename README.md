# proj

> **Terminal project manager** — browse, search, open, and check git status of all your projects from one place.

<p align="center">
  <img src="https://img.shields.io/github/license/GODONG-DN/projcli" alt="License">
</p>

---

## The problem

You have 30+ projects scattered across your disk. Finding one means `cd ~/Projects/something` from memory. And you never know which ones have uncommitted work.

## What proj does

```
proj ls        # see all your projects with git status at a glance
proj scan      # auto-discover git repos on your disk
proj open my-project  # fuzzy find and open
proj status    # summary: 12 clean, 3 dirty
proj tui       # interactive browser (pip install projcli[tui])
```

---

## Quickstart

```bash
pip install projcli

# If you have textual installed:
pip install projcli[tui]
```

```bash
proj scan                    # auto-discover all git repos
proj ls                      # beautiful table with lang/status/branch
proj ls --dirty              # only ones with uncommitted changes
proj open my-awesome-project # open in file explorer
proj add ~/work/secret-repo  # manually register one
proj rm old-project          # remove from index
```

---

## Example output

```
$ proj ls

12 projects

+--------------------------+
| Name       | Lang  | Branch | Status | Last     |
|------------+-------+--------+--------+----------|
| dotfiles   | ?     | master | clean  | 2026-01  |
| mcphub     | Python| master | 2M     | 2026-05  |
| old-blog   | JS/TS | main   | clean  | 2025-11  |
| reqcli     | Python| master | 1S/1M  | 2026-05  |
+--------------------------+

$ proj status
  4 clean  1 dirty  5 total
  reqcli — 1S/1M on master
```

---

## TUI mode

```
proj tui
```

Interactive browser with keyboard navigation:
- `j/k` or arrows — move selection
- `Enter` or `o` — open project in file explorer
- `/` — search/filter
- `r` — refresh git status
- `d` — delete from index
- `a` — add current directory

---

## Disclaimer

proj only reads your filesystem metadata and runs `git status`. It does not send data anywhere. Your project list stays in `~/.config/proj/projects.json`.

---

## License

Open-source under the MIT License. © [GODONG-DN](https://github.com/GODONG-DN)
