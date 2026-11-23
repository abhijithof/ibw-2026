import sys
from pathlib import Path
sys.path.insert(0, r"C:\Users\USER\ibw-pip-generator")
from generator import photo as P
P.PROMPT = """Use your built-in image generation tool exactly once to EDIT the attached image (image-to-image edit of this exact artwork). Do not write code, do not run shell commands, do not browse.

The attached image is a hand-drawn illustrated avatar ({desc}). Keep it an ILLUSTRATION in exactly the same art style, line work, colours and character design. Do not make it photorealistic and do not redesign the character.
- Remove the coloured background, paper texture and any handwriting.
- Upscale and clean it: crisp line art, clean colour fills, no blur or JPEG artefacts.
- Framing: the character centred horizontally, the top of the hood in the upper part of the frame with a little space above it, both shoulders fully in frame; extend the body and clothing down to the chest so the body runs off the bottom edge of the image, in the same drawing style.
- Background: pure flat black (#000000), completely uniform, no gradient, no props, no text, no watermark. Clean edge around the hair and shoulders.
- Portrait orientation (4:5), highest quality.

When the image has been generated, reply with the single word: done"""
src, dst = sys.argv[1], sys.argv[2]
P.PROMPT = P.PROMPT.replace("{desc}", sys.argv[3])
P.chatgpt_enhance(src, dst, Path(r"C:\Users\USER\ibw-speaker-posts\work\gpt") / Path(dst).parent.name, bw=False, log=print)
print("OK")
