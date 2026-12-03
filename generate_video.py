import json
import os
import subprocess
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

OUTPUT_VIDEO = "Story_Reel_Chef_Owner.mp4"
WIDTH, HEIGHT = 720, 1280
FPS = 30

# 10 scenes totaling 76.0 seconds matching the uploaded story structure
SCENES = [
    {
        "id": "peek_steal",
        "duration": 10.0,
        "caption": "ರೆಸ್ಟೋರೆಂಟ್ ಮಾಲೀಕ ತನ್ನ ಹೆಡ್ ಶೆಫ್ ಕಳ್ಳತನ ಮಾಡುತ್ತಿದ್ದದ್ದನ್ನ ಗಮನಿಸಿದ...",
        "zoom_from": 1.0,
        "zoom_to": 1.12,
    },
    {
        "id": "dilemma",
        "duration": 6.0,
        "caption": "ಶೆಫ್ ಕೆಲಸದಲ್ಲಿ ಎತ್ತಿದ ಕೈ! ತೆಗೆದು ಹಾಕಿದರೆ ಬಿಸಿನೆಸ್‌ಗೆ ದೊಡ್ಡ ಹೊಡೆತ...",
        "zoom_from": 1.06,
        "zoom_to": 1.0,
    },
    {
        "id": "idea",
        "duration": 4.0,
        "caption": "ಹಾಗಾಗಿ ಮಾಲೀಕ ಒಂದು ವಿಚಿತ್ರ ಉಪಾಯ ಮಾಡಿದ 💡",
        "zoom_from": 1.0,
        "zoom_to": 1.14,
    },
    {
        "id": "gift_basket",
        "duration": 8.0,
        "caption": "ಕ್ಯಾಬಿನ್‌ಗೆ ಕರೆಸಿ ದುಬಾರಿ ಟೀ, ವೈನ್, ಮೆಡಿಸಿನ್ಸ್ ಮತ್ತು ಕ್ಯಾಶ್ ಗಿಫ್ಟ್ ಕೊಟ್ಟರು!",
        "zoom_from": 1.0,
        "zoom_to": 1.12,
    },
    {
        "id": "chef_shock",
        "duration": 5.0,
        "caption": "ಗಿಫ್ಟ್ ನೋಡಿ ಹೆಡ್ ಶೆಫ್‌ಗೆ ಫುಲ್ ಶಾಕ್ ಆಯ್ತು! 😱",
        "zoom_from": 1.08,
        "zoom_to": 1.0,
    },
    {
        "id": "owner_kindness",
        "duration": 9.0,
        "caption": "“ನಿನಗೆ ದುಡ್ಡಿನ ಕಷ್ಟ ಇರಬಹುದು ಅನ್ನಿಸ್ತು, ಅದಕ್ಕೆ ಈ ಸಣ್ಣ ಗಿಫ್ಟ್...”",
        "zoom_from": 1.0,
        "zoom_to": 1.10,
    },
    {
        "id": "floor_crack",
        "duration": 6.0,
        "caption": "ಶೆಫ್‌ಗೆ ಕಾಲ ಕೆಳಗಿನ ನೆಲವೇ ಕುಸಿದಂತಾಯಿತು... ಮಾತಾಡಲು ಪದಗಳೇ ಸಿಗಲಿಲ್ಲ!",
        "zoom_from": 1.0,
        "zoom_to": 1.15,
    },
    {
        "id": "hard_work",
        "duration": 8.0,
        "caption": "ಆ ದಿನದಿಂದ ಕಿಚನ್‌ನಿಂದ ಒಂದು ವಸ್ತುವೂ ಕಾಣೆಯಾಗಲಿಲ್ಲ — ಡಬಲ್ ಶ್ರಮ ಹಾಕಿದ!",
        "zoom_from": 1.0,
        "zoom_to": 1.12,
    },
    {
        "id": "psychology_label",
        "duration": 11.0,
        "caption": "ಜವಾಬ್ದಾರಿಯುತ ವ್ಯಕ್ತಿ ಅನ್ನುವ ಲೇಬಲ್ ಕೊಟ್ಟಾಗ ಮೆದುಳು ತಾನಾಗಿಯೇ ಬದಲಾಗುತ್ತೆ!",
        "zoom_from": 1.0,
        "zoom_to": 1.10,
    },
    {
        "id": "respect_moral",
        "duration": 9.0,
        "caption": "ತಪ್ಪು ಮಾಡಿದಾಗಲೂ ಗೌರವ ಕೊಟ್ಟರೆ ಅವರ ಆತ್ಮಸಾಕ್ಷಿಯೇ ಅವರನ್ನ ಬದಲಾಯಿಸುತ್ತೆ ❤️",
        "zoom_from": 1.04,
        "zoom_to": 1.14,
    },
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 720px; height: 1280px; overflow: hidden;
    background: #000;
    font-family: 'Nirmala UI', 'Noto Sans Kannada', 'Segoe UI', sans-serif;
    display: flex; flex-direction: column; justify-content: space-between; align-items: center;
  }
  .top-bar {
    width: 100%; height: 185px; background: #000;
    display: flex; align-items: flex-end; justify-content: center;
    padding-bottom: 24px; z-index: 5;
  }
  .hook-text {
    color: #ffe600;
    font-size: 46px;
    font-weight: 900;
    letter-spacing: 1px;
    text-shadow: 0 3px 14px rgba(255, 230, 0, 0.45);
  }
  .stage-wrap {
    width: 720px; height: 900px; position: relative; overflow: hidden;
    background: #1b1b1b;
  }
  canvas { width: 720px; height: 900px; display: block; }
  .watermark {
    position: absolute; bottom: 16px; left: 50%; transform: translateX(-50%);
    color: rgba(255,255,255,0.42); font-size: 28px; font-weight: 800;
    letter-spacing: 1px; pointer-events: none;
  }
  .bottom-bar {
    width: 100%; height: 195px; background: #000;
    display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
    padding: 20px 34px 0; text-align: center; z-index: 5;
  }
  .caption-box {
    color: #ffffff;
    font-size: 30px;
    font-weight: 700;
    line-height: 1.38;
    min-height: 84px;
  }
  .pbar-wrap {
    width: 640px; height: 6px; background: rgba(255,255,255,0.18);
    border-radius: 6px; margin-top: 16px; overflow: hidden;
  }
  .pbar { height: 100%; background: #ffe600; width: 0%; }
</style>
</head>
<body>
  <div class="top-bar">
    <div class="hook-text" id="hookText">ಕೊನೆವರೆಗೂ ನೋಡಿ..! ✋</div>
  </div>
  <div class="stage-wrap">
    <canvas id="sceneCanvas" width="720" height="900"></canvas>
    <div class="watermark">Yochne.maadu</div>
  </div>
  <div class="bottom-bar">
    <div class="caption-box" id="captionBox"></div>
    <div class="pbar-wrap"><div class="pbar" id="pbar"></div></div>
  </div>

<script>
const SCENES = __SCENES_JSON__;
const TOTAL_DURATION = SCENES.reduce((a, s) => a + s.duration, 0);
const canvas = document.getElementById('sceneCanvas');
const ctx = canvas.getContext('2d');
const captionBox = document.getElementById('captionBox');
const pbar = document.getElementById('pbar');
const hookText = document.getElementById('hookText');

function drawKitchenBg() {
  // Mint tile wall
  ctx.fillStyle = '#cbe7d8';
  ctx.fillRect(0, 0, 720, 620);
  ctx.strokeStyle = 'rgba(0,0,0,0.08)';
  ctx.lineWidth = 2;
  for (let x = 0; x <= 720; x += 60) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 620); ctx.stroke();
  }
  for (let y = 0; y <= 620; y += 60) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(720, y); ctx.stroke();
  }
  // Checkered floor
  ctx.fillStyle = '#aeb6bf';
  ctx.fillRect(0, 620, 720, 280);
  for (let r = 0; r < 5; r++) {
    for (let c = 0; c < 10; c++) {
      if ((r + c) % 2 === 0) {
        ctx.fillStyle = '#d5dbdb';
        ctx.fillRect(c * 72, 620 + r * 56, 72, 56);
      }
    }
  }
  // Stove & exhaust hood
  ctx.fillStyle = '#7f8c8d';
  ctx.fillRect(230, 80, 260, 140);
  ctx.fillStyle = '#bdc3c7';
  ctx.beginPath();
  ctx.moveTo(230, 220); ctx.lineTo(490, 220); ctx.lineTo(540, 290); ctx.lineTo(180, 290);
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#95a5a6';
  ctx.fillRect(200, 440, 320, 180);
  // Pantry shelf on left
  ctx.fillStyle = '#8e6b4e';
  ctx.fillRect(20, 180, 145, 440);
  const jarColors = ['#e74c3c', '#f1c40f', '#2ecc71', '#e67e22', '#9b59b6'];
  for (let row = 0; row < 4; row++) {
    ctx.fillStyle = '#5d4037';
    ctx.fillRect(20, 250 + row * 95, 145, 10);
    for (let j = 0; j < 3; j++) {
      ctx.fillStyle = jarColors[(row + j) % jarColors.length];
      ctx.fillRect(32 + j * 42, 205 + row * 95, 30, 45);
    }
  }
}

