import os
import shutil
import subprocess
import wave
from dataclasses import dataclass
from typing import Callable, List
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 1080, 1920, 24
SAMPLE_RATE = 24000


@dataclass
class Beat:
    start_s: float
    end_s: float
    caption: str
    zoom_start: float
    zoom_end: float
    whip: bool
    sfx_freq: float
    draw_fn: Callable[[Image.Draw, float, float], None]


def check_local_tools() -> None:
    missing = [t for t in ("ffmpeg",) if shutil.which(t) is None]
    if missing:
        raise RuntimeError(f"Missing required system tools: {', '.join(missing)}")


def find_kannada_font(size: int = 44):
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansKannada-Bold.otf",
        "C:\\Windows\\Fonts\\Nirmala.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def scene_night_bed(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(38, 44, 82))
    d.rectangle([150, 1040, 930, 1380], fill=(116, 74, 46))
    d.rectangle([190, 995, 250 + int(60 * p), 1085], fill=(232, 234, 242))
    d.rectangle([190, 1110, 890, 1345], fill=(196, 82, 62))
    d.ellipse([470, 925, 610, 1065], fill=(236, 196, 154))


def scene_phone_chat(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(232, 218, 198))
    d.rounded_rectangle([250, 250, 830, 1450], radius=54, fill=(32, 34, 42))
    d.rounded_rectangle([282, 286, 798, 1414], radius=38, fill=(246, 247, 250))
    d.rectangle([282, 286, 798, 420], fill=(38, 145, 115))
    shift = int(40 * p)
    d.rounded_rectangle([330, 470 - shift, 660, 550 - shift], radius=20, fill=(224, 229, 238))
    d.rounded_rectangle([420, 590 - shift, 750, 670 - shift], radius=20, fill=(210, 244, 224))


def scene_wardrobe_shirt(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(214, 198, 174))
    d.rectangle([200, 300, 880, 1440], fill=(125, 132, 140))
    d.rectangle([245, 345, 835, 1385], fill=(75, 80, 88))
    sway = int(12 * np.sin(2 * np.pi * 1.5 * p))
    d.polygon(
        [(430 + sway, 510), (540 + sway, 455), (650 + sway, 510), (630 + sway, 940), (450 + sway, 940)],
        fill=(246, 232, 200),
    )


def scene_coffee_chair(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(162, 182, 168))
    d.rectangle([330, 800, 398, 1380], fill=(118, 74, 42))
    d.rectangle([330, 1050, 700, 1108], fill=(138, 88, 50))
    d.rectangle([632, 1108, 696, 1380], fill=(118, 74, 42))
    d.rounded_rectangle([790, 895 - int(12 * p), 866, 960 - int(12 * p)], radius=10, fill=(244, 241, 234))


def scene_city_world(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(24, 34, 72))
    d.rectangle([380, 260, 700, 1340], fill=(42, 58, 112))
    d.rectangle([0, 1180, WIDTH, 1330], fill=(78, 86, 112))
    x = int(120 + p * 680)
    d.rounded_rectangle([x, 1125, x + 150, 1185], radius=16, fill=(245, 200, 70))


def scene_boulder_push(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(58, 44, 96))
    d.ellipse([275, 310, 445, 410], fill=(248, 249, 250))
    d.ellipse([335, 336, 385, 386], fill=(34, 37, 42))
    d.ellipse([635, 310, 805, 410], fill=(248, 249, 250))
    d.ellipse([695, 336, 745, 386], fill=(34, 37, 42))
    d.polygon([(0, 1520), (WIDTH, 980), (WIDTH, HEIGHT), (0, HEIGHT)], fill=(122, 108, 138))
    cx = 640 - int(p * 65)
    cy = 1040 - int(p * 40)
    d.ellipse([cx - 140, cy - 140, cx + 140, cy + 140], fill=(155, 162, 175))


def scene_morning_outro(d: ImageDraw.Draw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(246, 216, 140))
    d.ellipse([472, 792, 608, 928], fill=(235, 196, 155))
    d.arc([512, 845, 568, 895], start=15, end=165, fill=(45, 34, 27), width=6)
    d.rectangle([430, 950, 650, 1140], fill=(246, 232, 200))


