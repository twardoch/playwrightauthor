# this_file: tests/test_cli_output_encoding.py
"""The CLI must survive terminals and logs that cannot show its symbols."""

import os
import subprocess
import sys


def test_cli_when_output_is_cp1252_then_symbols_do_not_crash():
    code = (
        "import sys, fire, playwrightauthor.__main__ as cli;"
        "raw = sys.stdout;"
        # Like colorama on Windows: a wrapper that is not a TextIOWrapper.
        "sys.stdout = type('Wrapped', (), {'write': raw.write, 'flush': raw.flush})();"
        "fire.Fire = lambda component: print('\\u274c done');"
        "cli.main()"
    )
    # conftest.py blocks subprocess.run, so that no test downloads a browser.
    with subprocess.Popen(
        [sys.executable, "-c", code],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
    ) as process:
        out, err = process.communicate(timeout=60)
    assert process.returncode == 0, err.decode("cp1252")
    assert b"? done" in out
