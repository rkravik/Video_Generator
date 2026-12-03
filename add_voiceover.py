import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import tempfile
import urllib.parse
import urllib.request
import certifi
import edge_tts
import imageio_ffmpeg

VIDEO_CANDIDATES = [
    "Player_Spotlight_Ep2_ABD.mp4",
]
OUTPUT_PATH = "Player_Spotlight_Ep2_ABD_Final.mp4"
SFX_CACHE_DIR = Path("cache_sfx")

VOICE = "kn-IN-GaganNeural"

# Expressive, phrase-by-phrase narration across the entire 210s (3m 30s) Episode 02 video
# Format: (start_sec, pitch, rate, is_climax, text)
NARRATION_BEATS = [
    # --- INTRO (0s - 15s) ---
    (0.4, "-14Hz", "-6%", True, "ಒಬ್ಬ ಪ್ಲೇಯರ್... ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್!"),
    (4.2, "-12Hz", "-2%", False, "ಕ್ರಿಕೆಟ್ ಲೋಕದ ಏಲಿಯನ್... ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ..."),
    (8.0, "-14Hz", "-5%", True, "ಆರ್‌ಸಿಬಿಯ ಸೂಪರ್‌ಮ್ಯಾನ್ ಎಬಿ ಡಿವಿಲಿಯರ್ಸ್ ಅವರ ರೋಚಕ ಪಯಣ ಇಲ್ಲಿದೆ!"),

    # --- CHAPTER 1: 2011 ARRIVAL (15s - 40s) ---
    (15.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ಒಂದು... ಬೆಂಗಳೂರಿಗೆ ಬಂದ ಸೂಪರ್‌ಮ್ಯಾನ್!"),
    (19.8, "-12Hz", "+0%", False, "ಎರಡು ಸಾವಿರದ ಹನ್ನೊಂದು... ಆರ್‌ಸಿಬಿ ತಂಡಕ್ಕೆ ಕಾಲಿಟ್ಟ ಎಬಿ ಡಿವಿಲಿಯರ್ಸ್, ಸತತ ಹನ್ನೊಂದು ಸೀಸನ್‌ಗಳ ಕಾಲ ತಂಡದ ಬ್ಯಾಟಿಂಗ್ ಬೆನ್ನೆಲುಬಾದರು."),
    (28.5, "-12Hz", "+1%", False, "ಸೌತ್ ಆಫ್ರಿಕಾದಿಂದ ಬಂದು... ಪ್ರತಿಯೊಬ್ಬ ಕನ್ನಡಿಗನ ಹೃದಯ ಗೆದ್ದ ಆಟಗಾರ..."),
    (34.0, "-14Hz", "-5%", True, "ಚಿನ್ನಸ್ವಾಮಿ ಅಂಗಳದ ಪ್ರೀತಿಯ ಎಬಿಡಿ!"),

    # --- CHAPTER 2: MR. 360 (40s - 65s) ---
    (40.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ಎರಡು... ಮೈದಾನದ ಮೂಲೆ ಮೂಲೆಗೂ ಸಿಕ್ಸರ್!"),
    (44.8, "-11Hz", "+2%", False, "ಸ್ಕೂಪ್, ರಿವರ್ಸ್ ಸ್ವೀಪ್, ಸ್ವಿಚ್-ಹಿಟ್... ಹೀಗೆ ಕ್ರಿಕೆಟ್ ಪುಸ್ತಕದಲ್ಲೇ ಇಲ್ಲದ ಶಾಟ್‌ಗಳನ್ನು ಆಡುತ್ತಿದ್ದ ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ!"),
    (53.5, "-12Hz", "+0%", False, "ಬೌಲರ್‌ಗಳಿಗೆ ಫೀಲ್ಡ್ ಸೆಟ್ ಮಾಡುವುದೇ ಅಸಾಧ್ಯವಾಗಿತ್ತು..."),
    (58.8, "-14Hz", "-5%", True, "ಕ್ರಿಕೆಟ್ ಜಗತ್ತು ಕಂಡ ಅತ್ಯಂತ ಅಪಾಯಕಾರಿ ಬ್ಯಾಟ್ಸ್‌ಮನ್!"),

    # --- CHAPTER 3: IPL DOMINANCE (65s - 90s) ---
    (65.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ಮೂರು... ಐಪಿಎಲ್ ಇತಿಹಾಸದ ದಿಗ್ಗಜ!"),
    (69.5, "-11Hz", "+2%", False, "ನೂರಾ ಎಂಬತ್ನಾಲ್ಕು ಐಪಿಎಲ್ ಪಂದ್ಯಗಳಲ್ಲಿ... ಐದು ಸಾವಿರದ ನೂರಾ ಅರವತ್ತೆರಡು ರನ್ ಗಳಿಸಿರುವ ಎಬಿಡಿ!"),
    (77.8, "-11Hz", "+2%", False, "ಆರ್‌ಸಿಬಿ ಪರ ನಾಲ್ಕು ಸಾವಿರದ ನಾನೂರ ತೊಂಬತ್ತೊಂದು ರನ್, ಮೂರು ಶತಕ ಮತ್ತು ನಲವತ್ತು ಅರ್ಧಶತಕಗಳು!"),
    (84.2, "-14Hz", "-4%", True, "ನಾನೂರ ಹದಿಮೂರು ಬೌಂಡರಿ... ಮತ್ತು ಇನ್ನೂರ ಐವತ್ತೊಂದು ಸಿಕ್ಸರ್‌ಗಳ ಅಬ್ಬರ!"),

    # --- CHAPTER 4: UNBREAKABLE BOND (90s - 115s) ---
    (90.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ನಾಲ್ಕು... ವಿರಾಟ್ ಮತ್ತು ಎಬಿಡಿ ಅಜರಾಮರ ಜೋಡಿ!"),
    (95.2, "-12Hz", "+1%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನಾರರಲ್ಲಿ ಗುಜರಾತ್ ಲಯನ್ಸ್ ವಿರುದ್ಧ ಇಬ್ಬರ ಶತಕದ ಅಬ್ಬರ..."),
    (102.0, "-11Hz", "+2%", False, "ಎಬಿಡಿ ಕೇವಲ ಐವತ್ತೆರಡು ಎಸೆತಗಳಲ್ಲಿ ಅಜೇಯ ನೂರಾ ಇಪ್ಪತ್ತೊಂಬತ್ತು ರನ್ ಸಿಡಿಸಿ, ಕೊಹ್ಲಿ ಜೊತೆ ಇನ್ನೂರ ಇಪ್ಪತ್ತೊಂಬತ್ತು ರನ್‌ಗಳ ಜೊತೆಯಾಟವಾಡಿದರು!"),
    (110.2, "-14Hz", "-5%", True, "ಕ್ರಿಕೆಟ್ ಲೋಕದ ಅತ್ಯಂತ ಪ್ರೀತಿಯ ಗೆಳೆತನ!"),

    # --- CHAPTER 5: SIGNATURE KNOCK (115s - 140s) ---
    (115.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ಐದು... ಅಜೇಯ ನೂರಾ ಮೂವತ್ತಮೂರು ರನ್‌ಗಳ ಸಿಡಿಲು!"),
    (119.8, "-11Hz", "+2%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನೈದರಲ್ಲಿ ಮುಂಬೈ ವಿರುದ್ಧ ಕೇವಲ ಐವತ್ತೊಂಬತ್ತು ಎಸೆತಗಳಲ್ಲಿ ನೂರಾ ಮೂವತ್ತಮೂರು ರನ್ ಚಚ್ಚಿದ ಆ ಇನ್ನಿಂಗ್ಸ್!"),
    (128.5, "-12Hz", "+1%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನಾರರ ಕ್ವಾಲಿಫೈಯರ್-ಒಂದರಲ್ಲಿ ಎಪ್ಪತ್ತೊಂಬತ್ತು ರನ್ ಗಳಿಸಿ ತಂಡವನ್ನು ಫೈನಲ್‌ಗೆ ಕೊಂಡೊಯ್ದರು."),
    (134.8, "-14Hz", "-5%", True, "ಸೋಲುವ ಪಂದ್ಯಗಳನ್ನೂ ಏಕಾಂಗಿಯಾಗಿ ಗೆಲ್ಲಿಸಿದ ವೀರ!"),

    # --- CHAPTER 6: SUPERMAN (140s - 165s) ---
    (140.4, "-14Hz", "-6%", True, "ಅಧ್ಯಾಯ ಆರು... ಗಾಳಿಯಲ್ಲಿ ಹಾರುವ ಸೂಪರ್‌ಮ್ಯಾನ್!"),
    (145.0, "-12Hz", "+1%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನೆಂಟರಲ್ಲಿ ಬೌಂಡರಿ ಲೈನ್ ಬಳಿ ಒಂದೇ ಕೈಯಲ್ಲಿ ಹಿಡಿದ ಆ ಸ್ಪೈಡರ್-ಮ್ಯಾನ್ ಕ್ಯಾಚ್ ಯಾರು ತಾನೇ ಮರೆಯಲು ಸಾಧ್ಯ?"),
    (153.5, "-12Hz", "+0%", False, "ಬ್ಯಾಟಿಂಗ್, ಕೀಪಿಂಗ್, ಫೀಲ್ಡಿಂಗ್... ಎಲ್ಲದರಲ್ಲೂ ನಂಬರ್ ಒನ್..."),
    (158.8, "-14Hz", "-5%", True, "ನೂರಾ ಹದಿನೆಂಟು ಕ್ಯಾಚ್‌ಗಳೊಂದಿಗೆ ಮೈದಾನದ ನಿಜವಾದ ಸೂಪರ್ ಹೀರೋ!"),

    # --- CHAPTER 7: HALL OF FAME (165s - 190s) ---
    (165.4, "-14Hz", "-5%", True, "ಅಧ್ಯಾಯ ಏಳು... ಶಾಶ್ವತ ನೆನಪು, ಆರ್‌ಸಿಬಿ ಹಾಲ್ ಆಫ್ ಫೇಮ್!"),
    (170.2, "-12Hz", "+1%", False, "ಕನ್ನಡಿಗರ ಪ್ರೀತಿಗೆ ಕನ್ನಡದಲ್ಲೇ ಧನ್ಯವಾದ ಹೇಳಿದ ಎಬಿಡಿ..."),
    (176.2, "-12Hz", "+0%", False, "ನಿವೃತ್ತಿಯ ನಂತರವೂ ಚಿನ್ನಸ್ವಾಮಿ ಮೈದಾನದಲ್ಲಿ ಎಬಿಡಿ... ಎಬಿಡಿ ಎಂಬ ಘೋಷಣೆ ಕಡಿಮೆಯಾಗಿಲ್ಲ!"),
    (183.2, "-14Hz", "-5%", True, "ಆರ್‌ಸಿಬಿ ಇತಿಹಾಸದ ಅಜರಾಮರ ದಂತಕಥೆ!"),

    # --- OUTRO (190s - 210s) ---
    (190.4, "-13Hz", "-3%", False, "ಮುಂದಿನ ಪ್ಲೇಯರ್ ಸ್ಪಾಟ್‌ಲೈಟ್ ಎಪಿಸೋಡ್ ಮೂರರಲ್ಲಿ... ಯೂನಿವರ್ಸ್ ಬಾಸ್ ಕ್ರಿಸ್ ಗೇಲ್ ಅವರ ಕಥೆ ಬೇಕಾ?"),
    (196.8, "-12Hz", "+0%", False, "ಕಾಮೆಂಟ್ ಮಾಡಿ... ಲೈಕ್ ಮಾಡಿ... ಮತ್ತು ಶೇರ್ ಮಾಡಿ."),
    (202.2, "-15Hz", "-7%", True, "ನೆನಪಿರಲಿ... ಒಬ್ಬ ಪ್ಲೇಯರ್... ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್! ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ ಎಬಿಡಿ!"),
]

# Transition & scene audio cues across the full 210s
ONLINE_SFX_CUES = [
    (0.0, "drum impact boom", 0.85, 2.4, 0.05, 0.65, True),
    (14.7, "whoosh wind swipe", 0.65, 1.3, 0.12, 0.35, False),
    (39.7, "cricket bat ball hit", 0.90, 1.8, 0.05, 0.45, True),
    (64.7, "whoosh wind swipe", 0.65, 1.3, 0.12, 0.35, False),
    (89.7, "stadium crowd cheering applause", 0.78, 4.5, 0.40, 0.85, False),
    (114.7, "cricket bat ball hit", 0.90, 1.8, 0.05, 0.45, True),
    (139.7, "whoosh wind swipe", 0.65, 1.3, 0.12, 0.35, False),
    (164.7, "stadium crowd cheering applause", 0.90, 6.5, 0.50, 1.10, True),
    (189.7, "drum impact boom", 0.85, 2.4, 0.05, 0.65, True),
]

AUDIO_EXTS = (".ogg", ".wav", ".mp3", ".oga")


def find_video_path(filenames: list[str]) -> str:
    user_home = Path.home()
    search_dirs = [
        Path.cwd(),
        user_home,
        user_home / "Downloads",
        user_home / "Desktop",
        user_home / "Videos",
        Path("C:/"),
    ]
    for folder in search_dirs:
        for name in filenames:
            candidate = folder / name
            if candidate.exists() and candidate.is_file():
                return str(candidate)
    raise FileNotFoundError(
        f"None of {filenames} found! Run 'generate_video.py' first."
    )


def synthesize_fallback_sfx(query: str, out_path: str, ffmpeg_exe: str) -> str:
    """Generates clean procedural SFX via FFmpeg if online download is blocked or SSL fails."""
    q = query.lower()
    if "drum" in q or "boom" in q:
        src = "sine=f=65:d=1.8"
        af = "afade=t=in:st=0:d=0.02,afade=t=out:st=0.2:d=1.5,lowpass=f=180,volume=1.6"
    elif "bat" in q or "hit" in q:
        src = "anoisesrc=c=white:d=0.35"
        af = "bandpass=f=1400:w=800,afade=t=in:st=0:d=0.005,afade=t=out:st=0.04:d=0.28,volume=1.8"
    elif "crowd" in q or "cheer" in q:
        src = "anoisesrc=c=pink:d=6.5"
        af = "bandpass=f=650:w=500,afade=t=in:st=0:d=0.8,afade=t=out:st=4.8:d=1.7,volume=0.9"
    else:
        src = "anoisesrc=c=pink:d=1.4"
        af = "bandpass=f=480:w=350,afade=t=in:st=0:d=0.35,afade=t=out:st=0.7:d=0.65,volume=1.1"

    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "lavfi", "-i", src, "-af", af, out_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return out_path


def fetch_online_sfx(query: str, temp_dir: str, index: int) -> str:
    SFX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.md5(query.encode("utf-8")).hexdigest()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    for ext in (*AUDIO_EXTS, ".wav"):
        cached = SFX_CACHE_DIR / f"{cache_key}{ext}"
        if cached.exists() and cached.stat().st_size > 2_000:
            dest = os.path.join(temp_dir, f"online_sfx_{index}{ext}")
            shutil.copyfile(cached, dest)
            print(f"Using cached SFX for '{query}'")
            return dest

    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    headers = {"User-Agent": "RCBReelsGenerator/2.5 (contact: local-script)"}
    search_url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=6"
        "&prop=imageinfo&iiprop=url|mime&format=json"
    )
    try:
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=12, context=ssl_ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            info = page.get("imageinfo", [{}])[0]
            audio_url = info.get("url", "")
            lower_url = audio_url.lower()
            matched_ext = next((ext for ext in AUDIO_EXTS if lower_url.endswith(ext)), "")
            if audio_url and matched_ext:
                cached = SFX_CACHE_DIR / f"{cache_key}{matched_ext}"
                a_req = urllib.request.Request(audio_url, headers=headers)
                with urllib.request.urlopen(a_req, timeout=15, context=ssl_ctx) as a_resp, open(cached, "wb") as f:
                    shutil.copyfileobj(a_resp, f)

                if cached.stat().st_size > 2_000:
                    dest = os.path.join(temp_dir, f"online_sfx_{index}{matched_ext}")
                    shutil.copyfile(cached, dest)
                    print(f"Fetched & cached online SFX '{query}'")
                    return dest
    except Exception as e:
        print(f"Online SFX fallback used for '{query}': {e}")

    fallback_cached = SFX_CACHE_DIR / f"{cache_key}.wav"
    synthesize_fallback_sfx(query, str(fallback_cached), ffmpeg_exe)
    dest = os.path.join(temp_dir, f"online_sfx_{index}.wav")
    shutil.copyfile(fallback_cached, dest)
    print(f"Generated studio SFX for '{query}'")
    return dest


async def generate_tts_clips(temp_dir: str):
    clips = []
    for idx, (start_sec, pitch, rate, is_climax, text) in enumerate(NARRATION_BEATS):
        out_mp3 = os.path.join(temp_dir, f"vo_{idx}.mp3")
        for attempt in range(1, 4):
            try:
                communicate = edge_tts.Communicate(
                    text, VOICE, rate=rate, pitch=pitch
                )
                await communicate.save(out_mp3)
                break
            except Exception as e:
                if attempt == 3:
                    raise RuntimeError(f"TTS failed on beat {idx + 1}: {e}") from e
                await asyncio.sleep(1.0 * attempt)

        vol = 1.65 if is_climax else 1.45
        clips.append((start_sec, out_mp3, vol, is_climax))
        print(f"Generated expressive voice beat {idx + 1}/{len(NARRATION_BEATS)} at {start_sec}s")
    return clips


def merge_all_audio(ffmpeg_exe: str, video_path: str, tts_clips, sfx_clips, output_path: str):
    cmd = [ffmpeg_exe, "-y", "-i", video_path]
    filter_parts = []
    mix_inputs = []
    input_idx = 1

    # 1. Kichcha Sudeep-style deep baritone vocal chain
    for idx, (start_sec, mp3_path, vol, is_climax) in enumerate(tts_clips):
        cmd.extend(["-i", mp3_path])
        delay_ms = max(0, int(start_sec * 1000))
        climax_reverb = ",aecho=0.85:0.75:55:0.16" if is_climax else ""
        filter_parts.append(
            f"[{input_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.12,"
            f"bass=g=8:f=95:w=0.6,"
            f"equalizer=f=175:t=q:w=1.2:g=4.5,"
            f"equalizer=f=2800:t=q:w=1.4:g=3.2,"
            f"acompressor=threshold=-19dB:ratio=3.5:attack=12:release=160:makeup=3"
            f"{climax_reverb},"
            f"adelay={delay_ms}|{delay_ms},volume={vol}[vo{idx}]"
        )
        mix_inputs.append(f"[vo{idx}]")
        input_idx += 1

    # 2. Transition & stadium crowd SFX clips
    for idx, (start_sec, sfx_path, vol, max_dur, fade_in, fade_out, echo_effect) in enumerate(sfx_clips):
        cmd.extend(["-i", sfx_path])
        delay_ms = max(0, int(start_sec * 1000))
        fade_out_start = max(0.05, max_dur - fade_out)
        echo_chain = ",aecho=0.8:0.7:120:0.25" if echo_effect else ""
        filter_parts.append(
            f"[{input_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"atrim=0:{max_dur},"
            f"afade=t=in:st=0:d={fade_in:.2f},"
            f"afade=t=out:st={fade_out_start:.2f}:d={fade_out:.2f}"
            f"{echo_chain},"
            f"adelay={delay_ms}|{delay_ms},volume={vol}[sfx{idx}]"
        )
        mix_inputs.append(f"[sfx{idx}]")
        input_idx += 1

    if not mix_inputs:
        raise RuntimeError("No audio clips available to merge.")

    filter_parts.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=longest:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        output_path,
    ])
    subprocess.run(cmd, check=True)


async def main():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    video_path = find_video_path(VIDEO_CANDIDATES)
    print(f"Found full Episode 02 video at: {video_path}")

    with tempfile.TemporaryDirectory() as temp_dir:
        print("1/3 Fetching online transition & stadium sound effects...")
        sfx_clips = []
        for idx, cue in enumerate(ONLINE_SFX_CUES):
            start_sec, query, vol, max_dur, fade_in, fade_out, echo_effect = cue
            path = fetch_online_sfx(query, temp_dir, idx)
            if path:
                sfx_clips.append((start_sec, path, vol, max_dur, fade_in, fade_out, echo_effect))

        print("2/3 Generating 34 expressive Sudeep-style baritone Kannada beats (full 3m30s)...")
        tts_clips = await generate_tts_clips(temp_dir)

        print("3/3 Mastering full 210s voiceover & SFX into final Episode 02 video...")
        merge_all_audio(ffmpeg_exe, video_path, tts_clips, sfx_clips, OUTPUT_PATH)

    print(f"Done! Full 3m30s Episode 02 expressive video saved to: {os.path.abspath(OUTPUT_PATH)}")


if __name__ == "__main__":
    asyncio.run(main())
