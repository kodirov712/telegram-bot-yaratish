"""FFmpeg bilan ishlash: sahnalar, subtitr, musiqa."""
import asyncio
import wave
from pathlib import Path

import numpy as np

from . import config

FPS = 25


async def run(*args, cwd=None) -> str:
    p = await asyncio.create_subprocess_exec(
        *map(str, args), cwd=cwd, stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(p.communicate(), 900)
    except BaseException:
        if p.returncode is None:
            p.kill()
        raise
    if p.returncode:
        raise RuntimeError(f"{args[0]}: {err.decode(errors='replace')[-600:]}")
    return out.decode()


def ff(*args, cwd=None):
    lite = ["-threads", "1", "-filter_threads", "1", "-filter_complex_threads", "1"] if config.LITE else []
    return run("ffmpeg", "-v", "error", "-y", *lite, *args, cwd=cwd)


async def duration(p: Path) -> float:
    return float(await run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p))


ENC = [*(["-threads", "1"] if config.LITE else []), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"]


async def scene(img: Path, audio: Path, fmt: str, i: int, out: Path) -> float:
    """Rasmni sekin yaqinlashtirib/uzoqlashtirib, ovoz bilan birlashtiradi."""
    w, h = config.FORMATS[fmt]
    k = 1 if config.LITE else 2  # kattaroq rasmda yaqinlashtirish silliqroq chiqadi
    n = round((await duration(audio) + 0.35) * FPS)
    z = f"1+0.12*on/{n}" if i % 2 == 0 else f"1.12-0.12*on/{n}"
    vf = (f"scale={w*k}:{h*k}:force_original_aspect_ratio=increase,crop={w*k}:{h*k},"
          f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={n}:s={w}x{h}:fps={FPS},setsar=1")
    await ff("-i", img, "-i", audio, "-vf", vf, "-af", "apad", "-frames:v", n, "-t", n / FPS, *ENC, out)
    return n / FPS


async def normalize(src: Path, fmt: str, out: Path) -> float:
    w, h = config.FORMATS[fmt]
    d = await duration(src)
    has_audio = await run("ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", src)
    extra = [] if has_audio.strip() else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    await ff("-i", src, *extra, "-map", "0:v:0", "-map", "0:a:0" if not extra else "1:a:0",
             "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={FPS}",
             "-af", "apad", "-t", f"{d:.3f}", *ENC, out)
    return d


def _ts(t):
    cs = max(0, round(t * 100))
    return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"


def _clean(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def chunks(text: str, words: list, length: float) -> list:
    """Subtitr bo'laklari (3 tagacha so'z). So'z vaqtlari bo'lmasa, uzunlikka qarab taqsimlaydi."""
    toks = text.split()
    if not toks:
        return []
    groups = [toks[i:i + 3] for i in range(0, len(toks), 3)]
    if len(words) == len(toks):
        res = [(words[i * 3][0], " ".join(g)) for i, g in enumerate(groups)]
        end = words[-1][1] + 0.2
    else:
        start = words[0][0] if words else 0
        end = words[-1][1] if words else max(0.5, length - 0.35)
        total, t, res = sum(len(" ".join(g)) for g in groups), start, []
        for g in groups:
            s = " ".join(g)
            res.append((t, s))
            t += (end - start) * len(s) / total
    return [(s, res[i + 1][0] if i + 1 < len(res) else min(end, length), x) for i, (s, x) in enumerate(res)]


def write_ass(path: Path, lines: list, fmt: str):
    w, h = (720, 1280) if fmt == "9:16" else (1280, 720)  # subtitr o'lchovi; videoga libass moslaydi
    size, margin = (62, 290) if h > w else (54, 70)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,DejaVu Sans,{size},&H00FFFFFF,&H00FFFFFF,&H00201010,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,50,50,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path.write_text(head + "".join(
        f"Dialogue: 0,{_ts(a)},{_ts(b)},D,,0,0,0,,{{\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)}}{_clean(t)}\n"
        for a, b, t in lines), encoding="utf-8")


async def assemble(clips: list, lines: list, fmt: str, music: str, out: Path):
    """Kliplarni ulaydi, subtitr va musiqa qo'shadi. Barcha fayllar out papkasida."""
    d = out.parent
    (d / "list.txt").write_text("".join(f"file '{c.name}'\n" for c in clips))
    write_ass(d / "subs.ass", lines, fmt)
    args = ["-f", "concat", "-safe", "0", "-i", "list.txt"]
    if music != "yoq":
        args += ["-stream_loop", "-1", "-i", music_file(music)]
        audio = ("[0:a]asplit[v][k];[1:a]volume=0.35[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:release=500[d];"
                 "[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        audio = "[0:a]anull[a]"
    await ff(*args, "-filter_complex", f"[0:v]ass=subs.ass[o];{audio}", "-map", "[o]", "-map", "[a]",
             *ENC, "-movflags", "+faststart", out.name, cwd=d)


# --- musiqa: mualliflik huquqi muammosiz, dasturning o'zi yaratadi ---
CHORDS = {
    "iliq": (3.0, [(48, 64, 67, 71), (45, 60, 64, 67), (41, 57, 60, 64), (43, 59, 62, 67)], 0.75),
    "sirli": (4.0, [(45, 57, 60, 64), (41, 57, 60, 65), (38, 57, 62, 65), (40, 56, 59, 64)], 1.0),
    "quvnoq": (2.0, [(48, 64, 67, 72), (43, 62, 67, 71), (45, 64, 69, 72), (41, 65, 69, 72)], 0.25),
}


def music_file(name: str) -> Path:
    """data/music/<nom>.wav ni o'z musiqangizga almashtirsangiz, o'sha ishlatiladi."""
    p = config.DATA / "music" / f"{name}.wav"
    if p.exists():
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    sr = 44100
    bar, chords, step = CHORDS[name]
    seq = chords * 2
    buf = np.zeros(int(sr * bar * len(seq)))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(at, length, note, vol, pluck):
        t = np.arange(int(sr * length)) / sr
        env = np.exp(-t * 4) * np.minimum(1, t / 0.005) if pluck else np.sin(np.pi * t / length) ** 0.7
        tone = sum(np.sin(2 * np.pi * hz(note) * k * t) / k ** 2 for k in (1, 2, 3)) * env * vol
        np.add.at(buf, (int(at * sr) + np.arange(len(t))) % len(buf), tone)

    for i, ch in enumerate(seq):
        for n in ch:
            add(i * bar, bar * 1.25, n, 0.10, False)
        for k in range(int(bar / step)):
            add(i * bar + k * step, 1.2, ch[1 + k % 3] + 12, 0.16, True)
    buf = (buf / np.abs(buf).max() * 0.8 * 32767).astype("<i2")
    tmp = p.with_suffix(".tmp")
    with wave.open(str(tmp), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(sr)
        f.writeframes(buf.tobytes())
    tmp.rename(p)
    return p


# --- sinov rejimi ---
async def demo_image(out: Path, fmt: str):
    w, h = config.FORMATS[fmt]
    sub = f"{out.name}.ass"
    write_ass(out.parent / sub, [(0, 5, "DEMO")], fmt)
    f = out.parent / sub
    f.write_text(f.read_text("utf-8").replace("{\\fscx92", "{\\an5\\fscx92"), "utf-8")  # ekran o'rtasiga
    await ff("-f", "lavfi", "-i", f"gradients=s={w}x{h}:c0=0x0f4c4a:c1=0xb3263a:n=2:seed={hash(out.name) % 999}", "-vf",
             f"ass={sub}", "-frames:v", "1", "-f", "image2", "-c:v", "png", out.name, cwd=out.parent)


async def demo_clip(out: Path, fmt: str):
    img = out.with_suffix(".demo.png")
    await demo_image(img, fmt)
    await ff("-loop", "1", "-i", img, "-t", "3", "-r", FPS, "-pix_fmt", "yuv420p", out)


async def silence(out: Path, sec: float):
    await ff("-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{sec:.2f}", "-f", "mp3", out)
