"""Exercise startup over OS pipes using disposable rr and GDB stand-ins."""
import os
import sys

import pytest

from rr_context_mcp.backend import DebuggerError, RRBackend


def script(path, body):
    path.write_text(f"#!{sys.executable}\n" + body)
    path.chmod(0o755)


@pytest.mark.parametrize("fail_attach", [False, True])
def test_noninteractive_replay_startup(monkeypatch, tmp_path, fail_attach):
    rr = tmp_path / "rr"
    script(rr, """import os, sys, time
if sys.argv[1] == 'replay':
    assert sys.stdin.read() == ''
    open(os.environ['RR_PID'], 'w').write(str(os.getpid()))
    print('target remote localhost:12345', flush=True)
    time.sleep(60)
""")
    binary = tmp_path / "program with spaces"
    binary.touch()
    script(tmp_path / "gdb", """import json, os, re, sys
assert os.environ['DEBUGINFOD_URLS'] == ''
assert os.environ['BINARY'] not in sys.argv
sys.stdout.buffer.write(b'~"diagnostic: \\xff"\\n')
sys.stdout.flush()
for line in sys.stdin:
    token, command = re.fullmatch(r'([0-9]+)(-.*)', line.rstrip()).groups()
    with open(os.environ['COMMANDS'], 'a') as log:
        print(command, file=log)
    result = '^done'
    if command.startswith('-file-exec-and-symbols '):
        assert json.loads(command.split(' ', 1)[1]) == os.environ['BINARY']
    if command.startswith('-target-select') and os.environ['FAIL'] == 'True':
        result = '^error,msg="attach failed"'
    print(token + result, flush=True)
""")
    pidfile = tmp_path / "pid"
    commands = tmp_path / "commands"
    for name, value in {"PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
                        "BINARY": str(binary), "RR_PID": str(pidfile), "COMMANDS": str(commands),
                        "FAIL": str(fail_attach), "DEBUGINFOD_URLS": "unreachable"}.items():
        monkeypatch.setenv(name, value)
    backend = RRBackend()
    if fail_attach:
        with pytest.raises(DebuggerError, match="attach failed"):
            backend.start(str(tmp_path), str(binary))
    else:
        session = backend.start(str(tmp_path), str(binary))
        backend.close(session["session_id"])
    assert not backend.sessions
    assert commands.read_text().splitlines()[:3] == [
        "-gdb-set pagination off", "-gdb-set confirm off",
        '-file-exec-and-symbols "' + str(binary) + '"']
    with pytest.raises(ProcessLookupError):
        os.kill(int(pidfile.read_text()), 0)
