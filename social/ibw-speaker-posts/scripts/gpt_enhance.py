"""Clean up speaker photos with ChatGPT's image model via the Codex CLI (same route as ibw-pip-generator):
same person, colour, sharpened/upscaled, on flat black - like the user's hand-made black-bg shots.
Then cutout.py + build.py take it from there.
usage: python scripts/gpt_enhance.py slug=photo [slug=photo ...]   -> photos/user/gpt/<slug>.png"""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\USER\ibw-pip-generator")
from generator import photo as P  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "photos" / "user" / "gpt"

P.PROMPT = """Use your built-in image generation tool exactly once to EDIT the attached photo (image-to-image edit of this exact photo). Do not write code, do not run shell commands, do not browse.

Goal: a clean, sharp, high-resolution portrait of the SAME real person, for an event speaker card.
- Preserve identity exactly: face shape, every facial feature, skin tone and texture, age, expression, hairline and hairstyle, facial hair, glasses, clothing and its colours. Do not beautify, slim, de-age or alter the person.
- {tone}
- Fix blur, noise and compression artefacts: crisp detail in eyes, hair and fabric, natural skin texture (no plastic smoothing), no over-sharpening, flattering soft studio light.
- Framing: portrait from just above the top of the head down to the chest or waist, facing the camera as in the original, head centred horizontally in the upper part of the frame with some space above the hair, both shoulders fully in frame, the body running off the bottom edge of the image.
- If the photo is cropped tight (only the head or shoulders show), extend the shoulders and chest naturally in clothing that continues what is visible. If it is a full-length or wide shot, crop in to the upper body.
- Keep only this person: remove every microphone, lanyard badge, caption, logo, graphic and other person.
- Background: pure flat black (#000000), completely uniform, no gradient, no vignette, no props, no text, no watermark. Keep a clean, natural edge around the hair and shoulders.
- Portrait orientation (4:5), highest quality.{extra}

When the image has been generated, reply with the single word: done"""


def main(pairs):
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for pair in pairs:
        slug, src = pair.split("=", 1)
        dst = OUT / f"{slug}.png"
        if dst.exists():
            print(slug, "exists, skipping", flush=True)
            continue
        try:
            P.chatgpt_enhance(src, dst, ROOT / "work" / "gpt" / slug, bw=False,
                              log=lambda m: print(f"  {slug}: {m}", flush=True))
            score = P.identity_score(Image.open(src).convert("RGB"), Image.open(dst).convert("RGB"))
            report[slug] = round(score, 3) if score is not None else None
            print(f"{slug} OK identity={report[slug]}", flush=True)
        except Exception as e:
            report[slug] = f"FAILED: {e}"
            print(f"{slug} FAILED {e}", flush=True)
    rp = OUT / "identity.json"
    old = json.loads(rp.read_text()) if rp.exists() else {}
    rp.write_text(json.dumps({**old, **report}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
