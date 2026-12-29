"""Sandbox entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import os, shutil
from pathlib import Path

src = Path("/bot/PREDICTED.json")
if not src.exists():
    src = Path(__file__).resolve().parent / "PREDICTED.json"
out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
out_dir.mkdir(parents=True, exist_ok=True)
shutil.copyfile(src, out_dir / "PREDICTED.json")
print("copied PREDICTED.json")
