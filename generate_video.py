import base64
import hashlib
import json
import os
import ssl
import subprocess
import urllib.parse
import urllib.request
import certifi
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

OUTPUT_VIDEO = "Player_Spotlight_Ep2_ABD.mp4"
WIDTH, HEIGHT = 720, 1280
FPS = 30

# Total duration = 210.0s (3 minutes 30 seconds)
# Distinct Midnight-Cyan-Gold "Mr. 360 Alien HUD" theme (zero overlap with Ep 01's sunburst/confetti style)
SLIDES = [
    {
        "type": "intro",
        "duration": 15.0,
        "bg_top": "#03071e",
        "bg_bot": "#0b132b",
        "accent": "#00f5d4",
        "radar": True,
        "sparks": True,
        "image_queries": ["AB de Villiers batting", "AB de Villiers cricket"],
        "must_match": ["de villiers", "villiers"],
        "title_top": "MR. 360°",
        "title_main": "AB DE VILLIERS",
        "subtitle": "ಒಬ್ಬ player, ಲಕ್ಷ fans!",
        "badge": "PLAYER SPOTLIGHT • EPISODE 02 👽⚡",
    },
    {
        "type": "item",
        "num": 1,
        "duration": 25.0,
        "bg_top": "#070b19",
        "bg_bot": "#141e30",
        "accent": "#00f5d4",
        "radar": True,
        "sparks": False,
        "image_queries": ["AB de Villiers South Africa", "AB de Villiers ODI", "AB de Villiers"],
        "must_match": ["de villiers", "villiers"],
        "year": "STAGE 01 // 2011 ARRIVAL",
        "headline": "ಬೆಂಗಳೂರಿಗೆ ಬಂದ ಸೂಪರ್‌ಮ್ಯಾನ್",
        "big_stat": "2011",
        "stat_label": "RCB ತಂಡಕ್ಕೆ ಎಬಿ ಡಿವಿಲಿಯರ್ಸ್ ಎಂಟ್ರಿ",
        "details": [
            "11 ಸೀಸನ್‌ಗಳ ಕಾಲ RCB ಬ್ಯಾಟಿಂಗ್ ಬೆನ್ನೆಲುಬು",
            "ಸೌತ್ ಆಫ್ರಿಕಾದಿಂದ ಬಂದು ಕನ್ನಡಿಗರ ಹೃದಯ ಗೆದ್ದ ಆಟಗಾರ",
            "ಚಿನ್ನಸ್ವಾಮಿ ಅಂಗಳದ ಪ್ರೀತಿಯ ಎಬಿಡಿ!",
        ],
    },
    {
        "type": "item",
        "num": 2,
        "duration": 25.0,
        "bg_top": "#031926",
        "bg_bot": "#0b3954",
        "accent": "#38bdf8",
        "radar": True,
        "sparks": True,
        "image_queries": ["AB de Villiers batting", "AB de Villiers shot", "AB de Villiers sweep"],
        "must_match": ["de villiers", "villiers"],
        "year": "STAGE 02 // 360° PHYSICS",
        "headline": "ಮೈದಾನದ ಮೂಲೆ ಮೂಲೆಗೂ ಸಿಕ್ಸರ್!",
        "big_stat": "360°",
        "stat_label": "ಭೌತಶಾಸ್ತ್ರದ ನಿಯಮಗಳನ್ನೇ ಮೀರಿದ ಬ್ಯಾಟಿಂಗ್",
        "details": [
            "ಸ್ಕೂಪ್, ರಿವರ್ಸ್ ಸ್ವೀಪ್, ಸ್ವಿಚ್-ಹಿಟ್ - ಎಲ್ಲವೂ ಸಲೀಸು",
            "ಬೌಲರ್‌ಗಳಿಗೆ ಫೀಲ್ಡ್ ಸೆಟ್ ಮಾಡುವುದೇ ಅಸಾಧ್ಯ",
            "ಕ್ರಿಕೆಟ್ ಜಗತ್ತು ಕಂಡ ಅತ್ಯಂತ ಅಪಾಯಕಾರಿ ಬ್ಯಾಟ್ಸ್‌ಮನ್!",
        ],
    },
    {
        "type": "item",
        "num": 3,
        "duration": 25.0,
        "bg_top": "#090d16",
        "bg_bot": "#1b263b",
        "accent": "#ffbe0b",
        "radar": False,
        "sparks": True,
        "image_queries": ["AB de Villiers portrait", "AB de Villiers Test", "AB de Villiers"],
        "must_match": ["de villiers", "villiers"],
        "year": "STAGE 03 // IPL DOMINANCE",
        "headline": "IPL ಇತಿಹಾಸದ ದಿಗ್ಗಜ",
        "big_stat": "5,162",
        "stat_label": "184 ಪಂದ್ಯಗಳು • 151.69 ಸ್ಟ್ರೈಕ್ ರೇಟ್",
        "details": [
            "RCB ಪರ 156 ಪಂದ್ಯಗಳಲ್ಲಿ 4,491 ರನ್‌ಗಳ ಅಬ್ಬರ",
            "3 ಭರ್ಜರಿ ಶತಕಗಳು ಮತ್ತು 40 ಅರ್ಧಶತಕಗಳು",
            "413 ಬೌಂಡರಿಗಳು ಮತ್ತು 251 ಆಕಾಶದೆತ್ತರದ ಸಿಕ್ಸರ್‌ಗಳು!",
        ],
    },
    {
        "type": "item",
        "num": 4,
        "duration": 25.0,
        "bg_top": "#12061f",
        "bg_bot": "#240b36",
        "accent": "#f72585",
        "radar": True,
        "sparks": True,
        "image_queries": ["AB de Villiers Virat Kohli", "AB de Villiers batting", "Virat Kohli batting"],
        "must_match": ["de villiers", "villiers", "virat", "kohli"],
        "year": "STAGE 04 // UNBREAKABLE BOND",
        "headline": "ವಿರಾಟ್ - ಎಬಿಡಿ ಜೋಡಿ",
        "big_stat": "229",
        "stat_label": "IPL ಇತಿಹಾಸದ ಅತಿ ದೊಡ್ಡ ಜೊತೆಯಾಟ!",
        "details": [
            "2016 ರಲ್ಲಿ ಗುಜರಾತ್ ಲಯನ್ಸ್ ವಿರುದ್ಧ ಇಬ್ಬರ ಶತಕದ ಅಬ್ಬರ",
            "ಎಬಿಡಿ ಕೇವಲ 52 ಎಸೆತಗಳಲ್ಲಿ ಅಜೇಯ 129* ರನ್",
            "ಕ್ರಿಕೆಟ್ ಲೋಕದ ಅತ್ಯಂತ ಪ್ರೀತಿಯ ಗೆಳೆತನ!",
        ],
    },
    {
        "type": "item",
        "num": 5,
        "duration": 25.0,
        "bg_top": "#041b15",
        "bg_bot": "#0c3b2e",
        "accent": "#00f5d4",
        "radar": False,
        "sparks": True,
        "image_queries": ["AB de Villiers century", "AB de Villiers celebration", "AB de Villiers 2015"],
        "must_match": ["de villiers", "villiers"],
        "year": "STAGE 05 // SIGNATURE KNOCK",
        "headline": "ಅಜೇಯ 133* ರನ್‌ಗಳ ಸಿಡಿಲು",
        "big_stat": "133*",
        "stat_label": "ಕೇವಲ 59 ಎಸೆತಗಳಲ್ಲಿ ಮುಂಬೈ ವಿರುದ್ಧ ಅಬ್ಬರ",
        "details": [
            "2015 ರಲ್ಲಿ ವಾಂಖೆಡೆ ಸ್ಟೇಡಿಯಂನಲ್ಲಿ 19 ಬೌಂಡರಿ & 4 ಸಿಕ್ಸರ್",
            "2016 ಕ್ವಾಲಿಫೈಯರ್-1 ರಲ್ಲಿ 79* ರನ್ ಗಳಿಸಿ ಫೈನಲ್‌ಗೆ ಎಂಟ್ರಿ",
            "ಸೋಲುವ ಪಂದ್ಯಗಳನ್ನೂ ಏಕಾಂಗಿಯಾಗಿ ಗೆಲ್ಲಿಸಿದ ವೀರ!",
        ],
    },
    {
        "type": "item",
        "num": 6,
        "duration": 25.0,
        "bg_top": "#051024",
        "bg_bot": "#0f284e",
        "accent": "#38bdf8",
        "radar": True,
        "sparks": False,
        "image_queries": ["AB de Villiers fielding", "AB de Villiers wicketkeeper", "AB de Villiers catch"],
        "must_match": ["de villiers", "villiers"],
        "year": "STAGE 06 // SUPERMAN",
        "headline": "ಗಾಳಿಯಲ್ಲಿ ಹಾರುವ ಸೂಪರ್‌ಮ್ಯಾನ್",
        "big_stat": "118",
        "stat_label": "IPL ಕ್ಯಾಚ್‌ಗಳು • ಅಸಾಧ್ಯ ಫೀಲ್ಡಿಂಗ್",
        "details": [
            "2018 ರಲ್ಲಿ ಬೌಂಡರಿ ಲೈನ್ ಬಳಿ ಹಿಡಿದ ಆ 'ಸ್ಪೈಡರ್-ಮ್ಯಾನ್' ಕ್ಯಾಚ್",
            "ಬ್ಯಾಟಿಂಗ್, ಕೀಪಿಂಗ್, ಫೀಲ್ಡಿಂಗ್ - ಎಲ್ಲದರಲ್ಲೂ ನಂಬರ್ 1",
            "ಕ್ರಿಕೆಟ್ ಮೈದಾನದ ನಿಜವಾದ ಸೂಪರ್ ಹೀರೋ!",
        ],
    },
    {
        "type": "item",
        "num": 7,
        "duration": 25.0,
        "bg_top": "#160d02",
        "bg_bot": "#2c1a04",
        "accent": "#ffbe0b",
        "radar": True,
        "sparks": True,
        "image_queries": ["M. Chinnaswamy Stadium", "Chinnaswamy Stadium Bangalore", "AB de Villiers"],
        "must_match": ["chinnaswamy", "de villiers", "villiers"],
        "year": "STAGE 07 // HALL OF FAME",
        "headline": "ಶಾಶ್ವತ ನೆನಪು • Hall of Fame",
        "big_stat": "#17",
        "stat_label": "RCB ಹಾಲ್ ಆಫ್ ಫೇಮ್ ಗೌರವ!",
        "details": [
            "ಕನ್ನಡಿಗರ ಪ್ರೀತಿಗೆ ಕನ್ನಡದಲ್ಲೇ ಧನ್ಯವಾದ ಹೇಳಿದ ಎಬಿಡಿ",
            "ನಿವೃತ್ತಿಯ ನಂತರವೂ ಕಡಿಮೆಯಾಗದ 'ಎಬಿಡಿ... ಎಬಿಡಿ...' ಘೋಷಣೆ",
            "RCB ಇತಿಹಾಸದ ಅಜರಾಮರ ದಂತಕಥೆ!",
        ],
    },
    {
        "type": "outro",
        "duration": 20.0,
        "bg_top": "#03071e",
        "bg_bot": "#141e30",
        "accent": "#00f5d4",
        "radar": True,
        "sparks": True,
        "image_queries": ["AB de Villiers", "M. Chinnaswamy Stadium"],
        "must_match": ["de villiers", "villiers", "chinnaswamy"],
        "question": "Episode 03 'Universe Boss' Chris Gayle ಬೇಕಾ?",
        "cta": "Comment ಮಾಡಿ • Like ಮಾಡಿ • Share ಮಾಡಿ",
        "chant": "ಒಬ್ಬ player, ಲಕ್ಷ fans! MR. 360° ABD 👽⚡",
    },
]

