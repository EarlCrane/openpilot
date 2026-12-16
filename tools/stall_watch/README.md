# stall_watch

Read-only diagnostic for the hardwared stall seen 2026-12-15 22:08:13-22:08:21 UTC (comma four, branch
`test/rivian-pedal-and-personality`), which stopped `deviceState` for ~8 s and triggered `commIssue/softDisable`.

## Findings that led here (rlog segment 000000f3--ebda1c8239--10 + device journal)
- Nav recompute is NOT the cause: mapd/navd idle in procLog; same-drive segment 3 had identical nav + CPU load, no stall.
- hardwared's main loop blocked ~8.1 s; its other thread kept running; pandaStates/managerState/procLog kept publishing.
- Core 4 runs SCHED_FIFO card (~43%) + controlsd (~31%) + selfdrived (~25%) = ~100%, 0% idle while engaged.
- Kernel logged 9x `BUG: workqueue lockup - pool cpus=4` on 2026-12-15/16 (starved per-CPU kworkers).
- Hypothesis (unproven): hardwared blocks in a kernel call that needs a CPU4 kworker.

## What it does
Subscribes to `deviceState`. If silent > 2 s it writes JSON lines to `/data/stall_watch/captures.jsonl` containing, for every
hardwared thread: state, CPU, wchan, syscall, kernel stack; plus D-state tasks, tasks on CPU4, PSI, loadavg, dmesg tail.
Runs at nice 19 on cores 0-3. No params, no publishing, no changes to control processes. Caps: 60 captures / 5 MB.

## Use
    # on the device, one-off check
    PYTHONPATH=/data/openpilot /usr/local/venv/bin/python /data/stall_watch/stall_watch.py --selftest
    # run in background (does not survive reboot)
    PYTHONPATH=/data/openpilot nohup nice -n 19 /usr/local/venv/bin/python /data/stall_watch/stall_watch.py >/data/stall_watch/out.log 2>&1 &
    # liveness / results
    cat /data/stall_watch/heartbeat; tail -n 3 /data/stall_watch/captures.jsonl
