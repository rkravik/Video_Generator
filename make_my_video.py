import os
import shutil
import subprocess
import wave
from dataclasses import dataclass
from typing import Callable, List
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 1080, 1920, 24
DURATION_S = 59.633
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
    style_mode: str  # "flat-vector" or "cut-out"
    draw_fn: Callable[[ImageDraw.ImageDraw, float, float], None]


def check_tools() -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required in PATH.")


def load_kannada_font(size: int = 44):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansKannada-Bold.otf",
        "C:\\Windows\\Fonts\\Nirmala.ttc",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def add_paper_grain(img: Image.Image, strength: int = 10) -> Image.Image:
    arr = np.asarray(img, dtype=np.int16)
    noise = np.random.default_rng(42).integers(-strength, strength + 1, size=(HEIGHT, WIDTH, 1))
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


def draw_cutout_shadow(d: ImageDraw.ImageDraw, box, offset=(10, 12), fill=(25, 22, 20)):
    x0, y0, x1, y1 = box
    dx, dy = offset
    d.rounded_rectangle([x0 + dx, y0 + dy, x1 + dx, y1 + dy], radius=18, fill=fill)


def scene_night_bed(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(34, 40, 78))
    d.rounded_rectangle([720, 230, 960, 560], radius=16, fill=(20, 28, 56), outline=(92, 108, 165), width=8)
    d.ellipse([805, 295, 875, 365], fill=(248, 236, 176))
    draw_cutout_shadow(d, [140, 1030, 940, 1390])
    d.rounded_rectangle([140, 1030, 940, 1390], radius=18, fill=(112, 70, 44))
    d.rounded_rectangle([185, 985, 340 + int(45 * p), 1080], radius=22, fill=(238, 240, 246))
    d.rounded_rectangle([185, 1110, 895, 1350], radius=14, fill=(198, 78, 58))
    d.ellipse([465, 915, 605, 1055], fill=(238, 198, 156))


def scene_phone_chat(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(236, 222, 202))
    draw_cutout_shadow(d, [250, 240, 830, 1460], offset=(14, 16))
    d.rounded_rectangle([250, 240, 830, 1460], radius=56, fill=(28, 30, 38))
    d.rounded_rectangle([282, 278, 798, 1422], radius=40, fill=(248, 249, 252))
    d.rectangle([282, 278, 798, 415], fill=(34, 142, 112))
    shift = int(45 * p)
    d.rounded_rectangle([325, 475 - shift, 665, 555 - shift], radius=22, fill=(222, 227, 238))
    d.rounded_rectangle([415, 595 - shift, 755, 675 - shift], radius=22, fill=(206, 244, 222))


def scene_wardrobe_shirt(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(218, 200, 176))
    draw_cutout_shadow(d, [200, 300, 880, 1440], offset=(12, 14))
    d.rounded_rectangle([200, 300, 880, 1440], radius=16, fill=(122, 128, 136))
    d.rectangle([245, 345, 835, 1385], fill=(72, 78, 86))
    sway = int(14 * np.sin(2 * np.pi * 1.4 * p))
    d.polygon(
        [(425 + sway, 510), (540 + sway, 450), (655 + sway, 510), (632 + sway, 950), (448 + sway, 950)],
        fill=(248, 234, 202),
        outline=(198, 174, 128),
    )


def scene_coffee_chair(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(164, 184, 170))
    d.rectangle([0, 1360, WIDTH, HEIGHT], fill=(138, 122, 102))
    draw_cutout_shadow(d, [330, 800, 700, 1380])
    d.rounded_rectangle([330, 800, 398, 1380], radius=10, fill=(116, 72, 40))
    d.rounded_rectangle([330, 1050, 700, 1108], radius=12, fill=(140, 88, 48))
    d.rounded_rectangle([632, 1108, 696, 1380], radius=10, fill=(116, 72, 40))
    d.rounded_rectangle([790, 895 - int(14 * p), 866, 960 - int(14 * p)], radius=10, fill=(246, 243, 236))


def scene_city_world(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(22, 32, 70))
    d.rectangle([370, 250, 710, 1340], fill=(42, 58, 114))
    d.rectangle([0, 1180, WIDTH, 1330], fill=(78, 86, 112))
    x = int(110 + p * 690)
    draw_cutout_shadow(d, [x, 1125, x + 150, 1185], offset=(6, 8))
    d.rounded_rectangle([x, 1125, x + 150, 1185], radius=16, fill=(246, 200, 68))


