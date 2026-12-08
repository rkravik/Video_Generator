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
SFX_CACHE_DIR = Path("cache_sfx_ep2")

VOICE = "kn-IN-GaganNeural"

# Expressive, phrase-by-phrase narration across the entire 210s (3m 30s) Episode 02 video
NARRATION_BEATS = [
    # --- INTRO (0s - 15s) ---
    (0.4, "-13Hz", "-4%", True, "ಒಬ್ಬ ಪ್ಲೇಯರ್... ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್!"),
    (4.2, "-11Hz", "+1%", False, "ಕ್ರಿಕೆಟ್ ಲೋಕದ ಏಲಿಯನ್... ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ..."),
    (8.0, "-13Hz", "-3%", True, "ಆರ್‌ಸಿಬಿಯ ಸೂಪರ್‌ಮ್ಯಾನ್ ಎಬಿ ಡಿವಿಲಿಯರ್ಸ್ ಅವರ ರೋಚಕ ಪಯಣ ಇಲ್ಲಿದೆ!"),

    # --- STAGE 01: 2011 ARRIVAL (15s - 40s) ---
    (15.4, "-13Hz", "-3%", True, "ಹಂತ ಒಂದು... ಬೆಂಗಳೂರಿಗೆ ಬಂದ ಸೂಪರ್‌ಮ್ಯಾನ್!"),
    (19.8, "-11Hz", "+2%", False, "ಎರಡು ಸಾವಿರದ ಹನ್ನೊಂದು... ಆರ್‌ಸಿಬಿ ತಂಡಕ್ಕೆ ಕಾಲಿಟ್ಟ ಎಬಿ ಡಿವಿಲಿಯರ್ಸ್, ಸತತ ಹನ್ನೊಂದು ಸೀಸನ್‌ಗಳ ಕಾಲ ತಂಡದ ಬ್ಯಾಟಿಂಗ್ ಬೆನ್ನೆಲುಬಾದರು."),
    (28.5, "-11Hz", "+2%", False, "ಸೌತ್ ಆಫ್ರಿಕಾದಿಂದ ಬಂದು... ಪ್ರತಿಯೊಬ್ಬ ಕನ್ನಡಿಗನ ಹೃದಯ ಗೆದ್ದ ಆಟಗಾರ..."),
    (34.0, "-13Hz", "-4%", True, "ಚಿನ್ನಸ್ವಾಮಿ ಅಂಗಳದ ಪ್ರೀತಿಯ ಎಬಿಡಿ!"),

    # --- STAGE 02: MR. 360 (40s - 65s) ---
    (40.4, "-13Hz", "-3%", True, "ಹಂತ ಎರಡು... ಮೈದಾನದ ಮೂಲೆ ಮೂಲೆಗೂ ಸಿಕ್ಸರ್!"),
    (44.8, "-10Hz", "+4%", False, "ಸ್ಕೂಪ್, ರಿವರ್ಸ್ ಸ್ವೀಪ್, ಸ್ವಿಚ್-ಹಿಟ್... ಹೀಗೆ ಕ್ರಿಕೆಟ್ ಪುಸ್ತಕದಲ್ಲೇ ಇಲ್ಲದ ಶಾಟ್‌ಗಳನ್ನು ಆಡುತ್ತಿದ್ದ ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ!"),
    (53.5, "-11Hz", "+2%", False, "ಬೌಲರ್‌ಗಳಿಗೆ ಫೀಲ್ಡ್ ಸೆಟ್ ಮಾಡುವುದೇ ಅಸಾಧ್ಯವಾಗಿತ್ತು..."),
    (58.8, "-13Hz", "-4%", True, "ಕ್ರಿಕೆಟ್ ಜಗತ್ತು ಕಂಡ ಅತ್ಯಂತ ಅಪಾಯಕಾರಿ ಬ್ಯಾಟ್ಸ್‌ಮನ್!"),

    # --- STAGE 03: IPL DOMINANCE (65s - 90s) ---
    (65.4, "-13Hz", "-3%", True, "ಹಂತ ಮೂರು... ಐಪಿಎಲ್ ಇತಿಹಾಸದ ದಿಗ್ಗಜ!"),
    (69.5, "-10Hz", "+4%", False, "ನೂರಾ ಎಂಬತ್ನಾಲ್ಕು ಐಪಿಎಲ್ ಪಂದ್ಯಗಳಲ್ಲಿ... ಐದು ಸಾವಿರದ ನೂರಾ ಅರವತ್ತೆರಡು ರನ್ ಗಳಿಸಿರುವ ಎಬಿಡಿ!"),
    (77.8, "-10Hz", "+4%", False, "ಆರ್‌ಸಿಬಿ ಪರ ನಾಲ್ಕು ಸಾವಿರದ ನಾನೂರ ತೊಂಬತ್ತೊಂದು ರನ್, ಮೂರು ಶತಕ ಮತ್ತು ನಲವತ್ತು ಅರ್ಧಶತಕಗಳು!"),
    (84.2, "-13Hz", "-3%", True, "ನಾನೂರ ಹದಿಮೂರು ಬೌಂಡರಿ... ಮತ್ತು ಇನ್ನೂರ ಐವತ್ತೊಂದು ಸಿಕ್ಸರ್‌ಗಳ ಅಬ್ಬರ!"),

    # --- STAGE 04: UNBREAKABLE BOND (90s - 115s) ---
    (90.4, "-13Hz", "-3%", True, "ಹಂತ ನಾಲ್ಕು... ವಿರಾಟ್ ಮತ್ತು ಎಬಿಡಿ ಅಜರಾಮರ ಜೋಡಿ!"),
    (95.2, "-11Hz", "+2%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನಾರರಲ್ಲಿ ಗುಜರಾತ್ ಲಯನ್ಸ್ ವಿರುದ್ಧ ಇಬ್ಬರ ಶತಕದ ಅಬ್ಬರ..."),
    (102.0, "-10Hz", "+4%", False, "ಎಬಿಡಿ ಕೇವಲ ಐವತ್ತೆರಡು ಎಸೆತಗಳಲ್ಲಿ ಅಜೇಯ ನೂರಾ ಇಪ್ಪತ್ತೊಂಬತ್ತು ರನ್ ಸಿಡಿಸಿ, ಕೊಹ್ಲಿ ಜೊತೆ ಇನ್ನೂರ ಇಪ್ಪತ್ತೊಂಬತ್ತು ರನ್‌ಗಳ ಜೊತೆಯಾಟವಾಡಿದರು!"),
    (110.2, "-13Hz", "-4%", True, "ಕ್ರಿಕೆಟ್ ಲೋಕದ ಅತ್ಯಂತ ಪ್ರೀತಿಯ ಗೆಳೆತನ!"),

    # --- STAGE 05: SIGNATURE KNOCK (115s - 140s) ---
    (115.4, "-13Hz", "-3%", True, "ಹಂತ ಐದು... ಅಜೇಯ ನೂರಾ ಮೂವತ್ತಮೂರು ರನ್‌ಗಳ ಸಿಡಿಲು!"),
    (119.8, "-10Hz", "+4%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನೈದರಲ್ಲಿ ಮುಂಬೈ ವಿರುದ್ಧ ಕೇವಲ ಐವತ್ತೊಂಬತ್ತು ಎಸೆತಗಳಲ್ಲಿ ನೂರಾ ಮೂವತ್ತಮೂರು ರನ್ ಚಚ್ಚಿದ ಆ ಇನ್ನಿಂಗ್ಸ್!"),
    (128.5, "-11Hz", "+2%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನಾರರ ಕ್ವಾಲಿಫೈಯರ್-ಒಂದರಲ್ಲಿ ಎಪ್ಪತ್ತೊಂಬತ್ತು ರನ್ ಗಳಿಸಿ ತಂಡವನ್ನು ಫೈನಲ್‌ಗೆ ಕೊಂಡೊಯ್ದರು."),
    (134.8, "-13Hz", "-4%", True, "ಸೋಲುವ ಪಂದ್ಯಗಳನ್ನೂ ಏಕಾಂಗಿಯಾಗಿ ಗೆಲ್ಲಿಸಿದ ವೀರ!"),

    # --- STAGE 06: SUPERMAN (140s - 165s) ---
    (140.4, "-13Hz", "-4%", True, "ಹಂತ ಆರು... ಗಾಳಿಯಲ್ಲಿ ಹಾರುವ ಸೂಪರ್‌ಮ್ಯಾನ್!"),
    (145.0, "-11Hz", "+2%", False, "ಎರಡು ಸಾವಿರದ ಹದಿನೆಂಟರಲ್ಲಿ ಬೌಂಡರಿ ಲೈನ್ ಬಳಿ ಒಂದೇ ಕೈಯಲ್ಲಿ ಹಿಡಿದ ಆ ಸ್ಪೈಡರ್-ಮ್ಯಾನ್ ಕ್ಯಾಚ್ ಯಾರು ತಾನೇ ಮರೆಯಲು ಸಾಧ್ಯ?"),
    (153.5, "-11Hz", "+2%", False, "ಬ್ಯಾಟಿಂಗ್, ಕೀಪಿಂಗ್, ಫೀಲ್ಡಿಂಗ್... ಎಲ್ಲದರಲ್ಲೂ ನಂಬರ್ ಒನ್..."),
    (158.8, "-13Hz", "-4%", True, "ನೂರಾ ಹದಿನೆಂಟು ಕ್ಯಾಚ್‌ಗಳೊಂದಿಗೆ ಮೈದಾನದ ನಿಜವಾದ ಸೂಪರ್ ಹೀರೋ!"),

    # --- STAGE 07: HALL OF FAME (165s - 190s) ---
    (165.4, "-13Hz", "-3%", True, "ಹಂತ ಏಳು... ಶಾಶ್ವತ ನೆನಪು, ಆರ್‌ಸಿಬಿ ಹಾಲ್ ಆಫ್ ಫೇಮ್!"),
    (170.2, "-11Hz", "+2%", False, "ಕನ್ನಡಿಗರ ಪ್ರೀತಿಗೆ ಕನ್ನಡದಲ್ಲೇ ಧನ್ಯವಾದ ಹೇಳಿದ ಎಬಿಡಿ..."),
    (176.2, "-11Hz", "+1%", False, "ನಿವೃತ್ತಿಯ ನಂತರವೂ ಚಿನ್ನಸ್ವಾಮಿ ಮೈದಾನದಲ್ಲಿ ಎಬಿಡಿ... ಎಬಿಡಿ ಎಂಬ ಘೋಷಣೆ ಕಡಿಮೆಯಾಗಿಲ್ಲ!"),
    (183.2, "-13Hz", "-4%", True, "ಆರ್‌ಸಿಬಿ ಇತಿಹಾಸದ ಅಜರಾಮರ ದಂತಕಥೆ!"),

    # --- OUTRO (190s - 210s) ---
    (190.4, "-12Hz", "-2%", False, "ಮುಂದಿನ ಪ್ಲೇಯರ್ ಸ್ಪಾಟ್‌ಲೈಟ್ ಎಪಿಸೋಡ್ ಮೂರರಲ್ಲಿ... ಯೂನಿವರ್ಸ್ ಬಾಸ್ ಕ್ರಿಸ್ ಗೇಲ್ ಅವರ ಕಥೆ ಬೇಕಾ?"),
    (196.8, "-11Hz", "+1%", False, "ಕಾಮೆಂಟ್ ಮಾಡಿ... ಲೈಕ್ ಮಾಡಿ... ಮತ್ತು ಶೇರ್ ಮಾಡಿ."),
    (202.2, "-14Hz", "-5%", True, "ನೆನಪಿರಲಿ... ಒಬ್ಬ ಪ್ಲೇಯರ್... ಲಕ್ಷಾಂತರ ಫ್ಯಾನ್ಸ್! ಮಿಸ್ಟರ್ ತ್ರೀ ಸಿಕ್ಸ್ಟಿ ಎಬಿಡಿ!"),
]

