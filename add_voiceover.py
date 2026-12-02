import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.parse
import urllib.request
import edge_tts
import imageio_ffmpeg

VIDEO_CANDIDATES = [
    "Player_Spotlight_Ep1_Virat.mp4",
    "Player_Spotlight_Virat.mp4",
]
OUTPUT_PATH = "Player_Spotlight_Ep1_Virat_Final.mp4"
SFX_CACHE_DIR = Path("cache_sfx")

# Deep, heavy baritone Kannada voice tuned for weight and authority
VOICE = "kn-IN-GaganNeural"
VOICE_PITCH = "-14Hz"   # Deeper chest register (try "-11Hz" to "-16Hz" to taste)
VOICE_RATE = "+2%"      # Measured, authoritative delivery

SEGMENTS = [
    (0.5, "ಒಬ್ಬ ಪ್ಲೇಯರ್, ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್! ಆರ್‌ಸಿಬಿ ಸಾಮ್ರಾಜ್ಯದ ರಾಜ, ಕಿಂಗ್ ವಿರಾಟ್ ಕೊಹ್ಲಿ ಅವರ ಸ್ಪೂರ್ತಿದಾಯಕ ಪಯಣದ ಸಂಪೂರ್ಣ ಕಥೆ ಇಲ್ಲಿದೆ!"),
    (15.5, "ಅಧ್ಯಾಯ ಒಂದು: ಬೆಂಗಳೂರಿಗೆ ಬಂದ ಯುವ ಸಿಂಹ. ಎರಡು ಸಾವಿರದ ಎಂಟರಲ್ಲಿ ಅಂಡರ್-ನೈಂಟೀನ್ ವಿಶ್ವಕಪ್ ಗೆದ್ದ ನಾಯಕನಾಗಿ ಆರ್‌ಸಿಬಿ ಸೇರಿದ ಹತ್ತೊಂಬತ್ತು ವರ್ಷದ ಹುಡುಗ. ಮೊದಲ ಸೀಸನ್‌ನಲ್ಲಿ ಕೇವಲ ನೂರಾ ಅರವತ್ತೈದು ರನ್ ಗಳಿಸಿದರೂ, ಆತನ ಕಣ್ಣಲ್ಲಿ ಜಗತ್ತನ್ನೇ ಗೆಲ್ಲುವ ಕಿಚ್ಚಿತ್ತು."),
    (40.5, "ಅಧ್ಯಾಯ ಎರಡು: ಒಂದೇ ತಂಡ, ಅಚಲ ನಿಯತ್ತು! ಐಪಿಎಲ್ ಇತಿಹಾಸದಲ್ಲೇ ಒಂದೇ ಫ್ರಾಂಚೈಸಿ ಪರ ಸತತ ಹತ್ತೊಂಬತ್ತು ಸೀಸನ್ ಆಡಿದ ಏಕೈಕ ಆಟಗಾರ. ತಂಡ ಗೆದ್ದಾಗಲೂ, ಸೋತಾಗಲೂ ಬೆಂಗಳೂರನ್ನು ಬಿಡದ ಈ ರಾಜ, ಇಂದು ಕನ್ನಡಿಗರ ಮನೆಯ ಮಗನಾಗಿದ್ದಾರೆ."),
    (65.5, "ಅಧ್ಯಾಯ ಮೂರು: ಐಪಿಎಲ್ ರನ್ ಸಾಮ್ರಾಟ. ಇನ್ನೂರ ಎಂಬತ್ತಮೂರು ಪಂದ್ಯಗಳಲ್ಲಿ ಒಂಬತ್ತು ಸಾವಿರದ ಮುನ್ನೂರ ಮೂವತ್ತಾರು ರನ್ ಗಳಿಸಿರುವ ಏಕೈಕ ಬ್ಯಾಟ್ಸ್‌ಮನ್! ಎಂಟುನೂರ ನಲವತ್ನಾಲ್ಕು ಬೌಂಡರಿಗಳು ಮತ್ತು ಮುನ್ನೂರ ಹದಿನಾರು ಸಿಕ್ಸರ್‌ಗಳೊಂದಿಗೆ ಐಪಿಎಲ್‌ನ ಪ್ರತಿಯೊಂದು ಬ್ಯಾಟಿಂಗ್ ದಾಖಲೆಯನ್ನೂ ತಮ್ಮ ಹೆಸರಿಗೆ ಬರೆದುಕೊಂಡಿದ್ದಾರೆ."),
    (90.5, "ಅಧ್ಯಾಯ ನಾಲ್ಕು: ಮರೆಯಲಾಗದ ಎರಡು ಸಾವಿರದ ಹದಿನಾರರ ಸೀಸನ್! ಕೈಗೆ ಒಂಬತ್ತು ಹೊಲಿಗೆ ಬಿದ್ದಿದ್ದರೂ ಮೈದಾನಕ್ಕಿಳಿದು ಶತಕ ಸಿಡಿಸಿದ ಆ ಛಲ ಯಾರು ತಾನೇ ಮರೆಯಲು ಸಾಧ್ಯ? ಒಂದೇ ಸೀಸನ್‌ನಲ್ಲಿ ನಾಲ್ಕು ಶತಕ ಮತ್ತು ಏಳು ಅರ್ಧಶತಕಗಳೊಂದಿಗೆ ಒಂಬೈನೂರ ಎಪ್ಪತ್ತಮೂರು ರನ್ ಗಳಿಸಿದ ವಿಶ್ವದಾಖಲೆ ಇಂದಿಗೂ ಅಜೇಯವಾಗಿದೆ!"),
    (115.5, "ಅಧ್ಯಾಯ ಐದು: ಒತ್ತಡದಲ್ಲೂ ಅಬ್ಬರಿಸುವ ಚೇಸ್ ಮಾಸ್ಟರ್. ಒಂಬತ್ತು ಐಪಿಎಲ್ ಶತಕಗಳು ಮತ್ತು ಅರವತ್ತೆಂಟು ಅರ್ಧಶತಕಗಳೊಂದಿಗೆ, ಚೇಸಿಂಗ್ ಎಂದರೆ ವಿರಾಟ್ ಕೊಹ್ಲಿ ಎಂಬ ಭರವಸೆ ಹುಟ್ಟಿಸಿದ್ದಾರೆ. ಎರಡು ಸಾವಿರದ ಇಪ್ಪತ್ನಾಲ್ಕರಲ್ಲಿ ಏಳು ನೂರ ನಲವತ್ತೊಂದು ರನ್ ಸಿಡಿಸಿ ಎರಡನೇ ಆರೆಂಜ್ ಕ್ಯಾಪ್ ಕೂಡ ಮುಡಿಗೇರಿಸಿಕೊಂಡರು."),
    (140.5, "ಅಧ್ಯಾಯ ಆರು: ಒಬ್ಬ ಪ್ಲೇಯರ್, ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್! ಚಿನ್ನಸ್ವಾಮಿ ಮೈದಾನಕ್ಕೆ ಕೊಹ್ಲಿ ಕಾಲಿಟ್ಟರೆ ಸಾಕು, ನೂರಾ ಇಪ್ಪತ್ತೈದು ಡೆಸಿಬಲ್‌ಗೂ ಹೆಚ್ಚು ಶಬ್ದದಲ್ಲಿ ಕೊಹ್ಲಿ, ಕೊಹ್ಲಿ ಎಂಬ ಘೋಷಣೆ ಮುಗಿಲು ಮುಟ್ಟುತ್ತದೆ. ದೇಶದ ಯಾವ ಮೂಲೆಗೆ ಹೋದರೂ ಕಾಣುವ ಆರ್‌ಸಿಬಿ ಜೆರ್ಸಿಗಳ ಅಲೆಗೆ ಈ ಒಬ್ಬ ಆಟಗಾರನೇ ಕಾರಣ!"),
    (165.5, "ಅಧ್ಯಾಯ ಏಳು: ಹದಿನೆಂಟು ವರ್ಷಗಳ ಕನಸು ನನಸಾದ ಕ್ಷಣ! ಎರಡು ಸಾವಿರದ ಇಪ್ಪತ್ತೈದು ಮತ್ತು ಇಪ್ಪತ್ತಾರರಲ್ಲಿ ಸತತ ಎರಡು ಐಪಿಎಲ್ ಟ್ರೋಫಿಗಳನ್ನು ಗೆದ್ದು, ಫೈನಲ್‌ನಲ್ಲಿ ಅಜೇಯ ಎಪ್ಪತ್ತೈದು ರನ್ ಸಿಡಿಸಿ ಕಪ್ ಎತ್ತಿ ಹಿಡಿದಾಗ, ಇಡೀ ಬೆಂಗಳೂರು ಸಂಭ್ರಮದ ಕಡಲಲ್ಲಿ ಮುಳುಗಿತ್ತು!"),
    (190.5, "ಮುಂದಿನ ಪ್ಲೇಯರ್ ಸ್ಪಾಟ್‌ಲೈಟ್ ಎಪಿಸೋಡ್ ಎರಡು ಯಾವ ಆರ್‌ಸಿಬಿ ಆಟಗಾರನ ಮೇಲೆ ಬೇಕು? ಕಾಮೆಂಟ್ ಮೂಲಕ ತಿಳಿಸಿ, ವಿಡಿಯೋ ಇಷ್ಟವಾದರೆ ಲೈಕ್ ಮತ್ತು ಶೇರ್ ಮಾಡಿ. ನೆನಪಿರಲಿ, ಒಬ್ಬ ಪ್ಲೇಯರ್, ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್!"),
]

