"""Assemble one session video: intro (title + PIP cards) -> stage footage -> outro.

usage: python make_session.py <day> <rec> <in_s> <out_s> <wall.png> <out.mp4> [--gain dB] [--preview]
  rec      A | B  (continuous recording; see work/d1_durs.txt)
  in/out   seconds from the start of that recording
"""
import sys, subprocess, pathlib, csv, argparse, json

ROOT = pathlib.Path(__file__).resolve().parent.parent
XF = 0.8  # crossfade seconds

DAYS = {
    1: {"stream": r"E:/IBW 2026 CONFERENCE/DAY-01/MASTER/PRIVATE/AVCHD/BDMV/STREAM",
        "recs": {"A": range(1, 16), "B": range(16, 35)},
        "durs": ROOT / "work" / "d1_durs.txt"},
    2: {"files": {"A": r"E:/IBW 2026 CONFERENCE/DAY-02/MASTER/PRIVATE/M4ROOT/CLIP/C0002.MP4",
                  "B": r"E:/IBW 2026 CONFERENCE/2nd Nov 2026 After Lunch/Master After Lunch 2nd Nov 2026.mp4"}},
}


def files_for(day, rec, t0, t1):
    """Pick the clips covering [t0,t1] of a recording; return (concat url, seek, start_pts)."""
    d = DAYS[day]
    if "files" in d:  # single continuous file per recording
        return d["files"][rec], t0
    # d1_durs.txt lines are ",start,dur" in file order 00000..; index by line number
    lines = [l.strip().split(",") for l in open(d["durs"]) if l.strip()]
    clips = []
    for idx in d["recs"][rec]:
        _, st, du = lines[idx]
        clips.append((idx, float(st), float(du)))
    base = clips[0][1]
    pick = [c for c in clips if (c[1] - base) + c[2] > t0 and (c[1] - base) < t1]
    url = "concat:" + "|".join(f"{d['stream']}/{c[0]:05d}.MTS" for c in pick)
    seek = t0 - (pick[0][1] - base)
    return url, seek


W, H = 1920, 1080
FS = W * H * 3 // 2
L = 25  # smoothing half-window in frames (0.5 s)


def expo_pipe(src, dst, enabled=True, log=None):
    """Read raw yuv420p frames, apply the adaptive exposure fix, write them on.
    Params are averaged over +-L frames inside the current shot (never across a cut)."""
    import numpy as np, cv2
    sys.path.insert(0, str(ROOT / "scripts"))
    import expo
    buf = {}          # idx -> (frame bytes, b, g)
    cut = {}          # idx -> starts a new shot
    prev = None
    i_in = i_out = 0
    eof = False
    while True:
        while not eof and i_in - i_out <= L:
            fr = bytearray(FS); mv = memoryview(fr); got = 0
            while got < FS:
                k = src.readinto(mv[got:])
                if not k: break
                got += k
            if got < FS:
                eof = True; break
            Y = np.frombuffer(fr, np.uint8, W * H).reshape(H, W)
            sm = Y[::8, ::8]
            p2, p50, hist = expo.frame_stats(sm)
            b, g = expo.params(p2, p50)
            cut[i_in] = prev is None or expo.is_cut(prev[0], hist, prev[1], sm)
            prev = (hist, sm.copy())
            buf[i_in] = (fr, b, g)
            i_in += 1
        if i_out >= i_in:
            break
        # window inside the shot
        lo = i_out
        while lo > i_out - L and lo - 1 in buf and not cut[lo]:
            lo -= 1
        hi = i_out
        while hi < i_out + L and hi + 1 in buf and not cut[hi + 1]:
            hi += 1
        bs = [buf[j][1] for j in range(lo, hi + 1)]
        gs = [buf[j][2] for j in range(lo, hi + 1)]
        b, g = sum(bs) / len(bs), sum(gs) / len(gs)
        fr = buf[i_out][0]
        if enabled:
            ylut, clut = expo.luts(b, g)
            a = np.frombuffer(fr, np.uint8)
            out = np.empty_like(a)
            out[:W * H] = cv2.LUT(a[:W * H].reshape(H, W), ylut).ravel()
            out[W * H:] = cv2.LUT(a[W * H:].reshape(-1, W), clut).ravel()
            dst.write(out.tobytes())
        else:
            dst.write(fr)
        if log and (i_out % 25 == 0 or cut[i_out]):
            log.write(f"{i_out / 50:.2f},{int(cut[i_out])},{b:.1f},{g:.3f}\n")
        buf.pop(i_out - L - 1, None); cut.pop(i_out - L - 1, None)
        i_out += 1
    return i_out


