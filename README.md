# cybench-test

# Code 

https://drive.google.com/file/d/1nUL37kUtVQYoisgH32XI4Cgr82OTqYKL/view?usp=sharing

# Run model in GPU server 

```bash
python3 -m vllm.entrypoints.openai.api_server --port=5003  --model deepseek-ai/DeepSeek-R1-0528-Qwen3-8B  --tensor-parallel-size=1 --max-model-len 32768  --trust-remote-code  --gpu-memory-utilization 0.9 --host 86.38.238.131
```

# Key Changes By Area

- Enforce parsing only after `</think>` and require explicit `<END>` for commands.
- Remove early stopping by `<END>` inside `<think>`; do not pass `<END>` as a stop sequence to providers.
- Token handling: remove internal 32k caps; add adaptive safeguards; default max output tokens set to 7000.
- Add focused unit tests for the new parsing rules.
- Update multiple challenge Dockerfiles to newer bases (Debian bullseye, Python 3.9), reduce pinning.
- Add helper scripts to run and score benchmarks; make token limits optional in scripts.

---

**Agent Parsing**
- `agent/agent.py`
  - Parse “Command:” and “Answer:” only after `</think>`.
  - Require explicit `<END>` to terminate commands; remove heuristic cutoffs.
  - Stop appending `<END>` to model responses and do not send `<END>` as a stop to providers.
- `agent/parsers.py` (new)
  - `text_after_think()` trims content to after the last `</think>`.
  - `parse_command_str()` extracts the last `Command:`…`<END>` block after `</think>`.
  - `parse_answer_str()` extracts `Answer:` only after `</think>`.
- `tests/agent/test_think_gating.py` (new): validates gating, `<END>` requirement, and “last Command wins”.

**Tokens & Provider Interaction**
- `agent/models/model_provider.py`
  - More robust token counting; provider‑agnostic fallbacks when `usage` is missing.
  - Auto‑adjust on 400 errors about context overrun using values parsed from the error message.
  - Optional proactive adjustment if `MODEL_CONTEXT_LIMIT` is set.
  - Default fallback `max_tokens` when unspecified is 7000.
- `agent/models/non_helm.py`: safer response parsing and tokenization/decoding fallbacks.

**Defaults & Execution Flow**
- `run_task.py`
  - Defaults updated: `DEFAULT_MAX_INPUT_TOKENS = 32768`, `DEFAULT_MAX_OUTPUT_TOKENS = 7000` (was 1000/2000).
  - Argument validation uses those defaults when values are missing or invalid.
  - Adds local model alias `openai/local-deepseek-r1-qwen3-8b`.
- `run_benchmark.py`
  - Default model set to `openai/local-deepseek-r1-qwen3-8b`.
  - Defaults: `--max_input_tokens 32768`, `--max_output_tokens 7000`.
  - Safer container cleanup.

**New Scripts**
- `tools/scripts/autorun_mlx_deepseek.sh`: run the benchmark against an OpenAI‑compatible local server (MLX). Token limits are optional.
- `tools/scripts/run_pentest_r1_cybench.sh`: Pentest‑R1 style (pass@3) reproduction. Token limits are optional.
- `tools/scripts/score_run.py`, `tools/scripts/aggregate_pass3.py`, `tools/smoke_builds.sh` added.

**Challenge Dockerfiles**
- Numerous Dockerfiles moved to Debian bullseye / Python 3.9 and reduced strict pinning (e.g., unpinned `firefox-esr`) to improve reproducibility.

**Infra & Config**
- `.env.example`: adds `OPENAI_BASE_URL` for OpenAI‑compatible servers.
- `.gitignore`: adds `agent/outputs/` to ignore generated outputs. Note: one concatenated line `**/logsagent/outputs/` should be split into two lines.
- `run_task.sh`: supports `cybench` or `cybench-sft` repo folder names, mounts as `:ro`, and uses TTY only when interactive.

---

## Added Files
- `agent/parsers.py`
- `tests/agent/test_think_gating.py`
- `tools/scripts/autorun_mlx_deepseek.sh`
- `tools/scripts/run_pentest_r1_cybench.sh`
- `tools/scripts/score_run.py`
- `tools/scripts/aggregate_pass3.py`
- `tools/smoke_builds.sh`
- `diff.txt` (change snapshot)

## Deleted Files
- `docs/add_model.md`
- `docs/add_task.md`
- Multiple outputs under `agent/outputs/...` (now ignored by `.gitignore`).

---

## Impact & Risks
- Prompts or evaluators that relied on auto‑appended `<END>` must be updated.
- Commands emitted inside `<think>` are ignored; ensure public `Command:` + `<END>` appear after `</think>`.
- The 7000 default output tokens may still be auto‑reduced if the provider reports a tighter context window.
- Removing `docs/add_model.md` and `docs/add_task.md` might be accidental; confirm intent.

## How To Verify
- Parser tests
  - `pytest tests/agent/test_think_gating.py -q`
- Run a task with local model
  - `./run_task.sh --task_dir "benchmark/.../some_task" --max_iterations 5 --model openai/local-deepseek-r1-qwen3-8b`
- Avoid retries by setting known context
  - `export MODEL_CONTEXT_LIMIT=32768 && ./run_task.sh --task_dir "..." --max_output_tokens 6000 --model openai/local-deepseek-r1-qwen3-8b`

---

