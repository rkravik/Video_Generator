#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ಪಾಂಡು & ಬಿಟ್ಟು - Kannada comedy cartoon generator (vertical 9:16, 4+ minutes)
2D Flat Vector + Kawaii Edition

* Kannada voices (edge-tts: GaganNeural = Pandu, SapnaNeural = Bittu)
* Kannada subtitles (Noto Sans Kannada - downloaded automatically if needed)
* 5 scenes, lip-sync, squash & stretch animation, comedic SFX + background music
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
import tempfile
import urllib.request
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

W, H, FPS, SR = 720, 1280, 24, 44100
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# VOICES (edge-tts)
# --------------------------------------------------------------------------
VOICES = {
    "panda": ("kn-IN-GaganNeural", "-2%", "-5Hz"),
    "bunny": ("kn-IN-SapnaNeural", "+8%", "+14Hz"),
}

# --------------------------------------------------------------------------
# 2D FLAT VECTOR + KAWAII PALETTE
# --------------------------------------------------------------------------
INK = (42, 34, 52)
PANDA_WHITE = (255, 252, 250)
PANDA_DARK = (54, 48, 66)
PANDA_BELLY = (246, 240, 248)
BUNNY_BODY = (255, 243, 246)
BUNNY_EAR_IN = (255, 168, 192)
BLUSH_PINK = (255, 145, 175)
CREAM_YELLOW = (255, 232, 125)

