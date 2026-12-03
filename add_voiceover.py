import asyncio
import os
import subprocess
import tempfile
import edge_tts
import imageio_ffmpeg

VIDEO_FILENAME = "Story_Reel_Chef_Owner.mp4"
OUTPUT_PATH = "Story_Reel_Chef_Owner_Final.mp4"
VOICE = "kn-IN-GaganNeural"

# Synced beat-for-beat to the 76-second story timeline
NARRATION_BEATS = [
    (0.3, "-11Hz", "+4%", False, "ಒಬ್ಬ ರೆಸ್ಟೋರೆಂಟ್ ಮಾಲೀಕ ತನ್ನ ಹೆಡ್ ಶೆಫ್ ಅಡುಗೆ ಮನೆಯಿಂದ ಕದ್ದು ಸಾಮಾನುಗಳನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತಿದ್ದದ್ದನ್ನ ಗಮನಿಸಿದ."),
    (6.8, "-12Hz", "+2%", False, "ಮಾಲೀಕ ಮನಸ್ಸು ಮಾಡಿದರೆ ಆ ಕ್ಷಣವೇ ಅವನನ್ನ ಕೆಲಸದಿಂದ ಕಿತ್ತು ಹಾಕಬಹುದಿತ್ತು."),
    (10.5, "-11Hz", "+3%", False, "ಆದರೆ ಸಮಸ್ಯೆ ಏನಂದರೆ ಆ ಶೆಫ್ ತನ್ನ ಕೆಲಸದಲ್ಲಿ ಎತ್ತಿದ ಕೈ! ಅವನನ್ನ ತೆಗೆದು ಹಾಕಿದರೆ ಇಡೀ ಬಿಸಿನೆಸ್‌ಗೆ ಹೊಡೆತ ಬೀಳುತ್ತಿತ್ತು."),
    (16.4, "-13Hz", "-2%", True, "ಹಾಗಾಗಿ ಮಾಲೀಕ ಒಂದು ವಿಚಿತ್ರ ಉಪಾಯ ಮಾಡಿದ!"),
    (20.4, "-11Hz", "+3%", False, "ಅವರು ಶೆಫ್ ನ ಕ್ಯಾಬಿನ್ ಗೆ ಕರೆಸಿ ಟೀ ಕುಡಿಸಿ, ಅವನ ಕೈಗೆ ಒಂದು ಭರ್ಜರಿ ಗಿಫ್ಟ್ ಬಾಸ್ಕೆಟ್ ಕೊಟ್ಟರು. ಅದರಲ್ಲಿ ದುಬಾರಿ ಟೀ, ವೈನ್, ಮೆಡಿಸಿನ್ಸ್ ಮತ್ತೆ ಕ್ಯಾಶ್ ಇತ್ತು."),
    (28.5, "-14Hz", "-4%", True, "ಶೆಫ್ ಗೆ ಫುಲ್ ಶಾಕ್ ಆಯ್ತು!"),
    (33.4, "-12Hz", "+0%", False, "ಆಗ ಓನರ್ ನಗುತ್ತಾ ಹೇಳಿದರು... ನೀನು ಕಳ್ಳತನ ಮಾಡ್ತಿದ್ದೀಯ ಅಂತ ಯಾರೋ ನನಗೆ ಹೇಳಿದ್ರು, ಆದರೆ ನನಗೆ ನಂಬಿಕೆ ಬರಲಿಲ್ಲ."),
    (38.5, "-12Hz", "-1%", False, "ನಿನಗೆ ದುಡ್ಡಿನ ಕಷ್ಟ ಇರಬಹುದು ಅಂತ ಅನ್ನಿಸ್ತು... ಅದಕ್ಕೆ ನನ್ನ ಕಡೆಯಿಂದ ಈ ಸಣ್ಣ ಗಿಫ್ಟ್!"),
    (42.5, "-14Hz", "-5%", True, "ಶೆಫ್ ಗೆ ಕಾಲ ಕೆಳಗಿನ ನೆಲವೇ ಕುಸಿದಂತಾಯಿತು... ಅವನಿಗೆ ಮಾತಾಡೋಕೆ ಪದಗಳೇ ಸಿಗಲಿಲ್ಲ!"),
    (48.4, "-12Hz", "+2%", False, "ಆ ದಿನದಿಂದ ಕಿಚನ್ ಇಂದ ಒಂದು ಸಣ್ಣ ವಸ್ತುವೂ ಕಾಣೆಯಾಗಲಿಲ್ಲ. ಉಲ್ಟಾ ಶೆಫ್ ರೆಸ್ಟೋರೆಂಟ್ ಗಾಗಿ ಡಬಲ್ ಶ್ರಮ ಹಾಕಿ ಕೆಲಸ ಮಾಡೋಕೆ ಶುರು ಮಾಡಿದ!"),
    (56.4, "-12Hz", "+1%", False, "ಯಾರಿಗಾದರೂ ಜವಾಬ್ದಾರಿಯುತ ವ್ಯಕ್ತಿ ಅನ್ನುವ ಲೇಬಲ್ ಕೊಟ್ಟಾಗ, ಅವರ ಮೆದುಳು ಆ ಇಮೇಜ್ ಉಳಿಸಿಕೊಳ್ಳುವುದಕ್ಕೆ ತಾನಾಗಿಯೇ ಬದಲಾಗುವುದಕ್ಕೆ ಶುರು ಮಾಡುತ್ತೆ."),
    (63.2, "-11Hz", "+2%", False, "ಕೋಪ ಮತ್ತೆ ಬೆದರಿಕೆಯಿಂದ ಜನ ಇನ್ನೂ ಮೊಂಡುರಾಗ್ತಾರೆ..."),
    (67.4, "-14Hz", "-5%", True, "ಆದರೆ ತಪ್ಪು ಮಾಡಿದಾಗಲೂ ನೀವು ಅವರಿಗೆ ಗೌರವ ಕೊಟ್ಟರೆ, ಅವರ ಆತ್ಮಸಾಕ್ಷಿಯೇ ಅವರನ್ನ ಬದಲಾಗುವಂತೆ ಮಾಡುತ್ತೆ!"),
]

