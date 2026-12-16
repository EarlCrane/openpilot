#!/usr/bin/env python3
"""
stall_watch: read-only diagnostic for hardwared stalls (deviceState going silent).

Background: on 2026-12-15 22:08:13-22:08:21 UTC hardwared's main loop blocked ~8 s, deviceState stopped, and
selfdrived raised commIssue/softDisable. This tool watches deviceState and, when it goes silent, records what each
hardwared thread is blocked in (wchan, kernel stack, state, CPU) plus system context (D-state tasks, CPU4 tasks,
PSI, dmesg tail). It never writes to openpilot params/messages and never touches control processes.

Run on the device (does not need to be onroad; deviceState publishes offroad too):
  PYTHONPATH=/data/openpilot nohup nice -n 19 /usr/local/venv/bin/python stall_watch.py &
Self test (forces one capture and exits):
  PYTHONPATH=/data/openpilot /usr/local/venv/bin/python stall_watch.py --selftest
"""
import argparse, json, os, subprocess, sys, time

OUTDIR_DEFAULT = "/data/stall_watch"
MAX_BYTES = 5 * 1024 * 1024


def rd(path, limit=4096):
  try:
    with open(path, "r", errors="replace") as f:
      return f.read(limit).strip()
  except Exception as e:
    return f"<{type(e).__name__}>"


def sudo_cat(path):
  try:
    r = subprocess.run(["sudo", "-n", "cat", "--", path], capture_output=True, text=True, timeout=1.5)
    return (r.stdout or r.stderr).strip()[:1500]
  except Exception as e:
    return f"<{type(e).__name__}>"


def find_pids(needle):
  me = os.getpid()
  out = []
  for p in os.listdir("/proc"):
    if not p.isdigit() or int(p) == me:
      continue
    cmd = rd(f"/proc/{p}/cmdline", 512).replace("\0", " ")
    if needle in cmd and "stall_watch" not in cmd:
      out.append(int(p))
  return out


def thread_info(pid, tid):
  stat = rd(f"/proc/{pid}/task/{tid}/stat", 1024)
  try:  # fields after the ')' that closes comm
    f = stat.rsplit(")", 1)[1].split()
    state, psr = f[0], f[36]
  except Exception:
    state = psr = "?"
  return {
    "tid": tid, "comm": rd(f"/proc/{pid}/task/{tid}/comm", 64), "state": state, "cpu": psr,
    "wchan": rd(f"/proc/{pid}/task/{tid}/wchan", 128),
    "syscall": rd(f"/proc/{pid}/task/{tid}/syscall", 200),
    "stack": sudo_cat(f"/proc/{pid}/task/{tid}/stack"),
  }


def ps_lines():
  try:
    r = subprocess.run(["ps", "-eLo", "pid,tid,cls,rtprio,psr,stat,pcpu,wchan:32,comm"], capture_output=True, text=True, timeout=2)
    return r.stdout.splitlines()
  except Exception:
    return []


def capture(tag, stalled_s):
  rec = {"ts": time.time(), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tag": tag, "silent_s": round(stalled_s, 2)}
  rec["hardwared"] = []
  for pid in find_pids("hardwared"):
    ths = []
    try:
      for tid in sorted(int(t) for t in os.listdir(f"/proc/{pid}/task")):
        ths.append(thread_info(pid, tid))
    except Exception as e:
      ths.append({"error": type(e).__name__})
    rec["hardwared"].append({"pid": pid, "threads": ths})
  lines = ps_lines()
  rec["d_state"] = [l for l in lines if len(l.split()) > 5 and l.split()[5].startswith("D")]
  rec["cpu4"] = [l for l in lines if len(l.split()) > 4 and l.split()[4] == "4"][:40]
  rec["loadavg"] = rd("/proc/loadavg", 128)
  rec["psi"] = {k: rd(f"/proc/pressure/{k}", 256) for k in ("cpu", "io", "memory")}
  rec["proc_stat_cpu4"] = next((l for l in rd("/proc/stat", 16384).splitlines() if l.startswith("cpu4 ")), "")
  try:
    r = subprocess.run(["sudo", "-n", "dmesg"], capture_output=True, text=True, timeout=3)
    rec["dmesg_tail"] = [l for l in r.stdout.splitlines() if "[hardware] engaged" not in l][-30:]
  except Exception as e:
    rec["dmesg_tail"] = [f"<{type(e).__name__}>"]
  return rec


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--threshold", type=float, default=2.0, help="seconds of deviceState silence that trigger a capture")
  ap.add_argument("--outdir", default=OUTDIR_DEFAULT)
  ap.add_argument("--max-captures", type=int, default=60)
  ap.add_argument("--selftest", action="store_true")
  a = ap.parse_args()

  os.nice(19)
  try:
    os.sched_setaffinity(0, {0, 1, 2, 3})  # keep off core 4 (control) and 6/7 (models)
  except Exception:
    pass
  os.makedirs(a.outdir, exist_ok=True)
  out = os.path.join(a.outdir, "captures.jsonl")

  if a.selftest:
    rec = capture("selftest", 0.0)
    print(json.dumps(rec, indent=1)[:6000])
    return 0

  from openpilot.cereal import messaging
  sm = messaging.SubMaster(["deviceState"])
  last = time.monotonic(); stalled = False; start = None; samples = 0; n = 0; hb = 0.0
  while True:
    sm.update(100)
    now = time.monotonic()
    if sm.updated["deviceState"]:
      if stalled:
        dur = now - start
        with open(out, "a") as f:
          f.write(json.dumps({"ts": time.time(), "tag": "recovered", "stall_s": round(dur, 2)}) + "\n")
      last = now; stalled = False; samples = 0
    silent = now - last
    room = n < a.max_captures and (not os.path.exists(out) or os.path.getsize(out) < MAX_BYTES)
    if silent > a.threshold and room:
      if not stalled:
        stalled = True; start = last; samples = 0
      if samples < 8 and (samples == 0 or silent - samples * 1.0 >= a.threshold):
        with open(out, "a") as f:
          f.write(json.dumps(capture("stall", silent)) + "\n")
        samples += 1; n += 1
    if now - hb > 60:
      hb = now
      with open(os.path.join(a.outdir, "heartbeat"), "w") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} alive captures={n}\n")


if __name__ == "__main__":
  sys.exit(main())