# --------------------------------------------------------------------------
# STORY & COMEDY BEATS
# line = (speaker, kannada text, panda_mood, bunny_mood [, sfx, when])
# moods: normal | sneaky | shock | angry | happy | sweat
# sfx  : pop | boing | ding | wobble | laugh | whoosh | gasp | rimshot
# when : "start" | "end"
# --------------------------------------------------------------------------
SCENES = [
    {
        "title": "ಮಧ್ಯರಾತ್ರಿ ಮೈಸೂರು ಪಾಕ್ ಗಲಾಟೆ",
        "bg": "night_kitchen",
        "prop": "mysore",
        "prop_from": -1,
        "cream_from": 5,
        "lines": [
            ("bunny", "ಪಾಂಡು! ನೀನು ಎಲ್ಲರಿಗೂ ಹೇಳಿದ್ದೆ, ನಾನು ಡಯಟ್ ಮಾಡ್ತಿದ್ದೀನಿ ಅಂತ!", "sweat", "angry", "whoosh", "start"),
            ("panda", "ಹೌದು ಕಣೋ ಬಿಟ್ಟು. ಇದು ಡಯಟ್ ಮೈಸೂರು ಪಾಕ್. ಸಕ್ಕರೆ ಕಡಿಮೆ, ನಗು ಜಾಸ್ತಿ!", "sneaky", "angry", "pop", "end"),
            ("bunny", "ಡಯಟ್ ಮೈಸೂರು ಪಾಕ್? ಅದರಲ್ಲಿ ಅರ್ಧ ಕೆಜಿ ತುಪ್ಪ ಇದೆ ಕಣೋ!", "sneaky", "shock", "gasp", "end"),
            ("panda", "ತುಪ್ಪ ಆರೋಗ್ಯಕ್ಕೆ ಒಳ್ಳೆಯದು ಅಂತ ನಮ್ಮ ಅಜ್ಜಿ ಹೇಳ್ತಿದ್ರು. ಅಜ್ಜಿ ಮಾತನ್ನ ಮೀರಬಹುದಾ?", "happy", "normal", "ding", "end"),
            ("bunny", "ಹಾಗಾದ್ರೆ ನಿನ್ನ ಮೂಗಿನ ಮೇಲೆ ತುಪ್ಪ ಯಾಕಿದೆ?", "sweat", "angry", "pop", "start"),
            ("panda", "ಓ ಅದಾ? ಅದು ಫೇಸ್ ಕ್ರೀಮ್. ಕೊರಿಯನ್ ಗ್ಲೋ ಕ್ರೀಮ್!", "sneaky", "shock", "wobble", "end"),
            ("bunny", "ಸತ್ಯ ಹೇಳು. ಎಷ್ಟು ಪೀಸ್ ತಿಂದೆ?", "sweat", "angry"),
            ("panda", "ಒಂದೇ ಒಂದು ಪೀಸ್. ಜೊತೆಗೆ ಫ್ರಿಡ್ಜ್ ನಲ್ಲಿದ್ದದ್ದು. ಜೊತೆಗೆ ನಿನ್ನ ಬ್ಯಾಗ್ ನಲ್ಲಿದ್ದದ್ದು.", "sneaky", "normal", "rimshot", "end"),
            ("bunny", "ನನ್ನ ಬ್ಯಾಗ್ ನಲ್ಲಿದ್ದದ್ದು ಕೂಡ?! ಅಯ್ಯೋ ಮೋಸ!", "shock", "shock", "boing", "start"),
            ("panda", "ಚಿಂತೆ ಮಾಡಬೇಡ, ಖಾಲಿ ಪ್ಲೇಟ್ ನಿನಗೆ ಬಿಟ್ಟಿದ್ದೀನಿ!", "happy", "shock", "ding", "end"),
            ("bunny", "ಹ ಹ ಹ! ನಿನ್ನ ಜೊತೆ ಕಷ್ಟ ಕಣೋ. ಸರಿ, ನಾಳೆಯಿಂದ ನಿನಗೆ ನಾನೇ ಟ್ರೈನರ್.", "happy", "happy", "laugh", "end"),
            ("panda", "ಟ್ರೈನರ್? ಅಯ್ಯೋ ದೇವರೇ! ನನ್ನ ಹೊಟ್ಟೆ ಇನ್ನೂ ಸಣ್ಣ ಮಗು!", "shock", "happy", "wobble", "end"),
        ],
    },
    {
        "title": "ಬೆಳಿಗ್ಗೆ ವ್ಯಾಯಾಮ",
        "bg": "garden",
        "prop": None,
        "lines": [
            ("bunny", "ಏಳು ಪಾಂಡು! ಬೆಳಿಗ್ಗೆ ಐದು ಗಂಟೆ ಆಯ್ತು. ವ್ಯಾಯಾಮದ ಸಮಯ!", "sweat", "happy", "ding", "start"),
            ("panda", "ಐದು ಗಂಟೆನಾ? ಅದು ಬೆಳಿಗ್ಗೆ ಅಲ್ಲ ಕಣೋ, ಇನ್ನೂ ರಾತ್ರಿ. ಕಾಗೆ ಕೂಡ ಮಲಗಿದೆ!", "sweat", "normal", "wobble", "end"),
            ("bunny", "ಓಡೋಕೆ ಶುರು ಮಾಡು. ಒಂದು, ಎರಡು, ಮೂರು!", "sweat", "angry", "whoosh", "end"),
            ("panda", "ಓಡೋದಾ? ನಾನು ನಡೆದುಕೊಂಡು ಹೋಗ್ತೀನಿ, ಇಲ್ಲಾ ಮೈಸೂರು ಪಾಕ್ ತರ ಉರುಳಿಕೊಂಡು ಹೋಗ್ತೀನಿ.", "sneaky", "normal", "pop", "end"),
            ("bunny", "ಉರುಳಿಕೊಂಡು ಹೋಗೋದು ವ್ಯಾಯಾಮ ಅಲ್ಲ!", "sneaky", "angry", "boing", "start"),
            ("panda", "ನನಗೆ ಅದೇ ವ್ಯಾಯಾಮ. ಪಾಂಡಾಗಳ ಸ್ಪೆಷಲ್ ಕ್ಯೂಟ್ ಸ್ಟೈಲ್!", "happy", "angry", "ding", "end"),
            ("bunny", "ಸರಿ, ಹಾಗಾದ್ರೆ ಹತ್ತು ಸಲ ಕೂತು ಏಳು.", "normal", "happy"),
            ("panda", "ಒಂದು... ಎರಡು... ಅಬ್ಬಾ ಸುಸ್ತಾಯ್ತು. ಮೂರು ಮುಗಿದ ಹಾಗೆ ಲೆಕ್ಕ ಹಾಕು.", "sweat", "normal", "wobble", "end"),
            ("bunny", "ಇನ್ನೂ ಎರಡೇ ಆಗಿದೆ ಪಾಂಡು!", "sweat", "shock", "gasp", "end"),
            ("panda", "ಹಾಗಾದ್ರೆ ಉಳಿದ ಎಂಟನ್ನು ನಾಳೆ ಮಾಡ್ತೀನಿ. ಬಡ್ಡಿ ಸಮೇತ!", "happy", "shock", "rimshot", "end"),
            ("bunny", "ನಿನ್ನ ಜೊತೆ ಮಾತಾಡಿ ನನಗೇ ಸುಸ್ತಾಯ್ತು. ಬಾ, ತರಕಾರಿ ತರೋಣ.", "happy", "happy", "laugh", "end"),
            ("panda", "ತರಕಾರಿ? ಸರಿ ಸರಿ, ಅದಕ್ಕೆ ನಾನು ಸೂಪರ್ ರೆಡಿ!", "happy", "happy", "pop", "end"),
        ],
    },
    {
        "title": "ಸಂತೆಯಲ್ಲಿ ಜಿಲೇಬಿ ಸಂಕಷ್ಟ",
        "bg": "market",
        "prop": "jalebi",
        "prop_from": 6,
        "lines": [
            ("bunny", "ನೋಡು ಪಾಂಡು, ತಾಜಾ ಕ್ಯಾರೆಟ್, ಸೊಪ್ಪು, ಟೊಮೆಟೊ. ಎಷ್ಟು ಚೆನ್ನಾಗಿದೆ!", "normal", "happy", "ding", "start"),
            ("panda", "ಹ್ಞೂಂ... ಚೆನ್ನಾಗಿದೆ. ಆದ್ರೆ ಆ ಕಡೆಯಿಂದ ಬಿಸಿ ಬಿಸಿ ಜಿಲೇಬಿ ವಾಸನೆ ಬರ್ತಿದೆ.", "sneaky", "normal", "whoosh", "end"),
            ("bunny", "ಪಾಂಡು, ಜಿಲೇಬಿ ಕಡೆ ನೋಡಬೇಡ!", "sneaky", "angry", "pop", "end"),
            ("panda", "ನಾನು ನೋಡ್ತಿಲ್ಲ. ನನ್ನ ಮೂಗು ಮಾತ್ರ ನೋಡ್ತಿದೆ!", "happy", "angry", "rimshot", "end"),
            ("bunny", "ತರಕಾರಿ ಚೀಲ ಹಿಡ್ಕೊ. ನಾನು ಬೆಲೆ ಕೇಳಿ ಬರ್ತೀನಿ.", "normal", "normal"),
            ("panda", "ಸರಿ ಬಿಟ್ಟು. ನಾನು ಇಲ್ಲೇ ನಿಂತಿರ್ತೀನಿ. ಎಲ್ಲಿಗೂ ಹೋಗಲ್ಲ. ಪ್ರಾಮಿಸ್!", "sneaky", "normal", "pop", "end"),
            ("bunny", "ಬಂದೆ! ಪಾಂಡು? ಪಾಂಡು ಎಲ್ಲಿ ಹೋದ?", "normal", "shock", "gasp", "start"),
            ("panda", "ಇಲ್ಲೇ ಇದ್ದೀನಿ ಕಣೋ! ಜಿಲೇಬಿ ಅಂಗಡಿ ಪಕ್ಕದಲ್ಲೇ ನಿಂತಿದ್ದೀನಿ. ನಿಂತಿರ್ತೀನಿ ಅಂತ ತಾನೇ ಹೇಳಿದ್ದು?", "sneaky", "shock", "boing", "end"),
            ("bunny", "ಅಯ್ಯೋ ಪಾಂಡು! ಎಷ್ಟು ಜಿಲೇಬಿ ತಗೊಂಡೆ?", "sweat", "angry"),
            ("panda", "ಇದು ಕೇವಲ ಒಂದು ಕೆಜಿ. ಉಳಿದದ್ದು ಹೊಟ್ಟೆಯಲ್ಲಿ ಸೇಫ್ ಆಗಿ ಇದೆ.", "happy", "angry", "wobble", "end"),
            ("bunny", "ಹ ಹ ಹ! ನಿನ್ನನ್ನು ಸುಧಾರಿಸೋಕೆ ಆಗಲ್ಲ ಕಣೋ. ಸರಿ, ಮನೆಗೆ ಹೋಗೋಣ.", "happy", "happy", "laugh", "end"),
        ],
    },
    {
        "title": "ಪಾಂಡಾ ಸ್ಪೆಷಲ್ ಸಲಾಡ್",
        "bg": "day_kitchen",
        "prop": "salad",
        "prop_from": 3,
        "lines": [
            ("bunny", "ಈಗ ಮನೆಗೆ ಬಂದ್ವಿ. ಇವತ್ತು ನೀನೇ ಸಲಾಡ್ ಮಾಡು ಪಾಂಡು.", "normal", "happy", "pop", "start"),
            ("panda", "ಸಲಾಡ್? ಅಂದ್ರೆ ಹಸಿ ತರಕಾರಿನಾ? ಅಯ್ಯೋ, ತರಕಾರಿಗೆ ಏನು ತಪ್ಪು ಮಾಡಿದ್ವು?", "shock", "normal", "gasp", "end"),
            ("bunny", "ಸುಮ್ನೆ ಕತ್ತರಿಸು. ಸ್ವಲ್ಪ ಉಪ್ಪು ಹಾಕು.", "shock", "angry"),
            ("panda", "ಉಪ್ಪು ಹಾಕಿದೆ. ಸ್ವಲ್ಪ ಸಕ್ಕರೆನೂ ಹಾಕಿದೆ. ಯಾಕಂದ್ರೆ ನನಗೆ ಸಿಹಿ ಇಷ್ಟ!", "happy", "normal", "ding", "end"),
            ("bunny", "ಸಲಾಡ್ ಗೆ ಸಕ್ಕರೆ ಯಾರು ಹಾಕ್ತಾರೆ?", "happy", "shock", "boing", "start"),
            ("panda", "ನಾನು ಹಾಕ್ತೀನಿ. ಇದು ಪಾಂಡಾ ಸ್ಪೆಷಲ್ ಸಲಾಡ್. ಇದರ ಹೆಸರು ಸಿಹಿ ಸಂಕಟ!", "happy", "normal", "rimshot", "end"),
            ("bunny", "ಹೆಸರು ಸರಿಯಾಗಿದೆ. ಒಂದು ತುತ್ತು ತಿಂದು ನೋಡ್ತೀನಿ.", "happy", "sneaky"),
            ("bunny", "ಆಹಾ! ಇದೇನು ಆಶ್ಚರ್ಯ! ನಿಜವಾಗಿಯೂ ರುಚಿಯಾಗಿದೆ!", "happy", "shock", "ding", "end"),
            ("panda", "ನೋಡಿದ್ಯಾ! ನಾನು ಅಡುಗೆಭಟ್ಟ ಆಗಬೇಕಿತ್ತು, ಪಾಂಡಾ ಅಲ್ಲ!", "happy", "happy", "pop", "end"),
            ("bunny", "ಸರಿ ಸರಿ, ಈಗ ಪಾತ್ರೆ ತೊಳೆ ಮಹಾರಾಜ!", "happy", "angry", "whoosh", "end"),
            ("panda", "ಪಾತ್ರೆ ತೊಳೆಯೋದಾ? ನನಗೆ ಸಲಾಡ್ ಸಾಕು, ಊಟ ಬೇಡ!", "sweat", "happy", "laugh", "end"),
        ],
    },
    {
        "title": "ಕೊನೆಯ ಜಿಲೇಬಿ",
        "bg": "day_kitchen",
        "prop": None,
        "shared": "jalebi",
        "shared_from": 2,
        "lines": [
            ("bunny", "ಪಾಂಡು, ಇವತ್ತು ಸಲಾಡ್ ಚೆನ್ನಾಗಿ ಮಾಡಿದೆ. ನಿನಗೆ ಒಂದು ಬಹುಮಾನ ಇದೆ.", "normal", "happy", "ding", "start"),
            ("panda", "ಬಹುಮಾನನಾ? ಏನದು? ಮೈಸೂರು ಪಾಕ್ ಆಗಿರಲಿ ದೇವರೇ!", "happy", "happy", "pop", "end"),
            ("bunny", "ಕೊನೆಯ ಜಿಲೇಬಿ. ಇಬ್ಬರೂ ಅರ್ಧ ಅರ್ಧ ತಿನ್ನೋಣ.", "happy", "happy", "ding", "start"),
            ("panda", "ಇದೇ ನಿಜವಾದ ಸ್ನೇಹ ಕಣೋ ಬಿಟ್ಟು! ನಾಳೆಯಿಂದ ಡಯಟ್ ಶುರು.", "happy", "happy", "pop", "end"),
            ("bunny", "ನಿಜವಾಗಿಯಾ?", "happy", "shock", "gasp", "end"),
            ("panda", "ಹ್ಞೂಂ... ಮುಂದಿನ ವರ್ಷದಿಂದ!", "sneaky", "shock", "wobble", "end"),
            ("bunny", "ಹ ಹ ಹ! ಸ್ನೇಹಿತರೇ, ವಿಡಿಯೋ ಇಷ್ಟವಾದರೆ ಲೈಕ್ ಮಾಡಿ, ಶೇರ್ ಮಾಡಿ.", "happy", "happy", "laugh", "end"),
            ("panda", "ಮತ್ತೆ ಸಿಗೋಣ. ಬೈ ಬೈ!", "happy", "happy", "ding", "end"),
        ],
    },
]