# Transition & scene audio cues: (start_sec, query, volume, max_dur, fade_in, fade_out, echo_effect)
ONLINE_SFX_CUES = [
    (0.0, "drum impact boom", 0.80, 2.2, 0.05, 0.6, True),
    (14.6, "whoosh wind swipe", 0.65, 1.4, 0.15, 0.35, False),
    (39.6, "whoosh wind swipe", 0.65, 1.4, 0.15, 0.35, False),
    (64.6, "cricket bat ball hit", 0.88, 1.8, 0.05, 0.45, True),
    (89.6, "stadium crowd cheering applause", 0.75, 4.5, 0.40, 0.80, False),
    (114.6, "whoosh wind swipe", 0.65, 1.4, 0.15, 0.35, False),
    (139.6, "stadium crowd cheering applause", 0.88, 5.2, 0.45, 0.90, False),
    (164.6, "stadium crowd cheering applause", 0.92, 6.2, 0.50, 1.00, True),
    (189.6, "drum impact boom", 0.80, 2.2, 0.05, 0.65, True),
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
        f"None of {filenames} found! Run your video generation script first."
    )


def fetch_online_sfx(query: str, temp_dir: str, index: int) -> str:
    """Downloads a CC-licensed audio effect from Wikimedia Commons with local caching."""
    SFX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.md5(query.encode("utf-8")).hexdigest()

    for ext in AUDIO_EXTS:
        cached = SFX_CACHE_DIR / f"{cache_key}{ext}"
        if cached.exists() and cached.stat().st_size > 2_000:
            dest = os.path.join(temp_dir, f"online_sfx_{index}{ext}")
            shutil.copyfile(cached, dest)
            print(f"Using cached SFX for '{query}'")
            return dest

    headers = {"User-Agent": "RCBReelsGenerator/1.3 (contact: local-script)"}
    search_url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=6"
        "&prop=imageinfo&iiprop=url|mime&format=json"
    )
    try:
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as resp:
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
                with urllib.request.urlopen(a_req, timeout=15) as a_resp, open(cached, "wb") as f:
                    shutil.copyfileobj(a_resp, f)

                if cached.stat().st_size > 2_000:
                    dest = os.path.join(temp_dir, f"online_sfx_{index}{matched_ext}")
                    shutil.copyfile(cached, dest)
                    print(f"Fetched & cached SFX '{query}'")
                    return dest
    except Exception as e:
        print(f"Online SFX skipped for '{query}': {e}")
    return ""


