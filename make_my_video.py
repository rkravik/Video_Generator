# make_my_video.py - FULL UPDATED FINAL
# pip install pillow gtts pydub

from PIL import Image, ImageDraw, ImageFont
import os, urllib.request, shutil, subprocess

W, H = 1080, 1350
OUT = "my_frames"
LONG = "long_frames"
os.makedirs(OUT, exist_ok=True)
os.makedirs(LONG, exist_ok=True)

FONT_BIG = "NotoSansKannada-Bold.ttf"
FONT_SMALL = "NotoSansKannada-Regular.ttf"

def ensure_fonts():
    urls = {
        FONT_BIG: "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansKannada/NotoSansKannada-Bold.ttf",
        FONT_SMALL: "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansKannada/NotoSansKannada-Regular.ttf"
    }
    for name, url in urls.items():
        if not os.path.exists(name):
            print(f"Downloading {name}...")
            urllib.request.urlretrieve(url, name)
            print(f"Saved {name}")

ensure_fonts()

def get_font(size, bold=True):
    path = FONT_BIG if bold else FONT_SMALL
    try:
        return ImageFont.truetype(path, size)
    except Exception as e:
        print("Font fallback:", e)
        return ImageFont.load_default()

def torn_paper(d, text, y=1000):
    d.rounded_rectangle([40, y, W-40, y+230], radius=8, fill=(246,238,221))
    if "|" in text:
        a,b = text.split("|")
        d.text((W//2, y+65), a, font=get_font(38), fill=(30,30,30), anchor="mm")
        d.text((W//2, y+145), b, font=get_font(38), fill=(200,40,30), anchor="mm")
    else:
        d.text((W//2, y+115), text, font=get_font(38), fill=(30,30,30), anchor="mm")

def draw_man(d, x, y, pose="sit"):
    d.ellipse([x-35, y-110, x+35, y-40], fill=(255,205,160), outline=(60,40,30), width=3)
    d.ellipse([x-12, y-85, x-4, y-77], fill=(0,0,0))
    d.ellipse([x+8, y-85, x+16, y-77], fill=(0,0,0))
    if pose == "sit":
        d.rectangle([x-30, y-40, x+30, y+50], fill=(180,180,190))
        d.rectangle([x-30, y+50, x+10, y+140], fill=(60,60,70))
        d.rectangle([x+10, y+50, x+30, y+140], fill=(60,60,70))
    elif pose == "lie":
        d.rectangle([x-90, y-20, x+90, y+30], fill=(200,80,70))

def bedroom(night=True, pose="sit", text=""):
    bg = (35,40,90) if night else (255,180,90)
    img = Image.new("RGB", (W,H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([580,110,990,570], fill=(20,30,70) if night else (255,220,130), outline=(170,110,50), width=10)
    d.line([785,110,785,570], fill=(170,110,50), width=6)
    d.line([580,340,990,340], fill=(170,110,50), width=6)
    if night:
        d.ellipse([860,160,940,240], fill=(255,255,220))
    else:
        d.ellipse([850,180,950,280], fill=(255,200,50))
    d.rectangle([70,620,540,730], fill=(130,85,50))
    d.rectangle([80,580,540,650], fill=(255,255,255))
    d.rectangle([80,640,540,730], fill=(185,70,60))
    d.rectangle([830,630,960,770], fill=(170,110,60))
    d.polygon([(855,630),(935,630),(895,540)], fill=(255,230,120))
    d.rectangle([120,180,260,280], fill=(255,255,255), outline=(200,60,60), width=4)
    d.rectangle([110,320,240,420], fill=(255,255,255))
    if pose == "sit":
        draw_man(d, 300, 620, "sit")
    else:
        draw_man(d, 220, 600, "lie")
        d.ellipse([185,555,225,595], fill=(255,205,160))
    torn_paper(d, text)
    return img

def phone_scene(text):
    img = Image.new("RGB", (W,H), (245,235,215))
    d = ImageDraw.Draw(img)
    for x in range(60,W,90):
        for y in range(60,H,90):
            d.ellipse([x-18,y-18,x+18,y+18], outline=(220,120,80), width=3)
    d.rounded_rectangle([310,180,770,950], radius=45, fill=(15,35,50))
    d.text((540,320), "7:42", font=get_font(90), fill="white", anchor="mm")
    d.text((540,410), "3 missed calls", font=get_font(36,False), fill="white", anchor="mm")
    d.rounded_rectangle([350,500,730,610], radius=20, fill=(40,50,80))
    d.text((540,555), "ಅಮ್ಮ - ಎಲ್ಲಿದ್ದೀಯಾ?", font=get_font(36), fill="white", anchor="mm")
    d.rounded_rectangle([350,640,730,750], radius=20, fill=(40,50,80))
    d.text((540,695), "Office Team - Standup?", font=get_font(32), fill="white", anchor="mm")
    torn_paper(d, text)
    return img

def wardrobe_scene(text, taken=False):
    img = Image.new("RGB", (W,H), (210,190,170))
    d = ImageDraw.Draw(img)
    d.rectangle([240,180,840,920], fill=(110,130,150))
    d.rectangle([280,220,800,420], fill=(50,60,80))
    for i,col in enumerate([(80,120,200),(200,60,60),(230,180,60),(60,160,120)]):
        d.rectangle([300+i*120,250,390+i*120,380], fill=col)
    if not taken:
        d.rectangle([380,480,700,660], fill=(255,250,230), outline=(180,140,80), width=4)
        d.text((540,570), "ಹೊಸ ಶರ್ಟ್", font=get_font(36), fill=(200,40,30), anchor="mm")
    torn_paper(d, text)
    return img

def chair_scene(text, empty=False):
    img = Image.new("RGB", (W,H), (165,195,180))
    d = ImageDraw.Draw(img)
    d.ellipse([150,150,210,210], fill=(255,255,255), outline=(100,80,60), width=5)
    d.rectangle([700,140,1020,480], fill=(255,220,160), outline=(80,80,80), width=5)
    d.rectangle([380,380,420,750], fill=(140,90,50))
    d.rectangle([380,540,620,580], fill=(140,90,50))
    d.rectangle([380,740,620,780], fill=(140,90,50))
    if not empty:
        draw_man(d, 500, 540, "sit")
        d.rectangle([620,620,700,700], fill=(255,255,255))
    torn_paper(d, text)
    return img

scenes = [
    bedroom(True, "sit", "ಒಂದು ನಿಮಿಷ|ಯೋಚಿಸಿ ನೋಡು"),
    bedroom(True, "lie", "ಇವತ್ತು ರಾತ್ರಿ|ಕಣ್ಣು ಮುಚ್ಚಿದ್ರೆ ಏನಾಗುತ್ತೆ?"),
    bedroom(False, "sit", "ನಾಳೆ ಬೆಳಿಗ್ಗೆ|ಪ್ರಪಂಚ ನಿಲ್ಲುತ್ತಾ?"),
    phone_scene("ನಿನ್ ಫೋನ್|ರಿಂಗ್ ಆಗ್ತಾನೆ ಇರುತ್ತೆ"),
    phone_scene("ಮೆಸೇಜ್ ಮೇಲೆ|ಮೆಸೇಜ್ ಬರುತ್ತೆ"),
    wardrobe_scene("ಸ್ಪೆಷಲ್ ಡೇಗೆ ಅಂತ|ಇಟ್ಟಿದ್ದ ಹೊಸ ಶರ್ಟ್..."),
    wardrobe_scene("ಅದು ಹಾಗೆ|ಉಳಿದುಬಿಡುತ್ತೆ", taken=True),
    chair_scene("ದಿನಾ ಕಾಫಿ ಕುಡಿತಿದ್ದ|ಆ ಕುರ್ಚಿ ಖಾಲಿ ಆಗುತ್ತೆ"),
    chair_scene("ಮೊದಲು ಎಲ್ಲರೂ|ಅಳ್ತಾರೆ", empty=True),
    chair_scene("ಒಂದು ತಿಂಗಳ ಮೇಲೆ|ಬೇರೆಯವರು ಅಲ್ಲಿ ನಗ್ತಾರೆ", empty=False),
    bedroom(False, "sit", "ಇವತ್ತು ಬದುಕು...|ಇವತ್ತೇ ನಗು"),
    wardrobe_scene("ಆ ಹೊಸ ಶರ್ಟ್...|ಇವತ್ತೇ ಹಾಕ್ಕೋ"),
    chair_scene("ಯಾಕಂದ್ರೆ...|ನಾಳೆ ಯಾರು ನೋಡಿದ್ದಾರೆ?"),
]

for i,img in enumerate(scenes):
    img.save(f"{OUT}/frame_{i:03d}.png")
    print(f"Saved frame {i}")

print(f"Done {len(scenes)} frames in {OUT}")

# --- MAKE LONG FRAMES: 2 SEC PER SCENE ---
idx = 0
for i in range(len(scenes)):
    src = f"{OUT}/frame_{i:03d}.png"
    for r in range(48):
        shutil.copy(src, f"{LONG}/frame_{idx:05d}.png")
        idx += 1
print(f"Made {idx} long frames in {LONG}")

# --- MAKE VIDEO ---
cmd = "ffmpeg -y -framerate 24 -i long_frames/frame_%05d.png -c:v libx264 -pix_fmt yuv420p my_video.mp4"
print(cmd)
subprocess.run(cmd, shell=True)
print("Video done: my_video.mp4")

# --- VOICEOVER ---
try:
    from gtts import gTTS
    from pydub import AudioSegment
    text = """ಒಂದು ನಿಮಿಷ ಯೋಚಿಸಿ ನೋಡು. ಇವತ್ತು ರಾತ್ರಿ ಕಣ್ಣು ಮುಚ್ಚಿದ್ರೆ ಏನಾಗುತ್ತೆ?
    ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಪ್ರಪಂಚ ನಿಲ್ಲುತ್ತಾ? ನಿನ್ ಫೋನ್ ರಿಂಗ್ ಆಗ್ತಾನೆ ಇರುತ್ತೆ.
    ಮೆಸೇಜ್ ಮೇಲೆ ಮೆಸೇಜ್ ಬರುತ್ತೆ. ಸ್ಪೆಷಲ್ ಡೇಗೆ ಅಂತ ಇಟ್ಟಿದ್ದ ಹೊಸ ಶರ್ಟ್ ಅದು ಹಾಗೆ ಉಳಿದುಬಿಡುತ್ತೆ.
    ದಿನಾ ಕಾಫಿ ಕುಡಿತಿದ್ದ ಆ ಕುರ್ಚಿ ಖಾಲಿ ಆಗುತ್ತೆ. ಮೊದಲು ಎಲ್ಲರೂ ಅಳ್ತಾರೆ.
    ಒಂದು ತಿಂಗಳ ಮೇಲೆ ಬೇರೆಯವರು ಅಲ್ಲಿ ನಗ್ತಾರೆ.
    ಇವತ್ತು ಬದುಕು. ಇವತ್ತೇ ನಗು. ಆ ಹೊಸ ಶರ್ಟ್ ಇವತ್ತೇ ಹಾಕ್ಕೋ.
    ಯಾಕಂದ್ರೆ ನಾಳೆ ಯಾರು ನೋಡಿದ್ದಾರೆ?"""
    tts = gTTS(text=text, lang='kn', slow=True)
    tts.save("voice_raw.mp3")
    v = AudioSegment.from_mp3("voice_raw.mp3")
    v = v._spawn(v.raw_data, overrides={"frame_rate": int(v.frame_rate*0.92)}).set_frame_rate(44100)
    v = v.fade_in(400).fade_out(700)
    v.export("voice_final.mp3", format="mp3")
    print("Voice done: voice_final.mp3")
    cmd2 = "ffmpeg -y -i my_video.mp4 -i voice_final.mp3 -c:v copy -c:a aac -shortest final.mp4"
    print(cmd2)
    subprocess.run(cmd2, shell=True)
    print("FINAL DONE: final.mp4")
except Exception as e:
    print("Voice skipped:", e)
    print("Install: pip install gtts pydub")
