"""Run the desktop entrypoint with a disposable home and a stand-in Supervisor."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ENTRYPOINT = Path(__file__).resolve().parents[1] / "base-scripts/entrypoint.sh"


@unittest.skipUnless(shutil.which("bash"), "requires Bash")
class EntrypointTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "test home"
        tools = self.home / "bin"
        tools.mkdir(parents=True)
        shutil.copy(ENTRYPOINT.with_name("check-directories.sh"), tools)
        for directory in ("run", ".desktop-in-docker", ".cache/mozilla/firefox", ".mozilla/firefox"):
            (self.home / directory).mkdir(parents=True)
        for tool in ("sudo", "find", "chown", "start-supervisord.sh"):
            script = tools / tool
            script.write_text('#!/bin/sh\necho "${0##*/}" >> "$HOME/calls"\n')
            script.chmod(0o755)
        self.env = dict(os.environ, HOME=str(self.home), PATH=f"{tools}:{os.environ['PATH']}")

    def test_starts_without_scanning_or_changing_ownership(self):
        (self.home / "log/supervisor").mkdir(parents=True)
        subprocess.run(["bash", ENTRYPOINT], cwd=self.home.parent, env=self.env, check=True)
        self.assertEqual((self.home / "calls").read_text().splitlines(), ["start-supervisord.sh"])

    def test_missing_log_directory_stops_before_supervisor(self):
        result = subprocess.run(["bash", ENTRYPOINT], env=self.env, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("log/supervisor", result.stderr)
        self.assertFalse((self.home / "calls").exists())

    def test_extra_mount_is_checked_before_supervisor(self):
        (self.home / "log/supervisor").mkdir(parents=True)
        path = self.home / "Android/Sdk"
        result = subprocess.run(["bash", ENTRYPOINT, "Android/Sdk"], env=self.env, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(path), result.stderr)
        self.assertIn("UID ", result.stderr)
        self.assertIn("GID ", result.stderr)
        self.assertFalse((self.home / "calls").exists())
        self.assertFalse(path.exists())
