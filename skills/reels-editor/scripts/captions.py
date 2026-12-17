#!/usr/bin/env python3
"""Word-by-word captions (ASS) for a 1080x1920 reel, inside the Reels/Shorts safe zone.

    python captions.py work/words_cut.json --hook "Похудел без диет" --keys 44,привычки --out work/subs.ass
    ffmpeg -i work/cut.mp4 -vf "ass=work/subs.ass" -c:a copy work/reel.mp4

- a phrase is at most --max-words words and breaks on pauses, so a thought is not torn mid-word
- the word being said lights up; --keys words are always in the accent colour and in caps
- --hook: big text for the first seconds (<= 7 words)
"""
import argparse
import json

W, H = 1080, 1920
SAFE_BOTTOM = 440  # Reels/Shorts buttons and caption area live here
PAUSE_BREAK = 0.35


def ass_color(hex_rgb):
    h = hex_rgb.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def t(sec):
    sec = max(sec, 0)
    return f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}:{sec % 60:05.2f}"


def clean(w):
    return w.lower().strip(".,!?…:;«»\"'()")


def phrases(words, max_words):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["s"] - cur[-1]["e"] > PAUSE_BREAK):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("words")
    p.add_argument("--out", default="work/subs.ass")
    p.add_argument("--max-words", type=int, default=3)
    p.add_argument("--font", default="Montserrat")
    p.add_argument("--size", type=int, default=78)
    p.add_argument("--accent", default="#D7FF38")
    p.add_argument("--keys", default="", help="comma-separated key words")
    p.add_argument("--hook", default="")
    p.add_argument("--hook-until", type=float, default=2.5)
    a = p.parse_args()

    words = json.load(open(a.words, encoding="utf-8"))
    keys = {clean(k) for k in a.keys.split(",") if k.strip()}
    acc = ass_color(a.accent)
    margin_v = SAFE_BOTTOM + 80

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{a.font},{a.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,2,2,90,140,{margin_v},1
Style: Hook,{a.font},{int(a.size * 1.35)},{acc},&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,7,3,8,90,140,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if a.hook:
        ev.append(f"Dialogue: 1,{t(0)},{t(a.hook_until)},Hook,,0,0,0,,{{\\fad(120,150)}}{a.hook.upper()}")

    groups = phrases(words, a.max_words)
    for gi, g in enumerate(groups):
        # a caption ends at the next phrase, never later: it must not hang over a cut
        g_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.6
        for wi, cur in enumerate(g):
            start = cur["s"] if wi else g[0]["s"]
            end = g[wi + 1]["s"] if wi + 1 < len(g) else g_end
            parts = []
            for w in g:
                text = w["w"]
                if clean(text) in keys:
                    parts.append(f"{{\\c{acc}&}}{text.upper()}{{\\c&H00FFFFFF&}}")
                elif w is cur:
                    parts.append(f"{{\\c{acc}&}}{text.lower()}{{\\c&H00FFFFFF&}}")
                else:
                    parts.append(text.lower())
            pop = "{\\fscx104\\fscy104\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
            ev.append(f"Dialogue: 0,{t(start)},{t(end)},Cap,,0,0,0,,{pop}{' '.join(parts)}")

    with open(a.out, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(ev) + "\n")
    print(f"{len(groups)} captions -> {a.out}")


if __name__ == "__main__":
    main()