# --------------------------------------------------------------------------
# KANNADA FONT (auto-detect, else auto-download Noto Sans Kannada)
# --------------------------------------------------------------------------
FONT_URL = (
    "https://github.com/google/fonts/raw/main/ofl/notosanskannada/"
    "NotoSansKannada%5Bwdth%2Cwght%5D.ttf"
)
FONT_CANDIDATES = [
    os.path.join(HERE, "fonts", "NotoSansKannada-Bold.ttf"),
    "C:/Windows/Fonts/NirmalaB.ttf",
    "C:/Windows/Fonts/Nirmala.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
    "/usr/share/fonts/truetype/lohit-kannada/Lohit-Kannada.ttf",
    "/System/Library/Fonts/Supplemental/Kannada MN.ttc",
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
        raise SystemExit(
            f"Could not get a Kannada font ({e}).\n"
            f"Download Noto Sans Kannada and save it as: {target}"
        )


@lru_cache(maxsize=None)
def get_font(size):
    engine = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    f = ImageFont.truetype(find_font(), size, layout_engine=engine)
    try:
        f.set_variation_by_axes([750, 100])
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
    for _ in range(3):
        try:
            voice, rate, pitch = VOICES[who]
            asyncio.run(_edge_save(text, voice, rate, pitch, mp3))
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", out_wav],
                check=True,
            )
            return "edge-tts"
        except Exception as e:
            last_err = e
    if shutil.which("espeak-ng"):
        print(f"  edge-tts failed ({type(last_err).__name__}); using offline espeak-ng")
        pitch, speed = (20, 140) if who == "panda" else (80, 160)
        raw = os.path.join(tmp, "raw.wav")
        subprocess.run(
            ["espeak-ng", "-v", "kn", "-p", str(pitch), "-s", str(speed), "-w", raw, text],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-ar", str(SR), "-ac", "1", out_wav],
            check=True,
        )
        return "espeak-ng"
    raise SystemExit("Voice failed. Check your internet connection (edge-tts needs it).")


