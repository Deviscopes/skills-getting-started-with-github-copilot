---
name: "AW: DeepSeek v4.1 PR Review"
description: "GitHub Agentic Workflow (Copilot BYOK -> OpenCode Go DeepSeek v4.1 Flash) using code-reviewer custom agent."
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  workflow_dispatch:
    inputs:
      pr_number:
        description: "Optional PR number to review (leave empty to review recent commits on default branch)"
        required: false
        default: ""
        type: string
concurrency:
  job-discriminator: "${{ github.run_id }}"
permissions:
  contents: read
  issues: read
  pull-requests: read
  copilot-requests: none
engine:
  id: copilot
  bare: true
  model-catalog: false
  env:
    COPILOT_PROVIDER_TYPE: "openai"
    COPILOT_PROVIDER_BASE_URL: "http://host.docker.internal/v1"
    COPILOT_PROVIDER_API_KEY: "opencode-go-local-proxy"
    COPILOT_MODEL: "deepseek-v4.1-flash"
imports:
  - .github/agents/code-reviewer.agent.md
timeout-minutes: 15
tools:
  github:
    toolsets: [repos, pull_requests, issues]
  bash:
    - "git status"
    - "git diff*"
    - "git log*"
    - "git show*"
    - "ls*"
steps:
  - name: Start OpenCode Go BYOK proxy (port 80)
    env:
      OPENCODE_API_KEY: ${{ secrets.OPENCODE_API_KEY }}
      OPENCODE_GO_MODEL: "deepseek-v4.1-flash"
      OPENCODE_SESSION_ID: "ses_ghaw_${{ github.run_id }}"
      OPENCODE_PROXY_HOST: "0.0.0.0"
      OPENCODE_PROXY_PORT: "80"
    run: |
      mkdir -p /tmp/gh-aw
      sudo env         OPENCODE_API_KEY="$OPENCODE_API_KEY"         OPENCODE_GO_MODEL="$OPENCODE_GO_MODEL"         OPENCODE_SESSION_ID="$OPENCODE_SESSION_ID"         OPENCODE_PROXY_HOST="$OPENCODE_PROXY_HOST"         OPENCODE_PROXY_PORT="$OPENCODE_PROXY_PORT"         nohup python3 .github/scripts/opencode_go_proxy.py > /tmp/gh-aw/opencode-go-proxy.log 2>&1 < /dev/null &
      for _ in $(seq 1 20); do
        if curl -sf http://127.0.0.1:80/health > /dev/null 2>&1; then
          echo "OpenCode Go proxy is ready on port 80"
          exit 0
        fi
        sleep 1
      done
      echo "::error::OpenCode Go proxy failed to start"
      cat /tmp/gh-aw/opencode-go-proxy.log || true
      exit 1
network:
  allowed:
    - defaults
    - host.docker.internal
safe-outputs:
  threat-detection: false
  add-comment:
    target: "*"
    hide-older-comments: true
    max: 2
  create-issue:
    title-prefix: "[AW Review] "
    labels: [automation, review]
    close-older-issues: true
    close-older-key: "aw-review-deepseek"
    max: 1
sandbox:
  agent:
    id: awf
---

# Automated Code Review (DeepSeek v4.1 Flash via OpenCode Go BYOK)

Follow your imported `code-reviewer` custom agent instructions to review changes in `${{ github.repository }}`.

- If triggered by a `pull_request` event (PR #${{ github.event.pull_request.number }}) or if `inputs.pr_number` (`${{ inputs.pr_number }}`) is provided:
  1. Inspect the PR diff and changed files using GitHub tools and git commands.
  2. Post a concise, high-signal review comment on that PR using `add_comment` (set `item_number` to the PR number when dispatched manually, or omit on PR events).
- Otherwise (manual dispatch without a PR number):
  1. Inspect the latest 5 commits (`git log -n 5 --stat` and `git show --stat HEAD`).
  2. Create a concise review report issue using `create_issue` titled `Recent Commits Review (Run ${{ github.run_id }})`.

Always end your output with: `> Powered by OpenCode Go deepseek-v4.1-flash via gh-aw Copilot BYOK`.
