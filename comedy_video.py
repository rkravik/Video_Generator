#!/usr/bin/env python3
"""
Midnight Cake Drama - an original vertical (9:16) comedy cartoon generator.

Characters : Pandu the Panda  &  Bittu the Bunny
Output     : comedy_video.mp4  (720x1280, 24 fps, with voices + sound effects)
No watermark, no logos, family-friendly dialogue.

Requirements
------------
    pip install pillow numpy edge-tts
    ffmpeg  (must be installed and on PATH)

Voice engines (automatic):
    1) edge-tts  -> natural voices, needs internet  (default)
    2) espeak-ng -> offline robotic fallback        (sudo apt install espeak-ng)

Run:
    python comedy_video.py
    python comedy_video.py --lang hi      # Hindi voices
    python comedy_video.py --lang kn      # Kannada voices (see note near SCRIPT)
"""
import argparse
import asyncio
import math
import os
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
W, H, FPS, SR = 720, 1280, 24, 44100
OUT_FILE = "comedy_video.mp4"

# edge-tts voices:  (voice name, rate, pitch)   -> change freely
VOICES = {
    "en": {"panda": ("en-US-GuyNeural", "-5%", "-8Hz"),
           "bunny": ("en-US-AnaNeural", "+8%", "+25Hz")},
    "hi": {"panda": ("hi-IN-MadhurNeural", "-5%", "-8Hz"),
           "bunny": ("hi-IN-SwaraNeural", "+8%", "+20Hz")},
    "kn": {"panda": ("kn-IN-GaganNeural", "-5%", "-5Hz"),
           "bunny": ("kn-IN-SapnaNeural", "+5%", "+15Hz")},
}

# --------------------------------------------------------------------------
# Story script:  (speaker, spoken text, panda_mood, bunny_mood)
# moods: normal | sneaky | shock | angry | happy | sweat
# For Hindi/Kannada: translate the text strings. Pillow subtitles need a font
# that supports the script (e.g. Noto Sans Kannada) -> set FONT_PATH below.
# --------------------------------------------------------------------------
SCRIPT = {
    "en": [
        ("bunny", "Pandu! You told everyone you are on a strict diet!", "sweat", "angry"),
        ("panda", "I am! This is... uh... diet cake.", "sneaky", "angry"),
        ("bunny", "Diet cake? It has five layers and a cherry!", "sneaky", "shock"),
        ("panda", "The cherry is the healthy part!", "happy", "normal"),
        ("bunny", "Then why is there cream on your nose?", "sweat", "angry"),
        ("panda", "That is face cream. Very expensive.", "sneaky", "shock"),
        ("bunny", "Be honest. How many cakes did you eat?", "sweat", "angry"),
        ("panda", "Only one. Plus the one in the fridge. And the one in your bag.", "sneaky", "normal"),
        ("bunny", "My bag?!", "shock", "shock"),
        ("panda", "Don't worry. I left you the plate!", "happy", "shock"),
        ("bunny", "Ha ha ha! You are impossible. Come, let us share the last slice.", "happy", "happy"),
        ("panda", "Now that is real friendship!", "happy", "happy"),
    ],
}
# Re-use the English text for other languages until you translate it.
SCRIPT["hi"] = SCRIPT["kn"] = SCRIPT["en"]

TITLE = "MIDNIGHT CAKE DRAMA"
FONT_PATH = None   # e.g. "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf"


def get_font(size):
    candidates = [FONT_PATH, "DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "C:/Windows/Fonts/arialbd.ttf"]
    for c in candidates:
        if c:
            try:
                return ImageFont.truetype(c, size)
            except OSError:
                pass
    return ImageFont.load_default()


# --------------------------------------------------------------------------
# VOICE  (text -> speech)
# --------------------------------------------------------------------------
async def _edge_save(text, voice, rate, pitch, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path)


def make_voice(text, who, lang, out_wav, tmp):
    """Create a mono 44.1 kHz wav for one line of dialogue."""
    mp3 = os.path.join(tmp, "line.mp3")
    done = False
    try:
        voice, rate, pitch = VOICES[lang][who]
        asyncio.run(_edge_save(text, voice, rate, pitch, mp3))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3,
                        "-ar", str(SR), "-ac", "1", out_wav], check=True)
        done = True
    except Exception as e:  # no internet / edge-tts missing
        print(f"  (edge-tts unavailable: {type(e).__name__}) -> using espeak-ng")
    if not done:
        if not shutil.which("espeak-ng"):
            raise SystemExit("No voice engine: install edge-tts (internet) or espeak-ng.")
        pitch, speed = (25, 150) if who == "panda" else (85, 175)
        raw = os.path.join(tmp, "raw.wav")
        subprocess.run(["espeak-ng", "-v", "en-us", "-p", str(pitch), "-s", str(speed),
                        "-w", raw, text], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw,
                        "-ar", str(SR), "-ac", "1", out_wav], check=True)


