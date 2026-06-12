"""Capture an RGB frame + depth, ask Moondream (via Ollama) about it, speak the answer.

Usage:
    python3 talking_eye.py "Describe what you see."
    python3 talking_eye.py "What objects are on the desk?"

Requires Ollama running locally with the `moondream` model pulled:
    ollama serve &
    ollama pull moondream

Moondream is a literal visual-question-answering model: it's great at grounded
questions ("what color is the shirt?", "how many people?") but not opinions/jokes.
Some phrasings make it return an empty answer, so we retry + fall back.
"""
import sys
import pyrealsense2 as rs
import numpy as np
import subprocess, base64, json, io, urllib.request
from PIL import Image


def say(text):
    subprocess.run(["espeak-ng", text, "-w", "/tmp/say.wav"])
    subprocess.run(["pw-play", "/tmp/say.wav"])


def ask_moondream(jpg_bytes, prompt):
    payload = json.dumps({
        "model": "moondream",
        "prompt": prompt,
        "images": [base64.b64encode(jpg_bytes).decode()],
        "stream": False,
    }).encode()
    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read())["response"].strip()


question = sys.argv[1] if len(sys.argv) > 1 else "Describe what you see."

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.rgb8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
align = rs.align(rs.stream.color)
pipeline.start(config)
print("Camera started, capturing a frame...")
try:
    for _ in range(30):                          # let exposure settle
        frames = pipeline.wait_for_frames()
    frames = align.process(frames)
    color = frames.get_color_frame()
    depth = frames.get_depth_frame()

    img = np.asanyarray(color.get_data())
    pil = Image.fromarray(img)
    pil.save("/tmp/frame.jpg")                    # saved so you can inspect it
    buf = io.BytesIO(); pil.save(buf, format="JPEG"); jpg = buf.getvalue()

    cdist = depth.get_distance(depth.get_width() // 2, depth.get_height() // 2)

    print("Question:", question)
    print("Thinking... (15-30s on the Pi)")
    answer = ask_moondream(jpg, question)
    if not answer:                                # some prompts make it bail
        answer = ask_moondream(jpg, "Describe what you see in detail.")
    if not answer:
        answer = "I am not sure what I am looking at."
    print("Moondream:", answer)

    if cdist > 0:
        msg = f"{answer} The center is about {round(cdist*100)} centimeters away."
    else:
        msg = answer
    print("Speaking:", msg)
    say(msg)
finally:
    pipeline.stop()
