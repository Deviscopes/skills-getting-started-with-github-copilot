---
name: "AW: DeepSeek v4.1 Repo Analysis"
description: "GitHub Agentic Workflow (Copilot BYOK -> OpenCode Go DeepSeek v4.1 Flash) using repo-analyst custom agent."
on:
  workflow_dispatch:
    inputs:
      focus:
        description: "Focus area for analysis (e.g., architecture, security, tests, workflows)"
        required: false
        default: "general repository health and top 3 actionable improvements"
        type: string
  schedule: weekly on monday
concurrency:
  job-discriminator: "${{ github.run_id }}"
permissions:
  contents: read
  issues: read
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
  - .github/agents/repo-analyst.agent.md
timeout-minutes: 15
tools:
  github:
    toolsets: [repos, issues]
  bash:
    - "git status"
    - "git log*"
    - "ls*"
    - "find*"
    - "wc*"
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
  create-issue:
    title-prefix: "[AW Analysis] "
    labels: [automation, analysis]
    close-older-issues: true
    close-older-key: "aw-analysis-deepseek"
    max: 1
sandbox:
  agent:
    id: awf
---

# Automated Repository Analysis (DeepSeek v4.1 Flash via OpenCode Go BYOK)

Analyze `${{ github.repository }}` with focus: **${{ inputs.focus || 'general repository health and top 3 actionable improvements' }}**.

1. Inspect the repository layout, key source files, README, and `.github/workflows/`.
2. Follow your imported `repo-analyst` custom agent instructions to produce a concise, evidence-backed report with exact file paths.
3. Publish the report using `create_issue` with:
   - Title: `Repo Health Analysis (Run ${{ github.run_id }})`
   - Body containing the Executive Summary, Findings Table, Prioritized Next Steps, and footer `> Powered by OpenCode Go deepseek-v4.1-flash via gh-aw Copilot BYOK`.
