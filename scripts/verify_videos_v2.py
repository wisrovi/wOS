#!/usr/bin/env python3
"""Automated QA verifier for wOS Studio v2 videos using ffprobe."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def verify_dir(video_dir: Path) -> dict:
    mp4s = sorted(video_dir.glob("*.mp4"))
    report = {"dir": str(video_dir), "count": len(mp4s), "passed": 0, "failed": []}
    for p in mp4s:
        pr = subprocess.check_output(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(p)],
            text=True,
        )
        meta = json.loads(pr)
        dur = float(meta["format"]["duration"])
        v = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
        a = next((s for s in meta["streams"] if s["codec_type"] == "audio"), None)
        srt = p.with_suffix(".es.srt")
        yt = p.with_suffix(".youtube.json")
        ok = (
            v is not None
            and a is not None
            and v["codec_name"] == "h264"
            and 15.0 <= dur <= 130.0
            and srt.exists()
            and yt.exists()
        )
        if ok:
            report["passed"] += 1
        else:
            report["failed"].append({"file": p.name, "dur": dur, "has_srt": srt.exists(), "has_yt": yt.exists()})
    return report


if __name__ == "__main__":
    dirs = [ROOT / "media" / "marketing_v2", ROOT / "media" / "shorts"]
    all_ok = True
    for d in dirs:
        if d.exists():
            rep = verify_dir(d)
            print(json.dumps(rep, indent=2))
            if rep["failed"]:
                all_ok = False
    sys.exit(0 if all_ok else 1)
