#!/usr/bin/env python3
"""Turn any episode JSON (see EPISODE_SCHEMA.md) into a finished Reel.

    python3 make_video.py episode.json OUT_DIR     -> OUT_DIR/video.mp4 (+ previews with --previews)

Also importable:  from make_video import make_video; make_video(episode_dict, out_dir)
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recap.audio import make_audio
from recap.render import render, previews

def make_video(ep, out_dir, with_previews=False):
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(out_dir, "_work"); os.makedirs(work, exist_ok=True)
    tm = make_audio(ep, work)
    json.dump(tm, open(os.path.join(work, "timing.json"), "w"), indent=1)
    raw = os.path.join(work, "raw.mp4")
    render(ep, tm, raw, os.path.join(work, "mix.wav"))
    final = os.path.join(out_dir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", final], check=True)
    if with_previews: previews(ep, tm, os.path.join(work, "preview_"))
    return final, tm["total"]

if __name__ == "__main__":
    ep = json.load(open(sys.argv[1]))
    path, dur = make_video(ep, sys.argv[2], "--previews" in sys.argv)
    print(f"{path} ({dur:.1f}s)")