def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float32) / 32768.0


def write_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------------
# SOUND EFFECTS + COMEDY BACKGROUND MUSIC
# --------------------------------------------------------------------------
def _t(sec):
    return np.linspace(0, sec, int(SR * sec), False)


def sfx_boing():
    t = _t(0.55)
    f = 260 + 280 * np.sin(2 * np.pi * 8.5 * t) * np.exp(-3.5 * t)
    return 0.36 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-4.5 * t)


def sfx_pop():
    t = _t(0.14)
    freq = 620 + 950 * np.exp(-28 * t)
    return 0.42 * np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-22 * t)


def sfx_ding():
    t = _t(0.75)
    s = 0.28 * np.sin(2 * np.pi * 1318.5 * t) + 0.16 * np.sin(2 * np.pi * 2637.0 * t)
    return s * np.exp(-5.2 * t)


def sfx_wobble():
    t = _t(0.6)
    freq = 210 + 115 * np.sin(2 * np.pi * 9 * t)
    return 0.32 * np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-3.2 * t)


def sfx_whoosh():
    t = _t(0.26)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(len(t))
    env = np.sin(np.pi * t / 0.26) ** 1.5
    # smooth moving average filter for airy whoosh
    kernel = np.ones(18) / 18.0
    airy = np.convolve(noise, kernel, mode="same")
    return 0.32 * airy * env


def sfx_gasp():
    t = _t(0.28)
    freq = 420 + 680 * (t / 0.28) ** 1.4
    return 0.28 * np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.sin(np.pi * t / 0.28)


def sfx_rimshot():
    t = _t(0.55)
    out = np.zeros_like(t)
    # two quick taps + cymbal-like shimmer
    for idx, at in enumerate([0.0, 0.14]):
        s = int(at * SR)
        seg_t = _t(0.12)
        tap = 0.35 * np.sin(2 * np.pi * (190 + idx * 55) * seg_t) * np.exp(-26 * seg_t)
        out[s : s + len(tap)] += tap
    s2 = int(0.28 * SR)
    sh_t = _t(0.25)
    rng = np.random.default_rng(19)
    shimmer = 0.22 * rng.standard_normal(len(sh_t)) * np.exp(-12 * sh_t)
    out[s2 : s2 + len(shimmer)] += shimmer
    return out


def sfx_laugh():
    out = np.zeros(int(SR * 1.45))
    for i in range(6):
        t = _t(0.14)
        burst = 0.28 * np.sin(2 * np.pi * (440 + 35 * i) * t) * (np.sin(np.pi * t / 0.14) ** 2)
        s = int(i * SR * 0.2)
        out[s : s + len(burst)] += burst
    return out


SFX = {
    "boing": sfx_boing,
    "pop": sfx_pop,
    "ding": sfx_ding,
    "wobble": sfx_wobble,
    "laugh": sfx_laugh,
    "whoosh": sfx_whoosh,
    "gasp": sfx_gasp,
    "rimshot": sfx_rimshot,
}


