"""Re-render the IBW Main Day background loop (pattern on) at 3240x1080 for the intro/outro."""
import os, sys
sys.path.insert(0, r"C:/Users/USER/ibw-reel-generator/generator")
os.chdir(r"C:/Users/USER/ibw-reel-generator")
import engine, share_all
OUT = r"C:/Users/USER/ibw-interview-sekar/gfx/bg_ibw.mp4"
job = share_all.share_job(engine.RenderJob, "background", pattern=True)
job.scale = 3240 / job.SIZE[0]
job.files = [OUT]
def enc(w, h, frames):
    return ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(engine.FPS),
            "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", "-vf", engine.YUV_709, "-an", OUT]
job.encoder_args = enc
job.run()
print(job.state, job.error, job.SIZE)
