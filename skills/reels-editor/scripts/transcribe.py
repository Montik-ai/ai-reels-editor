#!/usr/bin/env python3
"""Speech -> words with timestamps (faster-whisper).

    pip install faster-whisper
    python transcribe.py input.mp4 --lang ru --out work/

Writes:
  work/words.json      [{"i": 0, "w": "Привет", "s": 0.52, "e": 0.91}, ...]
  work/transcript.txt  one line per phrase: "[12.34-15.60] #17-#25 текст"
The agent reads transcript.txt to choose segments; scripts use words.json.
"""
import argparse
import json
import os

PHRASE_GAP = 0.6  # a pause longer than this starts a new phrase line


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--lang", default="ru")
    p.add_argument("--model", default="large-v3", help="tiny/base/small/medium/large-v3")
    p.add_argument("--out", default="work")
    a = p.parse_args()

    from faster_whisper import WhisperModel  # imported here so --help works without it

    os.makedirs(a.out, exist_ok=True)
    model = WhisperModel(a.model, device="auto", compute_type="auto")
    segments, _ = model.transcribe(a.input, language=a.lang, word_timestamps=True, vad_filter=False)

    words = []
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"i": len(words), "w": text, "s": round(w.start, 2), "e": round(w.end, 2)})

    with open(os.path.join(a.out, "words.json"), "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=0)

    lines, cur = [], []
    for w in words:
        if cur and w["s"] - cur[-1]["e"] > PHRASE_GAP:
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    with open(os.path.join(a.out, "transcript.txt"), "w", encoding="utf-8") as f:
        for ln in lines:
            text = " ".join(w["w"] for w in ln)
            f.write(f"[{ln[0]['s']:.2f}-{ln[-1]['e']:.2f}] #{ln[0]['i']}-#{ln[-1]['i']} {text}\n")
    print(f"{len(words)} words, {len(lines)} phrases -> {a.out}/")


if __name__ == "__main__":
    main()