def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float32) / 32768.0


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------------
# SOUND EFFECTS + soft background music (all synthesised, no files needed)
# --------------------------------------------------------------------------
def sfx_boing():
    t = np.linspace(0, 0.5, int(SR * 0.5), False)
    f = 300 + 250 * np.sin(2 * np.pi * 7 * t) * np.exp(-4 * t)
    return 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-5 * t)


def sfx_pop():
    t = np.linspace(0, 0.15, int(SR * 0.15), False)
    return 0.4 * np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-25 * t)


def sfx_ding():
    t = np.linspace(0, 0.8, int(SR * 0.8), False)
    return 0.3 * (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-5 * t)


def sfx_wobble():
    t = np.linspace(0, 0.6, int(SR * 0.6), False)
    return 0.3 * np.sin(2 * np.pi * (200 + 120 * np.sin(2 * np.pi * 9 * t)) * t) * np.exp(-3 * t)


def sfx_laugh():
    """Cartoon 'ha-ha-ha' made from 5 short rising bursts."""
    out = np.zeros(int(SR * 1.4))
    for i in range(5):
        n = int(SR * 0.16)
        t = np.linspace(0, 0.16, n, False)
        f = 420 + 40 * i
        burst = 0.28 * np.sin(2 * np.pi * f * t) * np.sin(np.pi * t / 0.16) ** 2
        s = int(i * SR * 0.22)
        out[s:s + n] += burst
    return out


def music_loop(seconds):
    """Tiny cheerful bass-and-bell loop, kept very quiet."""
    notes = [262, 330, 392, 330, 294, 349, 440, 349]
    out = np.zeros(int(SR * seconds))
    step = int(SR * 0.4)
    for i in range(int(seconds / 0.4)):
        f = notes[i % len(notes)]
        n = min(step, len(out) - i * step)
        if n <= 0:
            break
        t = np.linspace(0, n / SR, n, False)
        out[i * step:i * step + n] += 0.05 * np.sin(2 * np.pi * f * t) * np.exp(-3 * t)
    return out


def mix_in(track, clip, at_sec, gain=1.0):
    s = int(at_sec * SR)
    e = min(len(track), s + len(clip))
    if s < len(track):
        track[s:e] += clip[:e - s] * gain


# --------------------------------------------------------------------------
# DRAWING  (everything is drawn with code - no image files needed)
# --------------------------------------------------------------------------
INK = (35, 30, 40)


def ell(d, box, fill, outline=INK, w=5):
    d.ellipse(box, fill=fill, outline=outline, width=w)


def draw_eye(d, cx, cy, blink, mood, look=0):
    if blink:
        d.line([cx - 26, cy, cx + 26, cy], fill=INK, width=7)
        return
    r = 34 if mood == "shock" else 28
    ell(d, (cx - r, cy - r, cx + r, cy + r), (255, 255, 255), w=4)
    pr = 8 if mood == "shock" else 14
    px = cx + look * 8
    d.ellipse((px - pr, cy - pr, px + pr, cy + pr), fill=INK)
    d.ellipse((px - 4, cy - pr + 2, px + 2, cy - pr + 8), fill=(255, 255, 255))


def draw_brows(d, lx, rx, y, mood):
    if mood == "angry":
        d.line([lx - 32, y - 18, lx + 28, y + 6], fill=INK, width=9)
        d.line([rx - 28, y + 6, rx + 32, y - 18], fill=INK, width=9)
    elif mood in ("sweat", "sneaky"):
        d.line([lx - 28, y + 4, lx + 28, y - 14], fill=INK, width=8)
        d.line([rx - 28, y - 14, rx + 28, y + 4], fill=INK, width=8)
    elif mood == "shock":
        d.arc((lx - 30, y - 30, lx + 30, y + 10), 200, 340, fill=INK, width=7)
        d.arc((rx - 30, y - 30, rx + 30, y + 10), 200, 340, fill=INK, width=7)


