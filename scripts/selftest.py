"""Self-check for the SudokuPad solution probe: python3 scripts/selftest.py

Runs offline against inline fixtures, one per payload shape seen upstream, so a
future parser tweak can be validated without hammering sudokupad.app.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lzstring_min import decompress_from_base64, decompress_from_encoded_uri_component  # noqa: E402
from scrape import has_solution  # noqa: E402

GRID = "248763159136952478975481263653278941789134625412695387321847596597326814864519732"

CASES = [
    # Sudoku Maker v2025 payload: metadata.solution as a string.
    ('{"metadata":{"solution":"' + GRID + '"}}', True),
    # Same, space-padded (blanks exported as spaces, as one setter's export does).
    ('{"metadata":{"solution":"   7892    9653 7213045 803126456120378493021"}}', True),
    # SudokuPad's own format: solution as a number array.
    ('{id:"x",solution:[5,9,8,2,3,1,4,7,6,7,1,4,6,5,8,2,9,3,6,1,2]}', True),
    # Quoted array.
    ('{id:"x",solution:["7","6","2","8","3","5","9","4","1","7","6","2","8","3","5","9","4","1"]}', True),
    # Oldest compact format: a note cell carrying the grid.
    ("{v:'solution: " + GRID + "'}", True),
    # No solution at all.
    ('{id:"x",metadata:{title:"Nope"},cells:[[{},{},{}]]}', False),
    # Present but empty.
    ("{id:\"x\",solution:\"\"}", False),
    ("{id:\"x\",solution:[]}", False),
    # Unrelated words must not trip the detector.
    ('{id:"x",metadata:{rules:"There is exactly one solution: prove it."}}', False),
]


def main() -> int:
    failures = 0
    for payload, expected in CASES:
        got = has_solution(payload)
        if got != expected:
            failures += 1
            print(f"FAIL expected {expected} got {got}: {payload[:70]}")

    print("ok" if not failures else f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
