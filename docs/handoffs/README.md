# Handoffs between agents

**Rule (Terry, 2026-12-29):** every piece of work that ends with something for GPT or for the PC
Claude Code session gets a file here, so Terry never has to copy and paste between them. A chat
"copy card" may still be posted, but the file is the source.

## Layout

| Folder | Who reads it |
|---|---|
| `for_gpt/` | GPT (6.3 Astra, in its own worktree on Terry's PC, e.g. `C:\Ziptide-gpt`) |
| `for_pc_claude/` | The Claude Code session on Terry's PC (`C:\Ziptide`, owns the Unity editor) |
| `for_cloud_claude/` | Claude sessions that work only through GitHub (Duet threads, Claude on the web) |
| top level | older handoffs (kept as history) |

File name: `YYYY-MM-DD_<topic>.md`. One handoff per file; never edit a sent handoff, add a new dated
file that says what it replaces.

Each file is self-contained: what was done, where it is (PR number, branch, folder), what to read
first, what to do, what not to do, what is waiting on Terry, and what to report back.

## Reading a handoff that is not on `main` yet

Handoffs are written on the branch of the PR they belong to. Until Terry merges it:

```
git fetch origin <branch>
git show origin/<branch>:docs/handoffs/for_gpt/<file>.md
```

## Replying

A reply goes in the folder of the agent it is for: GPT answering the PC session writes in
`for_pc_claude/`, and anyone answering a cloud Claude session writes in `for_cloud_claude/`. Cloud
Claude can only read GitHub, so a reply for it must be pushed to a branch (a `gpt/<topic>` branch is
fine). `docs/handoff_queue/` is a different, older mechanism for CI coordination; don't use it for these.

## Finding the newest handoff

Files are dated, so list the folder for you and read the newest first (`ls docs/handoffs/for_gpt/`).
There is no index table on purpose: several PRs add handoffs at once, and a shared table would make
them conflict.
