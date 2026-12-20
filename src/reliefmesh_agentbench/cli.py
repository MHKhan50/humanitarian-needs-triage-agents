import argparse
import json
from pathlib import Path

from .benchmark import run_benchmark
from .orchestrator import ReliefMeshOrchestrator
from .scenarios import REQUESTS


def main():
    p = argparse.ArgumentParser(prog="reliefmesh")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    b = sub.add_parser("benchmark")
    b.add_argument("--output", default="")
    a = p.parse_args()
    if a.command == "demo":
        result = ReliefMeshOrchestrator().run(REQUESTS[0])
    else:
        result = run_benchmark()
        if a.output:
            f = Path(a.output)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
