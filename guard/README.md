# Guard

The hook that makes the fellowship's rules real. Every role agent and Gandalf
run `guard.py <role>` before each tool call. It can deny or ask; it never
approves, so Copilot's normal permission prompts stay in charge.

## What is blocked, and when

The guard targets damage and theft, not everyday work. Each call gets one of
three outcomes.

| Outcome | When | Examples |
|---|---|---|
| **Allowed** | Anything not listed below | Edits, tests, `git`, `gh`, reading skills and agents under `~/.copilot` |
| **Ask Themis** | A step that publishes, deploys, logs in or fetches code to run. Prompts for every agent, Gandalf included | `npm publish`, `docker push`, `terraform apply`, `kubectl delete`, `ssh`, cloud CLIs, `curl ... \| sh`, `curl` uploads |
| **Denied** | The action is never needed | See below |

Denied for hooked roles:

- **Merging**: `git merge`, `gh pr merge`, merge calls through `gh api`. Gandalf
  gets an ask instead.
- **Destroying remote state**: plain force-push, `--delete`, `+ref`, `:ref`,
  `gh api -X DELETE`, `gh repo delete`. `--force-with-lease` passes only right
  after a finished rebase.
- **Privilege and secrets**: `sudo`, environment dumps, `gh auth token`, secret
  env vars, `.env`, keys, `~/.ssh`, token patterns.
- **Copilot's own files**: any write under `~/.copilot` (denied, except Gandalf's,
  which ask Themis first), and reads of
  `config.json`, `mcp-config.json`, `settings.json` and files named oauth,
  token, credential or secret. Other reads there are fine, including batches
  that read a skill and then run unrelated repo commands. Copilot path checks
  do not apply to `../`, `config.json` or token-related source filenames
  elsewhere in the repo.
- **Tampering**: the guard's state files, `--set-limit` (asks for Gandalf).
- **Spawning**: workers started by anyone but Gandalf, or without an explicit
  `agent_type`.
- **Non-public web**: private hosts, plain http, URLs with credentials.
- **Runaway work**: 500 calls in one session, or 10 denials, halts the role.
  `/tasks` or the `STOP` file stops it sooner (see Stopping agents).
- **Wrappers**: `eval`, `xargs`, `bash -c` and `$(...)` are checked as the
  command they run, so they do not hide a denied one.
- **Git that runs programs**: any `GIT_*` variable before a command
  (`GIT_TERMINAL_PROMPT` is allowed), and `git -c`. Abbreviated long flags
  (3+ characters after `--`) of `--output`, `--ext-diff`, `--upload-pack`,
  `--receive-pack`, `--exec`, `--exec-path`, `--open-files-in-pager` and
  `--config-env` are denied too.
- **Git internals**: reads and writes of `.git/config`, `.git/hooks/*` and
  `.git/credentials`.
- **Working inside Copilot's directory**: a cwd that resolves (symlinks
  included) into `~/.copilot` gets the same limits as an explicit path there.

Read-only git on the skills dir is allowed for every role: `git -C <skills dir>`
(or a cwd there) with `log`, `status`, `diff`, `show`, `ls-tree`, `rev-parse`
and `branch` listing, plus at most one pathspec after `--` inside that dir. A
second `-C`, `-c`, env prefixes, the denied flags and any other git verb
(merge, rebase, reset, checkout, push, pull, `branch -d`, commit, worktree,
config and so on) stay denied for roles; Gandalf asks as before.

Branch-name case is not enforced here; the rule lives in `ground-rules`.

## Install

User-level only. Repo-level hooks are skipped in untrusted folders, which would
silently drop the guard. Read `guard.py` first, then:

```sh
python3 scripts/install-agents.py
```

The installer copies all custom agents, the guard and routing into `~/.copilot`.
It replaces this repo's old symlinks, not foreign symlinks. Branch changes no
longer change the live guard. Rerun it to publish intentional updates, then
restart Copilot CLI. The agents find the guard at `~/.copilot/guard/guard.py`.
A bad payload or unknown role is printed as a deny. A guard bug (crash) denies
everything except reads (read, view, grep, glob) that touch no secret.

## Denial log

Every deny, ask and crash appends one redacted line (time, role, tool, rule
code, short session id; never the command, path or token) to
`~/.copilot/guard-logs/denials.log`. It rotates at 1 MB, keeps one backup, and
agents can read it. Set `GUARD_LOG` to move it. Count denials by rule with
`jq -r .code ~/.copilot/guard-logs/denials.log | sort | uniq -c | sort -rn`.

Denials show the rule and reason, for example:

```text
BLOCKED [state] backend: guard state is protected (matched 'gandalf-guard/STOP').
```