BEATS: List[Beat] = [
    Beat(0.0, 10.0, "ಒಂದು ಕ್ಷಣ ಯೋಚನೆ ಮಾಡು", 1.0, 1.25, False, 440.0, scene_night_bed),
    Beat(10.0, 18.0, "ಹಳೆ ಚಾಟ್ ಆಗಿ ಉಳಿಯುತ್ತೆ", 1.05, 1.32, True, 660.0, scene_phone_chat),
    Beat(18.0, 27.0, "ಹೊಸ ಶರ್ಟ್ ಬೀರಿನಲ್ಲಿ", 1.0, 1.28, True, 520.0, scene_wardrobe_shirt),
    Beat(27.0, 38.0, "ಆ ಕುರ್ಚಿ ನೆನಪು", 1.08, 1.35, True, 490.0, scene_coffee_chair),
    Beat(38.0, 45.0, "ಪ್ರಪಂಚ ನಿಲ್ಲಲ್ಲ", 1.0, 1.28, True, 390.0, scene_city_world),
    Beat(45.0, 52.0, "ಜೀವನ ಹಾಳು ಮಾಡ್ಕೋಬೇಡ", 1.05, 1.32, True, 260.0, scene_boulder_push),
    Beat(52.0, 59.633, "ಇವತ್ತು ಬದುಕು, ಕಳಿಸು", 1.0, 1.22, True, 784.0, scene_morning_outro),
]


def synthesize_audio(duration_s: float, wav_out: str) -> None:
    n = int(round(duration_s * SAMPLE_RATE))
    t = np.linspace(0, duration_s, n, endpoint=False)
    # Modulated vocal-like cadence + soft pad + timed beat SFX
    cadence = 0.55 + 0.45 * np.sin(2 * np.pi * 0.42 * t)
    f0 = 132.0 + 24.0 * np.sin(2 * np.pi * 1.15 * t) + 10.0 * np.cos(2 * np.pi * 2.6 * t)
    phase = 2 * np.pi * np.cumsum(f0) / SAMPLE_RATE
    voice_mod = (0.62 * np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.13 * np.sin(3 * phase)) * cadence
    pad = 0.045 * np.sin(2 * np.pi * 110.0 * t) + 0.025 * np.sin(2 * np.pi * 164.81 * t)
    duck = np.where((t >= 44.0) & (t <= 51.0), 0.15, 1.0)
    mix = voice_mod + pad * duck

    for b in BEATS:
        idx = int(b.start_s * SAMPLE_RATE)
        m = min(int(0.22 * SAMPLE_RATE), n - idx)
        if m > 0:
            tt = np.linspace(0, m / SAMPLE_RATE, m, endpoint=False)
            mix[idx : idx + m] += 0.14 * np.sin(2 * np.pi * b.sfx_freq * tt) * np.exp(-15.0 * tt)

    rms = np.sqrt(np.mean(mix ** 2) + 1e-12)
    mix = np.clip(mix * ((10 ** (-15.0 / 20.0)) / rms), -0.89, 0.89)
    with wave.open(wav_out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def render_frame(frame_idx: int, font) -> Image.Image:
    t = frame_idx / FPS
    beat = BEATS[-1]
    for b in BEATS:
        if b.start_s <= t < b.end_s:
            beat = b
            break
    prog = float(np.clip((t - beat.start_s) / max(1e-3, beat.end_s - beat.start_s), 0.0, 1.0))
    zoom = beat.zoom_start * ((beat.zoom_end / beat.zoom_start) ** prog)

    canvas = Image.new("RGB", (WIDTH, HEIGHT), (20, 20, 24))
    draw = ImageDraw.Draw(canvas)
    beat.draw_fn(draw, t, prog)

    if zoom != 1.0:
        zw, zh = int(WIDTH / zoom), int(HEIGHT / zoom)
        x0, y0 = (WIDTH - zw) // 2, (HEIGHT - zh) // 2
        canvas = canvas.crop((x0, y0, x0 + zw, y0 + zh)).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
        draw = ImageDraw.Draw(canvas)

    # 4-frame whip blur on scene transitions
    if beat.whip and (t - beat.start_s) < (4.0 / FPS):
        arr = np.asarray(canvas, dtype=np.float32)
        blurred = 0.5 * arr + 0.5 * np.roll(arr, 18, axis=1)
        canvas = Image.fromarray(np.clip(blurred, 0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(canvas)

    # Lower-safe yellow caption card
    draw.rounded_rectangle([100, 1520, WIDTH - 100, 1655], radius=24, fill=(24, 24, 28))
    draw.text((145, 1565), beat.caption, fill=(255, 224, 56), font=font)
    return canvas


def build_reel(out_mp4: str = "output_reel.mp4", wav_file: str = "voice_mix.wav") -> None:
    check_local_tools()
    synthesize_audio(BEATS[-1].end_s, wav_file)
    font = find_kannada_font(size=44)
    total_frames = int(round(BEATS[-1].end_s * FPS))
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", wav_file,
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(total_frames):
            proc.stdin.write(render_frame(i, font).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()


if __name__ == "__main__":
    build_reel()
