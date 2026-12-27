"""Exercise ownership migration on disposable Docker volumes with a local desktop image."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import uuid


@unittest.skipUnless(os.environ.get("DESKTOP_TEST_IMAGE"), "set DESKTOP_TEST_IMAGE to a local X11 image")
class VolumeInitTests(unittest.TestCase):
    def test_only_named_volumes_are_migrated_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(Path(__file__).resolve().parents[1] / "docker-compose.yml", root)
            (root / ".env").touch()
            image = os.environ["DESKTOP_TEST_IMAGE"]
            override = {"services": {s: {"image": image} for s in ("desktop", "volume-init")}}
            (root / "override.json").write_text(json.dumps(override))

            def compose(*args):
                return subprocess.check_output(
                    ["docker", "compose", "-p", project, "-f", "docker-compose.yml", "-f", "override.json", *args],
                    text=True, cwd=root)

            project = "desktop-volumes-" + uuid.uuid4().hex
            services = json.loads(compose("config", "--format", "json"))["services"]
            mounts = services["volume-init"]["volumes"]
            self.assertTrue(all(v["type"] == "volume" for v in mounts))
            self.assertEqual({v["source"] for v in mounts},
                             {v["source"] for v in services["desktop"]["volumes"] if v["type"] == "volume"})
            run = ("run", "--rm", "--pull", "never", "--no-deps")
            shell = (*run, "--entrypoint", "/bin/sh", "volume-init", "-ec")
            try:
                compose(*shell, 'cd /managed/bash_history; mkdir old; echo saved > old/data; ln -s /etc/passwd old/link')
                self.assertEqual(compose(*run, "volume-init").count("Initializing"), len(mounts))
                compose(*shell, """
                    owner="$(id -u "$SUPERVISOR_USER"):$(id -g "$SUPERVISOR_USER")"
                    for v in /managed/* /managed/bash_history/old/data; do
                        test "$(stat -c %u:%g "$v")" = "$owner"
                    done
                    test "$(cat /managed/bash_history/old/data)" = saved
                    test -L /managed/bash_history/old/link
                """)
                self.assertNotIn("Initializing", compose(*run, "volume-init"))
            finally:
                compose("down", "--volumes")
