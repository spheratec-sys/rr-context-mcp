# Development

Use Python 3.11 or newer. From the repository root, install the project and its
test dependency, then run the default mocked test suite:

```bash
python -m pip install -e '.[dev]'
pytest
```

GitHub Actions runs the default suite on Python 3.11 and 3.12. To exercise the full record/replay investigation locally, install rr, GDB and a C compiler on a Linux host with working performance counters. From the checkout, run:

```bash
RR_INTEGRATION=1 python -m pytest -s tests/test_live_mcp.py
```

The test checks that reverse execution stops at the incorrect invoice write in `apply_discount` and verifies the value before that write.

The shorter rr smoke test is also opt-in. On Linux with rr installed and performance
counters available, run:

```bash
RR_INTEGRATION=1 pytest tests/test_rr_integration.py
```

The integration test records `/bin/true` to a temporary trace and replays it.
The default test suite does not require rr, GDB, or performance-counter access.
Keep the MCP tool surface and Evidence contract v1 stable unless a change is
explicitly requested.
