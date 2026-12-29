"""Compare sampled RGBA frames in two audit folders containing report.json."""
import argparse
import json
import math
from pathlib import Path


def timeline(folder):
    data = json.loads((folder / "report.json").read_text(encoding="utf-8-sig"))
    rows = data["frames"]
    if not isinstance(rows, list) or not rows or data["errors"]:
        raise ValueError("missing frames or incomplete audit")
    result = {}
    for row in rows:
        index, time = row["frame_index"], row["timestamp_ms"]
        if type(index) is not int or index < 0 or index in result:
            raise ValueError("invalid or repeated frame")
        if type(time) not in (float, int) or not math.isfinite(time) or time < 0:
            raise ValueError("invalid timestamp")
        result[index] = time
    return result


def compare(before, after):
    try:
        from PIL import Image, ImageChops
    except ImportError as exc:
        raise ValueError("Pillow required") from exc
    times = timeline(before)
    if times != timeline(after):
        raise ValueError("different sampling schedules")
    changes = []
    for index, time in sorted(times.items()):
        name = f"frame_{index:04d}.png"
        left, right = before / name, after / name
        if left.is_symlink() or right.is_symlink() or left.samefile(right):
            raise ValueError("expected independent frame files")
        with Image.open(left, formats=["PNG"]) as a, Image.open(right, formats=["PNG"]) as b:
            if a.size != b.size or a.is_animated or b.is_animated:
                raise ValueError("expected matching still frame dimensions")
            bands = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA")).split()
            mask = bands[0]
            for band in bands[1:]:
                mask = ImageChops.lighter(mask, band)
            count = a.width * a.height - mask.histogram()[0]
            if count:
                changes.append(dict(index=index, ms=time, pixels=count, box=mask.getbbox()))
    changes.sort(key=lambda row: -row["pixels"])
    return dict(failed=bool(changes), samples=len(times), changed=len(changes), worst=changes[:5])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        if args.baseline.samefile(args.candidate):
            raise ValueError("expected two independent inputs")
        report = compare(args.baseline, args.candidate)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report))
    return int(report["failed"])


if __name__ == "__main__":
    raise SystemExit(main())