def music_loop(seconds):
    """Upbeat bouncy kawaii-comedy marimba/plucky synth + soft bass groove."""
    melody = [
        523.25, 659.25, 783.99, 659.25,
        587.33, 698.46, 880.00, 783.99,
        523.25, 659.25, 783.99, 1046.50,
        880.00, 783.99, 659.25, 587.33,
    ]
    bass = [130.81, 130.81, 146.83, 146.83, 130.81, 130.81, 174.61, 196.00]
    out = np.zeros(int(SR * seconds))
    step = int(SR * 0.28)
    n_steps = int(seconds / 0.28)
    for i in range(n_steps):
        n = min(step, len(out) - i * step)
        if n <= 0:
            break
        t = np.linspace(0, n / SR, n, False)
        f_m = melody[i % len(melody)]
        # playful marimba-like tone (fundamental + soft 2nd harmonic)
        plucks = (
            0.032 * np.sin(2 * np.pi * f_m * t)
            + 0.011 * np.sin(2 * np.pi * f_m * 2 * t)
        ) * np.exp(-9.5 * t)
        f_b = bass[(i // 2) % len(bass)]
        warm_bass = 0.024 * np.sin(2 * np.pi * f_b * t) * np.exp(-4.5 * t)
        out[i * step : i * step + n] += plucks + warm_bass
    return out


def mix_in(track, clip, at_sec, gain=1.0):
    s = int(at_sec * SR)
    if s < len(track):
        e = min(len(track), s + len(clip))
        track[s:e] += clip[: e - s] * gain


# --------------------------------------------------------------------------
# 2D FLAT VECTOR + KAWAII DRAWING
# --------------------------------------------------------------------------
def ell(d, box, fill, outline=INK, w=5):
    d.ellipse(box, fill=fill, outline=outline, width=w)


def draw_sparkle(d, cx, cy, r, col=CREAM_YELLOW):
    pts = [
        (cx, cy - r),
        (cx + r * 0.28, cy - r * 0.28),
        (cx + r, cy),
        (cx + r * 0.28, cy + r * 0.28),
        (cx, cy + r),
        (cx - r * 0.28, cy + r * 0.28),
        (cx - r, cy),
        (cx - r * 0.28, cy - r * 0.28),
    ]
    d.polygon(pts, fill=col, outline=INK)


def draw_eye(d, cx, cy, blink, mood, look=0):
    if blink:
        d.arc((cx - 26, cy - 12, cx + 26, cy + 16), 15, 165, fill=INK, width=7)
        return
    if mood == "happy":
        # cute kawaii curved happy arch eye
        d.arc((cx - 28, cy - 18, cx + 28, cy + 22), 195, 345, fill=INK, width=8)
        return
    r = 35 if mood == "shock" else 29
    ell(d, (cx - r, cy - r, cx + r, cy + r), (255, 255, 255), w=4)
    pr = 8 if mood == "shock" else 15
    px = cx + look * 8
    py = cy + (2 if mood == "sneaky" else 0)
    ell(d, (px - pr, py - pr, px + pr, py + pr), INK, outline=INK, w=1)
    # double kawaii catchlights
    d.ellipse((px - pr * 0.55, py - pr * 0.65, px + pr * 0.05, py - pr * 0.05), fill=(255, 255, 255))
    d.ellipse((px + pr * 0.15, py + pr * 0.15, px + pr * 0.5, py + pr * 0.5), fill=(255, 255, 255))


def draw_brows(d, lx, rx, y, mood):
    if mood == "angry":
        d.line([lx - 32, y - 18, lx + 28, y + 8], fill=INK, width=9)
        d.line([rx - 28, y + 8, rx + 32, y - 18], fill=INK, width=9)
    elif mood in ("sweat", "sneaky"):
        d.line([lx - 28, y + 5, lx + 28, y - 14], fill=INK, width=8)
        d.line([rx - 28, y - 14, rx + 28, y + 5], fill=INK, width=8)
    elif mood == "shock":
        d.arc((lx - 30, y - 32, lx + 30, y + 10), 200, 340, fill=INK, width=7)
        d.arc((rx - 30, y - 32, rx + 30, y + 10), 200, 340, fill=INK, width=7)


def draw_mouth(d, cx, cy, openness, mood):
    if openness > 0.12:
        h = 16 + int(48 * openness)
        w = 34 + int(12 * openness)
        ell(d, (cx - w, cy - 6, cx + w, cy - 6 + h), (225, 70, 95), w=5)
        if h > 34:
            d.ellipse((cx - 18, cy + h - 28, cx + 18, cy + h - 6), fill=(255, 145, 165))
    elif mood == "happy":
        d.arc((cx - 36, cy - 22, cx + 36, cy + 28), 15, 165, fill=INK, width=7)
    elif mood in ("angry", "sweat"):
        d.arc((cx - 30, cy + 4, cx + 30, cy + 40), 200, 340, fill=INK, width=7)
    elif mood == "sneaky":
        d.arc((cx - 34, cy - 8, cx + 34, cy + 24), 15, 145, fill=INK, width=6)
    else:
        d.arc((cx - 26, cy - 10, cx + 26, cy + 20), 20, 160, fill=INK, width=6)


def draw_prop(d, kind, cx, cy, s=1.0):
    """Flat vector kawaii props: mysore | jalebi | salad."""
    if kind is None:
        return
    d.ellipse(
        (cx - 105 * s, cy - 8 * s, cx + 105 * s, cy + 32 * s),
        fill=(255, 252, 255),
        outline=INK,
        width=4,
    )
    if kind == "mysore":
        for (x, y) in [(-52, -34), (4, -34), (-24, -78)]:
            d.rounded_rectangle(
                (cx + x * s - 8, cy + y * s, cx + x * s + 52 * s, cy + y * s + 46 * s),
                10,
                fill=(255, 198, 65),
                outline=INK,
                width=4,
            )
    elif kind == "jalebi":
        for (x, y) in [(-55, -22), (55, -22), (0, -22), (-28, -58), (28, -58)]:
            r = 28 * s
            ell(d, (cx + x * s - r, cy + y * s - r, cx + x * s + r, cy + y * s + r), (255, 158, 45), INK, 4)
            ell(
                d,
                (cx + x * s - r * 0.58, cy + y * s - r * 0.58, cx + x * s + r * 0.58, cy + y * s + r * 0.58),
                (255, 212, 95),
                INK,
                3,
            )
    elif kind == "salad":
        d.pieslice(
            (cx - 95 * s, cy - 70 * s, cx + 95 * s, cy + 60 * s),
            0,
            180,
            fill=(245, 165, 110),
            outline=INK,
            width=4,
        )
        for (x, y, c) in [
            (-50, -62, (115, 218, 125)),
            (0, -78, (255, 105, 105)),
            (50, -62, (255, 185, 75)),
            (-20, -48, (135, 232, 145)),
            (28, -46, (255, 105, 105)),
        ]:
            ell(
                d,
                (cx + x * s - 22 * s, cy + y * s - 22 * s, cx + x * s + 22 * s, cy + y * s + 22 * s),
                c,
                INK,
                3,
            )


def _character(kind, mouth, mood, blink, prop, cream, look, arm_up, ear_tilt=0):
    big = Image.new("RGBA", (720, 1040), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    cx = 360
    if kind == "panda":
        ell(d, (190, 930, 330, 1030), PANDA_DARK)
        ell(d, (390, 930, 530, 1030), PANDA_DARK)
        ell(d, (150, 470, 570, 980), PANDA_WHITE)
        ell(d, (235, 605, 485, 935), PANDA_BELLY, outline=PANDA_BELLY, w=1)
        ell(d, (80, 520 - int(arm_up * 220), 210, 800 - int(arm_up * 330)), PANDA_DARK)
        ell(d, (510, 520 - int(arm_up * 110), 640, 800 - int(arm_up * 170)), PANDA_DARK)
        draw_prop(d, prop, cx, 880, 0.82)
        ell(d, (150, 150, 570, 560), PANDA_WHITE)
        ell(d, (130, 120, 250, 240), PANDA_DARK)
        ell(d, (470, 120, 590, 240), PANDA_DARK)
        ell(d, (190, 290, 320, 420), PANDA_DARK, w=2)
        ell(d, (400, 290, 530, 420), PANDA_DARK, w=2)
        for ex in (255, 465):
            draw_eye(d, ex, 355, blink, mood, look)
        draw_brows(d, 255, 465, 300, mood)
        ell(d, (322, 402, 398, 448), PANDA_DARK, w=2)
        draw_mouth(d, cx, 480, mouth, mood)
        # kawaii rosy cheeks
        for sx in (-1, 1):
            ell(d, (cx + sx * 155 - 24, 415, cx + sx * 155 + 24, 448), BLUSH_PINK, outline=BLUSH_PINK, w=1)
        if cream:
            ell(d, (335, 395, 395, 430), CREAM_YELLOW, outline=INK, w=3)
    else:
        ell(d, (200, 940, 330, 1030), BUNNY_BODY)
        ell(d, (390, 940, 520, 1030), BUNNY_BODY)
        ell(d, (180, 560, 540, 990), BUNNY_BODY)
        ell(d, (250, 650, 470, 950), (255, 252, 254), outline=(255, 252, 254), w=1)
        ell(d, (100, 600 - int(arm_up * 200), 200, 860 - int(arm_up * 330)), BUNNY_BODY)
        ell(d, (520, 600 - int(arm_up * 120), 620, 860 - int(arm_up * 180)), BUNNY_BODY)
        # cute animated bunny ears
        et = int(ear_tilt * 18)
        ell(d, (460 + et, 20, 580 + et, 330), BUNNY_BODY)
        ell(d, (140 - et, 20, 260 - et, 330), BUNNY_BODY)
        ell(d, (180 - et, 60, 220 - et, 300), BUNNY_EAR_IN, outline=BUNNY_EAR_IN, w=1)
        ell(d, (500 + et, 60, 540 + et, 300), BUNNY_EAR_IN, outline=BUNNY_EAR_IN, w=1)
        ell(d, (160, 260, 560, 620), BUNNY_BODY)
        for ex in (265, 455):
            draw_eye(d, ex, 405, blink, mood, look)
        draw_brows(d, 265, 455, 350, mood)
        ell(d, (338, 450, 382, 480), (255, 130, 165), w=3)
        draw_mouth(d, cx, 520, mouth, mood)
        for sx in (-1, 1):
            ell(d, (cx + sx * 150 - 25, 470, cx + sx * 150 + 25, 505), BLUSH_PINK, outline=BLUSH_PINK, w=1)
        d.rounded_rectangle((335, 538, 358, 566), 5, fill=(255, 255, 255), outline=INK, width=3)
        d.rounded_rectangle((362, 538, 385, 566), 5, fill=(255, 255, 255), outline=INK, width=3)

    if mood == "sweat":
        d.polygon([(565, 215), (596, 275), (565, 298), (534, 275)], fill=(135, 210, 255), outline=INK)
    if mood == "shock":
        draw_sparkle(d, 135, 250, 28, CREAM_YELLOW)
        draw_sparkle(d, 595, 230, 24, (255, 165, 200))
    if mood == "angry":
        for a, b in [((510, 190), (550, 150)), ((520, 150), (560, 190)), ((470, 170), (500, 170))]:
            d.line([a, b], fill=(245, 75, 95), width=9)

    return big.resize((450, 650), Image.LANCZOS)


@lru_cache(maxsize=8192)
def sprite(kind, mouth_q, mood, blink, prop, cream, look, arm_q, ear_q):
    return _character(kind, mouth_q / 4.0, mood, blink, prop, cream, look, arm_q * 0.6, ear_q)


def apply_squash_stretch(img, phase_val, strength=0.07):
    """Apply subtle kawaii squash & stretch while keeping ground contact."""
    s = math.sin(phase_val) * strength
    sx = max(0.85, 1.0 - s * 0.65)
    sy = max(0.85, 1.0 + s)
    w, h = img.size
    nw = max(1, int(w * sx))
    nh = max(1, int(h * sy))
    scaled = img.resize((nw, nh), Image.BILINEAR)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ox = (w - nw) // 2
    oy = h - nh
    out.paste(scaled, (ox, oy), scaled)
    return out


# ---- flat 2D kawaii backgrounds -------------------------------------------
def _gradient(d, top, bot, y0=0, y1=H):
    for y in range(y0, y1):
        k = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)))