SKIP_KEYWORDS = (
    "logo", "flag", "icon", "diagram", "map", "chart", "signature",
    "emblem", "coat_of_arms", "banner", "poster", "svg", "graph", "jersey"
)
USED_HASHES = set()
ABD_POOL = []
SSL_CTX = ssl.create_default_context(cafile=certifi.where())


def is_suitable_photo(title: str, must_match: list) -> bool:
    low = title.lower()
    if any(k in low for k in SKIP_KEYWORDS):
        return False
    return any(term in low for term in must_match)


def download_image_as_data_uri(img_url: str, mime: str, headers: dict, allow_duplicate: bool = False) -> str:
    img_req = urllib.request.Request(img_url, headers=headers)
    with urllib.request.urlopen(img_req, timeout=15, context=SSL_CTX) as img_resp:
        raw = img_resp.read()
    if len(raw) < 10000:
        return ""
    digest = hashlib.md5(raw).hexdigest()
    if not allow_duplicate and digest in USED_HASHES:
        return ""
    USED_HASHES.add(digest)
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def fetch_topic_photos(queries: list, must_match: list, max_photos: int = 3) -> list:
    headers = {"User-Agent": "RCBReelsGenerator/3.0 (contact: local-script)"}
    collected = []

    for query in queries:
        if len(collected) >= max_photos:
            break

        search_url = (
            "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
            f"&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=20"
            "&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=800&format=json"
        )
        try:
            req = urllib.request.Request(search_url, headers=headers)
            with urllib.request.urlopen(req, timeout=12, context=SSL_CTX) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                if len(collected) >= max_photos:
                    break
                title = page.get("title", "")
                if not is_suitable_photo(title, must_match):
                    continue
                info = page.get("imageinfo", [{}])[0]
                mime = info.get("mime", "")
                width = info.get("width", 0)
                height = info.get("height", 0)
                img_url = info.get("thumburl") or info.get("url")
                if img_url and mime in ("image/jpeg", "image/png", "image/webp") and width >= 400 and height >= 280:
                    uri = download_image_as_data_uri(img_url, mime, headers, allow_duplicate=False)
                    if uri:
                        collected.append(uri)
                        ABD_POOL.append(uri)
                        print(f"  [+] Suitable photo for '{query}': {title}")
        except Exception as e:
            print(f"  [!] Commons search error for '{query}': {e}")

    while len(collected) < min(2, max_photos) and ABD_POOL:
        candidate = ABD_POOL[len(collected) % len(ABD_POOL)]
        if candidate not in collected:
            collected.append(candidate)
        else:
            break

    return collected


HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 720px; height: 1280px; overflow: hidden;
    font-family: 'Nirmala UI', 'Noto Sans Kannada', 'Segoe UI', sans-serif;
    color: #fff; background: #03071e; position: relative;
  }
  .bg-photo {
    position: absolute; inset: 0; width: 720px; height: 1280px;
    object-fit: cover; z-index: 0; opacity: 0.24;
    filter: contrast(1.2) saturate(0.85) hue-rotate(175deg);
  }
  canvas { position: absolute; inset: 0; width: 720px; height: 1280px; z-index: 1; }
  .ui {
    position: relative; z-index: 2; width: 100%; height: 100%;
    display: flex; flex-direction: column; align-items: center; padding: 42px 36px;
    text-align: center;
  }
  /* 7-Segment Neon Telemetry Bar (replaces Ep 1 circular pills) */
  .seg-bar {
    display: flex; gap: 10px; width: 100%; justify-content: center; margin-bottom: 20px;
  }
  .seg {
    flex: 1; max-width: 82px; height: 34px;
    clip-path: polygon(10% 0%, 100% 0%, 90% 100%, 0% 100%);
    background: rgba(255,255,255,0.12);
    display: flex; align-items: center; justify-content: center;
    font-size: 16px; font-weight: 800; color: rgba(255,255,255,0.45);
    letter-spacing: 1px;
  }
  .seg.done { background: rgba(0, 245, 212, 0.35); color: #00f5d4; }
  .seg.active { background: #ffbe0b; color: #03071e; transform: scale(1.08); }

  /* 360 Orbital Portal Frame (replaces Ep 1 rectangular card) */
  .orbital-wrap {
    width: 340px; height: 340px; position: relative;
    display: flex; align-items: center; justify-content: center;
    margin: 10px 0 18px;
  }
  .orbital-ring-outer {
    position: absolute; inset: 0; border-radius: 50%;
    border: 3px dashed var(--accent, #00f5d4);
  }
  .orbital-ring-inner {
    position: absolute; inset: 14px; border-radius: 50%;
    border: 3px solid #ffbe0b;
    box-shadow: 0 0 30px rgba(0, 245, 212, 0.45);
  }
  .orbital-photo {
    width: 294px; height: 294px; border-radius: 50%; overflow: hidden;
    background: #0b132b; position: relative;
  }
  .orbital-photo img {
    width: 100%; height: 100%; object-fit: cover; object-position: top center;
  }
  .stage-tag {
    border-left: 5px solid var(--accent, #00f5d4);
    border-right: 5px solid var(--accent, #00f5d4);
    background: rgba(0, 0, 0, 0.62);
    padding: 8px 28px;
    font-size: 23px; font-weight: 800; letter-spacing: 2px;
    color: var(--accent, #00f5d4);
    margin-bottom: 12px;
  }
  .headline {
    font-size: 42px; font-weight: 900; margin-bottom: 6px;
    text-shadow: 0 4px 18px rgba(0,0,0,0.9);
  }
  .big-stat {
    font-size: 122px; font-weight: 900; line-height: 1; margin: 4px 0 10px;
    color: #ffbe0b;
    text-shadow: 0 0 32px rgba(255, 190, 11, 0.65);
  }
  .stat-label {
    font-size: 29px; font-weight: 700; margin-bottom: 16px;
    color: #e0fbfc; text-shadow: 0 3px 12px #000;
  }
  .glass-card {
    width: 100%;
    background: linear-gradient(135deg, rgba(255,255,255,0.11), rgba(255,255,255,0.03));
    border: 1px solid rgba(0, 245, 212, 0.35);
    backdrop-filter: blur(6px);
    border-radius: 16px;
    padding: 10px 18px;
    margin: 5px 0;
    font-size: 24px; color: #ffffff; line-height: 1.35;
  }
  .intro-360 {
    font-size: 118px; font-weight: 900; letter-spacing: 4px; line-height: 1;
    color: #00f5d4; text-shadow: 0 0 34px rgba(0, 245, 212, 0.75);
  }
  .intro-name {
    font-size: 62px; font-weight: 900; margin: 12px 0 18px; letter-spacing: 2px;
    color: #ffbe0b;
  }
  .intro-sub { font-size: 44px; font-weight: 800; margin-bottom: 36px; }
  .intro-badge {
    border: 2px solid #00f5d4; border-radius: 12px; padding: 14px 28px;
    font-size: 24px; font-weight: 800; color: #00f5d4;
    background: rgba(3, 7, 30, 0.78);
  }
  .hud-prompt {
    border: 2px solid #ffbe0b; border-radius: 22px;
    background: rgba(3, 7, 30, 0.85); color: #ffbe0b;
    padding: 20px 54px; font-size: 42px; font-weight: 900; margin: 28px 0;
    box-shadow: 0 0 32px rgba(255, 190, 11, 0.35);
  }
  .progress-bar {
    position: absolute; bottom: 0; left: 0; height: 8px;
    background: linear-gradient(90deg, #00f5d4, #ffbe0b); z-index: 5;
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

// Rising neon sparks (replaces Ep 1 falling confetti)
const sparks = Array.from({length: 55}, (_, i) => ({
  x: (i * 113) % 720,
  y: (i * 191) % 1280,
  r: 2 + (i % 4),
  speed: 95 + (i % 5) * 35,
  color: i % 2 === 0 ? '#00f5d4' : '#ffbe0b'
}));

window.renderAtTime = function(t) {
  let elapsed = 0, slide = SLIDES[SLIDES.length - 1], localT = 0;
  for (const s of SLIDES) {
    if (t < elapsed + s.duration) {
      slide = s; localT = t - elapsed; break;
    }
    elapsed += s.duration;
  }

  document.body.style.setProperty('--accent', slide.accent || '#00f5d4');

  const photos = slide.images || [];
  let activeImg = '';
  let photoIdx = 0;
  let subProgress = localT / slide.duration;
  if (photos.length > 0) {
    const slotDur = slide.duration / photos.length;
    photoIdx = Math.min(photos.length - 1, Math.floor(localT / slotDur));
    activeImg = photos[photoIdx];
    subProgress = (localT - photoIdx * slotDur) / slotDur;
  }

  const zoom = 1.02 + subProgress * 0.13;
  const panY = (photoIdx % 2 === 0 ? 1 : -1) * (subProgress - 0.5) * 14;

  if (activeImg) {
    bgPhoto.style.display = 'block';
    if (bgPhoto.getAttribute('data-idx') !== `${slide.year}_${photoIdx}`) {
      bgPhoto.src = activeImg;
      bgPhoto.setAttribute('data-idx', `${slide.year}_${photoIdx}`);
    }
    bgPhoto.style.transform = `scale(${zoom.toFixed(4)}) translateY(${panY.toFixed(1)}px)`;
  } else {
    bgPhoto.style.display = 'none';
  }

  // Deep Midnight Gradient Background
  ctx.clearRect(0, 0, 720, 1280);
  const grad = ctx.createLinearGradient(0, 0, 0, 1280);
  grad.addColorStop(0, (slide.bg_top || '#03071e') + 'dd');
  grad.addColorStop(1, (slide.bg_bot || '#0b132b') + 'ee');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 720, 1280);

  // Perspective Cyber-Grid Floor
  ctx.strokeStyle = 'rgba(0, 245, 212, 0.12)';
  ctx.lineWidth = 1.5;
  for (let gx = -360; gx <= 1080; gx += 90) {
    ctx.beginPath();
    ctx.moveTo(360, 640);
    ctx.lineTo(gx, 1280);
    ctx.stroke();
  }
  for (let gy = 720; gy <= 1280; gy += 65) {
    ctx.beginPath();
    ctx.moveTo(0, gy);
    ctx.lineTo(720, gy);
    ctx.stroke();
  }

  // 360° Orbital Radar Rings & Sweep Beam
  if (slide.radar) {
    ctx.save();
    ctx.translate(360, 420);
    [190, 260, 330].forEach((rad, idx) => {
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.strokeStyle = idx === 1 ? 'rgba(255, 190, 11, 0.18)' : 'rgba(0, 245, 212, 0.16)';
      ctx.lineWidth = 2;
      ctx.stroke();
    });
    ctx.rotate(t * 1.15);
    const beam = ctx.createLinearGradient(0, 0, 330, 0);
    beam.addColorStop(0, 'rgba(0, 245, 212, 0.25)');
    beam.addColorStop(1, 'rgba(0, 245, 212, 0.0)');
    ctx.fillStyle = beam;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, 330, -0.25, 0.25);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  // Rising Neon Sparks
  if (slide.sparks) {
    for (const s of sparks) {
      const sy = 1280 - ((s.y + t * s.speed) % 1280);
      const sx = s.x + Math.cos(t * 2.4 + s.y) * 14;
      ctx.fillStyle = s.color;
      ctx.beginPath();
      ctx.arc(sx, sy, s.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  pbar.style.width = `${Math.min(100, (t / TOTAL_DURATION) * 100)}%`;

  const fade = (start, dur = 0.42) => Math.min(1, Math.max(0, (localT - start) / dur));
  const slideX = (start) => (1 - fade(start, 0.4)) * 45;
  const ringAngle = (t * 48) % 360;

  if (slide.type === 'intro') {
    const portalHtml = activeImg
      ? `<div class="orbital-wrap" style="opacity:${fade(0.1)}">
           <div class="orbital-ring-outer" style="transform:rotate(${ringAngle}deg)"></div>
           <div class="orbital-ring-inner"></div>
           <div class="orbital-photo"><img src="${activeImg}" style="transform:scale(${zoom.toFixed(3)})"/></div>
         </div>`
      : `<div style="height:160px"></div>`;
    ui.innerHTML = `
      ${portalHtml}
      <div class="intro-360" style="opacity:${fade(0.25)}">${slide.title_top}</div>
      <div class="intro-name" style="opacity:${fade(0.65)}">${slide.title_main}</div>
      <div class="intro-sub" style="opacity:${fade(1.1)}">${slide.subtitle}</div>
      <div class="intro-badge" style="opacity:${fade(1.6)}">${slide.badge}</div>
    `;
  } else if (slide.type === 'item') {
    const segHtml = [1,2,3,4,5,6,7].map(n => {
      const cls = n < slide.num ? 'done' : (n === slide.num ? 'active' : '');
      return `<div class="seg ${cls}">0${n}</div>`;
    }).join('');

    const portalHtml = activeImg
      ? `<div class="orbital-wrap" style="opacity:${fade(0.35)}">
           <div class="orbital-ring-outer" style="transform:rotate(${ringAngle}deg)"></div>
           <div class="orbital-ring-inner"></div>
           <div class="orbital-photo"><img src="${activeImg}" style="transform:scale(${zoom.toFixed(3)}) translateY(${panY.toFixed(1)}px)"/></div>
         </div>`
      : '';

    const cardsHtml = slide.details.map((d, i) =>
      `<div class="glass-card" style="opacity:${fade(1.9 + i * 0.32)}; transform:translateX(${slideX(1.9 + i * 0.32)}px)">${d}</div>`
    ).join('');

    ui.innerHTML = `
      <div class="seg-bar">${segHtml}</div>
      <div class="stage-tag" style="opacity:${fade(0.15)}">${slide.year}</div>
      <div class="headline" style="opacity:${fade(0.3)}">${slide.headline}</div>
      ${portalHtml}
      <div class="big-stat" style="opacity:${fade(0.95)}">${slide.big_stat}</div>
      <div class="stat-label" style="opacity:${fade(1.4)}">${slide.stat_label}</div>
      ${cardsHtml}
    `;
  } else if (slide.type === 'outro') {
    const portalHtml = activeImg
      ? `<div class="orbital-wrap" style="opacity:${fade(0.1)}">
           <div class="orbital-ring-outer" style="transform:rotate(${ringAngle}deg)"></div>
           <div class="orbital-ring-inner"></div>
           <div class="orbital-photo"><img src="${activeImg}"/></div>
         </div>`
      : `<div style="height:140px"></div>`;
    ui.innerHTML = `
      ${portalHtml}
      <div class="headline" style="font-size:42px; opacity:${fade(0.3)}">${slide.question}</div>
      <div class="hud-prompt" style="opacity:${fade(0.8)}">360° FAN POLL ⚡</div>
      <div class="glass-card" style="font-size:28px; margin-bottom:34px; opacity:${fade(1.3)}">${slide.cta}</div>
      <div class="headline" style="font-size:44px; color:#00f5d4; opacity:${fade(1.8)}">${slide.chant}</div>
    `;
  }
};
</script>
</body>
</html>
"""


def build_video():
    print("Fetching strictly verified AB de Villiers & Chinnaswamy photos for Ep 02...")
    for idx, s in enumerate(SLIDES):
        queries = s.get("image_queries", [])
        must_match = s.get("must_match", ["de villiers", "villiers"])
        print(f"Slide {idx + 1}/{len(SLIDES)}: searching {queries}")
        s["images"] = fetch_topic_photos(queries, must_match=must_match, max_photos=3)
        print(f"  -> Loaded {len(s['images'])} suitable photos for slide {idx + 1}")

    total_duration = sum(s["duration"] for s in SLIDES)
    total_frames = int(total_duration * FPS)
    html_content = HTML_TEMPLATE.replace("__SLIDES_JSON__", json.dumps(SLIDES, ensure_ascii=False))

    html_path = os.path.abspath("temp_ep2_reel.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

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

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(f"file:///{html_path}")

        for frame in range(total_frames):
            t = frame / FPS
            page.evaluate(f"window.renderAtTime({t:.4f})")
            png_bytes = page.screenshot(type="png")
            proc.stdin.write(png_bytes)

            if frame % (FPS * 5) == 0:
                print(f"Progress: {t:.0f}s / {total_duration:.0f}s")

        browser.close()

    proc.stdin.close()
    proc.wait()
    os.remove(html_path)
    print(f"Done! Saved 3m30s Episode 02 (360° Orbital HUD) video to: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    build_video()
