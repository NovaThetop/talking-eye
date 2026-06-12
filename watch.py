"""Real-time depth narrator: speaks your movement, distance, and direction.

Runs ~30x/second on depth data alone (no AI model), so it's responsive.
Speaks roughly every 3 seconds via espeak-ng -> pw-play (PipeWire -> Bluetooth).
Ctrl+C to stop.
"""
import pyrealsense2 as rs
import numpy as np
import subprocess, time


def say(text):
    subprocess.run(["espeak-ng", text, "-w", "/tmp/say.wav"])
    subprocess.run(["pw-play", "/tmp/say.wav"])


pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
pipeline.start(config)

prev = None
last_spoke = 0.0
prev_dist = None
print("Watching... move around! Ctrl+C to stop")
try:
    while True:
        frames = pipeline.wait_for_frames()
        depth = frames.get_depth_frame()
        d = np.asanyarray(depth.get_data()).astype(np.float32) * depth.get_units()
        h, w = d.shape
        cdist = float(d[h // 2, w // 2])

        motion = 0.0
        if prev is not None:
            mask = (d > 0) & (prev > 0)
            if mask.any():
                motion = float(np.mean(np.abs(d - prev)[mask]))
        prev = d

        now = time.time()
        if now - last_spoke > 3:                 # speak every ~3 seconds
            if cdist <= 0:
                msg = "I can't see anything in front of me"
            else:
                cm = round(cdist * 100)
                if motion > 0.05:
                    move = "You are moving a lot"
                elif motion > 0.015:
                    move = "You are moving a little"
                else:
                    move = "You are holding still"
                direction = ""
                if prev_dist is not None and cdist > 0:
                    if cdist - prev_dist > 0.15:
                        direction = ", moving away"
                    elif prev_dist - cdist > 0.15:
                        direction = ", coming closer"
                msg = f"{move}, about {cm} centimeters away{direction}"
                prev_dist = cdist
            print(msg)
            say(msg)
            last_spoke = time.time()
finally:
    pipeline.stop()
