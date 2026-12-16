# make_video.py
# Paper-cut explainer video generator - same style as @buddivantha.explains
# pip install pillow gtts pydub
# Need ffmpeg installed for pydub

from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1080, 1350  # 4:5 reel size
FPS = 24
OUT_DIR = "frames"
os.makedirs(OUT_DIR, exist_ok=True)

# --- Fonts: download NotoSansKannada-Bold.ttf and keep in same folder ---
FONT_BIG = "NotoSansKannada-Bold.ttf"
FONT_SMALL = "NotoSansKannada-Regular.ttf"

def draw_torn_paper(draw, text, y=1020):
    # torn paper strip at bottom
    draw.rectangle([40, y, W-40, y+180], fill=(245, 238, 220))
    draw.text((W//2, y+90), text, font=ImageFont.truetype(FONT_BIG, 42),
              fill=(30,30,30), anchor="mm")

def base_room(night=True):
    img = Image.new("RGB", (W,H), (38, 42, 92) if night else (255, 190, 90))
    d = ImageDraw.Draw(img)
    # window
    d.rectangle([560, 120, 980, 560], fill=(20,30,70) if night else (255,220,120), outline=(180,120,60), width=8)
    # bed
    d.rectangle([80, 620, 520, 720], fill=(120,80,50))
    d.rectangle([90, 580, 520, 650], fill=(255,255,255))
    d.rectangle([90, 630, 520, 720], fill=(180,70,60))
    # lamp
    d.rectangle([820, 620, 940, 760], fill=(160,100,60))
    d.polygon([(850,620),(910,620),(880,540)], fill=(255,230,100))
    return img

scenes = [
    ("ಒಂದು ಕ್ಷಣ ಯೋಚಿಸಿ ಮಾಡು", "night"),
    ("ಇವತ್ತು ರಾತ್ರಿ ನಿನ್ ಕಣ್ಣು ಶಾಶ್ವತವಾಗಿ ಮುಚ್ಚಿಹೋದ್ರೆ...", "night"),
    ("ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಏನಾಗುತ್ತೆ?", "morning"),
    ("ನಿನ್ ಫೋನ್ ರಿಂಗ್ ಆಗುತ್ತೆ...", "phone"),
    ("ಮೆಸೇಜ್ ಬರುತ್ತೆ...", "phone"),
    ("ಆದ್ರೆ ಕೆಲವೇ ದಿನದಲ್ಲಿ", "phone"),
    ("ನಿನ್ ನಂಬರ್... ಒಂದು ಹಳೇ ಚಾಟ್ ಆಗಿ ಉಳಿಯುತ್ತೆ", "phone"),
    ("ಯಾವುದೋ ಸ್ಪೆಷಲ್ ದಿನಕ್ಕೆ ಅಂತ ಇಟ್ಟಿದ್ದ ಹೊಸ ಶರ್ಟ್...", "wardrobe"),
    ("ಒಂದಲ್ಲೂ ಹಾಕಿಲ್ಲ...", "wardrobe"),
    ("ಬೇರೆ ಯಾರಿಗೋ ಕೊಟ್ಟುಬಿಟ್ಟಿದ್ದಾರೆ", "wardrobe"),
    ("ದಿನಾ ಕೂತು ಕಾಫಿ ಕುಡಿತಿದ್ದ ಆ ಕುರ್ಚಿ...", "chair"),
    ("ಮೊದಮೊದಲು ಅದನ್ನ ನೋಡಿ ಎಲ್ಲರೂ ಅಳ್ತಾರೆ", "chair"),
    ("ಒಂದು ತಿಂಗಳು ಆದ್ಮೇಲೆ...", "chair"),
    ("ಅದ್ರ ಮೇಲೆ ಇನ್ನಾರೋ ಕೂತು ನಗ್ತಾರೆ", "chair"),
    ("ಯಾರನ್ನ ಖುಷಿಯಾಗಿಡೋಕೆ", "balloon"),
    ("ನಿನ್ ಕನಸು, ನೆಮ್ಮದಿ, ನಿದ್ದೆ ಎಲ್ಲಾ ತ್ಯಾಗ ಮಾಡ್ತೀಯೋ...", "balloon"),
    ("ಅವು ತಿದ್ದಿ ಮುಗಿದ ಮೇಲೆ...", "photo"),
    ("ಅವರವರ ಜೀವನಕ್ಕೆ ವಾಪಸ್", "photo"),
    ("ಸತ್ಯ ತುಂಬಾ ಕಹಿ ಗುರು...", "city"),
    ("ನೀನು ಹೋದ್ರೆ... ಈ ಪ್ರಪಂಚ ಒಂದು ಕ್ಷಣನೂ ನಿಲ್ಲಲ್ಲ", "city"),
    ("ಅದಕ್ಕೆ... ಬೇರೆಯವರಿಗೆ ಪ್ರೂವ್ ಮಾಡೋಕೆ ನಿನ್ ಜೀವನ ಹಾಳ್ ಮಾಡ್ಕೋಬೇಡ", "rock"),
    ("ಇವತ್ತು ಬದುಕು...", "morning"),
    ("ಇವತ್ತು ನಗು", "morning"),
    ("ಆ ಹೊಸ ಶರ್ಟ್... ಇವತ್ತೇ ಹಾಕ್ಕೋ", "wardrobe"),
    ("ಯಾಕಂದ್ರೆ... ನಾಳೆ ಯಾರು ನೋಡಿದ್ದಾರೆ?", "chair"),
    ("ಇದನ್ನ ಯಾರು ನೋಡ್ಬೇಕು ಅನ್ಸುತ್ತೋ... ಅವ್ರಿಗೆ ಕಳು", "chair"),
]

for i, (text, kind) in enumerate(scenes):
    img = base_room(night=(kind!="morning"))
    d = ImageDraw.Draw(img)
    if kind == "phone":
        d.rounded_rectangle([300,200,780,900], radius=40, fill=(20,40,50))
        d.text((540,400), "7:42", font=ImageFont.truetype(FONT_BIG, 80), fill="white", anchor="mm")
        d.text((540,500), "3 missed calls", font=ImageFont.truetype(FONT_SMALL, 36), fill="white", anchor="mm")
    if kind == "wardrobe":
        d.rectangle([250,200,830,900], fill=(100,120,140))
        d.rectangle([280,250,800,450], fill=(60,70,90))
        d.rectangle([280,480,800,680], fill=(255,255,255))
    if kind == "photo":
        d.rectangle([350,250,730,600], fill=(220,220,220), outline=(100,80,60), width=8)
        d.ellipse([480,320,600,440], fill=(255,200,150))
    draw_torn_paper(d, text)
    img.save(f"{OUT_DIR}/frame_{i:03d}.png")

print("Frames done. Now make video:")
print("ffmpeg -framerate 24 -i frames/frame_%03d.png -c:v libx264 -pix_fmt yuv420p out.mp4")

# --- Voiceover with modulation ---
# gTTS Kannada is limited, so we generate Hindi/English style and pitch-shift with pydub
from gtts import gTTS
from pydub import AudioSegment

full_text = " ".join([t for t,_ in scenes])
tts = gTTS(text=full_text, lang='kn', slow=True)
tts.save("voice_raw.mp3")

voice = AudioSegment.from_mp3("voice_raw.mp3")
# modulation: lower pitch -2 semitones, slower, add slight echo feel
voice = voice._spawn(voice.raw_data, overrides={
    "frame_rate": int(voice.frame_rate * 0.92)  # lower pitch + slower
}).set_frame_rate(44100)
voice = voice.fade_in(500).fade_out(800)
voice.export("voice_modulated.mp3", format="mp3")
print("Voice done: voice_modulated.mp3")
print("Mux: ffmpeg -i out.mp4 -i voice_modulated.mp3 -c:v copy -c:a aac -shortest final.mp4")