def draw_mouth(d, cx, cy, openness, mood):
    if openness > 0.12:
        h = 14 + int(46 * openness)
        w = 36 + int(10 * openness)
        ell(d, (cx - w, cy - 6, cx + w, cy - 6 + h), (150, 40, 60), w=5)
        if h > 38:
            d.ellipse((cx - 18, cy + h - 30, cx + 18, cy + h - 8), fill=(240, 110, 130))
    elif mood in ("happy",):
        d.arc((cx - 38, cy - 24, cx + 38, cy + 28), 15, 165, fill=INK, width=7)
    elif mood in ("angry", "sweat"):
        d.arc((cx - 30, cy + 4, cx + 30, cy + 40), 200, 340, fill=INK, width=7)
    elif mood == "sneaky":
        d.arc((cx - 34, cy - 6, cx + 34, cy + 26), 20, 150, fill=INK, width=6)
    else:
        d.arc((cx - 28, cy - 10, cx + 28, cy + 22), 20, 160, fill=INK, width=6)


def draw_cake(d, cx, cy, s=1.0):
    """A little 3-layer cake with a cherry."""
    cols = [(255, 190, 210), (255, 235, 200), (230, 150, 170)]
    for i, c in enumerate(cols):
        y = cy - i * 38 * s
        d.rounded_rectangle((cx - 90 * s + i * 10, y - 34 * s, cx + 90 * s - i * 10, y),
                            radius=10, fill=c, outline=INK, width=4)
    d.ellipse((cx - 14, cy - 3 * 38 * s - 14, cx + 14, cy - 3 * 38 * s + 14),
              fill=(200, 30, 50), outline=INK, width=3)
    d.rectangle((cx - 110 * s, cy, cx + 110 * s, cy + 12), fill=(250, 250, 250), outline=INK, width=3)


