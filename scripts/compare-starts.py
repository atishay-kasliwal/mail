"""compare-starts.py ROUNDS NAME=PROGRAM... : on GitHub's runner, starts each program in turns, once with nothing of it cached and once with everything,
and prints for each the ms from its launch to the saved list and to the list from the store, then the memory of the welcome screen.
The figures are medians, with the lowest and highest, and for each pair of programs the difference in the same round."""
import importlib.util, json, statistics as st, subprocess, sys, time
from pathlib import Path
from types import SimpleNamespace
root = Path(__file__).resolve().parent.parent; sp = importlib.util.spec_from_file_location("bench", root / "scripts/benchmark-startup.py"); bench = importlib.util.module_from_spec(sp); sp.loader.exec_module(bench)
seen = {}; WHAT = {"warm_cache_frame": "saved list", "core_ready_frame": "list from the store"}
class Timed(subprocess.Popen):
    def __init__(self, *a, **k): seen.clear(); seen["launch"] = time.monotonic(); super().__init__(*a, **k)
bench.subprocess = SimpleNamespace(**{**vars(subprocess), "Popen": Timed})
def reader(stream, messages):
    for line in stream:
        now = time.monotonic()
        for name in WHAT:
            if name in line and bench.METRIC_PREFIX in line: seen.setdefault(name, now)
        messages.put(line.rstrip("\n"))
bench.stderr_reader = reader
rounds = int(sys.argv[1]); programs = dict(a.split("=", 1) for a in sys.argv[2:]); names = list(programs); cache = root / "resources/benchmarks/warm-cache"; got = {}
def start(name, cold, n, settle=0.3, idle=0.2):
    if cold: subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"], check=True); time.sleep(0.5)
    return bench.run_once(Path(programs[name]).resolve(), None, cache, settle, idle, 60, n)
for name in names: start(name, False, 0)
for n in range(rounds):
    for cold in True, False:
        order = names[n % len(names):] + names[:n % len(names)]
        if not cold: [start(name, False, 0) for name in order]  # reads each again after the cold ones
        for name in order:
            start(name, cold, n)
            for what in WHAT:
                if what in seen: got.setdefault((cold, what), {}).setdefault(name, []).append((seen[what] - seen["launch"]) * 1000)
for (cold, what), by in sorted(got.items(), reverse=True):
    print(f"START {'nothing cached' if cold else 'everything cached'}, {WHAT[what]}")
    for name, v in by.items(): print(f"  {name:8} {st.median(v):7.1f} ms  ({min(v):.1f} to {max(v):.1f}, {len(v)} starts)")
    for name in list(by)[1:]:
        d = [b - a for a, b in zip(by[names[0]], by[name])]; print(f"  {names[0]} against {name}: {-st.median(d):+.1f} ms in the same round")
for name in names:
    idle = [start(name, False, 0, 2.0, 3.0)["idle"] for _ in range(3)]; mb = lambda *k: st.median(sum(i[x] for x in k) for i in idle) * 1024 / 1e6
    print(f"MEMORY welcome screen {name:8} own {mb('pss_anon_kib', 'swap_pss_kib'):.2f} MB, program pages {mb('pss_file_kib'):.1f} MB, together {mb('pss_anon_kib', 'swap_pss_kib', 'pss_file_kib'):.1f} MB")
