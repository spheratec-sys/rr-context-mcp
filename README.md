# rr-context-mcp

Give a coding agent a recorded Linux C or C++ failure. It can watch a variable, run backward to the last write and report the source line, stack and replay event through MCP.

**[Try this example](#run-the-invoice-example)** · [Install v0.1.1](#quickstart) · [Discuss a debugging pilot](#debugging-pilot)

An invoice starts at **100**. A discount of 10 should leave **90**, but the program reports **110**. A reverse watchpoint on `total` stops at `invoice.c:3` in `apply_discount()`. The line reads `total += discount;`. Before that write, the value was **100**.

![Selected terminal output from the live invoice test: total is 110, reverse_continue stops in apply_discount at invoice.c line 3, and total is now 100.](docs/invoice-replay.png)

The screenshot shows selected output from a successful Linux run at [684cda3](https://github.com/spheratec-sys/rr-context-mcp/commit/684cda3a72b27f5cd52a937b0731140c1a5dd14a). The [changes through v0.1.1](https://github.com/spheratec-sys/rr-context-mcp/compare/684cda3a72b27f5cd52a937b0731140c1a5dd14a...v0.1.1) leave the server implementation and invoice test unchanged. The [tagged-release transcript](#verified-linux-replay-on-v011) is below.

## Debugging pilot

Have an intermittent Linux C or C++ failure that another engineer needs to verify? We offer a paid pilot on one agreed example. We check compatibility first. The report includes replay events, relevant source lines and steps to check the finding.

[Email Eddie about a pilot](mailto:info@spherexhub.com?subject=Linux%20replay%20pilot) with the symptom, Linux environment and frequency. A public example is ideal. Keep private traces and code out of the initial email.

## Run the invoice example

Use Linux with Python 3.11+, Git, a C compiler (`cc`), GDB and an rr installation with access to hardware performance counters. The [test client](https://github.com/spheratec-sys/rr-context-mcp/blob/v0.1.1/tests/test_live_mcp.py) launches the server over stdio, records the sample and checks the reverse watchpoint.

Run this block in Bash from a directory where you can create a fresh checkout. It saves the version, commit, tool responses and test result in a temporary log outside the checkout.

```bash
(
  set -eo pipefail
  git clone --branch v0.1.1 --single-branch https://github.com/spheratec-sys/rr-context-mcp.git
  cd rr-context-mcp
  test "$(git rev-parse HEAD)" = "3731c9f831e2b958b47dd3587eeaaef4f0e4e200"
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -e '.[dev]'
  log=$(mktemp)
  echo "Writing transcript to $log"
  {
    uname -sr
    git rev-parse HEAD
    python -c 'from importlib.metadata import version; print("rr-context-mcp", version("rr-context-mcp"))'
    RR_INTEGRATION=1 python -m pytest -s -rs tests/test_live_mcp.py
  } 2>&1 | tee "$log"
)
```

Look for **1 passed**. A skipped test leaves live replay unverified. The expected sequence is `total = 110`, a write watchpoint, `reverse_continue` stopping in `apply_discount()` at `invoice.c:3`, then `total = 100`. Review local paths and debugger data before sharing a transcript.

## Verified Linux replay on v0.1.1

Selected fields from the live MCP client transcript, with temporary paths shortened. The checkout was clean at tag `v0.1.1` (`3731c9f831e2b958b47dd3587eeaaef4f0e4e200`). The Ubuntu 24.04.5 VM ran Linux 6.8.0-151-generic and rr 5.7.0 with virtual performance counters enabled. The test ran as root inside the test VM because its `perf_event_paranoid` setting was 4.

```text
rr-context-mcp 0.1.1
MCP stdio rr_environment        can_record: true
rr_record(invoice)              exit_code: 1 (expected from the faulty invoice)
rr_replay_start                 frame: _start
rr_move(continue)               breakpoint-hit
rr_evaluate(total)              110
rr_watchpoint(total, write)
rr_move(reverse_continue)       watchpoint-trigger, apply_discount, invoice.c:3
rr_evaluate(total)              100
rr_session_close                closed
2 passed in 3.04s
```

The two passing tests were the live invoice investigation and the independent `/bin/true` record/replay smoke test.

## Quickstart

[Get rr-context-mcp v0.1.1 on GitHub (alpha release)](https://github.com/spheratec-sys/rr-context-mcp/releases/tag/v0.1.1)

Use a Linux host with Python 3.11+, Git and pipx. Live replay also requires rr, GDB and access to hardware performance counters. Install the tagged alpha and locate its executable:

```bash
pipx install 'git+https://github.com/spheratec-sys/rr-context-mcp.git@v0.1.1'
command -v rr-context-mcp
rr-context-mcp --help
```

If the path is empty, run `pipx ensurepath`, reopen your shell and repeat the path check. Connect [Claude Code](#claude-code-configuration) or [Cursor](#cursor-configuration), then ask your agent: “Use rr_environment to check this host.”

## Permissions and data

`rr_record` launches the requested program with your user permissions. Run trusted programs only. Recordings and debugger responses can contain sensitive data, including local variables. The MCP client receives tool results and may forward them to a model provider. Check your client settings before using confidential data.

## Live debugging example

Two fresh Claude Code sessions investigated the same intermittent C++ balance error on Ubuntu. Both found the lost update: two threads read 1000, then each wrote a balance calculated from that stale value. With rr-context-mcp, one saved run showed both reads at rr events 265 and 267 and the incorrect closing balance of 1075 at event 293. The same recording can be reopened to inspect those events.

Claude Code with GDB took 37 seconds. Claude Code with rr-context-mcp took 35 seconds including recording. This was one case, and the bug reproduced readily. The timings do not establish a general speed advantage.

<details>
<summary>Reproduce the original comparison build</summary>

To install the exact build used in the comparison on an rr-capable Linux host:

```sh
pipx install 'git+https://github.com/spheratec-sys/rr-context-mcp.git@684cda3a72b27f5cd52a937b0731140c1a5dd14a'
```

The replay startup fix is included in version 0.1.1.

</details>

## MCP tools

| Tool | Job in an investigation |
|---|---|
| `rr_record` | Capture the exact command and arguments that reproduce the failure. |
| `rr_environment` | Check rr, GDB, Linux, and likely performance-counter readiness. |
| `rr_list_traces` | Find existing recordings. |
| `rr_replay_start` | Connect rr's replay server to the matching executable and debug symbols. |
| `rr_inspect` | Return the stable Evidence contract: current frame, stack, locals, threads, stop reason, and position. |
| `rr_root_cause_hint` | Suggest investigation steps for crashes, assertions, wrong values, or hangs. |
| `rr_when` | Attach rr event and current-thread tick coordinates to an observation. |
| `rr_move` | Move forward or backward to bracket the event that caused the bad state. |
| `rr_interrupt` | Interrupt a currently running continue or reverse-continue operation. |
| `rr_breakpoint` | Stop at a likely causal location. |
| `rr_watchpoint` | Stop when a variable or expression is read, written, or accessed. |
| `rr_evaluate` | Inspect a single expression without exposing an arbitrary GDB console. |
| `rr_session_close` | Release the GDB and rr processes. |

## Evidence and error contracts

**Evidence contract version: v1.** This is the current stable schema for `rr_inspect` and `rr_move`.

Successful `rr_inspect` and `rr_move` calls, including dry-run mode, return the same fields:

```json
{
  "ok": true,
  "session_id": "rr-...",
  "frame": {
    "level": "0",
    "address": "0x4011a2",
    "function": "parse_packet",
    "file": "src/parser.c",
    "fullname": null,
    "line": "84"
  },
  "backtrace": [],
  "locals": [],
  "threads": [],
  "current_thread_id": "3",
  "stop_reason": {
    "reason": "signal-received",
    "signal_name": "SIGSEGV",
    "signal_meaning": "Segmentation fault",
    "thread_id": "3",
    "stopped_threads": "all",
    "frame": null,
    "details": {}
  },
  "position": {"event": 481, "ticks": 90214},
  "parse_warnings": []
}
```

Frame objects use fixed fields: `level`, `address`, `function`, `file`, `fullname`, and `line`; unavailable values are `null`. `stop_reason` uses fixed fields and retains stop-specific MI fields in `details`. `position` always contains numeric-or-null `event` and `ticks`. `parse_warnings` is empty for complete MI records. For incomplete records it contains `{ "parse_error": "...", "raw": "original MI line" }`, while any successfully parsed evidence remains available in its regular field.

`backtrace`, `locals`, and `threads` are always arrays, including when GDB provides no entries. `frame` may be `null` when no frame is available. Live and dry-run paths use the same frame and stop-reason field names.

All tool errors use this shape, with `code` identifying invalid input, unavailable runtime, timeout, a stopped target interrupt request, or an unexpected internal error:

```json
{ "ok": false, "error": { "code": "timeout", "message": "..." } }
```

Root-cause analysis should move from the observed failure toward the first event that violates an invariant. Agents can inspect at the crash, form a hypothesis, set a watchpoint on a value that should remain stable, and reverse-step or reverse-continue to identify the earlier mutation. Event/tick coordinates make observations easier to compare and cite.

## Replay limitations

- rr is Linux-only in normal use and has CPU/kernel/performance-counter requirements. Some virtual machines work only when performance counters are passed through.
- Recording captures the target process tree's execution. It does not capture arbitrary remote services or all machine state.
- Replay needs the executable that matches the recording. Debug symbols improve the quality of stack and local-variable evidence.
- The server can keep multiple replay sessions open in one MCP process, but process selection within a multi-process trace, checkpoints, and trace deletion are not implemented yet.
- The current execution wait is bounded by configurable forward/reverse timeouts; expired waits return a structured `timeout` error. `rr_interrupt` can send an asynchronous interrupt while a movement command is running.
- GDB/MI results are parsed into structured frames, locals, threads, stop reasons, and event/tick coordinates. Variable inspection still depends on symbols and the executable matching the trace.
- Expected tool failures are returned as JSON objects with `ok: false` and an error code/message. `rr_environment` reports missing binaries and a best-effort performance-counter check; only a real recording can confirm the host's full rr permissions.
- `rr_record` passes an argument array to the target executable. Build steps and shell pipelines must be represented by a wrapper executable/script or run separately before recording.

## Requirements

- Linux supported by rr
- Python 3.11+
- `rr` and `gdb` on `PATH`
- rr hardware performance counter access configured for your environment

Check rr independently before connecting the MCP server. Replay opens the interactive debugger, so exit it after the smoke test:

```bash
rr record -o /tmp/rr-smoke -- /bin/true && rr replay /tmp/rr-smoke
```

rr may not work inside containers or VMs without the necessary performance-counter access. Consult the rr installation guide for your CPU and distribution.

## Install from this checkout

Install the runtime package with pip:

```bash
python -m pip install .
```

For development and live tests, see [CONTRIBUTING.md](CONTRIBUTING.md).

Launch the stdio server directly:

```bash
rr-context-mcp
```

You can override rr's standard recording directory (`~/.local/share/rr`) with `RR_TRACE_DIR=/path/to/traces`.

## Dry run

To explore simulated data without rr or GDB, configure your MCP client to launch the server with the following argument.

```bash
rr-context-mcp --dry-run
```

When started directly, the server waits for a client on standard input. Ask the connected agent to call `rr_environment` and check for `mode: dry_run`. The simulated crash workflow uses a sample SIGSEGV and a watchpoint.

## Claude Code configuration

From the project where you use Claude Code, register the installed executable:

```bash
claude mcp add --transport stdio rr-context-mcp -- "$(command -v rr-context-mcp)"
```

Or create a project-local `.mcp.json`. Replace the example `command` with the absolute path printed by `command -v rr-context-mcp`:

```json
{
  "mcpServers": {
    "rr-context-mcp": {
      "type": "stdio",
      "command": "/home/you/.local/bin/rr-context-mcp"
    }
  }
}
```

## Cursor configuration

Create `.cursor/mcp.json` in your project. Replace the example `command` with the absolute path printed by `command -v rr-context-mcp`:

```json
{
  "mcpServers": {
    "rr-context-mcp": {
      "command": "/home/you/.local/bin/rr-context-mcp"
    }
  }
}
```

Restart or reload the MCP connection after changing configuration. For other stdio MCP clients, configure the same executable and environment.

## Typical agent workflow

1. Build the program with debug symbols and reproduce the problem once with `rr_record`, passing the executable and arguments separately.
2. Start replay with the returned `trace_path` and the matching executable.
3. Inspect the stop, stack, locals, and threads. Set a breakpoint or evaluate the suspect value.
4. Use `rr_move` with `reverse_step` or `reverse_continue` to identify when the incorrect value was created; move forward to confirm the causal path.
5. Report the observed evidence and close the session.

The server includes an `rr://guide` resource with this workflow.

<details>
<summary>Project background and architecture</summary>

## Existing-project review

This is a new implementation, not a fork. Both reference projects establish that rr can be made accessible to agents through MCP, so the useful design question is how to make the root-cause path clear and reliable.

| Project | What it does well | Design lesson for this MVP |
|---|---|---|
| [jnjaeschke/rr-mcp](https://github.com/jnjaeschke/rr-mcp) | Broad debugger coverage: multi-process replay sessions, reverse execution, breakpoints/watchpoints/catchpoints, session resources, and a detailed guide. Its reported 48 specialized tools make the GDB surface comprehensive. | Avoid presenting every GDB operation as an equally important starting point. Expose a compact investigation loop first; grow into multi-process and advanced breakpoint workflows after the basic loop is stable. |
| [karellen/karellen-rr-mcp](https://github.com/karellen/karellen-rr-mcp) | An end-to-end record, replay, and inspect flow. Uses GDB/MI to support persistent reverse-debugging sessions and has practical installation and rr troubleshooting guidance. | Keep an actual persistent debugger session and prioritize recording a failure, inspecting state, and moving backward. Avoid requiring a separate agent to manually orchestrate dozens of low-level steps for common cases. |

### Proposed architecture

```text
Coding agent (Claude Code / Cursor / other MCP host)
       │ MCP stdio
       ▼
MCP tool layer (workflow-oriented, typed, small outputs)
       │
       ├── Capture adapter ── argv-only `rr record`
       ├── Trace catalog ──── local rr trace directories
       └── Replay adapter ─── `rr replay -s` + persistent GDB/MI2
                                  │
                                  └── structured evidence: stop, stack, locals, threads
```

</details>

## License

[MIT](LICENSE)
