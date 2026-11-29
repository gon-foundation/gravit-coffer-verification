"""Fetch every successful transaction of every Coffer pool in a time window
(read-only, resumable through the local cache)."""

import json
import sys
import time
from pathlib import Path

from .chain import POOL_LEN_V61, PROGRAM_ID, fetch_transaction, rpc, signatures

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "tx"


def pools() -> list:
    out = []
    for size in (1683, POOL_LEN_V61):  # v5/v6 layout and, since 26 Nov 2026, the v6.1 layout
        accs = rpc("getProgramAccounts", [PROGRAM_ID, {"encoding": "base64", "dataSlice": {"offset": 0, "length": 0},
                                                       "filters": [{"dataSize": size}]}])
        out += [a["pubkey"] for a in accs]
    return sorted(out)


def main(start: int, end: int) -> None:
    plan = []
    for p in pools():
        sigs = [s for s in signatures(p) if s["err"] is None and start <= (s.get("blockTime") or 0) < end]
        plan += [(p, s["signature"]) for s in sigs]
    tag = "" if PROGRAM_ID != "6DhW1Ek5WLJSnFSpBBGYeVRbRiWtCXHbqyGJ6LcVZgH9" else "-v6"
    out = ROOT / ".cache" / f"window-{start}-{end}{tag}.json"
    out.write_text(json.dumps(plan))
    print(f"{len(plan)} transactions in window", flush=True)
    for i, (_, sig) in enumerate(plan):
        fetch_transaction(sig, CACHE)
        if i % 500 == 0:
            print(f"  {i}/{len(plan)}  {time.strftime('%H:%M')}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