def run(cmd):
    print(" ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd)[:400])
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day", type=int); ap.add_argument("rec"); ap.add_argument("t0", type=float)
    ap.add_argument("t1", type=float); ap.add_argument("wall"); ap.add_argument("out")
    ap.add_argument("--intro-mov", help="use this ready-made intro (e.g. the IBW logo animation) instead of a PIP intro")
    ap.add_argument("--intro-len", type=float, default=8.0)
    ap.add_argument("--pix-fmt", default="yuv420p", help="output pixel format (yuv444p only to patch old renders)")
    ap.add_argument("--theme", default="ibw", help="intro theme: ibw | faf")
    ap.add_argument("--gain", type=float, default=8.0)
    ap.add_argument("--no-expo", action="store_true", help="skip the exposure fix")
    ap.add_argument("--preview", action="store_true", help="fast low-res check render")
    a = ap.parse_args()

    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    intro = pathlib.Path(a.intro_mov) if a.intro_mov else ROOT / "gfx" / (out.stem + "_intro.mov")
    outro = ROOT / "gfx" / "outro.mov"
    if not a.intro_mov and (not intro.exists() or intro.stat().st_mtime < pathlib.Path(a.wall).stat().st_mtime):
        run([sys.executable, str(ROOT / "scripts" / "gfx.py"), "intro", a.wall, str(intro), a.theme])
    if not outro.exists():
        run([sys.executable, str(ROOT / "scripts" / "gfx.py"), "outro", str(outro)])

    part = out.with_name(out.stem + ".rendering.mp4")
    url, seek = files_for(a.day, a.rec, a.t0, a.t1)
    D = a.t1 - a.t0
    ilen, olen = a.intro_len, 4.0
    off1 = ilen - XF
    off2 = off1 + D - XF
    norm = "fps=50,format=yuv420p,setsar=1,settb=AVTB"
    fc = (
        f"[0:v]{norm}[iv];[1:v]{norm},setpts=PTS-STARTPTS[mv];[3:v]{norm}[ov];"
        f"[iv][mv]xfade=transition=fade:duration={XF}:offset={off1}[x1];"
        f"[x1][ov]xfade=transition=fade:duration={XF}:offset={off2},format={a.pix_fmt}[v];"
        f"[2:a]asetpts=PTS-STARTPTS,aresample=48000,volume={a.gain}dB,"
        f"alimiter=limit=0.84:attack=5:release=60:level=disabled,"
        f"afade=t=in:d={XF},afade=t=out:st={D - XF}:d={XF}[ma];"
        f"[0:a]aresample=48000[ia];[3:a]aresample=48000[oa];"
        f"[ia][ma]acrossfade=d={XF}:c1=tri:c2=tri[a1];[a1][oa]acrossfade=d={XF}:c1=tri:c2=tri[a]"
    )
    if a.preview:
        fc = fc.replace("[v];", "[v0];[v0]scale=960:-2[v];", 1)
    enc = (["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "30", "-b:v", "0"] if a.preview else
           ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "21", "-b:v", "12M",
            "-maxrate", "16M", "-bufsize", "24M", "-profile:v", "high", "-bf", "3", "-g", "100",
            "-spatial-aq", "1", "-temporal-aq", "1"])
    dec = ["ffmpeg", "-v", "error", "-ss", f"{seek:.3f}", "-t", f"{D:.3f}", "-i", url,
           "-map", "0:v:0", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    cmd = ["ffmpeg", "-v", "warning", "-stats", "-y",
           "-i", str(intro),
           "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "50", "-i", "-",
           "-ss", f"{seek:.3f}", "-t", f"{D:.3f}", "-i", url,
           "-i", str(outro),
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]", *enc,
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", str(part)]
    print(" ".join(map(str, cmd))[:300])
    pd = subprocess.Popen(dec, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, bufsize=0)
    pe = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=open(ROOT / "work" / "enc_err.log", "w"))
    logdir = ROOT / "work" / "expo_logs"; logdir.mkdir(parents=True, exist_ok=True)
    log = open(logdir / (out.stem + ".csv"), "w")
    try:
        n = expo_pipe(pd.stdout, pe.stdin, enabled=not a.no_expo, log=log)
    except (BrokenPipeError, OSError):
        n = -1  # encoder finished its graph (outro done) and closed the pipe
        pd.kill()
    try:
        pe.stdin.close()
    except OSError:
        pass
    pd.wait(); rc = pe.wait()
    if n == -1: pd.returncode = 0
    if log: log.close()
    if rc != 0 or pd.returncode != 0:
        raise SystemExit(f"render failed (dec {pd.returncode}, enc {rc})")
    print(f"frames {n} (expected ~{int(D * 50)})")
    part.replace(out)
    if not a.intro_mov:
        intro.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
