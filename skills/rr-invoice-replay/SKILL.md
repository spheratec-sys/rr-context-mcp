---
name: rr-invoice-replay
description: Use a local rr-context-mcp server to trace an incorrect invoice total back to the write that changed it. Use when a developer asks to try the Linux C invoice example or learn reverse watchpoints.
---

# Find the write that changed the invoice total

A customer starts with a balance of 100 and gets a discount of 10. The invoice check expects 90 and fails. Use live debugger evidence to explain why.

## Before recording

Use a Linux machine with Python 3.11+, a C compiler (`cc`), GDB, rr with working hardware performance counters, and rr-context-mcp v0.1.1 connected to the agent. Compile on the same host and filesystem as the MCP server. This skill supplies instructions only. If the rr tools are missing, give the user the [setup instructions](https://github.com/spheratec-sys/rr-context-mcp#quickstart). Call `rr_environment` and check `can_record`. Stop on a failed check and report the reason. Use only the synthetic program below for this walkthrough.

## Prepare the sample

Run the following in Bash. Keep the printed absolute path for the tool calls. The blank-line-free C source matches the tagged integration test.

```bash
(
  set -eu
  work=$(mktemp -d)
  cd "$work"
  cat > invoice.c <<'EOF'
static volatile int total = 100;
static void apply_discount(int discount) {
    total += discount;
}
static int verify(void) { return total != 90; }
int main(void) { apply_discount(10); return verify(); }
EOF
  cc -g -O0 invoice.c -o invoice
  printf '%s/invoice\n' "$PWD"
)
```

## Investigate through MCP

1. Call `rr_record` with `command` set to a one-element array containing the absolute binary path. The sample deliberately exits with code 1. Check that a trace path was returned.
2. Call `rr_replay_start` with that `trace_path` and the binary path as `executable`. Pass the returned `session_id` to every subsequent call.
3. Call `rr_breakpoint` with `location="verify"`. Call `rr_move` with `action="continue"` and confirm the breakpoint was hit. Call `rr_evaluate` with `expression="total"` and save the observed value.
4. Call `rr_watchpoint` with `expression="total"` and `access="write"`. Call `rr_move` with `action="reverse_continue"`. Save the actual stop reason, function, file, line and replay event if available.
5. Call `rr_evaluate` again for `total`. Close the session with `rr_session_close`, including if an intermediate call failed.

Report the two observed values, the writer's source line, and why the arithmetic caused the discrepancy. For this fixture the reference sequence is 110, then a watchpoint trigger at `apply_discount()` in `invoice.c:3`, then 100. The line adds the discount. Treat these as expected results only. If replay fails or differs, give the actual result and last successful step. Keep the binary, source and trace available for a second developer to verify locally.

[Release and installation](https://github.com/spheratec-sys/rr-context-mcp/releases/tag/v0.1.1) · [Reference test](https://github.com/spheratec-sys/rr-context-mcp/blob/v0.1.1/tests/test_live_mcp.py)