async def generate_tts_clips(temp_dir: str):
    clips = []
    for idx, (start_sec, text) in enumerate(SEGMENTS):
        out_mp3 = os.path.join(temp_dir, f"vo_{idx}.mp3")
        for attempt in range(1, 4):
            try:
                communicate = edge_tts.Communicate(
                    text, VOICE, rate=VOICE_RATE, pitch=VOICE_PITCH
                )
                await communicate.save(out_mp3)
                break
            except Exception as e:
                if attempt == 3:
                    raise RuntimeError(f"TTS failed on segment {idx + 1}: {e}") from e
                await asyncio.sleep(1.0 * attempt)

        clips.append((start_sec, out_mp3, 1.35))
        print(f"Generated voiceover {idx + 1}/{len(SEGMENTS)} at {start_sec}s")
    return clips


def merge_all_audio(ffmpeg_exe: str, video_path: str, tts_clips, sfx_clips, output_path: str):
    cmd = [ffmpeg_exe, "-y", "-i", video_path]
    filter_parts = []
    mix_inputs = []
    input_idx = 1

    # 1. Deep baritone Kannada voiceover with smooth entry/exit transitions & bass/compression
    for idx, (start_sec, mp3_path, vol) in enumerate(tts_clips):
        cmd.extend(["-i", mp3_path])
        delay_ms = max(0, int(start_sec * 1000))
        filter_parts.append(
            f"[{input_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.20,"
            f"bass=g=7:f=110:w=0.6,"
            f"equalizer=f=180:t=q:w=1.2:g=4,"
            f"equalizer=f=3200:t=q:w=1.5:g=2.5,"
            f"acompressor=threshold=-18dB:ratio=3:attack=15:release=180:makeup=2,"
            f"adelay={delay_ms}|{delay_ms},volume={vol}[vo{idx}]"
        )
        mix_inputs.append(f"[vo{idx}]")
        input_idx += 1

    # 2. Transition & scene SFX clips with custom fade-in, fade-out, trim, and optional echo tail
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
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,volume=0.85[aout]"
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
    print(f"Found video at: {video_path}")

    with tempfile.TemporaryDirectory() as temp_dir:
        print("1/3 Fetching online transition & scene sound effects...")
        sfx_clips = []
        for idx, cue in enumerate(ONLINE_SFX_CUES):
            start_sec, query, vol, max_dur, fade_in, fade_out, echo_effect = cue
            path = fetch_online_sfx(query, temp_dir, idx)
            if path:
                sfx_clips.append((start_sec, path, vol, max_dur, fade_in, fade_out, echo_effect))

        print("2/3 Generating deep baritone Kannada voiceover...")
        tts_clips = await generate_tts_clips(temp_dir)

        print("3/3 Merging voiceover, transitions & effects into final video...")
        merge_all_audio(ffmpeg_exe, video_path, tts_clips, sfx_clips, OUTPUT_PATH)

    print(f"Done! Final video saved to: {os.path.abspath(OUTPUT_PATH)}")


if __name__ == "__main__":
    asyncio.run(main())