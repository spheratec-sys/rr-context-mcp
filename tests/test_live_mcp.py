"""Opt-in proof that a real MCP client can trace a bad value to its writer."""
import asyncio
import json
import os
import shutil
import subprocess
import sys

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters


@pytest.mark.skipif(os.getenv("RR_INTEGRATION") != "1", reason="requires real rr")
def test_reverse_to_discount_write(tmp_path):
    compiler = shutil.which("cc")
    if not compiler:
        pytest.skip("requires a C compiler")
    source = tmp_path / "invoice.c"
    source.write_text("""static volatile int total = 100;
static void apply_discount(int discount) {
    total += discount;
}
static int verify(void) { return total != 90; }
int main(void) { apply_discount(10); return verify(); }
""")
    binary = tmp_path / "invoice"
    subprocess.run([compiler, "-g", "-O0", str(source), "-o", str(binary)], check=True)

    async def investigate():
        params = StdioServerParameters(command=sys.executable, args=["-m", "rr_context_mcp.server"],
                                      env=dict(os.environ, RR_TRACE_DIR=str(tmp_path / "traces")))
        async with Client(params, read_timeout_seconds=65) as client:
            async def call(tool, **args):
                response = await client.call_tool(tool, args)
                result = json.loads(response.content[0].text)
                print(json.dumps({"tool": tool, "arguments": args, "response": result}), flush=True)
                assert not response.is_error and result.get("ok") is not False, result
                return result

            recording = await call("rr_record", command=[str(binary)])
            assert recording["exit_code"] == 1
            session = await call("rr_replay_start", trace_path=recording["trace_path"], executable=str(binary))
            sid = {"session_id": session["session_id"]}
            try:
                await call("rr_breakpoint", location="verify", **sid)
                await call("rr_move", action="continue", **sid)
                assert (await call("rr_evaluate", expression="total", **sid))["result"]["value"] == "110"
                await call("rr_watchpoint", expression="total", access="write", **sid)
                stop = await call("rr_move", action="reverse_continue", **sid)
                assert stop["stop_reason"]["reason"] == "watchpoint-trigger"
                assert stop["frame"]["function"] == "apply_discount"
                assert stop["frame"]["fullname"] == str(source)
                assert stop["frame"]["line"] == "3"
                assert (await call("rr_evaluate", expression="total", **sid))["result"]["value"] == "100"
            finally:
                await call("rr_session_close", **sid)

    asyncio.run(investigate())
