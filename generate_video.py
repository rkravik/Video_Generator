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
# Strictly verified AB de Villiers & Chinnaswamy Stadium queries + 1-to-7 chapter pills
SLIDES = [
    {
        "type": "intro",
        "duration": 15.0,
        "bg": "#1a0404",
        "rays": True,
        "confetti": False,
        "image_queries": ["AB de Villiers batting", "AB de Villiers cricket"],
        "must_match": ["de villiers", "villiers"],
        "title_top": "RCB",
        "title_main": "MR. 360 • ABD",
        "subtitle": "ಒಬ್ಬ player, ಲಕ್ಷ fans!",
        "badge": "PLAYER SPOTLIGHT • EPISODE 02 ❤️💛",
    },
    {
        "type": "item",
        "num": 1,
        "duration": 25.0,
        "bg": "#12071a",
        "rays": False,
        "confetti": False,
        "image_queries": ["AB de Villiers South Africa", "AB de Villiers ODI", "AB de Villiers"],
        "must_match": ["de villiers", "villiers"],
        "year": "CHAPTER 1 • 2011 ARRIVAL",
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
        "bg": "#06141a",
        "rays": False,
        "confetti": False,
        "image_queries": ["AB de Villiers batting", "AB de Villiers shot", "AB de Villiers sweep"],
        "must_match": ["de villiers", "villiers"],
        "year": "CHAPTER 2 • MR. 360",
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
        "bg": "#051911",
        "rays": False,
        "confetti": False,
        "image_queries": ["AB de Villiers portrait", "AB de Villiers Test", "AB de Villiers"],
        "must_match": ["de villiers", "villiers"],
        "year": "CHAPTER 3 • IPL DOMINANCE",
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
        "bg": "#1f0505",
        "rays": True,
        "confetti": False,
        "image_queries": ["AB de Villiers Virat Kohli", "AB de Villiers batting", "Virat Kohli batting"],
        "must_match": ["de villiers", "villiers", "virat", "kohli"],
        "year": "CHAPTER 4 • UNBREAKABLE BOND",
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
        "bg": "#1c0a04",
        "rays": True,
        "confetti": False,
        "image_queries": ["AB de Villiers century", "AB de Villiers celebration", "AB de Villiers 2015"],
        "must_match": ["de villiers", "villiers"],
        "year": "CHAPTER 5 • SIGNATURE KNOCK",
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
        "bg": "#0a1026",
        "rays": False,
        "confetti": False,
        "image_queries": ["AB de Villiers fielding", "AB de Villiers wicketkeeper", "AB de Villiers catch"],
        "must_match": ["de villiers", "villiers"],
        "year": "CHAPTER 6 • SUPERMAN",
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
        "bg": "#211204",
        "rays": True,
        "confetti": True,
        "trophy": True,
        "image_queries": ["M. Chinnaswamy Stadium", "Chinnaswamy Stadium Bangalore", "AB de Villiers"],
        "must_match": ["chinnaswamy", "de villiers", "villiers"],
        "year": "CHAPTER 7 • HALL OF FAME",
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
        "bg": "#1a0404",
        "rays": True,
        "confetti": True,
        "image_queries": ["AB de Villiers", "M. Chinnaswamy Stadium"],
        "must_match": ["de villiers", "villiers", "chinnaswamy"],
        "question": "Episode 03 'Universe Boss' Chris Gayle ಬೇಕಾ?",
        "cta": "Comment ಮಾಡಿ • Like ಮಾಡಿ • Share ಮಾಡಿ",
        "chant": "ಒಬ್ಬ player, ಲಕ್ಷ fans! MR. 360 ABD 👽❤️",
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
    """Fetches strictly verified AB de Villiers / Chinnaswamy photos from Wikimedia Commons."""
    headers = {"User-Agent": "RCBReelsGenerator/2.5 (contact: local-script)"}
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

    # Fill remaining slots ONLY from verified AB de Villiers photos already fetched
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
    color: #fff; background: #111; position: relative;
  }
  .bg-photo {
    position: absolute; inset: 0; width: 720px; height: 1280px;
    object-fit: cover; z-index: 0; opacity: 0.34;
    filter: contrast(1.15) saturate(1.25);
    transition: opacity 0.4s ease;
  }
  canvas { position: absolute; inset: 0; width: 720px; height: 1280px; z-index: 1; }
  .ui {
    position: relative; z-index: 2; width: 100%; height: 100%;
    display: flex; flex-direction: column; align-items: center; padding: 46px 38px;
    text-align: center;
  }
  .avatar-ring {
    width: 260px; height: 260px; border-radius: 50%;
    border: 5px solid #ffca3a;
    box-shadow: 0 0 38px rgba(255, 202, 58, 0.7);
    overflow: hidden; margin: 12px 0 22px; background: #220606;
  }
  .avatar-ring img { width: 100%; height: 100%; object-fit: cover; object-position: top center; }
  .photo-card {
    width: 610px; height: 310px; border-radius: 26px;
    border: 3px solid rgba(255, 202, 58, 0.85);
    box-shadow: 0 16px 40px rgba(0,0,0,0.72);
    overflow: hidden; margin: 14px 0 20px; background: #180606;
    position: relative;
  }
  .photo-card img { width: 100%; height: 100%; object-fit: cover; object-position: top center; }
  .photo-dots {
    position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
    display: flex; gap: 8px; background: rgba(0,0,0,0.55); padding: 5px 12px; border-radius: 20px;
  }
  .photo-dot { width: 8px; height: 8px; border-radius: 50%; background: rgba(255,255,255,0.4); }
  .photo-dot.active { background: #ffca3a; transform: scale(1.25); }
  .gold { color: #ffca3a; text-shadow: 0 0 28px rgba(255, 190, 40, 0.65); }
  .pills { display: flex; gap: 14px; margin-bottom: 18px; }
  .pill {
    width: 42px; height: 42px; border-radius: 50%;
    border: 2px solid rgba(255,255,255,0.35);
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; font-weight: 700; color: rgba(255,255,255,0.5);
    background: rgba(0,0,0,0.4);
  }
  .pill.done { background: #c92a2a; border-color: #ff6b6b; color: #fff; }
  .pill.active { background: #ffca3a; border-color: #ffe066; color: #111; transform: scale(1.15); }
  .year-pill {
    border: 2px solid #ffca3a; border-radius: 40px; padding: 8px 34px;
    font-size: 25px; font-weight: 700; color: #ffca3a;
    background: rgba(0,0,0,0.55); margin-bottom: 14px;
  }
  .headline { font-size: 42px; font-weight: 800; margin-bottom: 8px; text-shadow: 0 4px 16px #000; }
  .big-stat { font-size: 124px; font-weight: 900; line-height: 1; margin: 4px 0 12px; }
  .stat-label { font-size: 30px; font-weight: 700; margin-bottom: 16px; text-shadow: 0 3px 12px #000; }
  .detail {
    font-size: 25px; color: #f8f9fa; margin: 5px 0; line-height: 1.35;
    background: rgba(0,0,0,0.5); padding: 6px 20px; border-radius: 14px;
  }
  .intro-rcb { font-size: 130px; font-weight: 900; letter-spacing: 6px; line-height: 1; }
  .intro-top { font-size: 68px; font-weight: 900; margin: 10px 0 22px; letter-spacing: 3px; }
  .intro-sub { font-size: 46px; font-weight: 800; margin-bottom: 45px; }
  .intro-badge {
    border: 2px solid #ffca3a; border-radius: 50px; padding: 16px 30px;
    font-size: 25px; color: #ffe066; background: rgba(0,0,0,0.6);
  }
  .bubble {
    background: #f8f0e3; color: #3b2f2f; border-radius: 45px;
    padding: 22px 80px; font-size: 50px; font-weight: 900; margin: 32px 0;
    box-shadow: 0 12px 35px rgba(0,0,0,0.5);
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

window.renderAtTime = function(t) {
  let elapsed = 0, slide = SLIDES[SLIDES.length - 1], localT = 0;
  for (const s of SLIDES) {
    if (t < elapsed + s.duration) {
      slide = s; localT = t - elapsed; break;
    }
    elapsed += s.duration;
  }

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

  const zoom = 1.0 + subProgress * 0.14;
  const panX = (photoIdx % 2 === 0 ? 1 : -1) * (subProgress - 0.5) * 18;

  if (activeImg) {
    bgPhoto.style.display = 'block';
    if (bgPhoto.getAttribute('data-idx') !== `${slide.year}_${photoIdx}`) {
      bgPhoto.src = activeImg;
      bgPhoto.setAttribute('data-idx', `${slide.year}_${photoIdx}`);
    }
    bgPhoto.style.transform = `scale(${zoom.toFixed(4)}) translateX(${panX.toFixed(1)}px)`;
  } else {
    bgPhoto.style.display = 'none';
  }

  ctx.clearRect(0, 0, 720, 1280);
  ctx.fillStyle = activeImg ? slide.bg + 'bf' : slide.bg;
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
  const pop = (start) => 0.78 + 0.22 * fade(start, 0.35);

  if (slide.type === 'intro') {
    const avatarHtml = activeImg
      ? `<div class="avatar-ring" style="opacity:${fade(0.1)}; transform:scale(${pop(0.1)})"><img src="${activeImg}" style="transform:scale(${zoom.toFixed(3)})"/></div>`
      : `<div style="height:140px"></div>`;
    ui.innerHTML = `
      ${avatarHtml}
      <div class="intro-rcb gold" style="opacity:${fade(0.25)}; transform:scale(${pop(0.25)})">${slide.title_top}</div>
      <div class="intro-top" style="opacity:${fade(0.65)}">${slide.title_main}</div>
      <div class="intro-sub" style="opacity:${fade(1.2)}">${slide.subtitle}</div>
      <div class="intro-badge" style="opacity:${fade(1.8)}">${slide.badge}</div>
    `;
  } else if (slide.type === 'item') {
    const pillsHtml = [1,2,3,4,5,6,7].map(n => {
      const cls = n < slide.num ? 'done' : (n === slide.num ? 'active' : '');
      return `<div class="pill ${cls}">${n}</div>`;
    }).join('');

    const dotsHtml = photos.length > 1
      ? `<div class="photo-dots">${photos.map((_, idx) => `<div class="photo-dot ${idx === photoIdx ? 'active' : ''}"></div>`).join('')}</div>`
      : '';

    const photoCardHtml = activeImg
      ? `<div class="photo-card" style="opacity:${fade(0.45)}"><img src="${activeImg}" style="transform:scale(${zoom.toFixed(3)}) translateX(${panX.toFixed(1)}px)"/>${dotsHtml}</div>`
      : '';

    const detailsHtml = slide.details.map((d, i) =>
      `<div class="detail" style="opacity:${fade(2.2 + i * 0.35)}">${d}</div>`
    ).join('');

    ui.innerHTML = `
      <div class="pills">${pillsHtml}</div>
      <div class="year-pill" style="opacity:${fade(0.2)}">${slide.year}</div>
      <div class="headline" style="opacity:${fade(0.4)}">${slide.headline}</div>
      ${photoCardHtml}
      <div class="big-stat gold" style="opacity:${fade(1.1)}; transform:scale(${pop(1.1)})">${slide.big_stat}</div>
      <div class="stat-label" style="opacity:${fade(1.6)}">${slide.stat_label}</div>
      ${detailsHtml}
    `;
  } else if (slide.type === 'outro') {
    const avatarHtml = activeImg
      ? `<div class="avatar-ring" style="opacity:${fade(0.1)}"><img src="${activeImg}"/></div>`
      : `<div style="height:120px"></div>`;
    ui.innerHTML = `
      ${avatarHtml}
      <div class="headline" style="font-size:44px; opacity:${fade(0.3)}">${slide.question}</div>
      <div class="bubble" style="opacity:${fade(0.8)}; transform:scale(${pop(0.8)})">• • •</div>
      <div class="detail" style="font-size:30px; margin-bottom:45px; opacity:${fade(1.4)}">${slide.cta}</div>
      <div class="headline gold" style="font-size:46px; opacity:${fade(2.0)}">${slide.chant}</div>
    `;
  }
};
</script>
</body>
</html>
"""


def build_video():
    print("Fetching strictly verified AB de Villiers & Chinnaswamy photos...")
    for idx, s in enumerate(SLIDES):
        queries = s.get("image_queries", [])
        must_match = s.get("must_match", ["de villiers", "villiers"])
        print(f"Slide {idx + 1}/{len(SLIDES)}: searching {queries}")
        s["images"] = fetch_topic_photos(queries, must_match=must_match, max_photos=3)
        print(f"  -> Loaded {len(s['images'])} suitable photos for slide {idx + 1}")

    total_duration = sum(s["duration"] for s in SLIDES)
    total_frames = int(total_duration * FPS)
    html_content = HTML_TEMPLATE.replace("__SLIDES_JSON__", json.dumps(SLIDES, ensure_ascii=False))

    html_path = os.path.abspath("temp_reel.html")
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
    print(f"Done! Saved 3m30s Episode 02 video to: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    build_video()