# Distinct Ep 02 SFX cues: sci-fi radar pings, laser swipes, thunder sixer hits & stadium roar
EP2_SFX_CUES = [
    (0.0, "radar_ping", 0.85, 2.0, 0.05, 0.50, True),
    (14.7, "laser_swipe", 0.65, 1.2, 0.10, 0.30, False),
    (39.7, "sixer_smash", 0.90, 1.6, 0.05, 0.40, True),
    (64.7, "radar_ping", 0.70, 1.5, 0.05, 0.40, False),
    (89.7, "stadium_roar", 0.78, 4.5, 0.40, 0.85, False),
    (114.7, "sixer_smash", 0.90, 1.6, 0.05, 0.40, True),
    (139.7, "laser_swipe", 0.65, 1.2, 0.10, 0.30, False),
    (164.7, "stadium_roar", 0.90, 6.2, 0.50, 1.00, True),
    (189.7, "radar_ping", 0.85, 2.0, 0.05, 0.50, True),
]


def find_video_path(filenames: list[str]) -> str:
    user_home = Path.home()
    for folder in [
        Path.cwd(),
        user_home,
        user_home / "Downloads",
        user_home / "Desktop",
        user_home / "Videos",
        Path("C:/"),
    ]:
        for name in filenames:
            candidate = folder / name
            if candidate.exists() and candidate.is_file():
                return str(candidate)
    raise FileNotFoundError(f"None of {filenames} found! Run 'generate_video.py' first.")


