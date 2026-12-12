"""Item 3: N attempts, two processes create the same new store simultaneously."""
import collections, multiprocessing as mp, os, shutil, sys, time, relate, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TMP = os.path.join(tempfile.gettempdir(), "relate-repro")
S = TMP + "/cli/race"


def worker(path, t0, q):
    while time.time() < t0:
        pass
    try:
        c = relate.connect(path); time.sleep(0.2); c.close(); q.put("OK")
    except Exception as e:
        q.put(f"{type(e).__name__}: {str(e)[:160]}")


if __name__ == "__main__":
    shutil.rmtree(S, ignore_errors=True); os.makedirs(S)
    res = collections.Counter()
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 20):
        p = f"{S}/s{i}.rl"; q = mp.Queue(); t0 = time.time() + 0.3
        ps = [mp.Process(target=worker, args=(p, t0, q)) for _ in range(2)]
        [x.start() for x in ps]; [x.join() for x in ps]
        res[tuple(sorted(q.get() for _ in range(2)))] += 1
    for k, v in res.items():
        print(v, "x", k)
