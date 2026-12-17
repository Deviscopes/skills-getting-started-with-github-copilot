---
name: "AW: DeepSeek v4.1 Autonomous Coding"
description: "GitHub Agentic Workflow (Copilot BYOK -> OpenCode Go DeepSeek v4.1 Flash) using auto-coder custom agent."
on:
  workflow_dispatch:
    inputs:
      task:
        description: "Scoped coding or documentation task to implement in a draft PR"
        required: true
        type: string
  issues:
    types: [labeled]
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
  - .github/agents/auto-coder.agent.md
timeout-minutes: 20
tools:
  github:
    toolsets: [repos, issues, pull_requests]
  edit:
  bash:
    - "*"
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
  create-pull-request:
    title-prefix: "[AW Coding] "
    labels: [automation, coding]
    draft: true
    max: 1
  add-comment:
    max: 1
sandbox:
  agent:
    id: awf
---

# Autonomous Coding Task (DeepSeek v4.1 Flash via OpenCode Go BYOK)

Follow your imported `auto-coder` custom agent instructions to complete the requested task on `${{ github.repository }}`.

- If triggered by `workflow_dispatch`, execute:
  > ${{ inputs.task }}
- If triggered by an `issues` event, proceed ONLY if the issue has the `aw-code` label; otherwise stop without making changes.

## Deliverables
1. Inspect the relevant files first and make the smallest clean change that solves the task.
2. Verify your change with any available local checks or tests.
3. Open a draft pull request using `create_pull_request` summarizing the changes, verification results, and noting `Powered by OpenCode Go deepseek-v4.1-flash via gh-aw Copilot BYOK`.