In Copilot CLI, click the failed tool entry or press `Ctrl+O` on an empty
prompt to expand the full error. The CLI controls its colour. The guard emits
plain JSON, not terminal colour codes.

## Stopping agents

- Open `/tasks`, select a worker and press `x` to stop it.
- `touch "${TMPDIR:-/tmp}/gandalf-guard/STOP"` denies every call from every
  guarded agent until you delete the file. It does not cancel in-flight work
  or stop unhooked built-ins. Gandalf asks you to use `/tasks` when he has no
  runtime cancellation tool.
- A role is halted for the rest of its session after 10 policy denials (secrets, sudo, merge, force-push, spawn). Guard crashes and asks do not count.

## What is enforced

| Rule | Proof |
|---|---|
| **Merge**: `git merge`, `gh pr merge` and merge calls through `gh api` are denied for roles. Gandalf **asks Themis** (a real prompt) | `test_guard.py`; live: `backend` `gh pr merge` denied |
| `sudo`, plain force-push (`--force`, `-f`, `+ref`, `:ref`, `--delete`) and `gh api -X DELETE` are denied (Gandalf asks for the API delete). `--force-with-lease` is allowed only right after a finished rebase (last reflog entry). Publishing, deploys, ssh and cloud CLIs, `curl | sh` and `curl` uploads **ask Themis** for every agent | `test_guard.py` |
| Secret files, secret env vars, env dumps, `gh auth token`, token patterns. Under `~/.copilot` agents may read everything except `config.json`, `mcp-config.json`, `settings.json` and files named oauth, token, credential or secret. Writes there are denied for every role except Gandalf, whose writes ask Themis first. Read-only pipelines there can share a batch with unrelated repo commands. Pipelines that execute or write, and commands after `cd ~/.copilot`, stay checked. Hard denials take precedence over approval prompts | `test_guard.py`; `../scripts/test_install_agents.py` |
| Any hooked role can research public https; private URLs and credentials are denied | `test_guard.py` |
| Only Gandalf starts workers, with an explicit custom or built-in `agent_type`. Missing types and recursive Gandalf runs are denied | `test_guard.py` |
| Freeform patches check every file and move target for secrets and protected configuration | `test_guard.py`; `../scripts/test_install_agents.py` |
| Installation copies stay unchanged when the source checkout changes | `../scripts/test_install_agents.py` |
| Line breaks, backticks, `$(...)` and process substitution are split into parts and each part is checked; heredocs fall back to a word check | `test_guard.py` |
| Calls without a `session_id` denied | `test_guard.py` |

Run the proof: `python3 guard/test_guard.py` and
`python3 scripts/test_install_agents.py`.

## What is not enforced

- Roles can edit anywhere, run any git or `gh` command except merge, and use the
  shell. Plan-first roles (plan mode) are a prompt convention, not enforced.
- The shell check is a tripwire, not a sandbox. `bash -c`, `eval` and `xargs`
  are unwrapped, but variables (`F=--force; git push $F`), interpreters
  (`python3 -c`), a file a role wrote and string obfuscation can still slip
  past it. The state files in the system temp directory can be removed with a
  broad glob such as `rm -rf /tmp/g*`; move them out of reach if that matters.
- Role prompts, `ground-rules` and the ask-first rules are advisory.
- Built-ins lack custom role hooks. Gandalf supplies their safety brief and
  supervises them; the guard does not enforce their calls.
- Workers may exchange task-relevant messages. Assigned collaborators, reporting
  to Gandalf and staying within the approved plan are brief rules, not hook checks.
- A hook that times out fails open, so the guard stays fast.
- Each role is denied after 500 tool calls in one session, to stop runaway
  loops. When Themis says to raise it, Gandalf runs
  `python3 ~/.copilot/guard/guard.py --set-limit 2000` (3 to 6 digits, never
  below 500, at most 100000). That command is a real approval prompt for Gandalf and
  denied for roles, as is any other touch of `gandalf-guard/`. The raise lasts
  until the state files are a day old. Whether subagents share the parent's session is unverified, so several
  instances of one role may share one count. Counter files live under the system
  temp directory and are pruned after a day.
- Tool names are matched case-insensitively. A tool the guard does not know,
  including every MCP tool, is allowed, and Copilot's normal permission flow decides.
- Roles reading Copilot's token and settings files are denied by design.
- In non-interactive `-p` runs, an `ask` has no one to answer it.
- Whether your organisation has its own policy is unknown.
- Copilot's command sandboxing is not used yet and could be a stronger layer.

## Later

Review cost and premium-request use of multi-agent runs.