def scene_boulder_push(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(56, 42, 94))
    d.ellipse([275, 310, 445, 410], fill=(248, 249, 250))
    d.ellipse([335, 336, 385, 386], fill=(32, 35, 40))
    d.ellipse([635, 310, 805, 410], fill=(248, 249, 250))
    d.ellipse([695, 336, 745, 386], fill=(32, 35, 40))
    d.polygon([(0, 1520), (WIDTH, 980), (WIDTH, HEIGHT), (0, HEIGHT)], fill=(122, 108, 138))
    cx = 640 - int(p * 70)
    cy = 1040 - int(p * 42)
    draw_cutout_shadow(d, [cx - 140, cy - 140, cx + 140, cy + 140], offset=(10, 12))
    d.ellipse([cx - 140, cy - 140, cx + 140, cy + 140], fill=(156, 164, 178))


def scene_morning_outro(d: ImageDraw.ImageDraw, t: float, p: float) -> None:
    d.rectangle([0, 0, WIDTH, HEIGHT], fill=(248, 218, 142))
    draw_cutout_shadow(d, [472, 792, 608, 928])
    d.ellipse([472, 792, 608, 928], fill=(238, 198, 156))
    d.arc([512, 845, 568, 895], start=15, end=165, fill=(45, 34, 27), width=6)
    d.rounded_rectangle([430, 950, 650, 1140], radius=16, fill=(248, 234, 202))


BEATS: List[Beat] = [
    Beat(0.0, 10.0, "ಒಂದು ಕ್ಷಣ ಯೋಚನೆ ಮಾಡು", 1.0, 1.25, False, 440.0, "cut-out", scene_night_bed),
    Beat(10.0, 18.0, "ಹಳೆ ಚಾಟ್ ಆಗಿ ಉಳಿಯುತ್ತೆ", 1.05, 1.32, True, 660.0, "flat-vector", scene_phone_chat),
    Beat(18.0, 27.0, "ಹೊಸ ಶರ್ಟ್ ಬೀರಿನಲ್ಲಿ", 1.0, 1.28, True, 520.0, "cut-out", scene_wardrobe_shirt),
    Beat(27.0, 38.0, "ಆ ಕುರ್ಚಿ ನೆನಪು", 1.08, 1.35, True, 490.0, "cut-out", scene_coffee_chair),
    Beat(38.0, 45.0, "ಪ್ರಪಂಚ ನಿಲ್ಲಲ್ಲ", 1.0, 1.28, True, 390.0, "flat-vector", scene_city_world),
    Beat(45.0, 52.0, "ಜೀವನ ಹಾಳು ಮಾಡ್ಕೋಬೇಡ", 1.05, 1.32, True, 260.0, "cut-out", scene_boulder_push),
    Beat(52.0, DURATION_S, "ಇವತ್ತು ಬದುಕು, ಕಳಿಸು", 1.0, 1.22, True, 784.0, "cut-out", scene_morning_outro),
]


def synthesize_audio(duration_s: float, wav_out: str) -> None:
    n = int(round(duration_s * SAMPLE_RATE))
    t = np.linspace(0, duration_s, n, endpoint=False)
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

    if beat.style_mode == "cut-out":
        canvas = add_paper_grain(canvas, strength=8)
        draw = ImageDraw.Draw(canvas)

    if zoom != 1.0:
        zw, zh = int(WIDTH / zoom), int(HEIGHT / zoom)
        x0, y0 = (WIDTH - zw) // 2, (HEIGHT - zh) // 2
        canvas = canvas.crop((x0, y0, x0 + zw, y0 + zh)).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
        draw = ImageDraw.Draw(canvas)

    if beat.whip and (t - beat.start_s) < (4.0 / FPS):
        arr = np.asarray(canvas, dtype=np.float32)
        blurred = 0.5 * arr + 0.5 * np.roll(arr, 18, axis=1)
        canvas = Image.fromarray(np.clip(blurred, 0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(canvas)

    draw.rounded_rectangle([100, 1520, WIDTH - 100, 1655], radius=24, fill=(24, 24, 28))
    draw.text((145, 1565), beat.caption, fill=(255, 224, 56), font=font)
    return canvas


def build_reel(out_mp4: str = "output_reel_styled.mp4", wav_file: str = "voice_mix.wav") -> None:
    check_tools()
    synthesize_audio(DURATION_S, wav_file)
    font = load_kannada_font(size=44)
    total_frames = int(round(DURATION_S * FPS))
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
