"""End-to-end CPU timing. Reads and processes every WAV, including repeats."""

import json
import sys
import tempfile
from pathlib import Path
from time import perf_counter, process_time

from pace import run


def benchmark():
    source = Path("samples/shore/lines.json").resolve()
    rows = json.loads(source.read_text())
    data = [
        dict(r, wav=str(source.parent / r["wav"]), paragraph=3 * i + r["paragraph"])
        for i in range(60)
        for r in rows
    ]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        sheet = root / "test.json"
        sheet.write_text(json.dumps(data))
        begin = perf_counter()
        cpu = process_time()
        report = run(sheet, root, breath=True)
        report.update(
            wall_sec=round(perf_counter() - begin, 3), process_sec=round(process_time() - cpu, 3)
        )
        print(json.dumps(report, indent=2), flush=True)
        assert abs(report["before_sec"] - 1200) < 0.1
        assert report["wall_sec"] <= 120
        assert abs(report["after"]["lufs"] + 16) <= 1
        assert report["after"]["peak_dbtp"] < 0
        if "--record" in sys.argv:
            Path("cpu.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    benchmark()
