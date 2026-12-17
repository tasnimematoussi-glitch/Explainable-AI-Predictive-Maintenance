"""
Records a demo video of SmartMaintain, ready for LinkedIn (MP4, 1920x1080).
Before: the API (uvicorn) and React (npm run dev) must be running. Do NOT run the simulator yourself.
Run from the project folder:   python demo/make_demo.py
"""
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
import requests
from playwright.sync_api import sync_playwright

APP, API = "http://localhost:5173", "http://127.0.0.1:8000"
GITHUB = "github.com/tasnimematoussi-glitch/Explainable-AI-Predictive-Maintenance"
WARMUP = 90                                   # seconds of simulated data before filming
OUT = Path("demo")

CARD = """<body style="margin:0;height:100vh;display:grid;place-items:center;text-align:center;
  background:#34431f;color:#fff;font-family:'Segoe UI',sans-serif"><div>{}</div></body>"""
INTRO = CARD.format("""<h1 style="font-size:72px;color:#c8e05a;margin:0">SmartMaintain</h1>
  <p style="font-size:30px;margin:8px 0 50px">Explainable AI for Predictive Maintenance</p>
  <p style="font-size:38px">What if a machine could tell you <b style="color:#c8e05a">why</b> it is about to fail?</p>""")
OUTRO = CARD.format(f"""<h1 style="font-size:60px;color:#c8e05a;margin:0">SmartMaintain</h1>
  <p style="font-size:30px;margin:30px 0">Random Forest &middot; F1 = 0.885 &middot; 58 of 66 failures detected</p>
  <p style="font-size:26px">React &middot; FastAPI &middot; PostgreSQL &middot; scikit-learn &middot; SHAP</p>
  <p style="font-size:26px;color:#c8e05a;margin-top:40px">{GITHUB}</p>""")


def freeze_with_alert():
    """Run the simulator until a machine is in alert, then stop it so the screen stays stable while filming."""
    sim = subprocess.Popen([sys.executable, "backend/simulator.py"], stdout=subprocess.DEVNULL)
    time.sleep(WARMUP)
    while not any(m["last"] and m["last"]["prediction"] for m in requests.get(f"{API}/machines").json()):
        time.sleep(1)
    sim.terminate()
    machines = [m for m in requests.get(f"{API}/machines").json() if m["last"]]
    return max(machines, key=lambda m: m["last"]["risk"])        # the riskiest machine


def caption(page, text, seconds):
    """Show a subtitle at the bottom of the screen for some seconds."""
    page.evaluate("""t => { let c = document.getElementById('cap');
      if (!c) { c = document.body.appendChild(document.createElement('div')); c.id = 'cap';
        c.style.cssText = 'position:fixed;left:50%;top:92px;transform:translateX(-50%);z-index:99;' +
          'background:#26301bf0;color:#fff;padding:14px 30px;border-radius:14px;font:600 24px Segoe UI,sans-serif'; }
      c.textContent = t; }""", text)
    page.wait_for_timeout(seconds * 1000)


def slide(page, index, start, end, step):
    """Move slider number 'index' smoothly from start to end (one 'step' at a time), like a hand would."""
    n = round(abs(end - start) / step)
    for i in range(n + 1):
        value = round(start + (end - start) * i / n, 1)
        page.locator('input[type="range"]').nth(index).fill(f"{value:g}")   # 300.0 -> "300"
        page.wait_for_timeout(100)


def record(machine):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        size = {"width": 1440, "height": 810}                             # big UI = readable on phones
        context = browser.new_context(viewport=size, record_video_dir=OUT / "raw", record_video_size=size)
        page = context.new_page()

        page.set_content(INTRO)                                           # 1. title
        page.wait_for_timeout(5000)

        page.goto(APP)                                                    # 2. dashboard
        page.wait_for_timeout(2500)
        caption(page, "Live dashboard: 24 machines monitored by a Random Forest model", 5)
        caption(page, "SHAP shows which sensors drive the failure risk", 4)

        page.get_by_role("button", name="Machine Monitoring").click()     # 3. monitoring
        caption(page, "Each machine gets a risk score, updated in real time", 4)
        page.locator(".machine", has_text=machine["id"]).click()
        caption(page, f"{machine['id']} is at risk... and the AI explains why", 6)

        page.get_by_role("button", name="Explainability").click()         # 4. what-if
        caption(page, "What if...? Change the sensors, the AI answers instantly", 3)
        slide(page, 0, 300, 302, 0.1)                                        # air temperature up
        slide(page, 2, 1500, 1340, 10)                                      # speed down
        caption(page, "Small temperature gap + low speed: heat dissipation failure risk", 5)
        slide(page, 1, 310, 312, 0.1)                                        # process temperature up
        caption(page, "Bigger temperature gap: the risk drops. The model found the physical rule by itself", 6)

        page.get_by_role("button", name="History").click()                # 5. history
        page.get_by_label("Alerts only").check()
        caption(page, "Every prediction is stored in PostgreSQL with its explanation", 5)

        page.set_content(OUTRO)                                           # 6. end card
        page.wait_for_timeout(6000)

        context.close()                                                   # saves the raw video
        raw = page.video.path()
        browser.close()
    return raw


if __name__ == "__main__":
    requests.get(f"{API}/stats", timeout=5)                               # stops here if the API is off
    print("1/3 Simulating the fleet until a machine is in alert...")
    machine = freeze_with_alert()
    print(f"2/3 Filming (about 1 min 15 s)... riskiest machine: {machine['id']}")
    raw = record(machine)
    print("3/3 Exporting the MP4...")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", raw,
                    "-vf", "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                    "-movflags", "+faststart", str(OUT / "smartmaintain_demo.mp4")], check=True)
    print("Done:", OUT / "smartmaintain_demo.mp4")
    