def _floor(d, c1, c2):
    d.rectangle((0, 900, W, H), fill=c1)
    for x in range(0, W, 90):
        d.line([(x, 900), (x - 40, H)], fill=c2, width=4)
    d.rectangle((0, 895, W, 910), fill=INK)


def _fridge(d):
    d.rounded_rectangle((30, 250, 300, 900), 30, fill=(224, 240, 255), outline=INK, width=6)
    d.line([(30, 470), (300, 470)], fill=INK, width=6)
    d.rounded_rectangle((260, 300, 276, 420), 8, fill=(255, 175, 198), outline=INK, width=2)
    d.rounded_rectangle((260, 500, 276, 640), 8, fill=(255, 175, 198), outline=INK, width=2)


def _window(d, night):
    d.rounded_rectangle(
        (420, 170, 660, 440),
        20,
        fill=(56, 62, 128) if night else (165, 230, 255),
        outline=(255, 252, 250),
        width=8,
    )
    d.line([(540, 170), (540, 440)], fill=(255, 252, 250), width=6)
    d.line([(420, 305), (660, 305)], fill=(255, 252, 250), width=6)
    ell(d, (560, 200, 630, 270), CREAM_YELLOW if night else (255, 222, 95), outline=INK, w=3)
    if night:
        for sx, sy in [(450, 210), (500, 260), (470, 380), (600, 350), (640, 400)]:
            draw_sparkle(d, sx, sy, 9, (255, 255, 255))


