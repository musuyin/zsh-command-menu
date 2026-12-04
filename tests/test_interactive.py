import os
from pathlib import Path
import select
import shutil
import signal
import struct
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    os.environ.get("ZCM_TEST_PTY") == "1" and shutil.which("fzf"),
    "Set ZCM_TEST_PTY=1 to run real terminal tests with fzf.",
)
class InteractiveTests(unittest.TestCase):
    def setUp(self):
        import fcntl
        import pty
        import termios

        self.temporary = tempfile.TemporaryDirectory(prefix="zcm-pty-")
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.marker = self.home / "must-not-exist"
        commands = self.home / "commands.tsv"
        commands.write_text(
            'Marker command\tprintf SAVED_TOKEN_$(touch "$ZCM_TEST_MARKER")\n'
        )
        env = {
            **os.environ, "TERM": "xterm-256color", "HOME": str(self.home),
            "ZCM_TEST_PLUGIN": str(ROOT / "zsh-command-menu.plugin.zsh"),
            "ZCM_COMMANDS_FILE": str(commands),
            "ZCM_TEST_MARKER": str(self.marker),
        }
        for name in ("ZCM_ACCEPT_KEY", "ZCM_CANCEL_KEY", "ZCM_BIND_ARROWS", "ZCM_HEIGHT"):
            env.pop(name, None)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execve(shutil.which("zsh"), ["zsh", "-dfi"], env)
        self.addCleanup(self.close_shell)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 140, 0, 0))
        self.collect(timeout=0.4)
        self.send(
            b'HISTFILE="$HOME/history"; HISTSIZE=100; SAVEHIST=100; '
            b'source "$ZCM_TEST_PLUGIN"; PROMPT="ZCM_TEST> "; '
            b'function _test_seed { fc -p "$HISTFILE" 100 100; '
            b"print -s -- 'printf OLDER_TOKEN_$(touch \"$ZCM_TEST_MARKER\") # git log older'; "
            b"print -s -- 'printf RECENT_TOKEN_$(touch \"$ZCM_TEST_MARKER\") # git log recent'; }; "
            b'_test_seed; print BOOT_READY\n'
        )
        self.collect(b"BOOT_READY\r\n")
        self.collect(timeout=0.3)

    def close_shell(self):
        # Close the terminal before reaping its shell and foreground jobs.
        os.close(self.fd)
        try:
            os.kill(self.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            try:
                reaped, _ = os.waitpid(self.pid, os.WNOHANG)
            except ChildProcessError:
                return
            if reaped:
                return
            time.sleep(0.05)

    def send(self, data):
        os.write(self.fd, data)

    def collect(self, token=None, timeout=8):
        output = b""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready, _, _ = select.select([self.fd], [], [], 0.1)
            if ready:
                try:
                    data = os.read(self.fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                output += data
                if b"\x1b[6n" in data:
                    self.send(b"\x1b[1;1R")
                if token and token in output:
                    return output
            elif output and token is None:
                return output
        if token:
            self.fail(f"Timeout waiting for {token!r}. Output: {output[-1500:]!r}")
        return output

    def test_arrows_space_filter_enter_disabled_and_right_selection(self):
        self.send(b"\x1b[A")
        self.collect(b"History >")
        self.send(b"git log")
        self.collect(timeout=0.3)
        self.send(b"\x1b[B")
        self.collect(timeout=0.3)
        self.send(b"\x1b[A")
        self.collect(timeout=0.3)
        self.send(b"\r\r")
        self.collect(timeout=0.4)
        self.assertFalse(self.marker.exists())
        self.send(b"\x1b[C")
        self.collect(b"RECENT_TOKEN")
        self.assertFalse(self.marker.exists())
        self.send(b'\x15printf "EDITED_TOKEN\\n"\r')
        self.collect(b"EDITED_TOKEN\r\n")
        self.collect(timeout=0.3)

        self.send(b"\x1b[B")
        self.collect(b"History >")
        self.send(b"OLDER_TOKEN")
        self.collect(timeout=0.3)
        self.send(b"\x1b[C")
        self.collect(b"OLDER_TOKEN")
        self.assertFalse(self.marker.exists())
        self.send(b'\x15printf "DOWN_EDITED\\n"\r')
        self.collect(b"DOWN_EDITED\r\n")

    def test_left_cancels_and_saved_menu_uses_right(self):
        self.send(b"printf CANCEL_PRESERVED")
        self.collect(b"CANCEL_PRESERVED")
        self.send(b"\x1b[A")
        self.collect(b"History >")
        self.send(b"\x1b[D")
        self.collect(timeout=0.4)
        self.send(b"\r")
        self.collect(b"CANCEL_PRESERVED")
        self.collect(timeout=0.3)
        self.assertFalse(self.marker.exists())

        self.send(b"zcm commands\r")
        self.collect(b"Saved commands >")
        self.send(b"\r")
        self.collect(timeout=0.3)
        self.send(b"\x1b[C")
        self.collect(b"SAVED_TOKEN")
        self.assertFalse(self.marker.exists())


if __name__ == "__main__":
    unittest.main()
