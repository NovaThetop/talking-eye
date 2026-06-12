"""Print the distance to the center of the camera's view (RealSense depth)."""
import pyrealsense2 as rs

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
pipeline.start(config)
print("Camera started. Reading center distance...")
try:
    for _ in range(30):          # let auto-exposure settle
        frames = pipeline.wait_for_frames()
    depth = frames.get_depth_frame()
    w, h = depth.get_width(), depth.get_height()
    dist = depth.get_distance(w // 2, h // 2)
    if dist == 0:
        print("Center: no reading (too close/far or reflective surface)")
    else:
        print(f"Center distance: {dist:.2f} m  ({dist*100:.0f} cm)")
finally:
    pipeline.stop()