SFX_CUES = [
    (0.0, "whoosh", 0.55),
    (16.2, "chime", 0.70),
    (28.2, "boom", 0.85),
    (42.2, "boom", 0.90),
    (56.2, "chime", 0.65),
]


def make_sfx(kind: str, path: str, ffmpeg_exe: str):
    if kind == "chime":
        src = "sine=f=880:d=0.6"
        af = "afade=t=in:st=0:d=0.02,afade=t=out:st=0.1:d=0.5,volume=0.8"
    elif kind == "boom":
        src = "sine=f=60:d=1.4"
        af = "afade=t=in:st=0:d=0.01,afade=t=out:st=0.15:d=1.2,lowpass=f=160,volume=1.6"
    else:
        src = "anoisesrc=c=pink:d=0.9"
        af = "bandpass=f=500:w=350,afade=t=in:st=0:d=0.2,afade=t=out:st=0.4:d=0.45,volume=0.9"
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "lavfi", "-i", src, "-af", af, path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )


async def main():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    if not os.path.exists(VIDEO_FILENAME):
        raise FileNotFoundError(f"Run generate_story_video.py first to create {VIDEO_FILENAME}")

    with tempfile.TemporaryDirectory() as tmp:
        tts_clips = []
        for i, (start_sec, pitch, rate, climax, text) in enumerate(NARRATION_BEATS):
            mp3 = os.path.join(tmp, f"vo_{i}.mp3")
            await edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).save(mp3)
            tts_clips.append((start_sec, mp3, 1.55 if climax else 1.40, climax))
            print(f"Generated voice beat {i + 1}/{len(NARRATION_BEATS)}")

        sfx_clips = []
        for i, (start_sec, kind, vol) in enumerate(SFX_CUES):
            wav = os.path.join(tmp, f"sfx_{i}.wav")
            make_sfx(kind, wav, ffmpeg_exe)
            sfx_clips.append((start_sec, wav, vol))

        cmd = [ffmpeg_exe, "-y", "-i", VIDEO_FILENAME]
        filters, mix, idx = [], [], 1

        for i, (st, mp3, vol, climax) in enumerate(tts_clips):
            cmd.extend(["-i", mp3])
            ms = int(st * 1000)
            rev = ",aecho=0.85:0.75:50:0.14" if climax else ""
            filters.append(
                f"[{idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"bass=g=7:f=100:w=0.6,equalizer=f=2800:t=q:w=1.4:g=3,"
                f"acompressor=threshold=-19dB:ratio=3.5:attack=12:release=160:makeup=3{rev},"
                f"adelay={ms}|{ms},volume={vol}[vo{i}]"
            )
            mix.append(f"[vo{i}]")
            idx += 1

        for i, (st, wav, vol) in enumerate(sfx_clips):
            cmd.extend(["-i", wav])
            ms = int(st * 1000)
            filters.append(
                f"[{idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"adelay={ms}|{ms},volume={vol}[sfx{i}]"
            )
            mix.append(f"[sfx{i}]")
            idx += 1

        filters.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,alimiter=limit=0.95[aout]")
        cmd.extend([
            "-filter_complex", ";".join(filters),
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            OUTPUT_PATH,
        ])
        subprocess.run(cmd, check=True)

    print(f"Done! Final story reel saved to: {os.path.abspath(OUTPUT_PATH)}")


if __name__ == "__main__":
    asyncio.run(main())
