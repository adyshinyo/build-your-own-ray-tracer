import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ray_tracer import default_scene, render, write_png

if __name__ == "__main__":
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 640
    height = width * 9 // 16
    start = time.time()
    pixels = render(default_scene(), width, height)
    out = os.path.join(os.path.dirname(__file__), "..", "render.png")
    write_png(out, pixels)
    print(f"Render {width}x{height} selesai dalam {time.time() - start:.1f} detik")
    print(f"Tersimpan: {os.path.abspath(out)}")
