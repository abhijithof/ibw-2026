"""Shareable reference set: each stage's videos (screensaver, background, logo loop) in every variation, as
small H.264 MP4s 1920 px wide (IBW / Future Asset Forum 1920x640, Institutional Forum 1920x800) that play
in any player and send easily.
Not for the wall: render those from the dashboard (HAP Q / HAP / ProRes at full size).

    python generator/share_all.py          -> out/Shareable/<stage>/<name>.mp4
    python generator/share_all.py logo     just one kind of video (reel / background / screensaver / logo / countdown)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine  # noqa: E402
import faf  # noqa: E402
import forum  # noqa: E402

SHARE_W = 1920
SHARE = os.path.join(engine.OUT_DIR, "Shareable")
STAGES = {"ibw": "IBW Main Day", "forum": "Institutional Forum", "faf": "Future Asset Forum"}


def share_job(base, mode, **opts):
    """A RenderJob of `base` with manifest options forced (pattern), drawn at 1920 px wide."""

    class Job(base):
        def manifest(self):
            m = super().manifest()
            m.update(opts)
            return m

        def encoder_args(self, w, h, frames):
            return ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                    "-r", str(engine.FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "22",
                    "-pix_fmt", "yuv420p", "-vf", engine.YUV_709, "-movflags", "+faststart", "-an", self.files[0]]

    job = Job(preview=False, formats=["mp4"], mode=mode)
    job.scale = SHARE_W / job.SIZE[0]
    job.preview = True                      # one file, no README
    job.folder = os.path.join(SHARE, STAGES[job.PROJECT])
    job.files = [os.path.join(job.folder, job.NAME + ".mp4")]
    return job


def jobs():
    only = sys.argv[1:]
    for base in (engine.RenderJob, forum.RenderJob):
        for mode in ("reel", "background", "logo"):
            for pattern in (False, True):
                if not only or mode in only:
                    yield share_job(base, mode, pattern=pattern)
    for pattern in (False, True):
        if not only or "countdown" in only:
            yield share_job(engine.RenderJob, "countdown", pattern=pattern)
    for mode in ("background", "screensaver", "logo"):     # the red bands look
        if not only or mode in only:
            yield share_job(faf.RenderJob, mode, bands=True)


if __name__ == "__main__":
    for job in jobs():
        t = time.time()
        job.run()
        size = os.path.getsize(job.files[0]) / 1e6 if os.path.exists(job.files[0]) else 0
        print(f"{job.state:5} {time.time() - t:5.0f}s {size:6.1f} MB  {os.path.relpath(job.files[0], SHARE)}"
              f"  {job.error or ''}", flush=True)
