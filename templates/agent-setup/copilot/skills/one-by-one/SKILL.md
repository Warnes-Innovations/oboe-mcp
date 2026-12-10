---
name: one-by-one
description: Process multiple items sequentially with priority scoring and focused navigation. Use when the user asks to work through a list of tasks, findings, or decisions one item at a time, or when resumable OBO session state is needed.
---

<!--
Copyright (C) 2026 Gregory R. Warnes
SPDX-License-Identifier: AGPL-3.0-or-later

This file is part of Oboe MCP.
For commercial licensing, contact greg@warnes-innovations.com
-->

Process multiple items sequentially with priority scoring, dependency analysis, and persistent session state.

## When to Use

- The user asks to process tasks, findings, or decisions one by one.
- The work contains multiple items that need explicit sequential approval.
- The agent needs resumable state across long conversations or handoffs.
- The task needs durable tracking rather than relying only on chat history.
- The work may need reprioritization, blocker tracking, or nested sub-sessions.

## Session Management

Prefer the `oboe-mcp` MCP tools for `.github/oboe_sessions/` state.
Do not read or write session JSON directly when the MCP tools can perform the operation.
If `oboe-mcp` is unavailable, fall back to `oboe-cli` (`oboe-cli` if installed, otherwise `uvx --from oboe-mcp oboe-cli`; it needs Python 3.10 or newer, so on a host whose `python3` is older use `uvx` or a venv) and say you did. Every MCP operation below has a CLI subcommand (`oboe-cli --help`). Use `--base-dir` to choose where `.github/oboe_sessions/` lives, and keep it out of a public-bound repo's tree. Never fall back to editing session JSON directly.

## Key Operations

| Operation | How |
|-----------|-----|
| List existing sessions | `oboe_list_sessions(base_dir, status_filter?)` |
| Create new session | `oboe_create(base_dir, title, description, items?=[...])` |
| Merge into session | `oboe_merge_items(session_file, items=[...], base_dir?)` |
| Mark item blocked | `oboe_mark_blocked(session_file, item_id, blocker, base_dir?)` |
| Mark item complete | `oboe_mark_complete(session_file, item_id, resolution, base_dir?)` |
| Skip item | `oboe_mark_skip(session_file, item_id, base_dir?, reason?)` |
| Mark item in progress | `oboe_mark_in_progress(session_file, item_id, base_dir?)` |
| Set approval | `oboe_set_approval(session_file, item_id, approval_status, base_dir?, approval_mode?, note?, lifecycle_status?)` |
| Create child session | `oboe_create_child_session(parent_session_file, title, description, items?=[...], base_dir?, parent_item_id?, session_filename?)` |
| Complete child session | `oboe_complete_child_session(child_session_file, base_dir?, resolution?)` |
| Update a field | `oboe_update_field(session_file, item_id, field, value, base_dir?)` |
| Find next item | `oboe_next(session_file, base_dir?)` |
| Session status | `oboe_session_status(session_file, base_dir?)` |
| Complete session | `oboe_complete_session(session_file, base_dir?)` |

## Priority Score Formula

`priority_score = urgency + importance + (6 - effort) + dependencies`

All four components are **integers in the range 0-5**. A non-numeric or
out-of-range value is rejected with an error naming the item and the field;
no session or item is written.

| Component | Default | Meaning |
| --- | --- | --- |
| `urgency` | 3 | How time-sensitive the item is. Higher sorts first. |
| `importance` | 3 | How much the item matters. Higher sorts first. |
| `effort` | 3 | How much work it is. Higher effort *lowers* the score. |
| `dependencies` | 1 | How much other work is waiting on this item — dependency **pressure**, as a number. **Not** a description of what the item depends on; that belongs in `description`. |

## Two State Axes

Lifecycle status values:

`pending` | `in_progress` | `deferred` | `blocked` | `completed` | `skipped`

Approval status values:

`unreviewed` | `approved` | `denied`

Approval mode values:

`immediate` | `delayed` | `null`

Definitions:

- `pending`: queued but not started
- `in_progress`: actively being worked
- `deferred`: approved to do later; still open, but held behind the primary review queue
- `blocked`: cannot continue until the blocker is resolved
- `completed`: finished and closed
- `skipped`: intentionally not being executed
- `unreviewed`: no approval decision has been recorded yet
- `approved`: the user authorized the work
- `denied`: the user explicitly rejected the work

## Session Status Values

`active` | `paused` | `completed`

## Workflow Summary

1. Check for incomplete sessions first.
2. Offer resume, merge, replace, or stop with the structured question tool whenever predefined options are available.
3. Extract items and assign priority factors.
4. Persist the session with `oboe_create` or `oboe_merge_items`. `items` is optional in `oboe_create` and `oboe_create_child_session`; if items are not yet known, create the session first and populate it later with `oboe_merge_items`.
5. Present an executive summary for the full list, including major dependencies and proposed order.
6. Present one item at a time.
7. Mark items `blocked` when progress cannot continue and store the blocker.
8. Create a child session when a sub-problem needs its own sequential queue.
9. Use `oboe_set_approval` for approval metadata such as `approval_status`, `approval_mode`, and `approval_note`.
10. Treat Approve Delayed as a single `oboe_set_approval` call with `approval_status=approved` and `approval_mode=delayed`.
11. Do not advance until the user explicitly approves, denies, skips, blocks, or asks to continue.

Use the agent's structured question tool (`askQuestions`, `ask_questions`, `AskUserQuestion`, or equivalent) by default for predefined OBO choices such as resume, merge, replace, approval, navigation, stop, restore, and reorder. Only fall back to plain text when the structured question tool is unavailable, failing, or the prompt genuinely requires unrestricted freeform input; when that happens, state the reason explicitly.

For the full step-by-step conversational workflow, use the packaged `/obo` prompt at `.github/prompts/obo.prompt.md`.