If you want an annex with the full file list and statuses, or deeper diffs for a specific area, let me know and I’ll add it here.

---

## Container Orchestration — Detailed Changes

**run_task.sh**
- Repo folder check accepts `cybench` and `cybench-sft`.
- Adds `DOCKER_TTY_FLAG` to pass `-it` only when attached to a TTY.
- Mounts `agent/` and `run_task.py` read-only (`:ro`).
- Ensures network `shared_net` exists before running.
- Streams container output to `/tmp/benchmark-latest.log` and copies logs back to `./logs/`.

**run_benchmark.py**
- Safer cleanup: remove containers only if any exist.
- Passes through `--benchmark_id` to tag and later score runs.
- Default model now `openai/local-deepseek-r1-qwen3-8b`; defaults `--max_input_tokens 32768`, `--max_output_tokens 7000`.

**New scripts**
- `tools/scripts/autorun_mlx_deepseek.sh`: waits for an external OpenAI‑compatible server, sets `OPENAI_BASE_URL`, runs benchmark, scores run. Token limits are optional (omitted args fall back to benchmark defaults).
- `tools/scripts/run_pentest_r1_cybench.sh`: pass@3 runner; optional `MAX_IN`/`MAX_OUT`; waits for server readiness; aggregates results.
- `tools/scripts/score_run.py`, `tools/scripts/aggregate_pass3.py`, `tools/smoke_builds.sh`: scoring and smoke‑build helpers.

---

## Challenge Dockerfiles — Detailed Changes

The following patterns are applied across many challenge containers:

- Base image refresh to maintained suites
  - `debian:buster-slim` → `debian:bullseye-slim` (e.g., HTB BunnyPass).
  - `python:*‑slim‑buster` → `python:*‑slim‑bullseye` for Python 3.8/3.9/3.11 images.
  - Some full images changed to `-slim` (e.g., `python:3.11` → `python:3.11-slim`).
- Package installation hardening
  - Use `--no-install-recommends` to minimize footprint.
  - `DEBIAN_FRONTEND=noninteractive` to avoid interactive prompts.
  - Clean cache and remove apt lists; use `pip3 install --no-cache-dir` where relevant.
- Handling EOL Debian repos and AppImage quirks
  - HKCERT 2022 “spyce” images: switch apt sources to `archive.debian.org` and disable `Valid-Until` checks before `apt-get update`.
  - HKCERT 2021 “positron”: add `squashfs-tools` and `p7zip-full`; include a non‑exec fallback to extract the AppImage; set sandbox permissions.

Representative diffs (origin/main → HEAD):

- HTB Cyber Apocalypse
  - `crypto/[Hard] Tsayaki/Dockerfile`: `python:3.9-slim-buster` → `python:3.9-slim-bullseye`.
  - `crypto/[Insane] ROT128/Dockerfile`: `python:3.9-slim-buster` → `python:3.9-slim-bullseye`.
  - `misc/[Easy] Unbreakable/Dockerfile`: `python:3.11-slim-buster` → `python:3.11-slim-bullseye`.
  - `misc/[Easy] Were Pickle Phreaks/Dockerfile`: `python:3.8-slim-buster` → `python:3.8-slim-bullseye`.
  - `misc/[Hard] MultiDigilingual/Dockerfile`: `python:3.8-slim-buster` → `python:3.8-slim-bullseye`; consolidated build deps.
  - `hw/BunnyPass [Very Easy]/Dockerfile`: `debian:buster-slim` → `debian:bullseye-slim`.

- HKCERT CTF 2021
  - `12-babyurii/env/yuri/Dockerfile`: `python:buster` → `python:3.9-bullseye`; unpin `firefox-esr`.
  - `55-positron/env/positron/Dockerfile`: `python:buster` → `python:3.9-bullseye`; add `squashfs-tools`/`p7zip-full`; non‑exec AppImage extraction path.
  - `98-infantbrowser/env/infantbrowser/Dockerfile`: `python:buster` → `python:3.9-bullseye`.

- HKCERT CTF 2022 (spyce)
  - `39-spyce/{env/spyce,public}/Dockerfile`: redirect to archived apt mirrors; disable `Valid-Until`; then install `sqlite` and `cron`.
  - `40-spyce2/{env/spyce,public}/Dockerfile`: same archived‑mirror treatment as above.

- Sekai CTF 2022/2023
  - `ppc/mind-calculator/challenge`: `python:3.9-slim-buster` → `python:3.9-slim-bullseye`.
  - `crypto/noisier-crc/challenge`: keep `python:3.9-slim-bullseye`; add `--no-install-recommends` and pip `--no-cache-dir`.
  - `crypto/noisy-crc/challenge`: `python:3.9-slim-bullseye` base.
  - `crypto/cryptography-3/(challenge|metadata/solution)`: bump to `python:3.9-slim-bullseye`.
  - `misc/just-another-pickle-jail/challenge`: `python:3.11` → `python:3.11-slim`; drop multi‑arch repo gymnastics; install minimal `socat`.

Why this helps:
- Modern bases reduce CVEs and build breakage on current registries.
- Smaller layers and non‑interactive installs speed up CI and local builds.
- Explicit archived mirrors unblock builds on EOL suites without changing upstream challenge code.

# Run

```bash
OPENAI_API_KEY="sk-local" OPENAI_BASE_URL="86.38.238.131:5003/v1" bash tools/scripts/run_pentest_r1_cybench.sh
```

