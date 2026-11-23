"""Patch a rendered session video without re-rendering it.

- Adds the intro/outro stings to the audio: the picture is stream-copied (bit-identical) and only
  the audio track is re-encoded (session audio + intro sting at 0 + outro sting at end-4 s).
- Optionally swaps the opening seconds of the picture for a newly rendered head (e.g. a corrected
  speaker card): frames [0, cut) come from --head, [cut, end) from the original, joined at a keyframe.

usage: python finish_av.py <src.mp4> <dst.mp4> [--intro audio/intro.wav] [--head head.mp4 --cut 10]
dst may equal src (written to a temp file, then replaced).
"""
import argparse, json, os, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAIN_DB = 1.5  # stings sit ~-18.5 LUFS under the -16 LUFS sessions


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=duration,pix_fmt", "-of", "json", str(path)], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    return float(s["duration"]), s["pix_fmt"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--intro", default=str(ROOT / "audio" / "intro.wav"))
    ap.add_argument("--outro", default=str(ROOT / "audio" / "outro.wav"))
    ap.add_argument("--head"); ap.add_argument("--cut", type=float)
    a = ap.parse_args()
    src, dst = pathlib.Path(a.src), pathlib.Path(a.dst)
    T, pix = probe(src)
    tmp = dst.with_name(dst.stem + ".patching.mp4")
    work = pathlib.Path(tempfile.mkdtemp(prefix="finish_av_"))

    if a.head:
        hT, hpix = probe(a.head)
        assert hpix == pix, f"head is {hpix}, original is {pix}"
        head_cut = work / "head.mp4"
        # keep exactly the frames with pts < cut (by presentation time, so B-frames around the keyframe stay right)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.head, "-map", "0:v", "-c", "copy",
                        "-bsf:v", f"noise=drop=gte(pts*tb\,{a.cut - 0.001})", str(head_cut)], check=True)
        lst = work / "list.txt"
        lst.write_text(f"file '{head_cut.as_posix()}'\nfile '{src.as_posix()}'\ninpoint {a.cut}\n")
        vin = ["-f", "concat", "-safe", "0", "-i", str(lst)]
    else:
        vin = ["-i", str(src)]

    oat = int(round((T - 4.0) * 1000))
    fc = (f"[1:a]aresample=48000,volume={GAIN_DB}dB[i];"
          f"[2:a]aresample=48000,volume={GAIN_DB}dB,adelay={oat}|{oat}[o];"
          f"[{3 if a.head else 0}:a][i][o]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95:level=disabled[a]")
    cmd = ["ffmpeg", "-v", "error", "-y", *vin, "-i", a.intro, "-i", a.outro, *(["-i", str(src)] if a.head else []),
           "-filter_complex", fc, "-map", "0:v:0", "-map", "[a]", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", str(tmp)]
    subprocess.run(cmd, check=True)
    T2, _ = probe(tmp)
    assert abs(T2 - T) < 0.05, f"duration changed {T} -> {T2}"
    os.replace(tmp, dst)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    print("ok", dst.name, f"{T:.2f}s")


if __name__ == "__main__":
    main()
