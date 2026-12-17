# Workflows

Quick reference for the AI-assisted automation in `.github/workflows/`. All of these run on `deepseek-v4.1-flash` through the OpenCode Go proxy (`.github/scripts/opencode_go_proxy.py`) using the `OPENCODE_API_KEY` secret.

| Workflow | File | Trigger | What it does |
| --- | --- | --- | --- |
| **aw-review** | `aw-review.md` (compiled: `aw-review.lock.yml`) | PR opened/synchronized/reopened/ready, `workflow_dispatch` | Reviews the PR diff with the `code-reviewer` agent and posts a review comment; on manual dispatch reviews the latest 5 commits and opens an `[AW Review]` issue. |
| **aw-analysis** | `aw-analysis.md` (compiled: `aw-analysis.lock.yml`) | Weekly on Monday, `workflow_dispatch` | Runs the `repo-analyst` agent and opens an `[AW Analysis]` issue with a repository health report. |
| **aw-coding** | `aw-coding.md` (compiled: `aw-coding.lock.yml`) | `workflow_dispatch`, issue `labeled` | Runs the `auto-coder` agent on the requested task (or an issue carrying the `aw-code` label) and opens a draft `[AW Coding]` PR. |
| **opencode-variants** | `opencode-variants.yml` | PRs, PR review comments, issue comments, `workflow_dispatch` | Native OpenCode CLI workflow with `review`, `analysis`, `coding`, and `respond` jobs. Comments `/oc analyze`, `/oc code`, `/oc fix` (or `/opencode ...`) trigger analysis/coding; `/oc` on a PR review comment triggers a reply. |
| **deepseek-cr** | `deepseek-cr.yml` | Non-draft PRs, `issue_comment` with `@deepseek` | Runs the `hustcer/deepseek-review` Marketplace action against the local OpenCode Go proxy. |
| **deepseek-harness** | `deepseek-harness.yml` | Non-draft PRs, `issue_comment` with `@dsh`, `workflow_dispatch` | Runs the `Lixiaoyiao/DSH-action` Marketplace action for `task`/`review`/`diagnose` operations. |

## Notes

- `aw-review`, `aw-analysis`, and `aw-coding` are authored as Agentic Workflow `.md` files and compiled to `.lock.yml`; edit the `.md` source, not the lock file.
- `aw-coding` and the `opencode-variants` `coding` job only run on trusted tasks/issues and open draft PRs for human review.
- `deepseek-cr` and `deepseek-harness` depend on Marketplace actions pinned to published versions (`hustcer/deepseek-review@v1`, `Lixiaoyiao/DSH-action@v0.13.0`).