function drawOfficeBg() {
  // Warm office walls
  ctx.fillStyle = '#e6c89c';
  ctx.fillRect(0, 0, 720, 620);
  // Floor
  ctx.fillStyle = '#9e7348';
  ctx.fillRect(0, 620, 720, 280);
  // Window with blinds on left
  ctx.fillStyle = '#fff5d6';
  ctx.fillRect(25, 120, 175, 310);
  ctx.strokeStyle = '#6e4726';
  ctx.lineWidth = 8;
  ctx.strokeRect(25, 120, 175, 310);
  ctx.lineWidth = 3;
  for (let y = 140; y < 420; y += 22) {
    ctx.beginPath(); ctx.moveTo(25, y); ctx.lineTo(200, y); ctx.stroke();
  }
  // Framed wall art
  ctx.fillStyle = '#f8f1e5';
  ctx.fillRect(510, 150, 165, 195);
  ctx.strokeStyle = '#5d4037';
  ctx.lineWidth = 8;
  ctx.strokeRect(510, 150, 165, 195);
  ctx.fillStyle = '#c05621';
  ctx.beginPath(); ctx.arc(575, 240, 42, 0, Math.PI * 2); ctx.fill();
  // Executive leather chair
  ctx.fillStyle = '#3e2723';
  ctx.beginPath(); ctx.roundRect(275, 250, 170, 240, 28); ctx.fill();
}

