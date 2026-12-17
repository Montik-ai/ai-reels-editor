#!/usr/bin/env python3
"""Cut a talking-head video by speech segments, make it 9:16 and social-loud.

    python cut.py input.mp4 work/segments.json --words work/words.json --out work/

segments.json: [[2.10, 12.90], [13.80, 19.70], ...]  seconds of the SOURCE, in play order.
Writes:
  work/cut.mp4         1080x1920, H.264 + AAC, loudness about -14 LUFS
  work/words_cut.json  words that survived, with times in the CUT video
  work/joins.txt       words repeated across a join ("и | и") - check them, a viewer hears a stutter
"""
import argparse
import json
import os
import subprocess

FADE = 0.012  # 12 ms audio fade at every edge: no clicks on joins


def norm(w):
    return w.lower().strip(".,!?…:;«»\"'()-—")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("segments")
    p.add_argument("--words")
    p.add_argument("--out", default="work")
    p.add_argument("--lufs", type=float, default=-14.0)
    p.add_argument("--no-crop", action="store_true", help="source is already vertical")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    segs = json.load(open(a.segments))

    parts, labels = [], []
    for k, (s, e) in enumerate(segs):
        d = e - s
        parts.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{k}]")
        parts.append(
            f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={FADE},afade=t=out:st={max(d - FADE, 0)}:d={FADE}[a{k}]"
        )
        labels.append(f"[v{k}][a{k}]")
    frame = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    if a.no_crop:
        frame = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
    parts.append(f"{''.join(labels)}concat=n={len(segs)}:v=1:a=1[vc][ac]")
    parts.append(f"[vc]{frame},setsar=1,fps=30[v]")
    parts.append(f"[ac]loudnorm=I={a.lufs}:TP=-1.5:LRA=11,aresample=48000[a]")

    out = os.path.join(a.out, "cut.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", a.input, "-filter_complex", ";".join(parts),
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out],
        check=True,
    )
    print("->", out)

    if not a.words:
        return
    words = json.load(open(a.words, encoding="utf-8"))
    kept, joins, offset = [], [], 0.0
    for k, (s, e) in enumerate(segs):
        inside = [w for w in words if w["s"] >= s - 0.05 and w["e"] <= e + 0.05]
        cut_words = [w for w in words if w["s"] < e and w["e"] > s and w not in inside]
        for w in cut_words:
            joins.append(f"segment {k + 1}: word «{w['w']}» ({w['s']}-{w['e']}) is cut in half - move the edge")
        if kept and inside and norm(kept[-1]["w"]) == norm(inside[0]["w"]):
            joins.append(f"join {k}|{k + 1}: «{kept[-1]['w']} | {inside[0]['w']}» - the viewer hears it twice")
        for w in inside:
            kept.append({"w": w["w"], "s": round(max(w["s"] - s, 0) + offset, 2), "e": round(min(w["e"], e) - s + offset, 2)})
        offset += e - s
    json.dump(kept, open(os.path.join(a.out, "words_cut.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    open(os.path.join(a.out, "joins.txt"), "w", encoding="utf-8").write("\n".join(joins) + ("\n" if joins else ""))
    print(f"{len(kept)} words kept, {offset:.1f} s; joins to check: {len(joins)}")


if __name__ == "__main__":
    main()
