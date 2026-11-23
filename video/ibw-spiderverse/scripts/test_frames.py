import sys, time
import cv2, numpy as np
import render as R
srcs = [int(a) for a in sys.argv[1:]]
for s in srcs:
    i = s if s < 0 else R.PRE + s - 1
    if s < 0: i = -s  # negative = raw output index
    t = time.time()
    f = R.render_frame(i)
    cv2.imwrite(f"../work/test/{i:05d}.png", cv2.cvtColor((f * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    print(i, s, f"{time.time()-t:.2f}s", flush=True)