function drawDesk() {
  ctx.fillStyle = '#6d4423';
  ctx.beginPath(); ctx.roundRect(70, 475, 580, 190, 14); ctx.fill();
  ctx.strokeStyle = '#3e2723';
  ctx.lineWidth = 4;
  ctx.stroke();
  // Laptop
  ctx.fillStyle = '#bdc3c7';
  ctx.beginPath(); ctx.moveTo(120, 425); ctx.lineTo(235, 425); ctx.lineTo(245, 495); ctx.lineTo(130, 495); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#7f8c8d';
  ctx.fillRect(130, 495, 135, 10);
}

function drawStickHead(x, y, r, expr = 'neutral', hasGlasses = false, hasMustache = false, hasChefHat = false) {
  ctx.save();
  ctx.translate(x, y);

  if (hasChefHat) {
    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = '#111';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(-28, -r - 24, 24, 0, Math.PI * 2);
    ctx.arc(0, -r - 34, 28, 0, Math.PI * 2);
    ctx.arc(28, -r - 24, 24, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.fillRect(-34, -r - 22, 68, 28);
    ctx.strokeRect(-34, -r - 22, 68, 28);
  }

  // Head circle
  ctx.fillStyle = '#ffffff';
  ctx.strokeStyle = '#111111';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(0, 0, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Hair for owner/boy
  if (!hasChefHat) {
    ctx.fillStyle = '#111111';
    ctx.beginPath();
    ctx.arc(0, -6, r + 2, Math.PI * 1.05, Math.PI * 1.98);
    ctx.fill();
  }

  // Eyes
  ctx.fillStyle = '#111';
  if (expr === 'shock') {
    ctx.beginPath(); ctx.arc(-18, -8, 12, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(18, -8, 12, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(-18, -8, 3, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(18, -8, 3, 0, Math.PI * 2); ctx.fill();
  } else {
    ctx.beginPath(); ctx.arc(-17, -8, 5, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(17, -8, 5, 0, Math.PI * 2); ctx.fill();
  }

  // Eyebrows
  ctx.lineWidth = 4;
  if (expr === 'sad' || expr === 'guilty') {
    ctx.beginPath(); ctx.moveTo(-28, -18); ctx.lineTo(-8, -24); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(8, -24); ctx.lineTo(28, -18); ctx.stroke();
  } else if (expr === 'determined') {
    ctx.beginPath(); ctx.moveTo(-28, -24); ctx.lineTo(-8, -16); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(8, -16); ctx.lineTo(28, -24); ctx.stroke();
  }

  if (hasGlasses) {
    ctx.strokeStyle = '#111';
    ctx.lineWidth = 4;
    ctx.strokeRect(-33, -20, 28, 20);
    ctx.strokeRect(5, -20, 28, 20);
    ctx.beginPath(); ctx.moveTo(-5, -10); ctx.lineTo(5, -10); ctx.stroke();
  }

  if (hasMustache) {
    ctx.fillStyle = '#111';
    ctx.beginPath();
    ctx.ellipse(-11, 10, 11, 5, -0.2, 0, Math.PI * 2);
    ctx.ellipse(11, 10, 11, 5, 0.2, 0, Math.PI * 2);
    ctx.fill();
  }

  // Mouth
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 4;
  ctx.beginPath();
  if (expr === 'smile' || expr === 'determined') {
    ctx.arc(0, 16, 16, 0.15 * Math.PI, 0.85 * Math.PI);
  } else if (expr === 'shock') {
    ctx.ellipse(0, 24, 13, 18, 0, 0, Math.PI * 2);
  } else if (expr === 'sad' || expr === 'guilty') {
    ctx.arc(0, 32, 15, 1.15 * Math.PI, 1.85 * Math.PI);
  } else {
    ctx.moveTo(-14, 22); ctx.lineTo(14, 22);
  }
  ctx.stroke();
  ctx.restore();
}

function drawOwnerBody(x, y, armPose = 'normal') {
  ctx.save();
  ctx.translate(x, y);
  // Shirt + dark waistcoat
  ctx.fillStyle = '#f5e6d3';
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 4;
  ctx.beginPath(); ctx.roundRect(-42, 0, 84, 145, 14); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#2c3e50';
  ctx.beginPath(); ctx.roundRect(-36, 0, 72, 145, 10); ctx.fill(); ctx.stroke();
  // Tie
  ctx.fillStyle = '#c0392b';
  ctx.beginPath(); ctx.moveTo(0, 5); ctx.lineTo(-9, 95); ctx.lineTo(0, 110); ctx.lineTo(9, 95); ctx.closePath(); ctx.fill();

  // Arms
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 6;
  if (armPose === 'think') {
    ctx.beginPath(); ctx.moveTo(-40, 20); ctx.lineTo(-65, 95); ctx.lineTo(-10, 115); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(40, 20); ctx.lineTo(75, -10); ctx.lineTo(22, -48); ctx.stroke();
  } else if (armPose === 'wave') {
    ctx.beginPath(); ctx.moveTo(-40, 20); ctx.lineTo(-105, -35); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(40, 20); ctx.lineTo(65, 110); ctx.stroke();
  } else {
    ctx.beginPath(); ctx.moveTo(-40, 20); ctx.lineTo(-65, 110); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(40, 20); ctx.lineTo(95, 75); ctx.stroke();
  }
  ctx.restore();
}

function drawChefBody(x, y, pose = 'stand') {
  ctx.save();
  ctx.translate(x, y);
  // Chef coat
  ctx.fillStyle = '#ffffff';
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 4;
  ctx.beginPath(); ctx.roundRect(-44, 0, 88, 145, 14); ctx.fill(); ctx.stroke();
  // Red neckerchief
  ctx.fillStyle = '#c0392b';
  ctx.beginPath(); ctx.moveTo(-22, 0); ctx.lineTo(22, 0); ctx.lineTo(0, 26); ctx.closePath(); ctx.fill();
  // Black apron
  ctx.fillStyle = '#2d3436';
  ctx.fillRect(-44, 95, 88, 110);
  ctx.strokeRect(-44, 95, 88, 110);

  // Legs
  ctx.strokeStyle = '#111';
  ctx.lineWidth = 7;
  ctx.beginPath(); ctx.moveTo(-20, 205); ctx.lineTo(-24, 305); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(20, 205); ctx.lineTo(24, 305); ctx.stroke();

  // Arms
  if (pose === 'hands_on_hips') {
    ctx.beginPath(); ctx.moveTo(-44, 20); ctx.lineTo(-82, 65); ctx.lineTo(-44, 100); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(44, 20); ctx.lineTo(82, 65); ctx.lineTo(44, 100); ctx.stroke();
  } else {
    ctx.beginPath(); ctx.moveTo(-44, 20); ctx.lineTo(-62, 115); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(44, 20); ctx.lineTo(62, 115); ctx.stroke();
  }
  ctx.restore();
}

function drawGiftBasket(cx, cy, scale = 1.0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(scale, scale);

  // Tea tin
  ctx.fillStyle = '#1e5631';
  ctx.strokeStyle = '#d4af37';
  ctx.lineWidth = 4;
  ctx.fillRect(-130, -120, 95, 130);
  ctx.strokeRect(-130, -120, 95, 130);

  // Bottle
  ctx.fillStyle = '#5c1a1b';
  ctx.fillRect(-15, -165, 44, 175);
  ctx.fillStyle = '#d4af37';
  ctx.fillRect(-7, -185, 28, 25);

  // Medicine boxes
  ctx.fillStyle = '#ffffff';
  ctx.strokeStyle = '#2980b9';
  ctx.lineWidth = 3;
  ctx.fillRect(45, -105, 55, 105);
  ctx.strokeRect(45, -105, 55, 105);
  ctx.fillStyle = '#2980b9';
  ctx.fillRect(67, -75, 12, 36);
  ctx.fillRect(55, -63, 36, 12);

  // Cash notes fan
  for (let i = 0; i < 4; i++) {
    ctx.save();
    ctx.translate(25 + i * 16, -25);
    ctx.rotate(-0.25 + i * 0.14);
    ctx.fillStyle = i % 2 === 0 ? '#7dcea0' : '#f5b041';
    ctx.strokeStyle = '#145a32';
    ctx.lineWidth = 2;
    ctx.fillRect(0, -40, 75, 42);
    ctx.strokeRect(0, -40, 75, 42);
    ctx.restore();
  }

  // Woven basket base
  ctx.fillStyle = '#c87d32';
  ctx.strokeStyle = '#5d3a1a';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(-165, 0); ctx.lineTo(165, 0); ctx.lineTo(135, 115); ctx.lineTo(-135, 115);
  ctx.closePath(); ctx.fill(); ctx.stroke();

  // Red ribbon bow
  ctx.fillStyle = '#c0392b';
  ctx.beginPath(); ctx.ellipse(-28, 12, 26, 14, -0.3, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(28, 12, 26, 14, 0.3, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(0, 12, 12, 0, Math.PI * 2); ctx.fill();

  ctx.restore();
}

window.renderAtTime = function(t) {
  let elapsed = 0, scene = SCENES[SCENES.length - 1], localT = 0;
  for (const s of SCENES) {
    if (t < elapsed + s.duration) {
      scene = s; localT = t - elapsed; break;
    }
    elapsed += s.duration;
  }

  const prog = localT / scene.duration;
  const zoom = scene.zoom_from + (scene.zoom_to - scene.zoom_from) * prog;
  const bob = Math.sin(t * 4.5) * 4;

  pbar.style.width = `${Math.min(100, (t / TOTAL_DURATION) * 100)}%`;
  captionBox.textContent = scene.caption;
  hookText.style.transform = `scale(${1 + Math.sin(t * 3) * 0.025})`;

  ctx.save();
  ctx.clearRect(0, 0, 720, 900);
  ctx.translate(360, 450);
  ctx.scale(zoom, zoom);
  ctx.translate(-360, -450);

  if (scene.id === 'peek_steal') {
    drawKitchenBg();
    const sneakX = 330 + Math.sin(localT * 1.4) * 35;
    drawChefBody(sneakX, 390 + bob, 'stand');
    drawStickHead(sneakX, 330 + bob, 46, 'guilty', false, false, true);
    // Grocery bag in chef hands
    ctx.fillStyle = '#b9935a';
    ctx.fillRect(sneakX - 45, 435 + bob, 90, 95);
    ctx.fillStyle = '#27ae60';
    ctx.beginPath(); ctx.arc(sneakX - 15, 428 + bob, 18, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#e74c3c';
    ctx.beginPath(); ctx.arc(sneakX + 20, 432 + bob, 16, 0, Math.PI * 2); ctx.fill();

    // Porthole door frame on left with owner peeking
    ctx.fillStyle = '#7f8c8d';
    ctx.fillRect(0, 0, 145, 900);
    drawOwnerBody(95, 470, 'normal');
    drawStickHead(115, 405, 52, 'shock', true, true, false);
  } else if (scene.id === 'dilemma') {
    drawOfficeBg();
    drawOwnerBody(340, 390 + bob, 'think');
    drawStickHead(340, 325 + bob, 54, 'sad', true, true, false);
    // Question marks floating
    ctx.fillStyle = '#c0392b';
    ctx.font = '900 54px sans-serif';
    ctx.fillText('?', 235, 250 - bob);
    ctx.fillText('?', 435, 235 + bob);
  } else if (scene.id === 'idea') {
    drawOfficeBg();
    drawOwnerBody(360, 390, 'think');
    drawStickHead(360, 325, 54, 'smile', true, true, false);
    drawDesk();
    // Glowing lightbulb
    const glow = 0.65 + 0.35 * Math.sin(t * 10);
    ctx.fillStyle = `rgba(255, 230, 0, ${glow})`;
    ctx.beginPath(); ctx.arc(360, 175, 56, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffe600';
    ctx.strokeStyle = '#111';
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.arc(360, 175, 34, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#7f8c8d';
    ctx.fillRect(346, 205, 28, 18);
  } else if (scene.id === 'gift_basket') {
    drawOfficeBg();
    drawOwnerBody(360, 330, 'smile');
    drawStickHead(360, 272, 44, 'smile', true, true, false);
    drawDesk();
    drawGiftBasket(360, 660 + bob * 0.5, 1.15);
  } else if (scene.id === 'chef_shock') {
    drawOfficeBg();
    drawChefBody(360, 385, 'stand');
    drawStickHead(360, 320, 56, 'shock', false, false, true);
    drawGiftBasket(360, 545, 0.72);
    // Shock lines
    ctx.strokeStyle = '#111';
    ctx.lineWidth = 5;
    for (let a = -0.8; a <= 0.8; a += 0.4) {
      ctx.beginPath();
      ctx.moveTo(360 + Math.sin(a) * 110, 250 - Math.cos(a) * 60);
      ctx.lineTo(360 + Math.sin(a) * 145, 250 - Math.cos(a) * 85);
      ctx.stroke();
    }
  } else if (scene.id === 'owner_kindness') {
    drawOfficeBg();
    drawOwnerBody(460, 355 + bob * 0.5, 'wave');
    drawStickHead(460, 295 + bob * 0.5, 48, 'smile', true, true, false);
    drawDesk();
    // Chef foreground back-shoulder + basket
    drawChefBody(190, 480, 'stand');
    drawStickHead(190, 415, 52, 'neutral', false, false, true);
    drawGiftBasket(310, 610, 0.68);
  } else if (scene.id === 'floor_crack') {
    drawOfficeBg();
    drawDesk();
    // Ground cracks under chef
    ctx.strokeStyle = '#2c1e16';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(110, 770); ctx.lineTo(240, 735); ctx.lineTo(350, 765); ctx.lineTo(490, 730); ctx.lineTo(610, 780);
    ctx.moveTo(240, 735); ctx.lineTo(290, 830);
    ctx.moveTo(410, 750); ctx.lineTo(450, 845);
    ctx.stroke();

    drawChefBody(360, 430 + bob, 'stand');
    drawStickHead(360, 365 + bob, 52, 'guilty', false, false, true);
    drawGiftBasket(360, 565 + bob, 0.65);
  } else if (scene.id === 'hard_work') {
    drawKitchenBg();
    drawChefBody(360, 385 + bob, 'hands_on_hips');
    drawStickHead(360, 320 + bob, 54, 'determined', false, false, true);
    // Sparkles around spotless kitchen
    ctx.fillStyle = '#ffe600';
    for (let i = 0; i < 6; i++) {
      const sx = 120 + i * 95;
      const sy = 160 + ((i % 2) * 140) + Math.sin(t * 6 + i) * 12;
      ctx.beginPath(); ctx.arc(sx, sy, 8, 0, Math.PI * 2); ctx.fill();
    }
  } else if (scene.id === 'psychology_label') {
    // Clean psychology explanation backdrop
    const grad = ctx.createRadialGradient(360, 420, 40, 360, 420, 460);
    grad.addColorStop(0, '#ffffff');
    grad.addColorStop(1, '#cfe4f7');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 720, 900);

    drawChefBody(360, 395 + bob, 'stand');
    drawStickHead(360, 330 + bob, 56, 'smile', false, false, false);
    // Glowing green "Responsible" badge on chest
    ctx.fillStyle = '#27ae60';
    ctx.strokeStyle = '#f1c40f';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(395, 435); ctx.lineTo(425, 445); ctx.lineTo(420, 478); ctx.lineTo(395, 492); ctx.lineTo(370, 478); ctx.lineTo(365, 445);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  } else if (scene.id === 'respect_moral') {
    const grad = ctx.createRadialGradient(360, 420, 40, 360, 420, 460);
    grad.addColorStop(0, '#fff9e6');
    grad.addColorStop(1, '#f9d5a7');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 720, 900);

    // Owner and Chef standing side by side smiling
    drawOwnerBody(250, 400 + bob, 'smile');
    drawStickHead(250, 338 + bob, 50, 'smile', true, true, false);
    drawChefBody(470, 400 - bob, 'hands_on_hips');
    drawStickHead(470, 338 - bob, 50, 'smile', false, false, true);
  }

  ctx.restore();
};
</script>
</body>
</html>
"""


def build_video():
    total_duration = sum(s["duration"] for s in SCENES)
    total_frames = int(total_duration * FPS)
    html_content = HTML_TEMPLATE.replace("__SCENES_JSON__", json.dumps(SCENES, ensure_ascii=False))

    html_path = os.path.abspath("temp_story_reel.html")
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
    print(f"Done! Saved 76s story video to: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    build_video()
