#!/usr/bin/env python3
"""Copy helper for the SD card / Switch (uses scripts/o2n_card.py from the fork).

Usage: o2n_auto_push.py <job.json>
The job describes files to copy, folders to empty and old files to remove.
Progress is printed on stdout as '@@PROGRESS <done> <total>'.
"""
import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    if len(sys.argv) != 2:
        print("usage: o2n_auto_push.py <job.json>", file=sys.stderr)
        return 2
    job = json.load(open(sys.argv[1], encoding="utf-8"))
    repo = job["repo"]
    sys.path.insert(0, os.path.join(repo, "scripts"))
    import o2n_card

    state = {"done": 0, "total": 0, "last": 0.0}

    class GuiProgress:
        def __init__(self, name, size, done_before, total):
            self.name, self.size, self.before, self.total = name, size, done_before, total
            self.sent = 0
        def __call__(self, n):
            self.sent += n
            state["done"] = self.before + self.sent
            state["total"] = self.total or state["total"]
            now = time.time()
            if now - state["last"] >= 0.7 or self.sent >= self.size:
                state["last"] = now
                print("@@PROGRESS %d %d" % (state["done"], state["total"]), flush=True)
    o2n_card.Progress = GuiProgress

    try:
        card = o2n_card.open_card(job.get("via") or "ftp", job.get("tmpdir"))
    except Exception as e:
        print("@@ERROR %s" % e, flush=True)
        return 1
    try:
        for p in job.get("remove", []):
            if card.exists(p):
                print("removing %s" % p, flush=True)
                card.remove_tree(p)
        for pr in job.get("prune", []):
            d, keep = pr["path"], set(pr["keep"])
            if card.is_dir(d):
                for name in card.list(d):
                    if name not in keep and name not in (".", "..") and "/" not in name:
                        print("removing %s/%s" % (d, name), flush=True)
                        card.remove_tree(d + "/" + name)
        for d in job.get("empty_dirs", []):
            if card.exists(d):
                card.remove_tree(d)
            card.mkdirs(d)
            print("empty folder %s" % d, flush=True)
        for d in job.get("dirs", []):
            card.mkdirs(d)
        files = job.get("files", [])
        total = 0
        for f in files:
            if not os.path.isfile(f["src"]):
                raise RuntimeError("source file missing: %s" % f["src"])
            total += os.path.getsize(f["src"])
        state["total"] = total
        state["done"] = 0
        print("@@PROGRESS 0 %d" % total, flush=True)
        done = 0
        for f in files:
            src, dst = f["src"], f["dst"]
            print("-> %s" % dst, flush=True)
            card.put(src, dst, done_before=done, total=total, full=bool(f.get("full", False)))
            done += os.path.getsize(src)
            state["done"] = done
            print("@@PROGRESS %d %d" % (done, total), flush=True)
        print("@@DONE", flush=True)
        return 0
    except Exception as e:
        print("@@ERROR %s" % e, flush=True)
        return 1
    finally:
        try:
            card.close()
        except Exception:
            pass

if __name__ == "__main__":
    sys.exit(main())
