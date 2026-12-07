"""Entry program for the Astral Age Sprint bounty.

The video itself was made before entry by generate.py (same repository) and
its still sheet by the kit's ffmpeg commands. This program only hands the
sheet to the judge: it copies keyframes.jpg to /output/entry.png and prints
that path. Standard library only.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT = os.path.join(OUT_DIR, "entry.png")

os.makedirs(OUT_DIR, exist_ok=True)
shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), OUT)
print(OUT)