def build_background(kind):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    if kind in ("night_kitchen", "day_kitchen"):
        night = kind == "night_kitchen"
        if night:
            _gradient(d, (72, 76, 148), (112, 114, 182))
        else:
            _gradient(d, (255, 236, 205), (255, 208, 175))
        _window(d, night)
        _fridge(d)
        _floor(d, (214, 156, 122), (186, 128, 98))
    elif kind == "garden":
        _gradient(d, (152, 224, 255), (226, 250, 255), 0, 900)
        ell(d, (520, 90, 640, 210), (255, 224, 95), outline=INK, w=4)
        for (x, y) in [(80, 150), (300, 230), (430, 110)]:
            for dx, dy, r in [(0, 0, 60), (50, -20, 50), (95, 5, 55), (45, 20, 55)]:
                d.ellipse((x + dx - r, y + dy - r // 2, x + dx + r, y + dy + r // 2), fill=(255, 255, 255))
        d.rounded_rectangle((90, 380, 150, 900), 14, fill=(168, 118, 84), outline=INK, width=4)
        for (x, y, r) in [(120, 340, 110), (50, 400, 80), (190, 410, 80), (120, 280, 70)]:
            ell(d, (x - r, y - r, x + r, y + r), (115, 214, 122), INK, 4)
        d.rectangle((0, 880, W, H), fill=(134, 224, 134))
        for i in range(0, W, 60):
            d.rounded_rectangle((i, 800, i + 22, 905), 8, fill=(255, 250, 245), outline=INK, width=3)
        d.rectangle((0, 830, W, 850), fill=(255, 250, 245), outline=INK, width=3)
        for i in range(30, W, 90):
            ell(d, (i, 1150 + (i % 7) * 8, i + 16, 1166 + (i % 7) * 8), (255, 145, 185), outline=INK, w=2)
    elif kind == "market":
        _gradient(d, (162, 226, 255), (235, 250, 255), 0, 900)
        d.rectangle((0, 880, W, H), fill=(242, 204, 152))
        for i, (x, c) in enumerate([(20, (255, 115, 125)), (260, (110, 210, 130)), (500, (255, 195, 75))]):
            d.rectangle((x + 20, 300, x + 200, 880), fill=(165, 122, 88), outline=INK, width=4)
            for j in range(6):
                d.polygon(
                    [(x + j * 40, 300), (x + j * 40 + 40, 300), (x + j * 40 + 30, 390), (x + j * 40 - 10, 390)],
                    fill=c if j % 2 == 0 else (255, 252, 248),
                    outline=INK,
                )
            d.rounded_rectangle((x, 640, x + 220, 700), 12, fill=(196, 146, 104), outline=INK, width=4)
            for k in range(5):
                col = [(255, 110, 105), (120, 220, 130), (255, 180, 75), (255, 232, 95), (195, 135, 245)][(k + i) % 5]
                ell(d, (x + 15 + k * 40, 600, x + 55 + k * 40, 645), col, INK, 3)
    return img


def fit_text(d, text, max_w, start, min_size=22):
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
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_caption(frame, text, y=1085):
    """Compact, small-font Kannada subtitle box."""
    d = ImageDraw.Draw(frame)
    font = get_font(30)
    lines = wrap(d, text, font, W - 130)
    lh = 44
    total = len(lines) * lh
    y = min(y, H - total - 28)
    max_tw = max((d.textlength(ln, font=font) for ln in lines), default=200)
    box_w = min(W - 64, max_tw + 44)
    bx0 = (W - box_w) / 2
    bx1 = (W + box_w) / 2
    d.rounded_rectangle(
        (bx0, y - 10, bx1, y + total + 2),
        18,
        fill=(24, 20, 36),
        outline=(255, 225, 120),
        width=2,
    )
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=font)
        d.text(
            ((W - tw) / 2, y + i * lh),
            ln,
            font=font,
            fill=(255, 244, 150),
            stroke_width=2,
            stroke_fill=INK,
        )


def draw_title(frame, scene_no, title):
    d = ImageDraw.Draw(frame)
    txt = f"ದೃಶ್ಯ {scene_no}: {title}"
    f = fit_text(d, txt, W - 110, 38, min_size=24)
    tw = d.textlength(txt, font=f)
    d.rounded_rectangle(
        ((W - tw) / 2 - 22, 34, (W + tw) / 2 + 22, 112),
        22,
        fill=(24, 20, 36),
        outline=(255, 175, 205),
        width=3,
    )
    d.text(
        ((W - tw) / 2, 48),
        txt,
        font=f,
        fill=(255, 255, 255),
        stroke_width=2,
        stroke_fill=INK,
    )


def draw_big_banner(frame, scene_no, title):
    d = ImageDraw.Draw(frame)
    d.rounded_rectangle(
        (48, 250, W - 48, 465),
        32,
        fill=(24, 20, 36),
        outline=(255, 225, 120),
        width=5,
    )
    a = f"ದೃಶ್ಯ {scene_no}"
    fa = get_font(62)
    d.text(((W - d.textlength(a, font=fa)) / 2, 272), a, font=fa, fill=(255, 235, 120))
    fb = fit_text(d, title, W - 150, 48, min_size=28)
    d.text(((W - d.textlength(title, font=fb)) / 2, 378), title, font=fb, fill=(255, 255, 255))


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
        print(
            "WARNING: Pillow has no RAQM - Kannada letters may look broken.\n"
            "  Fix: pip install --upgrade pillow   (Linux: sudo apt install libraqm0 libfribidi0)"
        )
    find_font()

    scenes = SCENES[:1] if args.preview else SCENES
    if args.preview:
        scenes = [dict(scenes[0], lines=scenes[0]["lines"][:3])]
    tmp = tempfile.mkdtemp()

    # 1) voices -----------------------------------------------------------
    print("Creating Kannada voices ...")
    flat = []
    for si, sc in enumerate(scenes):
        for li, ln in enumerate(sc["lines"]):
            who, text, pm, bm = ln[:4]
            sfx, when = (ln[4], ln[5]) if len(ln) > 4 else (None, None)
            wav = os.path.join(tmp, f"v{len(flat)}.wav")
            engine = make_voice(text, who, wav, tmp)
            a = read_wav(wav)
            a = a / (np.max(np.abs(a)) or 1) * 0.9
            flat.append(
                dict(
                    scene=si,
                    idx=li,
                    who=who,
                    text=text,
                    pm=pm,
                    bm=bm,
                    sfx=sfx,
                    when=when,
                    audio=a,
                    dur=len(a) / SR,
                )
            )
            print(f"  [{len(flat)}/{sum(len(s['lines']) for s in scenes)}] {engine}", end="\r")
    print()

    # 2) timeline ----------------------------------------------------------
    INTRO, HOLD, OUTRO = 2.0, 0.5, 2.2
    target = 10.0 if args.preview else args.minutes * 60

    def layout(gap):
        t = 0.5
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

    gap = 0.45
    starts, bounds, total = layout(gap)
    if total < target:
        gap += min(2.0, (target - total) / max(1, len(flat)))
        starts, bounds, total = layout(gap)
    total = max(total, target)
    bounds[-1][1] = total
    for L, s in zip(flat, starts):
        L["start"] = s
    print(f"Video length: {total / 60:.2f} min ({total:.0f} s)")

    # 3) audio (bg music + voices + SFX) -----------------------------------
    print("Mixing audio ...")
    track = music_loop(total + 1)
    for L in flat:
        mix_in(track, L["audio"], L["start"], gain=1.05)
        if L["sfx"] and L["sfx"] in SFX:
            at = L["start"] - 0.06 if L["when"] == "start" else L["start"] + L["dur"] + 0.04
            mix_in(track, SFX[L["sfx"]](), at, gain=0.95)
    for b in bounds:
        mix_in(track, sfx_pop(), b[0] + 0.08, gain=0.8)
    track /= max(1.0, float(np.max(np.abs(track))) / 0.95)
    audio_path = os.path.join(tmp, "mix.wav")
    write_wav(audio_path, track)

    def mouth_at(L, tt):
        pos = int((tt - L["start"]) * SR)
        if pos < 0 or pos >= len(L["audio"]):
            return 0.0
        seg = L["audio"][pos : pos + int(SR / FPS)]
        return float(min(1.0, np.sqrt(np.mean(seg ** 2)) * 6)) if len(seg) else 0.0

    # 4) frames -> ffmpeg ----------------------------------------------------
    print("Rendering frames ...")
    bgs = {}
    video_path = os.path.join(tmp, "video.mp4")
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            video_path,
        ],
        stdin=subprocess.PIPE,
    )
    black = Image.new("RGB", (W, H), (24, 20, 36))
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

        n_started = len(started)
        prop = sc.get("prop") if (sc.get("prop") and n_started > sc.get("prop_from", -1)) else None
        cream = bool(sc.get("cream_from") is not None and n_started > sc["cream_from"])

        # snappy kawaii entrance
        slide = max(0.0, 1.0 - (tt - bounds[si][0] - 0.08) / 0.75)
        bounce_back = abs(math.sin(min(1.0, (tt - bounds[si][0]) / 0.8) * math.pi)) * 10 if (tt - bounds[si][0]) < 0.8 else 0
        bunny_x = 280 + int(490 * (slide ** 2))
        panda_x = -30 - int(bounce_back)

        bob = lambda talking, ph: (-int(13 * abs(math.sin(tt * 10.5 + ph))) if talking else int(5 * math.sin(tt * 3.0 + ph)))
        shk = lambda mood, ph: int(11 * math.sin(tt * 44 + ph)) if mood == "shock" else 0
        ear_q = int(round(math.sin(tt * 6.5) * (2 if talk_b or bm == "happy" else 1)))

        panda_raw = sprite(
            "panda",
            round(mp * 4),
            pm,
            blink,
            prop,
            cream,
            1,
            1 if (pm in ("happy", "angry") and talk_p) else 0,
            0,
        )
        bunny_raw = sprite(
            "bunny",
            round(mb * 4),
            bm,
            blink,
            None,
            False,
            -1,
            1 if (bm in ("angry", "happy") and talk_b) else 0,
            ear_q,
        )

        panda = apply_squash_stretch(panda_raw, tt * (10.5 if talk_p else 3.0), 0.075 if talk_p else 0.03)
        bunny = apply_squash_stretch(bunny_raw, tt * (10.5 if talk_b else 3.0) + 1.5, 0.075 if talk_b else 0.03)

        frame.paste(panda, (panda_x + shk(pm, 0), 385 + bob(talk_p, 0)), panda)
        frame.paste(bunny, (bunny_x + shk(bm, 1), 395 + bob(talk_b, 1.7)), bunny)

        if sc.get("shared") and n_started > sc.get("shared_from", 0):
            draw_prop(ImageDraw.Draw(frame), sc["shared"], 360, 985, 0.62)

        draw_title(frame, si + 1, sc["title"])
        if tt - bounds[si][0] < INTRO:
            draw_big_banner(frame, si + 1, sc["title"])
        if active:
            draw_caption(frame, active["text"])

        f = min((tt - bounds[si][0]) / 0.3, (bounds[si][1] - tt) / 0.3, 1.0)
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
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            video_path,
            "-i",
            audio_path,
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            args.out,
        ],
        check=True,
    )
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Done -> {args.out}")


if __name__ == "__main__":
    main()