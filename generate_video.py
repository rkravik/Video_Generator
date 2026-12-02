import base64
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

OUTPUT_VIDEO = "Player_Spotlight_Ep1_Virat.mp4"
CACHE_DIR = Path("cache_images")
WIDTH, HEIGHT = 720, 1280
FPS = 30

# Total duration = 210.0s (3 minutes 30 seconds)
# Uses ONLY the URLs in each slide's "image_urls" list.
# Supported image_pos values:
#   "top-left", "top-right", "center", "bottom-left", "bottom-right", "bottom-center"
# Supported image_fit values:
#   "contain" (fits whole image without cropping) or "cover" (fills frame)
SLIDES = [
    {
        "type": "intro",
        "duration": 15.0,
        "bg": "#1a0404",
        "rays": True,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "top-right",
        "image_urls": [
            "https://encrypted-tbn1.gstatic.com/images?q=tbn:ANd9GcQY2RjeSpec0NJyq4Xlnsw8A9kTCtfHXIu41qDUbR3DCQofRs804fc_cNUmF5M",
        ],
        "title_top": "RCB",
        "title_main": "KING KOHLI",
        "subtitle": "ಒಬ್ಬ player, ಲಕ್ಷ fans!",
        "badge": "PLAYER SPOTLIGHT • EPISODE 01 ❤️💛",
    },
    {
        "type": "item",
        "num": 1,
        "duration": 25.0,
        "bg": "#12071a",
        "rays": False,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "top-left",
        "image_urls": [
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcToJRg7ZHPM-yRhWfdhwhas9IcXemnV4WCZsr7oKqG0dUseCdOjNT-0i_k&s=10",
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTHPUhiEvd7qDD0JTbsKKJGZQmH-u8vU3qBTNywXw_0_xM4R5XOGFFalhY&s=10",
        ],
        "year": "CHAPTER 1 • 2008",
        "headline": "ಬೆಂಗಳೂರಿಗೆ ಬಂದ ಯುವ ಸಿಂಹ",
        "big_stat": "2008",
        "stat_label": "U-19 ವಿಶ್ವಕಪ್ ವಿಜೇತ ನಾಯಕನ ಎಂಟ್ರಿ",
        "details": [
            "19 ವರ್ಷದ ಯುವ ಆಟಗಾರನಾಗಿ RCB ತಂಡಕ್ಕೆ ಸೇರ್ಪಡೆ",
            "ಆರಂಭಿಕ ಸೀಸನ್‌ನಲ್ಲಿ ಕೇವಲ 165 ರನ್",
            "ಆದರೆ ಆತನ ಕಣ್ಣಲ್ಲಿತ್ತು ಜಗತ್ತನ್ನೇ ಗೆಲ್ಲುವ ಕಿಚ್ಚು!",
        ],
    },
    {
        "type": "item",
        "num": 2,
        "duration": 25.0,
        "bg": "#051911",
        "rays": False,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "top-right",
        "image_urls": [
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRhlAE4c3xP2iTUgCZHLF46Hd7Z70H_twAytm3U2FVR2R1ov7frtiI7INc&s=10",
            "https://encrypted-tbn2.gstatic.com/images?q=tbn:ANd9GcSlGATIJkDMrYerxMsJxFLoO7KeltNCv2RMjVuYhUKPe3qeIDmH",
        ],
        "year": "CHAPTER 2 • LOYALTY",
        "headline": "ಒಂದೇ ತಂಡ, ಅಚಲ ನಿಯತ್ತು!",
        "big_stat": "19",
        "stat_label": "ಸೀಸನ್‌ಗಳು • ಒಂದೇ ಜೆರ್ಸಿ #18",
        "details": [
            "IPL ಇತಿಹಾಸದಲ್ಲಿ ಒಂದೇ ತಂಡಕ್ಕೆ 19 ಸೀಸನ್ ಆಡಿದ ಏಕೈಕ ಆಟಗಾರ",
            "ಗೆದ್ದಾಗಲೂ, ಸೋತಾಗಲೂ RCB ಬಿಡದ ರಾಜ",
            "ಬೆಂಗಳೂರಿನ ದತ್ತುಪುತ್ರ ವಿರಾಟ್ ಕೊಹ್ಲಿ!",
        ],
    },
    {
        "type": "item",
        "num": 3,
        "duration": 25.0,
        "bg": "#06141a",
        "rays": False,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "center",
        "image_urls": [
            "https://www.royalchallengers.com/PRRCB01/public/styles/1061x767_landscape/public/2020-05/3588749423001_4899940112001_virat100_2.jpg?h=3dbad689&itok=2DU8a2sZ",
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQN9keziF5g0Wd2lPQn6Df27NAdEXfDflXYi1NX5effyxPVgcxu95wbyVI&s=10",
        ],
        "year": "CHAPTER 3 • RUN MACHINE",
        "headline": "IPL ರನ್ ಸಾಮ್ರಾಟ",
        "big_stat": "9,336",
        "stat_label": "283 ಪಂದ್ಯಗಳು • 40.42 ಸರಾಸರಿ",
        "details": [
            "IPL ಇತಿಹಾಸದ ಅತಿ ಹೆಚ್ಚು ರನ್ ಸರದಾರ",
            "844 ಬೌಂಡರಿಗಳು ಮತ್ತು 316 ಭರ್ಜರಿ ಸಿಕ್ಸರ್‌ಗಳು",
            "ಪ್ರತಿ ಮೈಲಿಗಲ್ಲಲ್ಲೂ ಕಿಂಗ್ ಕೊಹ್ಲಿ ಹೆಸರು ಅಜರಾಮರ!",
        ],
    },
    {
        "type": "item",
        "num": 4,
        "duration": 25.0,
        "bg": "#1f0505",
        "rays": True,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "bottom-right",
        "image_urls": [
            "https://i.redd.it/q7dcav2vwx8g1.jpg",
            "https://encrypted-tbn2.gstatic.com/images?q=tbn:ANd9GcSlGATIJkDMrYerxMsJxFLoO7KeltNCv2RMjVuYhUKPe3qeIDmH",
        ],
        "year": "CHAPTER 4 • PEAK 2016",
        "headline": "ಮರೆಯಲಾಗದ 2016 ಸೀಸನ್",
        "big_stat": "973",
        "stat_label": "ಒಂದೇ ಸೀಸನ್‌ನಲ್ಲಿ 4 ಶತಕ & 7 ಅರ್ಧಶತಕ!",
        "details": [
            "ಕೈಗೆ 9 ಹೊಲಿಗೆ ಬಿದ್ದರೂ 113 ರನ್ ಸಿಡಿಸಿದ ಛಲ",
            "81.08 ಸರಾಸರಿ ಮತ್ತು 152.03 ಸ್ಟ್ರೈಕ್ ರೇಟ್",
            "ಇಂದಿಗೂ ಯಾರಿಂದಲೂ ಮುರಿಯಲಾಗದ ವಿಶ್ವದಾಖಲೆ!",
        ],
    },
    {
        "type": "item",
        "num": 5,
        "duration": 25.0,
        "bg": "#1c0a04",
        "rays": True,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "bottom-left",
        "image_urls": [
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQWt3ogtNPicdDPtTsbcHQlAqZ0Cf9lqbG5M-nsVCGOW3NCK3HHvgb-las&s=10",
            "https://encrypted-tbn3.gstatic.com/images?q=tbn:ANd9GcRpQ9LJ97PGHpMwrXCKFZ7Av7SOGTCGol5XMuwXTYIkl4qzUv3kKS4lbxbWon0",
        ],
        "year": "CHAPTER 5 • CHASE MASTER",
        "headline": "ಒತ್ತಡದಲ್ಲೂ ಅಬ್ಬರಿಸುವ ಕಿಂಗ್",
        "big_stat": "9",
        "stat_label": "IPL ಶತಕಗಳು • 68 ಅರ್ಧಶತಕಗಳು",
        "details": [
            "2023, 2024, 2025, 2026 - ಸತತ 4 ಸೀಸನ್ 600+ ರನ್",
            "2024 ರಲ್ಲಿ 741 ರನ್‌ಗಳೊಂದಿಗೆ 2ನೇ Orange Cap",
            "ಚೇಸಿಂಗ್ ಅಂದ್ರೆ ವಿರಾಟ್ ಕೊಹ್ಲಿ, ವಿರಾಟ್ ಅಂದ್ರೆ ಭರವಸೆ!",
        ],
    },
    {
        "type": "item",
        "num": 6,
        "duration": 25.0,
        "bg": "#1a040c",
        "rays": False,
        "confetti": False,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "bottom-center",
        "image_urls": [
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTaKZhLX3wUT-QSs2hgi6Z1KgJxUb4mvxXZn8M1synWCqGI1ILSI4-qtG0&s=10",
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQS0dlW67Le3Pai882asp3yd_bDEXWwRV_U64bjkbYd3UK9kIP86c3PcMA&s=10",
        ],
        "year": "CHAPTER 6 • THE CRAZE",
        "headline": "ಒಬ್ಬ player, ಲಕ್ಷ fans!",
        "big_stat": "125+ dB",
        "stat_label": "ಚಿನ್ನಸ್ವಾಮಿಯಲ್ಲಿ ಮುಗಿಲು ಮುಟ್ಟುವ 'ಕೊಹ್ಲಿ... ಕೊಹ್ಲಿ...'",
        "details": [
            "ಬ್ಯಾಟ್ ಹಿಡಿದು ಮೈದಾನಕ್ಕೆ ಕಾಲಿಟ್ಟರೆ ಸಾಕು ಸ್ಟೇಡಿಯಂ ನಡುಗುತ್ತೆ",
            "ಭಾರತದ ಯಾವ ಮೂಲೆಗೆ ಹೋದರೂ RCB ಜೆರ್ಸಿಗಳ ಅಲೆ",
            "ಕೋಟ್ಯಂತರ ಅಭಿಮಾನಿಗಳ ಎಮೋಷನ್ ವಿರಾಟ್ ಕೊಹ್ಲಿ!",
        ],
    },
    {
        "type": "item",
        "num": 7,
        "duration": 25.0,
        "bg": "#211204",
        "rays": True,
        "confetti": True,
        "trophy": True,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "top-left",
        "image_urls": [
            "https://images.mykhel.com/kn/img/2025/06/rcbprizedp-1748986782.jpg",
            "https://sgttimes.com/wp-content/uploads/2025/06/GsiuE5BasAMz67J.jpeg",
        ],
        "year": "CHAPTER 7 • CHAMPIONS",
        "headline": "ಕನಸು ನನಸಾದ ಕ್ಷಣ!",
        "big_stat": "2X",
        "stat_label": "2025 & 2026 IPL ಚಾಂಪಿಯನ್!",
        "details": [
            "18 ವರ್ಷಗಳ ಕಾಯುವಿಕೆಗೆ ಸಿಕ್ಕ ಐತಿಹಾಸಿಕ ಗೆಲುವು",
            "2026 ಫೈನಲ್‌ನಲ್ಲಿ 75* (42) ಅಜೇಯ ಮ್ಯಾಚ್-ವಿನ್ನಿಂಗ್ ಆಟ",
            "ಸತತ ಎರಡು ಟ್ರೋಫಿ ಗೆದ್ದಾಗ ಸಂಭ್ರಮಿಸಿದ ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್!",
        ],
    },
    {
        "type": "outro",
        "duration": 20.0,
        "bg": "#1a0404",
        "rays": True,
        "confetti": True,
        "use_image": True,
        "image_fit": "contain",
        "image_pos": "bottom-right",
        "image_urls": [
            "https://encrypted-tbn1.gstatic.com/images?q=tbn:ANd9GcQY2RjeSpec0NJyq4Xlnsw8A9kTCtfHXIu41qDUbR3DCQofRs804fc_cNUmF5M",
            "https://wallpapers.ipl.com/files/preview/961x1666/465891783558677wvr1pbal0qh7vmrfe120jgvnaoxpnzk8uynrqkm7oxusz5lcfwtncpj9aukbnjc0sbl8pwphmrr1gea8dkqsm3pjzqemjhftgvbw.jpg",
        ],
        "question": "Episode 02 ಯಾವ RCB ಆಟಗಾರನ ಮೇಲೆ ಬೇಕು?",
        "cta": "Comment ಮಾಡಿ • Like ಮಾಡಿ • Share ಮಾಡಿ",
        "chant": "ಒಬ್ಬ player, ಲಕ್ಷ fans! KING KOHLI 👑",
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}


def _detect_mime(raw: bytes, content_type: str = "") -> str:
    ct = content_type.split(";")[0].strip().lower()
    if ct in ("image/jpeg", "image/jpg"):
        return "image/jpeg"
    if ct in ("image/png", "image/webp", "image/gif"):
        return ct
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    return "image/jpeg"


def _bytes_to_data_uri(raw: bytes, mime: str) -> str:
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def load_slide_image_data_uri(image_urls: list[str]) -> str:
    """Downloads the first working URL from the slide's image_urls list, with caching."""
    if not image_urls:
        return ""

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    for url in image_urls:
        if not url or not url.strip():
            continue
        url = url.strip()
        key = hashlib.md5(url.encode("utf-8")).hexdigest()
        cached_bin = CACHE_DIR / f"{key}.bin"
        cached_mime = CACHE_DIR / f"{key}.mime"

        if cached_bin.exists() and cached_bin.stat().st_size > 1_000:
            mime = cached_mime.read_text(encoding="utf-8").strip() if cached_mime.exists() else "image/jpeg"
            print(f"Using cached image for URL: {url[:70]}...")
            return _bytes_to_data_uri(cached_bin.read_bytes(), mime)

        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
                ct = resp.headers.get("Content-Type", "")

            if len(raw) < 1_000:
                print(f"Skipping small/empty response from: {url[:70]}...")
                continue

            mime = _detect_mime(raw, ct)
            cached_bin.write_bytes(raw)
            cached_mime.write_text(mime, encoding="utf-8")
            print(f"Downloaded image ({len(raw)//1024} KB) from: {url[:70]}...")
            return _bytes_to_data_uri(raw, mime)
        except Exception as e:
            print(f"Failed URL ({url[:70]}...): {e}")

    return ""


HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 720px; height: 1280px; overflow: hidden;
    font-family: 'Nirmala UI', 'Noto Sans Kannada', 'Segoe UI', sans-serif;
    color: #fff; background: #111; position: relative;
  }
  .bg-photo {
    position: absolute; inset: 0; width: 720px; height: 1280px;
    object-fit: cover; z-index: 0; opacity: 0.22;
    filter: blur(4px) contrast(1.1) saturate(1.15);
  }
  canvas { position: absolute; inset: 0; width: 720px; height: 1280px; z-index: 1; }
  .ui {
    position: relative; z-index: 2; width: 100%; height: 100%;
    display: flex; flex-direction: column; padding: 44px 36px;
  }
  .placed-box {
    width: 340px; height: 240px;
    border-radius: 22px;
    border: 3px solid rgba(255, 202, 58, 0.85);
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.65);
    background: rgba(10, 10, 14, 0.78);
    overflow: hidden;
    display: flex; align-items: center; justify-content: center;
    margin: 10px 0 14px;
    flex-shrink: 0;
  }
  .placed-box img {
    width: 100%; height: 100%;
    transition: none;
  }
  .pos-top-left      { align-self: flex-start; text-align: left; }
  .pos-top-right     { align-self: flex-end;   text-align: right; }
  .pos-center        { align-self: center;     text-align: center; width: 520px; height: 260px; }
  .pos-bottom-left   { align-self: flex-start; text-align: left;   order: 20; margin-top: 14px; }
  .pos-bottom-right  { align-self: flex-end;   text-align: right;  order: 20; margin-top: 14px; }
  .pos-bottom-center { align-self: center;     text-align: center; order: 20; margin-top: 14px; width: 520px; height: 240px; }

  .text-left   { align-items: flex-start; text-align: left; }
  .text-right  { align-items: flex-end;   text-align: right; }
  .text-center { align-items: center;     text-align: center; }

  .gold { color: #ffca3a; text-shadow: 0 0 28px rgba(255, 190, 40, 0.65); }
  .pills { display: flex; gap: 12px; margin-bottom: 16px; justify-content: center; width: 100%; }
  .pill {
    width: 40px; height: 40px; border-radius: 50%;
    border: 2px solid rgba(255,255,255,0.35);
    display: flex; align-items: center; justify-content: center;
    font-size: 17px; font-weight: 700; color: rgba(255,255,255,0.5);
    background: rgba(0,0,0,0.45);
  }
  .pill.done { background: #c92a2a; border-color: #ff6b6b; color: #fff; }
  .pill.active { background: #ffca3a; border-color: #ffe066; color: #111; transform: scale(1.12); }
  .year-pill {
    border: 2px solid #ffca3a; border-radius: 40px; padding: 6px 28px;
    font-size: 24px; font-weight: 700; color: #ffca3a;
    background: rgba(0,0,0,0.55); margin-bottom: 12px; display: inline-block;
  }
  .headline { font-size: 40px; font-weight: 800; margin-bottom: 10px; text-shadow: 0 4px 16px #000; }
  .big-stat { font-size: 112px; font-weight: 900; line-height: 1; margin: 6px 0 10px; }
  .stat-label { font-size: 29px; font-weight: 700; margin-bottom: 14px; text-shadow: 0 3px 12px #000; }
  .detail {
    font-size: 24px; color: #f8f9fa; margin: 5px 0; line-height: 1.35;
    background: rgba(0,0,0,0.5); padding: 6px 18px; border-radius: 14px;
    max-width: 100%;
  }
  .intro-rcb { font-size: 120px; font-weight: 900; letter-spacing: 6px; line-height: 1; }
  .intro-top { font-size: 62px; font-weight: 900; margin: 8px 0 18px; letter-spacing: 3px; }
  .intro-sub { font-size: 42px; font-weight: 800; margin-bottom: 32px; }
  .intro-badge {
    border: 2px solid #ffca3a; border-radius: 50px; padding: 14px 28px;
    font-size: 24px; color: #ffe066; background: rgba(0,0,0,0.6); display: inline-block;
  }
  .bubble {
    background: #f8f0e3; color: #3b2f2f; border-radius: 45px;
    padding: 18px 70px; font-size: 46px; font-weight: 900; margin: 22px 0;
    box-shadow: 0 12px 35px rgba(0,0,0,0.5); display: inline-block;
  }
  .progress-bar {
    position: absolute; bottom: 0; left: 0; height: 10px;
    background: #ffca3a; z-index: 5;
  }
</style>
</head>
<body>
<img id="bgPhoto" class="bg-photo" src="" />
<canvas id="bgCanvas" width="720" height="1280"></canvas>
<div class="ui" id="ui"></div>
<div class="progress-bar" id="pbar"></div>

<script>
const SLIDES = __SLIDES_JSON__;
const TOTAL_DURATION = SLIDES.reduce((acc, s) => acc + s.duration, 0);
const bgPhoto = document.getElementById('bgPhoto');
const canvas = document.getElementById('bgCanvas');
const ctx = canvas.getContext('2d');
const ui = document.getElementById('ui');
const pbar = document.getElementById('pbar');

const particles = Array.from({length: 70}, (_, i) => ({
  x: (i * 97) % 720,
  y: (i * 173) % 1280,
  w: 8 + (i % 8),
  h: 5 + (i % 5),
  speed: 140 + (i % 5) * 45,
  color: ['#ffca3a', '#ff4d4d', '#ffffff', '#ffa94d'][i % 4]
}));

function getPosClass(pos) {
  const allowed = [
    'top-left', 'top-right', 'center',
    'bottom-left', 'bottom-right', 'bottom-center'
  ];
  return 'pos-' + (allowed.includes(pos) ? pos : 'center');
}

function getTextAlignClass(pos) {
  if (!pos) return 'text-center';
  if (pos.endsWith('left')) return 'text-left';
  if (pos.endsWith('right')) return 'text-right';
  return 'text-center';
}

window.renderAtTime = function(t) {
  let elapsed = 0, slide = SLIDES[SLIDES.length - 1], localT = 0;
  for (const s of SLIDES) {
    if (t < elapsed + s.duration) {
      slide = s; localT = t - elapsed; break;
    }
    elapsed += s.duration;
  }

  const zoom = 1.0 + (localT / slide.duration) * 0.08;
  const hasPhoto = Boolean(slide.use_image && slide.image_data);
  const fitMode = slide.image_fit === 'cover' ? 'cover' : 'contain';
  const posName = slide.image_pos || 'center';
  const posClass = getPosClass(posName);
  const alignClass = getTextAlignClass(posName);

  if (hasPhoto) {
    bgPhoto.style.display = 'block';
    bgPhoto.src = slide.image_data;
    bgPhoto.style.transform = `scale(${zoom.toFixed(4)})`;
  } else {
    bgPhoto.style.display = 'none';
  }

  ctx.clearRect(0, 0, 720, 1280);
  ctx.fillStyle = hasPhoto ? slide.bg + 'cc' : slide.bg;
  ctx.fillRect(0, 0, 720, 1280);

  if (slide.rays) {
    ctx.save();
    ctx.translate(360, 640);
    ctx.rotate(t * 0.18);
    const numRays = 24;
    for (let i = 0; i < numRays; i++) {
      ctx.rotate((Math.PI * 2) / numRays);
      ctx.fillStyle = i % 2 === 0 ? 'rgba(255, 180, 50, 0.08)' : 'rgba(0, 0, 0, 0.16)';
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(-45, -1000);
      ctx.lineTo(45, -1000);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  if (slide.confetti) {
    for (const p of particles) {
      const py = (p.y + t * p.speed) % 1280;
      const px = p.x + Math.sin(t * 2 + p.y) * 18;
      ctx.fillStyle = p.color;
      ctx.fillRect(px, py, p.w, p.h);
    }
  }

  pbar.style.width = `${Math.min(100, (t / TOTAL_DURATION) * 100)}%`;

  const fade = (start, dur = 0.45) => Math.min(1, Math.max(0, (localT - start) / dur));
  const pop = (start) => 0.85 + 0.15 * fade(start, 0.35);

  const imgBoxHtml = hasPhoto
    ? `<div class="placed-box ${posClass}" style="opacity:${fade(0.35)}; transform:scale(${pop(0.35)})"><img src="${slide.image_data}" style="object-fit:${fitMode}; transform:scale(${zoom.toFixed(3)})"/></div>`
    : '';

  ui.className = `ui ${alignClass}`;

  if (slide.type === 'intro') {
    ui.innerHTML = `
      ${imgBoxHtml}
      <div class="intro-rcb gold" style="opacity:${fade(0.25)}; transform:scale(${pop(0.25)})">${slide.title_top}</div>
      <div class="intro-top" style="opacity:${fade(0.65)}">${slide.title_main}</div>
      <div class="intro-sub" style="opacity:${fade(1.2)}">${slide.subtitle}</div>
      <div class="intro-badge" style="opacity:${fade(1.8)}">${slide.badge}</div>
    `;
  } else if (slide.type === 'item') {
    const pillsHtml = [1,2,3,4,5,6,7].map(n => {
      const cls = n > slide.num ? 'done' : (n === slide.num ? 'active' : '');
      return `<div class="pill ${cls}">${n}</div>`;
    }).join('');

    const detailsHtml = slide.details.map((d, i) =>
      `<div class="detail" style="opacity:${fade(2.4 + i * 0.35)}">${d}</div>`
    ).join('');

    ui.innerHTML = `
      <div class="pills">${pillsHtml}</div>
      <div class="year-pill" style="opacity:${fade(0.2)}">${slide.year}</div>
      <div class="headline" style="opacity:${fade(0.4)}">${slide.headline}</div>
      ${imgBoxHtml}
      <div class="big-stat gold" style="opacity:${fade(1.2)}; transform:scale(${pop(1.2)})">${slide.big_stat}</div>
      <div class="stat-label" style="opacity:${fade(1.7)}">${slide.stat_label}</div>
      ${detailsHtml}
    `;
  } else if (slide.type === 'outro') {
    ui.innerHTML = `
      ${imgBoxHtml}
      <div class="headline" style="font-size:42px; opacity:${fade(0.3)}">${slide.question}</div>
      <div class="bubble" style="opacity:${fade(0.8)}; transform:scale(${pop(0.8)})">• • •</div>
      <div class="detail" style="font-size:28px; margin-bottom:28px; opacity:${fade(1.4)}">${slide.cta}</div>
      <div class="headline gold" style="font-size:44px; opacity:${fade(2.0)}">${slide.chant}</div>
    `;
  }
};
</script>
</body>
</html>
"""


def build_video():
    print("Loading slide images strictly from each slide's image_urls...")
    for s in SLIDES:
        if s.get("use_image", True):
            s["image_data"] = load_slide_image_data_uri(s.get("image_urls", []))
        else:
            s["image_data"] = ""

    total_duration = sum(s["duration"] for s in SLIDES)
    total_frames = int(total_duration * FPS)
    html_content = HTML_TEMPLATE.replace("__SLIDES_JSON__", json.dumps(SLIDES, ensure_ascii=False))

    html_path = Path("temp_reel.html").resolve()
    html_path.write_text(html_content, encoding="utf-8")

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", str(FPS),
        "-i", "pipe:0",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        OUTPUT_VIDEO,
    ]

    print(f"Rendering {total_frames} frames ({total_duration}s @ {FPS}fps)...")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            page.goto(html_path.as_uri())

            for frame in range(total_frames):
                t = frame / FPS
                page.evaluate(f"window.renderAtTime({t:.4f})")
                png_bytes = page.screenshot(type="png")
                proc.stdin.write(png_bytes)

                if frame % (FPS * 5) == 0:
                    print(f"Progress: {t:.0f}s / {total_duration:.0f}s")

            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait()
        if html_path.exists():
            html_path.unlink()

    print(f"Done! Saved 3m30s video to: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    build_video()