def character(kind, mouth, mood, blink, cake=False, cream=False, look=0, arm_up=0.0):
    """Return an RGBA sprite (360 x 520). Drawn at 2x then shrunk for smooth edges."""
    big = Image.new("RGBA", (720, 1040), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    cx = 360

    if kind == "panda":
        BODY, DARK = (252, 252, 252), (45, 42, 52)
        ell(d, (190, 930, 330, 1030), DARK)
        ell(d, (390, 930, 530, 1030), DARK)
        ell(d, (150, 470, 570, 980), BODY)                              # body
        ell(d, (230, 600, 490, 940), (235, 240, 245), outline=(235, 240, 245), w=1)
        ell(d, (80, 520 - int(arm_up * 220), 210, 800 - int(arm_up * 330)), DARK)   # left arm
        ell(d, (510, 520, 640, 800), DARK)                              # right arm
        if cake:
            draw_cake(d, cx, 860, 0.8)
        ell(d, (150, 150, 570, 560), BODY)                              # head
        ell(d, (130, 120, 250, 240), DARK)
        ell(d, (470, 120, 590, 240), DARK)                              # ears
        ell(d, (190, 290, 320, 420), DARK, w=2)
        ell(d, (400, 290, 530, 420), DARK, w=2)                         # eye patches
        ex_l, ex_r, ey = 255, 465, 355
        for ex in (ex_l, ex_r):
            draw_eye(d, ex, ey, blink, mood, look)
        draw_brows(d, ex_l, ex_r, 300, mood)
        ell(d, (320, 400, 400, 450), DARK, w=2)                         # nose
        draw_mouth(d, cx, 480, mouth, mood)
        if cream:
            ell(d, (335, 395, 395, 430), (255, 245, 250), outline=(255, 190, 210), w=3)
    else:  # bunny
        BODY, INNER = (245, 236, 232), (255, 170, 190)
        ell(d, (200, 940, 330, 1030), BODY)
        ell(d, (390, 940, 520, 1030), BODY)
        ell(d, (180, 560, 540, 990), BODY)                              # body
        ell(d, (250, 650, 470, 950), (255, 252, 250), outline=(255, 252, 250), w=1)
        ell(d, (100, 600 - int(arm_up * 200), 200, 860 - int(arm_up * 330)), BODY)
        ell(d, (520, 600, 620, 860), BODY)
        ell(d, (460, 20, 580, 330), BODY)                               # ears
        ell(d, (140, 20, 260, 330), BODY)
        ell(d, (180, 60, 220, 300), INNER, outline=INNER, w=1)
        ell(d, (500, 60, 540, 300), INNER, outline=INNER, w=1)
        ell(d, (160, 260, 560, 620), BODY)                              # head
        ex_l, ex_r, ey = 265, 455, 405
        for ex in (ex_l, ex_r):
            draw_eye(d, ex, ey, blink, mood, look)
        draw_brows(d, ex_l, ex_r, 350, mood)
        ell(d, (338, 450, 382, 480), (255, 140, 165), w=3)              # nose
        draw_mouth(d, cx, 520, mouth, mood)
        for sx in (-1, 1):                                              # cheeks
            ell(d, (cx + sx * 150 - 25, 470, cx + sx * 150 + 25, 505), (255, 190, 200), outline=(255, 190, 200), w=1)
        d.rectangle((335, 538, 358, 566), fill=(255, 255, 255), outline=INK, width=3)  # teeth
        d.rectangle((362, 538, 385, 566), fill=(255, 255, 255), outline=INK, width=3)

    if mood == "sweat":
        d.polygon([(560, 220), (590, 280), (560, 300), (530, 280)], fill=(120, 190, 255), outline=INK)
    if mood == "angry" and kind == "bunny":
        d.text((520, 170), "#!", font=get_font(70), fill=(220, 40, 40))

    return big.resize((360, 520), Image.LANCZOS)


def build_background():
    img = Image.new("RGB", (W, H), (30, 36, 70))
    d = ImageDraw.Draw(img)
    # wall gradient (night kitchen)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(40 + 25 * k), int(48 + 25 * k), int(95 + 25 * k)))
    # window with moon
    d.rounded_rectangle((420, 170, 660, 440), 14, fill=(20, 25, 60), outline=(240, 240, 250), width=8)
    d.line([(540, 170), (540, 440)], fill=(240, 240, 250), width=6)
    d.line([(420, 305), (660, 305)], fill=(240, 240, 250), width=6)
    d.ellipse((560, 200, 630, 270), fill=(255, 245, 190))
    for sx, sy in [(450, 210), (500, 260), (470, 380), (600, 350), (640, 400)]:
        d.ellipse((sx, sy, sx + 6, sy + 6), fill=(255, 255, 255))
    # fridge
    d.rounded_rectangle((30, 250, 300, 900), 26, fill=(215, 225, 235), outline=INK, width=6)
    d.line([(30, 470), (300, 470)], fill=INK, width=6)
    d.rounded_rectangle((260, 300, 276, 420), 8, fill=(120, 130, 150))
    d.rounded_rectangle((260, 500, 276, 640), 8, fill=(120, 130, 150))
    # floor + table
    d.rectangle((0, 900, W, H), fill=(120, 80, 60))
    for x in range(0, W, 90):
        d.line([(x, 900), (x - 40, H)], fill=(95, 62, 48), width=4)
    d.rectangle((0, 895, W, 910), fill=(70, 45, 35))
    return img


def draw_caption(frame, text, y=1010):
    d = ImageDraw.Draw(frame)
    font = get_font(46)
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=font) < W - 90:
            cur = test
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    total = len(lines) * 62
    d.rounded_rectangle((30, y - 12, W - 30, y + total + 6), 24, fill=(15, 15, 25))
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2, y + i * 62), ln, font=font, fill=(255, 235, 90),
               stroke_width=3, stroke_fill=(0, 0, 0))


def draw_title(frame, t):
    d = ImageDraw.Draw(frame)
    f = get_font(52)
    tw = d.textlength(TITLE, font=f)
    d.text(((W - tw) / 2, 60), TITLE, font=f, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))


