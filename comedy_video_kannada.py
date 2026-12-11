#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ಪಾಂಡು & ಬಿಟ್ಟು - Kannada comedy cartoon generator (vertical 9:16, 4+ minutes)

* Kannada voices (edge-tts: GaganNeural = Pandu, SapnaNeural = Bittu)
* Kannada subtitles (Noto Sans Kannada - downloaded automatically if needed)
* 5 scenes, lip-sync, sound effects, music.  No watermark, no logo.
* Video length is guaranteed to be at least --minutes (default 4.0)

Install
-------
    pip install pillow numpy edge-tts
    ffmpeg must be installed and on PATH
    (Linux only, if Kannada letters look broken:  sudo apt install libraqm0 libfribidi0)

Run
---
    python comedy_video_kannada.py                 # full video, >= 4 minutes
    python comedy_video_kannada.py --minutes 5     # make it 5 minutes
    python comedy_video_kannada.py --preview       # 10-second test
"""
import argparse
import asyncio
import math
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

W, H, FPS, SR = 720, 1280, 24, 44100
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# VOICES (edge-tts).  Change names/rate/pitch to taste.
#   list all voices:  edge-tts --list-voices | findstr kn-IN
# --------------------------------------------------------------------------
VOICES = {
    "panda": ("kn-IN-GaganNeural", "-4%", "-6Hz"),
    "bunny": ("kn-IN-SapnaNeural", "+6%", "+12Hz"),
}

# --------------------------------------------------------------------------
# STORY
# line = (speaker, kannada text, panda_mood, bunny_mood [, sfx, when])
# moods: normal | sneaky | shock | angry | happy | sweat
# sfx  : pop | boing | ding | wobble | laugh      when: "start" | "end"
# --------------------------------------------------------------------------
SCENES = [
    {
        "title": "ಮಧ್ಯರಾತ್ರಿ ಮೈಸೂರು ಪಾಕ್ ಗಲಾಟೆ", "bg": "night_kitchen",
        "prop": "mysore", "prop_from": -1, "cream_from": 5,
        "lines": [
            ("bunny", "ಪಾಂಡು! ನೀನು ಎಲ್ಲರಿಗೂ ಹೇಳಿದ್ದೆ, ನಾನು ಡಯಟ್ ಮಾಡ್ತಿದ್ದೀನಿ ಅಂತ!", "sweat", "angry"),
            ("panda", "ಹೌದು ಕಣೋ ಬಿಟ್ಟು. ಇದು ಡಯಟ್ ಮೈಸೂರು ಪಾಕ್.", "sneaky", "angry"),
            ("bunny", "ಡಯಟ್ ಮೈಸೂರು ಪಾಕ್? ಅದರಲ್ಲಿ ಅರ್ಧ ಕೆಜಿ ತುಪ್ಪ ಇದೆ!", "sneaky", "shock"),
            ("panda", "ತುಪ್ಪ ಆರೋಗ್ಯಕ್ಕೆ ಒಳ್ಳೆಯದು ಅಂತ ನಮ್ಮ ಅಜ್ಜಿ ಹೇಳ್ತಿದ್ರು.", "happy", "normal"),
            ("bunny", "ಹಾಗಾದ್ರೆ ನಿನ್ನ ಮೂಗಿನ ಮೇಲೆ ತುಪ್ಪ ಯಾಕಿದೆ?", "sweat", "angry"),
            ("panda", "ಓ ಅದಾ? ಅದು ಫೇಸ್ ಕ್ರೀಮ್. ತುಂಬಾ ದುಬಾರಿ ಕ್ರೀಮ್.", "sneaky", "shock", "wobble", "end"),
            ("bunny", "ಸತ್ಯ ಹೇಳು. ಎಷ್ಟು ಪೀಸ್ ತಿಂದೆ?", "sweat", "angry"),
            ("panda", "ಒಂದೇ ಒಂದು ಪೀಸ್. ಜೊತೆಗೆ ಫ್ರಿಡ್ಜ್ ನಲ್ಲಿದ್ದದ್ದು. ಜೊತೆಗೆ ನಿನ್ನ ಬ್ಯಾಗ್ ನಲ್ಲಿದ್ದದ್ದು.", "sneaky", "normal"),
            ("bunny", "ನನ್ನ ಬ್ಯಾಗ್ ನಲ್ಲಿದ್ದದ್ದು ಕೂಡ?!", "shock", "shock", "boing", "start"),
            ("panda", "ಚಿಂತೆ ಮಾಡಬೇಡ, ಪ್ಲೇಟ್ ನಿನಗೆ ಬಿಟ್ಟಿದ್ದೀನಿ!", "happy", "shock", "ding", "end"),
            ("bunny", "ಹ ಹ ಹ! ನಿನ್ನ ಜೊತೆ ಕಷ್ಟ ಕಣೋ. ಸರಿ, ನಾಳೆಯಿಂದ ನಿನಗೆ ನಾನೇ ಟ್ರೈನರ್.", "happy", "happy", "laugh", "end"),
            ("panda", "ಟ್ರೈನರ್? ಅಯ್ಯೋ ದೇವರೇ!", "shock", "happy"),
        ],
    },
    {
        "title": "ಬೆಳಿಗ್ಗೆ ವ್ಯಾಯಾಮ", "bg": "garden",
        "prop": None,
        "lines": [
            ("bunny", "ಏಳು ಪಾಂಡು! ಬೆಳಿಗ್ಗೆ ಐದು ಗಂಟೆ ಆಯ್ತು. ವ್ಯಾಯಾಮದ ಸಮಯ!", "sweat", "happy"),
            ("panda", "ಐದು ಗಂಟೆನಾ? ಅದು ಬೆಳಿಗ್ಗೆ ಅಲ್ಲ ಕಣೋ, ಇನ್ನೂ ರಾತ್ರಿ!", "sweat", "normal"),
            ("bunny", "ಓಡೋಕೆ ಶುರು ಮಾಡು. ಒಂದು, ಎರಡು, ಮೂರು!", "sweat", "angry"),
            ("panda", "ಓಡೋದಾ? ನಾನು ನಡೆದುಕೊಂಡು ಹೋಗ್ತೀನಿ, ಇಲ್ಲಾ ಉರುಳಿಕೊಂಡು ಹೋಗ್ತೀನಿ.", "sneaky", "normal"),
            ("bunny", "ಉರುಳಿಕೊಂಡು ಹೋಗೋದು ವ್ಯಾಯಾಮ ಅಲ್ಲ!", "sneaky", "angry", "boing", "start"),
            ("panda", "ನನಗೆ ಅದೇ ವ್ಯಾಯಾಮ. ಪಾಂಡಾಗಳ ಸ್ಪೆಷಲ್ ಸ್ಟೈಲ್!", "happy", "angry"),
            ("bunny", "ಸರಿ, ಹಾಗಾದ್ರೆ ಹತ್ತು ಸಲ ಕೂತು ಏಳು.", "normal", "happy"),
            ("panda", "ಒಂದು... ಎರಡು... ಅಬ್ಬಾ ಸುಸ್ತಾಯ್ತು. ಮೂರು ಮುಗಿದ ಹಾಗೆ ಲೆಕ್ಕ ಹಾಕು.", "sweat", "normal", "wobble", "end"),
            ("bunny", "ಇನ್ನೂ ಎರಡೇ ಆಗಿದೆ ಪಾಂಡು!", "sweat", "shock"),
            ("panda", "ಹಾಗಾದ್ರೆ ಉಳಿದ ಎಂಟನ್ನು ನಾಳೆ ಮಾಡ್ತೀನಿ. ಬಡ್ಡಿ ಸಮೇತ!", "happy", "shock", "ding", "end"),
            ("bunny", "ನಿನ್ನ ಜೊತೆ ಮಾತಾಡಿ ನನಗೇ ಸುಸ್ತಾಯ್ತು. ಬಾ, ತರಕಾರಿ ತರೋಣ.", "happy", "happy", "laugh", "end"),
            ("panda", "ತರಕಾರಿ? ಸರಿ ಸರಿ, ಅದಕ್ಕೆ ನಾನು ರೆಡಿ!", "happy", "happy"),
        ],
    },
    {
        "title": "ಸಂತೆಯಲ್ಲಿ ಜಿಲೇಬಿ ಸಂಕಷ್ಟ", "bg": "market",
        "prop": "jalebi", "prop_from": 6,
        "lines": [
            ("bunny", "ನೋಡು ಪಾಂಡು, ತಾಜಾ ಕ್ಯಾರೆಟ್, ಸೊಪ್ಪು, ಟೊಮೆಟೊ. ಎಷ್ಟು ಚೆನ್ನಾಗಿದೆ!", "normal", "happy"),
            ("panda", "ಹ್ಞೂಂ... ಚೆನ್ನಾಗಿದೆ. ಆದ್ರೆ ಆ ಕಡೆಯಿಂದ ಜಿಲೇಬಿ ವಾಸನೆ ಬರ್ತಿದೆ.", "sneaky", "normal"),
            ("bunny", "ಪಾಂಡು, ಜಿಲೇಬಿ ಕಡೆ ನೋಡಬೇಡ!", "sneaky", "angry"),
            ("panda", "ನಾನು ನೋಡ್ತಿಲ್ಲ. ನನ್ನ ಮೂಗು ಮಾತ್ರ ನೋಡ್ತಿದೆ!", "happy", "angry"),
            ("bunny", "ತರಕಾರಿ ಚೀಲ ಹಿಡ್ಕೊ. ನಾನು ಬೆಲೆ ಕೇಳಿ ಬರ್ತೀನಿ.", "normal", "normal"),
            ("panda", "ಸರಿ ಬಿಟ್ಟು. ನಾನು ಇಲ್ಲೇ ನಿಂತಿರ್ತೀನಿ. ಎಲ್ಲಿಗೂ ಹೋಗಲ್ಲ. ಪ್ರಾಮಿಸ್!", "sneaky", "normal", "pop", "end"),
            ("bunny", "ಬಂದೆ! ಪಾಂಡು? ಪಾಂಡು ಎಲ್ಲಿ ಹೋದ?", "normal", "shock", "boing", "start"),
            ("panda", "ಇಲ್ಲೇ ಇದ್ದೀನಿ ಕಣೋ! ಜಿಲೇಬಿ ಅಂಗಡಿ ಪಕ್ಕದಲ್ಲೇ ನಿಂತಿದ್ದೀನಿ. ನಿಂತಿರ್ತೀನಿ ಅಂತ ತಾನೇ ಹೇಳಿದ್ದು?", "sneaky", "shock"),
            ("bunny", "ಅಯ್ಯೋ ಪಾಂಡು! ಎಷ್ಟು ಜಿಲೇಬಿ ತಗೊಂಡೆ?", "sweat", "angry"),
            ("panda", "ಇದು ಕೇವಲ ಒಂದು ಕೆಜಿ. ಉಳಿದದ್ದು ಹೊಟ್ಟೆಯಲ್ಲಿ ಇದೆ.", "happy", "angry", "wobble", "end"),
            ("bunny", "ಹ ಹ ಹ! ನಿನ್ನನ್ನು ಸುಧಾರಿಸೋಕೆ ಆಗಲ್ಲ ಕಣೋ. ಸರಿ, ಮನೆಗೆ ಹೋಗೋಣ.", "happy", "happy", "laugh", "end"),
        ],
    },
    {
        "title": "ಪಾಂಡಾ ಸ್ಪೆಷಲ್ ಸಲಾಡ್", "bg": "day_kitchen",
        "prop": "salad", "prop_from": 3,
        "lines": [
            ("bunny", "ಈಗ ಮನೆಗೆ ಬಂದ್ವಿ. ಇವತ್ತು ನೀನೇ ಸಲಾಡ್ ಮಾಡು ಪಾಂಡು.", "normal", "happy"),
            ("panda", "ಸಲಾಡ್? ಅಂದ್ರೆ ಹಸಿ ತರಕಾರಿನಾ? ಅಯ್ಯೋ, ತರಕಾರಿಗೆ ಏನು ತಪ್ಪು ಮಾಡಿದ್ವು?", "shock", "normal"),
            ("bunny", "ಸುಮ್ನೆ ಕತ್ತರಿಸು. ಸ್ವಲ್ಪ ಉಪ್ಪು ಹಾಕು.", "shock", "angry"),
            ("panda", "ಉಪ್ಪು ಹಾಕಿದೆ. ಸ್ವಲ್ಪ ಸಕ್ಕರೆನೂ ಹಾಕಿದೆ. ಯಾಕಂದ್ರೆ ನನಗೆ ಸಿಹಿ ಇಷ್ಟ!", "happy", "normal"),
            ("bunny", "ಸಲಾಡ್ ಗೆ ಸಕ್ಕರೆ ಯಾರು ಹಾಕ್ತಾರೆ?", "happy", "shock", "boing", "start"),
            ("panda", "ನಾನು ಹಾಕ್ತೀನಿ. ಇದು ಪಾಂಡಾ ಸ್ಪೆಷಲ್ ಸಲಾಡ್. ಇದರ ಹೆಸರು ಸಿಹಿ ಸಂಕಟ!", "happy", "normal"),
            ("bunny", "ಹೆಸರು ಸರಿಯಾಗಿದೆ. ಒಂದು ತುತ್ತು ತಿಂದು ನೋಡ್ತೀನಿ.", "happy", "sneaky"),
            ("bunny", "ಆಹಾ! ಇದೇನು ಆಶ್ಚರ್ಯ! ನಿಜವಾಗಿಯೂ ರುಚಿಯಾಗಿದೆ!", "happy", "shock", "ding", "end"),
            ("panda", "ನೋಡಿದ್ಯಾ! ನಾನು ಅಡುಗೆಭಟ್ಟ ಆಗಬೇಕಿತ್ತು, ಪಾಂಡಾ ಅಲ್ಲ!", "happy", "happy"),
            ("bunny", "ಸರಿ ಸರಿ, ಈಗ ಪಾತ್ರೆ ತೊಳೆ ಮಹಾರಾಜ!", "happy", "angry"),
            ("panda", "ಪಾತ್ರೆ ತೊಳೆಯೋದಾ? ನನಗೆ ಸಲಾಡ್ ಸಾಕು, ಊಟ ಬೇಡ!", "sweat", "happy", "laugh", "end"),
        ],
    },
    {
        "title": "ಕೊನೆಯ ಜಿಲೇಬಿ", "bg": "day_kitchen",
        "prop": None, "shared": "jalebi", "shared_from": 2,
        "lines": [
            ("bunny", "ಪಾಂಡು, ಇವತ್ತು ಸಲಾಡ್ ಚೆನ್ನಾಗಿ ಮಾಡಿದೆ. ನಿನಗೆ ಒಂದು ಬಹುಮಾನ ಇದೆ.", "normal", "happy"),
            ("panda", "ಬಹುಮಾನನಾ? ಏನದು? ಮೈಸೂರು ಪಾಕ್ ಆಗಿರಲಿ ದೇವರೇ!", "happy", "happy"),
            ("bunny", "ಕೊನೆಯ ಜಿಲೇಬಿ. ಇಬ್ಬರೂ ಅರ್ಧ ಅರ್ಧ ತಿನ್ನೋಣ.", "happy", "happy", "ding", "start"),
            ("panda", "ಇದೇ ನಿಜವಾದ ಸ್ನೇಹ ಕಣೋ ಬಿಟ್ಟು! ನಾಳೆಯಿಂದ ಡಯಟ್ ಶುರು.", "happy", "happy"),
            ("bunny", "ನಿಜವಾಗಿಯಾ?", "happy", "shock"),
            ("panda", "ಹ್ಞೂಂ... ಮುಂದಿನ ವರ್ಷದಿಂದ!", "sneaky", "shock", "wobble", "end"),
            ("bunny", "ಹ ಹ ಹ! ಸ್ನೇಹಿತರೇ, ವಿಡಿಯೋ ಇಷ್ಟವಾದರೆ ಲೈಕ್ ಮಾಡಿ, ಶೇರ್ ಮಾಡಿ.", "happy", "happy", "laugh", "end"),
            ("panda", "ಮತ್ತೆ ಸಿಗೋಣ. ಬೈ ಬೈ!", "happy", "happy"),
        ],
    },
]

# --------------------------------------------------------------------------
# KANNADA FONT  (auto-detect, else auto-download Noto Sans Kannada)
# --------------------------------------------------------------------------
FONT_URL = ("https://github.com/google/fonts/raw/main/ofl/notosanskannada/"
            "NotoSansKannada%5Bwdth%2Cwght%5D.ttf")
FONT_CANDIDATES = [
    os.path.join(HERE, "fonts", "NotoSansKannada-Bold.ttf"),
    "C:/Windows/Fonts/NirmalaB.ttf",                     # Windows (Nirmala UI Bold)
    "C:/Windows/Fonts/Nirmala.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",   # Linux
    "/usr/share/fonts/truetype/lohit-kannada/Lohit-Kannada.ttf",
    "/System/Library/Fonts/Supplemental/Kannada MN.ttc",         # macOS
    "/System/Library/Fonts/Kohinoor Kannada.ttc",
]
_FONT_PATH = None


def find_font():
    global _FONT_PATH
    if _FONT_PATH:
        return _FONT_PATH
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            _FONT_PATH = p
            return p
    target = FONT_CANDIDATES[0]
    os.makedirs(os.path.dirname(target), exist_ok=True)
    print("Downloading Kannada font (one time) ...")
    try:
        urllib.request.urlretrieve(FONT_URL, target)
        if os.path.getsize(target) < 100_000:
            raise OSError("bad download")
        _FONT_PATH = target
        return target
    except Exception as e:
        raise SystemExit(f"Could not get a Kannada font ({e}).\n"
                         f"Download Noto Sans Kannada and save it as: {target}")


@lru_cache(maxsize=None)
def get_font(size):
    engine = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    f = ImageFont.truetype(find_font(), size, layout_engine=engine)
    try:
        f.set_variation_by_axes([800, 100])      # bold, normal width (variable font)
    except Exception:
        pass
    return f


# --------------------------------------------------------------------------
# VOICE
# --------------------------------------------------------------------------
async def _edge_save(text, voice, rate, pitch, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path)


def make_voice(text, who, out_wav, tmp):
    mp3 = os.path.join(tmp, "line.mp3")
    last_err = None
    for _ in range(3):                                   # retry on network hiccups
        try:
            voice, rate, pitch = VOICES[who]
            asyncio.run(_edge_save(text, voice, rate, pitch, mp3))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3,
                            "-ar", str(SR), "-ac", "1", out_wav], check=True)
            return "edge-tts"
        except Exception as e:
            last_err = e
    # offline fallback (robotic Kannada)
    if shutil.which("espeak-ng"):
        print(f"  edge-tts failed ({type(last_err).__name__}); using offline espeak-ng")
        pitch, speed = (20, 140) if who == "panda" else (80, 160)
        raw = os.path.join(tmp, "raw.wav")
        subprocess.run(["espeak-ng", "-v", "kn", "-p", str(pitch), "-s", str(speed),
                        "-w", raw, text], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw,
                        "-ar", str(SR), "-ac", "1", out_wav], check=True)
        return "espeak-ng"
    raise SystemExit("Voice failed. Check your internet connection (edge-tts needs it).")


def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float32) / 32768.0


def write_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------------
# SOUND EFFECTS + music (synthesised)
# --------------------------------------------------------------------------
def _t(sec):
    return np.linspace(0, sec, int(SR * sec), False)


def sfx_boing():
    t = _t(0.5)
    f = 300 + 250 * np.sin(2 * np.pi * 7 * t) * np.exp(-4 * t)
    return 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-5 * t)


def sfx_pop():
    t = _t(0.15)
    return 0.4 * np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-25 * t)


def sfx_ding():
    t = _t(0.8)
    return 0.3 * (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-5 * t)


def sfx_wobble():
    t = _t(0.6)
    return 0.3 * np.sin(2 * np.pi * (200 + 120 * np.sin(2 * np.pi * 9 * t)) * t) * np.exp(-3 * t)


def sfx_laugh():
    out = np.zeros(int(SR * 1.4))
    for i in range(5):
        t = _t(0.16)
        burst = 0.28 * np.sin(2 * np.pi * (420 + 40 * i) * t) * np.sin(np.pi * t / 0.16) ** 2
        s = int(i * SR * 0.22)
        out[s:s + len(burst)] += burst
    return out


SFX = {"boing": sfx_boing, "pop": sfx_pop, "ding": sfx_ding, "wobble": sfx_wobble, "laugh": sfx_laugh}


def music_loop(seconds):
    notes = [262, 330, 392, 330, 294, 349, 440, 349]
    out = np.zeros(int(SR * seconds))
    step = int(SR * 0.4)
    for i in range(int(seconds / 0.4)):
        n = min(step, len(out) - i * step)
        if n <= 0:
            break
        t = np.linspace(0, n / SR, n, False)
        out[i * step:i * step + n] += 0.04 * np.sin(2 * np.pi * notes[i % 8] * t) * np.exp(-3 * t)
    return out


def mix_in(track, clip, at_sec, gain=1.0):
    s = int(at_sec * SR)
    if s < len(track):
        e = min(len(track), s + len(clip))
        track[s:e] += clip[:e - s] * gain


# --------------------------------------------------------------------------
# DRAWING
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
    elif mood == "happy":
        d.arc((cx - 38, cy - 24, cx + 38, cy + 28), 15, 165, fill=INK, width=7)
    elif mood in ("angry", "sweat"):
        d.arc((cx - 30, cy + 4, cx + 30, cy + 40), 200, 340, fill=INK, width=7)
    elif mood == "sneaky":
        d.arc((cx - 34, cy - 6, cx + 34, cy + 26), 20, 150, fill=INK, width=6)
    else:
        d.arc((cx - 28, cy - 10, cx + 28, cy + 22), 20, 160, fill=INK, width=6)


def draw_prop(d, kind, cx, cy, s=1.0):
    """Things the characters hold: mysore | jalebi | salad."""
    if kind is None:
        return
    d.ellipse((cx - 105 * s, cy - 8 * s, cx + 105 * s, cy + 32 * s), fill=(250, 250, 250), outline=INK, width=4)
    if kind == "mysore":
        for (x, y) in [(-52, -34), (4, -34), (-24, -78)]:
            d.rounded_rectangle((cx + x * s - 8, cy + y * s, cx + x * s + 52 * s, cy + y * s + 46 * s), 8,
                                fill=(226, 165, 40), outline=(120, 80, 20), width=3)
    elif kind == "jalebi":
        for (x, y) in [(-55, -22), (55, -22), (0, -22), (-28, -58), (28, -58)]:
            r = 28 * s
            ell(d, (cx + x * s - r, cy + y * s - r, cx + x * s + r, cy + y * s + r), (245, 140, 20), (150, 70, 10), 3)
            ell(d, (cx + x * s - r * .6, cy + y * s - r * .6, cx + x * s + r * .6, cy + y * s + r * .6),
                (255, 190, 60), (150, 70, 10), 3)
            d.ellipse((cx + x * s - 6, cy + y * s - 6, cx + x * s + 6, cy + y * s + 6), fill=(245, 140, 20))
    elif kind == "salad":
        d.pieslice((cx - 95 * s, cy - 70 * s, cx + 95 * s, cy + 60 * s), 0, 180, fill=(190, 120, 70), outline=INK, width=4)
        for (x, y, c) in [(-50, -62, (70, 170, 70)), (0, -78, (230, 60, 50)), (50, -62, (255, 150, 40)),
                          (-20, -48, (90, 190, 80)), (28, -46, (230, 60, 50))]:
            d.ellipse((cx + x * s - 22 * s, cy + y * s - 22 * s, cx + x * s + 22 * s, cy + y * s + 22 * s),
                      fill=c, outline=INK, width=3)


def _character(kind, mouth, mood, blink, prop, cream, look, arm_up):
    big = Image.new("RGBA", (720, 1040), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    cx = 360
    if kind == "panda":
        BODY, DARK = (252, 252, 252), (45, 42, 52)
        ell(d, (190, 930, 330, 1030), DARK)
        ell(d, (390, 930, 530, 1030), DARK)
        ell(d, (150, 470, 570, 980), BODY)
        ell(d, (230, 600, 490, 940), (235, 240, 245), outline=(235, 240, 245), w=1)
        ell(d, (80, 520 - int(arm_up * 220), 210, 800 - int(arm_up * 330)), DARK)
        ell(d, (510, 520, 640, 800), DARK)
        draw_prop(d, prop, cx, 880, 0.8)
        ell(d, (150, 150, 570, 560), BODY)
        ell(d, (130, 120, 250, 240), DARK)
        ell(d, (470, 120, 590, 240), DARK)
        ell(d, (190, 290, 320, 420), DARK, w=2)
        ell(d, (400, 290, 530, 420), DARK, w=2)
        for ex in (255, 465):
            draw_eye(d, ex, 355, blink, mood, look)
        draw_brows(d, 255, 465, 300, mood)
        ell(d, (320, 400, 400, 450), DARK, w=2)
        draw_mouth(d, cx, 480, mouth, mood)
        if cream:
            ell(d, (335, 395, 395, 430), (255, 240, 170), outline=(230, 190, 80), w=3)
    else:
        BODY, INNER = (245, 236, 232), (255, 170, 190)
        ell(d, (200, 940, 330, 1030), BODY)
        ell(d, (390, 940, 520, 1030), BODY)
        ell(d, (180, 560, 540, 990), BODY)
        ell(d, (250, 650, 470, 950), (255, 252, 250), outline=(255, 252, 250), w=1)
        ell(d, (100, 600 - int(arm_up * 200), 200, 860 - int(arm_up * 330)), BODY)
        ell(d, (520, 600, 620, 860), BODY)
        ell(d, (460, 20, 580, 330), BODY)
        ell(d, (140, 20, 260, 330), BODY)
        ell(d, (180, 60, 220, 300), INNER, outline=INNER, w=1)
        ell(d, (500, 60, 540, 300), INNER, outline=INNER, w=1)
        ell(d, (160, 260, 560, 620), BODY)
        for ex in (265, 455):
            draw_eye(d, ex, 405, blink, mood, look)
        draw_brows(d, 265, 455, 350, mood)
        ell(d, (338, 450, 382, 480), (255, 140, 165), w=3)
        draw_mouth(d, cx, 520, mouth, mood)
        for sx in (-1, 1):
            ell(d, (cx + sx * 150 - 25, 470, cx + sx * 150 + 25, 505), (255, 190, 200),
                outline=(255, 190, 200), w=1)
        d.rectangle((335, 538, 358, 566), fill=(255, 255, 255), outline=INK, width=3)
        d.rectangle((362, 538, 385, 566), fill=(255, 255, 255), outline=INK, width=3)
    if mood == "sweat":
        d.polygon([(560, 220), (590, 280), (560, 300), (530, 280)], fill=(120, 190, 255), outline=INK)
    if mood == "angry" and kind == "bunny":
        for a, b in [((510, 190), (550, 150)), ((520, 150), (560, 190)), ((470, 170), (500, 170))]:
            d.line([a, b], fill=(220, 40, 40), width=9)          # anger marks
    return big.resize((450, 650), Image.LANCZOS)      # smooth edges + bigger


@lru_cache(maxsize=4096)
def sprite(kind, mouth_q, mood, blink, prop, cream, look, arm_q):
    return _character(kind, mouth_q / 4.0, mood, blink, prop, cream, look, arm_q * 0.6)


# ---- backgrounds ----------------------------------------------------------
def _gradient(d, top, bot, y0=0, y1=H):
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)))


def _floor(d, c1, c2):
    d.rectangle((0, 900, W, H), fill=c1)
    for x in range(0, W, 90):
        d.line([(x, 900), (x - 40, H)], fill=c2, width=4)
    d.rectangle((0, 895, W, 910), fill=(70, 45, 35))


def _fridge(d):
    d.rounded_rectangle((30, 250, 300, 900), 26, fill=(215, 225, 235), outline=INK, width=6)
    d.line([(30, 470), (300, 470)], fill=INK, width=6)
    d.rounded_rectangle((260, 300, 276, 420), 8, fill=(120, 130, 150))
    d.rounded_rectangle((260, 500, 276, 640), 8, fill=(120, 130, 150))


def _window(d, night):
    d.rounded_rectangle((420, 170, 660, 440), 14, fill=(20, 25, 60) if night else (150, 215, 255),
                        outline=(240, 240, 250), width=8)
    d.line([(540, 170), (540, 440)], fill=(240, 240, 250), width=6)
    d.line([(420, 305), (660, 305)], fill=(240, 240, 250), width=6)
    d.ellipse((560, 200, 630, 270), fill=(255, 245, 190) if night else (255, 220, 80))
    if night:
        for sx, sy in [(450, 210), (500, 260), (470, 380), (600, 350), (640, 400)]:
            d.ellipse((sx, sy, sx + 6, sy + 6), fill=(255, 255, 255))


def build_background(kind):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    if kind in ("night_kitchen", "day_kitchen"):
        night = kind == "night_kitchen"
        if night:
            _gradient(d, (40, 48, 95), (65, 73, 120))
        else:
            _gradient(d, (255, 232, 190), (250, 205, 150))
        _window(d, night)
        _fridge(d)
        _floor(d, (120, 80, 60), (95, 62, 48))
    elif kind == "garden":
        _gradient(d, (120, 200, 250), (210, 240, 255), 0, 900)
        d.ellipse((520, 90, 640, 210), fill=(255, 225, 90))
        for (x, y) in [(80, 150), (300, 230), (430, 110)]:
            for dx, dy, r in [(0, 0, 60), (50, -20, 50), (95, 5, 55), (45, 20, 55)]:
                d.ellipse((x + dx - r, y + dy - r // 2, x + dx + r, y + dy + r // 2), fill=(255, 255, 255))
        d.rectangle((90, 380, 150, 900), fill=(120, 80, 50), outline=INK, width=4)
        for (x, y, r) in [(120, 340, 110), (50, 400, 80), (190, 410, 80), (120, 280, 70)]:
            ell(d, (x - r, y - r, x + r, y + r), (60, 160, 70), (30, 100, 40), 4)
        d.rectangle((0, 880, W, H), fill=(90, 190, 90))
        for i in range(0, W, 60):
            d.rectangle((i, 800, i + 22, 905), fill=(245, 245, 235), outline=INK, width=2)
        d.rectangle((0, 830, W, 850), fill=(245, 245, 235), outline=INK, width=2)
        for i in range(30, W, 90):
            d.ellipse((i, 1150 + (i % 7) * 8, i + 14, 1164 + (i % 7) * 8), fill=(255, 120, 160))
    elif kind == "market":
        _gradient(d, (140, 205, 250), (230, 245, 255), 0, 900)
        d.rectangle((0, 880, W, H), fill=(205, 170, 120))
        for i, (x, c) in enumerate([(20, (210, 60, 60)), (260, (60, 160, 80)), (500, (240, 170, 40))]):
            d.rectangle((x + 20, 300, x + 200, 880), fill=(110, 80, 55), outline=INK, width=4)   # stall
            for j in range(6):
                d.polygon([(x + j * 40, 300), (x + j * 40 + 40, 300), (x + j * 40 + 30, 390), (x + j * 40 - 10, 390)],
                          fill=c if j % 2 == 0 else (250, 250, 250), outline=INK)
            d.rectangle((x, 640, x + 220, 700), fill=(150, 105, 70), outline=INK, width=4)       # counter
            for k in range(5):
                col = [(230, 70, 50), (90, 190, 80), (255, 150, 40), (240, 220, 60), (150, 70, 150)][(k + i) % 5]
                d.ellipse((x + 15 + k * 40, 600, x + 55 + k * 40, 645), fill=col, outline=INK, width=3)
    return img


def fit_text(d, text, max_w, start, min_size=26):
    size = start
    while size > min_size and d.textlength(text, font=get_font(size)) > max_w:
        size -= 2
    return get_font(size)


def wrap(d, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def draw_caption(frame, text, y=1050):
    d = ImageDraw.Draw(frame)
    font = get_font(44)
    lines = wrap(d, text, font, W - 100)
    lh = 72
    total = len(lines) * lh
    y = min(y, H - total - 30)
    d.rounded_rectangle((24, y - 14, W - 24, y + total + 4), 26, fill=(12, 12, 22))
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2, y + i * lh), ln, font=font, fill=(255, 235, 90),
               stroke_width=3, stroke_fill=(0, 0, 0))


def draw_title(frame, scene_no, title):
    d = ImageDraw.Draw(frame)
    txt = f"ದೃಶ್ಯ {scene_no}: {title}"
    f = fit_text(d, txt, W - 90, 46)
    tw = d.textlength(txt, font=f)
    d.rounded_rectangle(((W - tw) / 2 - 24, 36, (W + tw) / 2 + 24, 130), 26, fill=(12, 12, 22))
    d.text(((W - tw) / 2, 52), txt, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))


def draw_big_banner(frame, scene_no, title):
    d = ImageDraw.Draw(frame)
    d.rounded_rectangle((40, 250, W - 40, 470), 36, fill=(12, 12, 22), outline=(255, 235, 90), width=6)
    a = f"ದೃಶ್ಯ {scene_no}"
    fa = get_font(70)
    d.text(((W - d.textlength(a, font=fa)) / 2, 270), a, font=fa, fill=(255, 235, 90))
    fb = fit_text(d, title, W - 140, 56)
    d.text(((W - d.textlength(title, font=fb)) / 2, 380), title, font=fb, fill=(255, 255, 255))


# --------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=4.0, help="minimum video length")
    ap.add_argument("--out", default="pandu_bittu_kannada.mp4")
    ap.add_argument("--preview", action="store_true", help="10-second test render")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not found - install it and add it to PATH.")
    if not features.check("raqm"):
        print("WARNING: Pillow has no RAQM - Kannada letters may look broken.\n"
              "  Fix: pip install --upgrade pillow   (Linux: sudo apt install libraqm0 libfribidi0)")
    find_font()

    scenes = SCENES[:1] if args.preview else SCENES
    if args.preview:
        scenes = [dict(scenes[0], lines=scenes[0]["lines"][:3])]
    tmp = tempfile.mkdtemp()

    # 1) voices -----------------------------------------------------------
    print("Creating Kannada voices ...")
    flat = []                                   # every spoken line, in order
    for si, sc in enumerate(scenes):
        for li, ln in enumerate(sc["lines"]):
            who, text, pm, bm = ln[:4]
            sfx, when = (ln[4], ln[5]) if len(ln) > 4 else (None, None)
            wav = os.path.join(tmp, f"v{len(flat)}.wav")
            engine = make_voice(text, who, wav, tmp)
            a = read_wav(wav)
            a = a / (np.max(np.abs(a)) or 1) * 0.9
            flat.append(dict(scene=si, idx=li, who=who, text=text, pm=pm, bm=bm,
                             sfx=sfx, when=when, audio=a, dur=len(a) / SR))
            print(f"  [{len(flat)}/{sum(len(s['lines']) for s in scenes)}] {engine}", end="\r")
    print()

    # 2) timeline (stretch pauses so the video is at least --minutes) ---------
    INTRO, HOLD, OUTRO = 2.2, 0.5, 2.5
    target = 10.0 if args.preview else args.minutes * 60

    def layout(gap):
        t = 0.6
        starts, bounds = [], []
        for si, sc in enumerate(scenes):
            b0 = t
            t += INTRO
            for L in [x for x in flat if x["scene"] == si]:
                starts.append(t)
                t += L["dur"] + gap
            t += HOLD
            bounds.append([b0, t])
        return starts, bounds, t + OUTRO

    gap = 0.5
    starts, bounds, total = layout(gap)
    if total < target:
        gap += min(2.0, (target - total) / len(flat))
        starts, bounds, total = layout(gap)
    total = max(total, target)
    bounds[-1][1] = total
    for L, s in zip(flat, starts):
        L["start"] = s
    print(f"Video length: {total / 60:.2f} min ({total:.0f} s)")

    # 3) audio ---------------------------------------------------------------
    print("Mixing audio ...")
    track = music_loop(total + 1)
    for L in flat:
        mix_in(track, L["audio"], L["start"])
        if L["sfx"]:
            at = L["start"] - 0.05 if L["when"] == "start" else L["start"] + L["dur"] + 0.05
            mix_in(track, SFX[L["sfx"]](), at)
    for b in bounds:
        mix_in(track, sfx_pop(), b[0] + 0.1)
    track /= max(1.0, float(np.max(np.abs(track))) / 0.95)
    audio_path = os.path.join(tmp, "mix.wav")
    write_wav(audio_path, track)

    def mouth_at(L, tt):
        pos = int((tt - L["start"]) * SR)
        if pos < 0 or pos >= len(L["audio"]):
            return 0.0
        seg = L["audio"][pos:pos + int(SR / FPS)]
        return float(min(1.0, np.sqrt(np.mean(seg ** 2)) * 6)) if len(seg) else 0.0

    # 4) frames -> ffmpeg ----------------------------------------------------
    print("Rendering frames (this takes a few minutes) ...")
    bgs = {}
    video_path = os.path.join(tmp, "video.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "21", video_path],
        stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H), (0, 0, 0))
    n_frames = int(total * FPS)
    for fr in range(n_frames):
        tt = fr / FPS
        si = next((i for i, b in enumerate(bounds) if b[0] <= tt < b[1]), len(scenes) - 1)
        sc = scenes[si]
        if sc["bg"] not in bgs:
            bgs[sc["bg"]] = build_background(sc["bg"])
        frame = bgs[sc["bg"]].copy()

        lines_here = [L for L in flat if L["scene"] == si]
        started = [L for L in lines_here if L["start"] <= tt + 0.15]
        active = next((L for L in lines_here if L["start"] <= tt < L["start"] + L["dur"] + 0.2), None)
        pm, bm = (started[-1]["pm"], started[-1]["bm"]) if started else ("normal", "normal")
        if lines_here and tt > lines_here[-1]["start"] + lines_here[-1]["dur"] and si == len(scenes) - 1:
            pm = bm = "happy"

        mp = mb = 0.0
        if active:
            m = mouth_at(active, tt)
            if active["who"] == "panda":
                mp = m
            else:
                mb = m
        talk_p, talk_b = mp > 0, mb > 0
        blink = (fr % (FPS * 3)) < 3

        # props
        n_started = len(started)
        prop = sc.get("prop") if (sc.get("prop") and n_started > sc.get("prop_from", -1)) else None
        cream = bool(sc.get("cream_from") is not None and n_started > sc["cream_from"])

        slide = max(0.0, 1.0 - (tt - bounds[si][0] - 0.1) / 0.9)
        bunny_x = 280 + int(480 * slide ** 2)
        panda_x = -30

        bob = lambda talking, ph: (-int(10 * abs(math.sin(tt * 9 + ph))) if talking else int(4 * math.sin(tt * 2.5 + ph)))
        shk = lambda mood, ph: int(9 * math.sin(tt * 40 + ph)) if mood == "shock" else 0

        panda = sprite("panda", round(mp * 4), pm, blink, prop, cream, 1,
                       1 if (pm == "happy" and talk_p) else 0)
        bunny = sprite("bunny", round(mb * 4), bm, blink, None, False, -1,
                       1 if (bm == "angry" and talk_b) else 0)
        frame.paste(panda, (panda_x + shk(pm, 0), 385 + bob(talk_p, 0)), panda)
        frame.paste(bunny, (bunny_x + shk(bm, 1), 395 + bob(talk_b, 1.7)), bunny)

        if sc.get("shared") and n_started > sc.get("shared_from", 0):
            draw_prop(ImageDraw.Draw(frame), sc["shared"], 360, 985, 0.6)

        draw_title(frame, si + 1, sc["title"])
        if tt - bounds[si][0] < INTRO:
            draw_big_banner(frame, si + 1, sc["title"])
        if active:
            draw_caption(frame, active["text"])

        # fade in / out between scenes
        f = min((tt - bounds[si][0]) / 0.35, (bounds[si][1] - tt) / 0.35, 1.0)
        if f < 1.0:
            frame = Image.blend(black, frame, max(0.0, f))
        ff.stdin.write(frame.tobytes())
        if fr % (FPS * 10) == 0:
            print(f"  {tt:6.0f}s / {total:.0f}s", end="\r")
    ff.stdin.close()
    ff.wait()
    print()

    # 5) mux ------------------------------------------------------------------
    print("Adding sound ...")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-i", audio_path,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", args.out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Done -> {args.out}")


if __name__ == "__main__":
    main()