def synthesize_ep2_sfx(kind: str, out_path: str, ffmpeg_exe: str) -> str:
    """Generates distinct futuristic 360° HUD & stadium SFX for Episode 02."""
    if kind == "radar_ping":
        src = "sine=f=1046:d=1.6"
        af = "afade=t=in:st=0:d=0.01,afade=t=out:st=0.08:d=1.4,aecho=0.8:0.7:180:0.45,volume=0.85"
    elif kind == "sixer_smash":
        src = "anoisesrc=c=white:d=0.45"
        af = "bandpass=f=1800:w=900,afade=t=in:st=0:d=0.005,afade=t=out:st=0.05:d=0.35,volume=1.7"
    elif kind == "stadium_roar":
        src = "anoisesrc=c=pink:d=6.2"
        af = "bandpass=f=720:w=520,afade=t=in:st=0:d=0.8,afade=t=out:st=4.6:d=1.5,volume=0.9"
    else:  # laser_swipe
        src = "sine=f=620:d=0.9"
        af = "vibrato=f=14:d=0.6,afade=t=in:st=0:d=0.1,afade=t=out:st=0.3:d=0.55,volume=0.7"

    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "lavfi", "-i", src, "-af", af, out_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return out_path


async def generate_tts_clips(temp_dir: str):
    clips = []
    for idx, (start_sec, pitch, rate, is_climax, text) in enumerate(NARRATION_BEATS):
        out_mp3 = os.path.join(temp_dir, f"vo_{idx}.mp3")
        for attempt in range(1, 4):
            try:
                communicate = edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch)
                await communicate.save(out_mp3)
                break
            except Exception as e:
                if attempt == 3:
                    raise RuntimeError(f"TTS failed on beat {idx + 1}: {e}") from e
                await asyncio.sleep(1.0 * attempt)

        vol = 1.65 if is_climax else 1.45
        clips.append((start_sec, out_mp3, vol, is_climax))
        print(f"Generated Episode 02 voice beat {idx + 1}/{len(NARRATION_BEATS)} at {start_sec}s")
    return clips