# --------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en", choices=list(VOICES))
    ap.add_argument("--out", default=OUT_FILE)
    ap.add_argument("--preview", action="store_true", help="only render 3 seconds")
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not found - please install it first.")

    tmp = tempfile.mkdtemp()
    script = SCRIPT[args.lang]

    # 1) voices ---------------------------------------------------------
    print("Creating voices ...")
    lines, t = [], 1.0                       # first line starts after 1 s
    for i, (who, text, pm, bm) in enumerate(script):
        wav = os.path.join(tmp, f"v{i}.wav")
        make_voice(text, who, args.lang, wav, tmp)
        audio = read_wav(wav)
        dur = len(audio) / SR
        lines.append(dict(who=who, text=text, pm=pm, bm=bm, audio=audio, start=t, dur=dur))
        t += dur + 0.45
    total = t + 2.2                          # outro for the laugh
    if args.preview:
        total = 3.0

    # 2) audio mix -----------------------------------------------------
    print("Mixing audio ...")
    track = music_loop(total + 1)
    mix_in(track, sfx_pop(), 0.35)
    for i, L in enumerate(lines):
        mix_in(track, L["audio"], L["start"], 1.0)
        if L["text"].startswith("My bag"):
            mix_in(track, sfx_boing(), L["start"] - 0.05)
        if "face cream" in L["text"]:
            mix_in(track, sfx_wobble(), L["start"] + L["dur"])
        if "left you the plate" in L["text"]:
            mix_in(track, sfx_ding(), L["start"] + L["dur"] + 0.05)
    mix_in(track, sfx_laugh(), lines[-1]["start"] + lines[-1]["dur"] + 0.2, 1.0)
    peak = np.max(np.abs(track)) or 1
    track = track / max(1.0, peak / 0.95)
    audio_path = os.path.join(tmp, "mix.wav")
    write_wav(audio_path, track)

    # 3) mouth movement from the voice loudness ---------------------------
    def mouth_at(L, tt):
        pos = int((tt - L["start"]) * SR)
        if pos < 0 or pos >= len(L["audio"]):
            return 0.0
        seg = L["audio"][pos:pos + int(SR / FPS)]
        return float(min(1.0, np.sqrt(np.mean(seg ** 2)) * 7)) if len(seg) else 0.0

    # 4) render frames -> ffmpeg pipe --------------------------------------
    print("Rendering video ...")
    bg = build_background()
    video_path = os.path.join(tmp, "video.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", video_path],
        stdin=subprocess.PIPE)

    n_frames = int(total * FPS)
    last_mood = ("normal", "normal")
    for fr in range(n_frames):
        tt = fr / FPS
        frame = bg.copy()

        active = next((L for L in lines if L["start"] <= tt < L["start"] + L["dur"] + 0.25), None)
        started = [L for L in lines if L["start"] <= tt + 0.2]
        if started:
            last_mood = (started[-1]["pm"], started[-1]["bm"])
        pm, bm = last_mood
        if tt > lines[-1]["start"] + lines[-1]["dur"]:
            pm = bm = "happy"

        mouth_p = mouth_b = 0.0
        if active:
            m = mouth_at(active, tt)
            if active["who"] == "panda":
                mouth_p = m
            else:
                mouth_b = m

        blink = (fr % (FPS * 3)) < 3
        talking = {"panda": bool(mouth_p), "bunny": bool(mouth_b)}
        # cake: Pandu holds it until the last line, then it is shared
        cake = True
        cream = tt > lines[3]["start"] if len(lines) > 3 else False

        bounce = lambda who, ph: (-int(10 * abs(math.sin(tt * 9 + ph))) if talking[who]
                                  else int(4 * math.sin(tt * 2.5 + ph)))
        shake = lambda mood, ph: int(9 * math.sin(tt * 40 + ph)) if mood == "shock" else 0

        # bunny slides in during the first second
        slide = max(0.0, 1.0 - tt / 0.9)
        bunny_x = 280 + int(480 * slide ** 2)
        panda_x = -30

        panda = character("panda", mouth_p, pm, blink, cake=cake, cream=cream, look=1,
                          arm_up=0.6 if (pm == "happy" and talking["panda"]) else 0.0)
        bunny = character("bunny", mouth_b, bm, blink, look=-1,
                          arm_up=0.7 if (bm == "angry" and talking["bunny"]) else 0.0)
        panda = panda.resize((450, 650), Image.LANCZOS)      # make characters bigger
        bunny = bunny.resize((450, 650), Image.LANCZOS)
        frame.paste(panda, (panda_x + shake(pm, 0), 385 + bounce("panda", 0)), panda)
        frame.paste(bunny, (bunny_x + shake(bm, 1), 395 + bounce("bunny", 1.7)), bunny)

        # shared cake in the final scene
        if tt > lines[-1]["start"] - 0.2:
            d = ImageDraw.Draw(frame)
            draw_cake(d, 360, 905, 0.55)

        draw_title(frame, tt)
        if active:
            draw_caption(frame, active["text"])
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    ff.wait()

    # 5) combine video + audio ------------------------------------------
    print("Adding sound ...")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-i", audio_path,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", args.out],
                   check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Done -> {args.out}")


if __name__ == "__main__":
    main()
