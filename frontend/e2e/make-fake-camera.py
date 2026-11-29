"""Write a Y4M clip (empty room, no person) for Chrome's fake camera: --use-file-for-fake-video-capture."""
import sys

import numpy as np

w, h, n = 360, 640, 30
out = sys.argv[1] if len(sys.argv) > 1 else "e2e/empty-room.y4m"
rng = np.random.default_rng(0)
with open(out, "wb") as f:
    f.write(f"YUV4MPEG2 W{w} H{h} F30:1 Ip A1:1 C420jpeg\n".encode())
    for i in range(n):
        y = np.clip(150 + rng.normal(0, 6, (h, w)), 0, 255).astype(np.uint8)
        y[int(h * 0.75):, :] = 110  # floor
        f.write(b"FRAME\n" + y.tobytes() + np.full((h // 2) * (w // 2) * 2, 128, np.uint8).tobytes())
print("wrote", out)