def merge_all_audio(ffmpeg_exe: str, video_path: str, tts_clips, sfx_clips, output_path: str):
    cmd = [ffmpeg_exe, "-y", "-i", video_path]
    filter_parts = []
    mix_inputs = []
    input_idx = 1

    # Crisp, punchy baritone vocal chain tuned for Episode 02
    for idx, (start_sec, mp3_path, vol, is_climax) in enumerate(tts_clips):
        cmd.extend(["-i", mp3_path])
        delay_ms = max(0, int(start_sec * 1000))
        climax_reverb = ",aecho=0.85:0.75:50:0.15" if is_climax else ""
        filter_parts.append(
            f"[{input_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.10,"
            f"bass=g=6.5:f=105:w=0.6,"
            f"equalizer=f=185:t=q:w=1.2:g=4.0,"
            f"equalizer=f=3100:t=q:w=1.4:g=3.5,"
            f"acompressor=threshold=-19dB:ratio=3.5:attack=12:release=160:makeup=3"
            f"{climax_reverb},"
            f"adelay={delay_ms}|{delay_ms},volume={vol}[vo{idx}]"
        )
        mix_inputs.append(f"[vo{idx}]")
        input_idx += 1

    for idx, (start_sec, sfx_path, vol, max_dur, fade_in, fade_out, echo_effect) in enumerate(sfx_clips):
        cmd.extend(["-i", sfx_path])
        delay_ms = max(0, int(start_sec * 1000))
        fade_out_start = max(0.05, max_dur - fade_out)
        echo_chain = ",aecho=0.8:0.7:110:0.22" if echo_effect else ""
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
    print(f"Found Episode 02 video at: {video_path}")

    with tempfile.TemporaryDirectory() as temp_dir:
        print("1/3 Synthesizing Episode 02 360° HUD & stadium sound effects...")
        sfx_clips = []
        for idx, cue in enumerate(EP2_SFX_CUES):
            start_sec, kind, vol, max_dur, fade_in, fade_out, echo_effect = cue
            wav_path = os.path.join(temp_dir, f"ep2_sfx_{idx}.wav")
            synthesize_ep2_sfx(kind, wav_path, ffmpeg_exe)
            sfx_clips.append((start_sec, wav_path, vol, max_dur, fade_in, fade_out, echo_effect))

        print("2/3 Generating 34 expressive Kannada narration beats (full 3m30s)...")
        tts_clips = await generate_tts_clips(temp_dir)

        print("3/3 Mastering full 210s voiceover & SFX into final Episode 02 video...")
        merge_all_audio(ffmpeg_exe, video_path, tts_clips, sfx_clips, OUTPUT_PATH)

    print(f"Done! Full 3m30s Episode 02 video saved to: {os.path.abspath(OUTPUT_PATH)}")


if __name__ == "__main__":
    asyncio.run(main())
