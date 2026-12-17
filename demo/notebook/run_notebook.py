#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Execute every notebook in this folder top to bottom; fail if any cell raises.

    uv sync --group notebook
    uv run python demo/notebook/run_notebook.py            # check they run (CI does this)
    uv run python demo/notebook/run_notebook.py --save     # also save the outputs into the notebooks
"""
import argparse
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

HERE = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--save", action="store_true", help="write the executed outputs back into the notebook")
    args = ap.parse_args()
    failed = 0
    for path in sorted(HERE.glob("*.ipynb")):
        nb = nbformat.read(path, as_version=4)
        client = NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(HERE)}})
        name = path.relative_to(HERE.parents[1])
        try:
            client.execute()
        except CellExecutionError as err:
            print(f"{name}: a cell failed\n{err}", file=sys.stderr)
            failed += 1
            continue
        if args.save:
            nbformat.write(nb, path)
        print(f"executed {name}: every cell ran" + (", outputs saved" if args.save else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
