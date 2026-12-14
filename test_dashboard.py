import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from dashboard import cpu_counters, cpu_percent, memory_percent

CLI = Path(__file__).resolve().parent / "dashboard.py"


class DashboardTests(unittest.TestCase):
    def test_cpu_fields_do_not_add_guest_time_twice(self):
        a = cpu_counters("cpu 10 2 3 20 5 1 2 2 7 3")
        b = cpu_counters("cpu 12 2 3 28 5 1 2 2 9 3")
        self.assertEqual(cpu_percent(a, b), 20)

    def test_available_memory(self):
        self.assertEqual(memory_percent("MemTotal: 200 kB\nMemAvailable: 150 kB\n"), 25)

    @unittest.skipUnless(sys.platform == "linux", "needs Linux /proc")
    def test_real_snapshot_and_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dashboard.html"
            cmd = [sys.executable, str(CLI), "--path", tmp, "--sample-seconds", ".2", "--html", str(out)]
            got = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self.assertEqual(got.returncode, 0, got.stderr)
            data = json.loads(got.stdout)
            for label in ("cpu_busy_percent", "memory_used_percent", "disk_used_percent"):
                self.assertTrue(0 <= data[label] <= 100)
            self.assertIn("Linux host health", out.read_text())
            refused = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self.assertEqual(refused.returncode, 2)
