# Linux Health Dashboard

A read-only Python CLI that measures a real Linux host or WSL instance, prints a JSON snapshot, and optionally makes a portable HTML dashboard. No internet, agent, database, or privileged account required.

Requires Python 3.10+ and Linux `/proc`.

    python dashboard.py
    python dashboard.py --path / --sample-seconds 1 --warn-percent 85 --html host-health.html

The HTML file must not already exist. Open it locally; no scripts or external assets load. See `sample-output.json` for a synthetic output example.

CPU busy is measured from two aggregate Linux CPU snapshots, excluding idle and I/O wait. RAM used is total minus the kernel's estimated available memory. Disk used describes the filesystem containing the chosen path, not the directory itself. Uptime is reported by Linux. Under containers and WSL the displayed metrics may describe the kernel or VM view, not the physical machine or container limits. This is a point-in-time report, not an alert service or load test. Check local paths before sharing reports.

## Exercise

Capture two dashboards at different times. Compare CPU busy and RAM while you use your own usual apps. Rerun with a low review threshold and see which rows are flagged, without trying to stress the machine.

## Tests

    python -m unittest discover -v
