# ai-dev-kit — VENDORED. Do not rebase onto upstream.

This is a **fork of `databricks-solutions/ai-dev-kit` that has been deliberately
frozen and is treated as vendored code we own.** `origin` is
`vermillion-tirana/ai-dev-kit`.

> **The `upstream` remote was removed on 2026-07-28. Do not re-add it, and do not
> `git merge upstream/main`.** It was removed because it is a loaded gun: at the
> time of removal this fork was **219 commits behind** an actively-developed
> upstream (which had shipped the day before), and merging that churn to benefit
> six tools is a bad trade. If a future session "helpfully" re-adds the remote and
> rebases, it will pull hundreds of commits of unrelated work — Builder App
> refactors, install-script changes, skills — into code we depend on for a
> narrow, well-understood slice.

## Why this fork exists at all

Five local commits, all authored here, none of them upstream:

| commit | what |
|---|---|
| `d851058` | warehouse cache + batch SQL — cuts ad-hoc query cost (#1) |
| `462fc14` | serverless-first warnings on cluster tool docstrings (#2) |
| `7f6e4f9` | `sample_size` on `execute_sql_multi` so it returns more than the default sample (#3) |
| `1006fe7` | **`DATABRICKS_WAREHOUSE_ID` pin + denylist** — stops auto-select grabbing a broken warehouse (#4) |
| `d84b30c` | gitignore the harness directory |

`execute_sql_batch` / `execute_sql_multi` are **our additions** — upstream has no
equivalent. That alone means upstream can never be a drop-in replacement.

## Setup

The server reads two environment variables at start-up: `DATABRICKS_CONFIG_PROFILE`
and `DATABRICKS_WAREHOUSE_ID`. Always pin a warehouse. Without one,
`get_best_warehouse()` makes two control-plane calls before every query. A change
to either needs the server restarted.

## Known sharp edges (still unfixed, by choice)

- **Long-lived MCP processes hold pooled HTTP connections** that go stale across
  laptop sleep or network changes. This is why a control-plane call the CLI does
  in 0.2s can block for the full SDK timeout in a server that has been up for
  hours.

Usage, wiring and replacement notes are kept privately, because this repo is public.

## Structure

```
ai-dev-kit/
├── .claude/
├── .claude-plugin/
├── .test/
├── databricks-builder-app/
├── databricks-mcp-server/
├── databricks-skills/
├── databricks-tools-core/
├── hooks/
└── scripts/
```

Sharp edges fixed in the past live in the commit history; only the still-unfixed
ones are listed above, because those are the ones that change what you do next.
