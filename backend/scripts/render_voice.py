"""Turn Ava's lines (voice_lines.json) into audio files with Kokoro-82M (Apache-2.0).

Done once, before the demo: nothing is generated during a call. The voices are synthetic.
Kokoro lives in its own environment so it cannot disturb the model's packages:
    python -m venv ../.venv-tts
    ../.venv-tts/Scripts/pip install kokoro soundfile
    ../.venv-tts/Scripts/python -I scripts/render_voice.py
Output (git-ignored): frontend/public/voice/<id>.wav and lines.json, which the desk reads.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
from lucent.closing import spoken_amount  # noqa: E402
OUT = BACKEND.parent / "frontend" / "public" / "voice"
REPO = "hexgrad/Kokoro-82M"
VOICES = {"hi": ("h", "hf_alpha"), "en": ("a", "af_heart")}     # (Kokoro language code, voice)
SR = 24000


def main():
    lines = json.loads((BACKEND / "voice_lines.json").read_text(encoding="utf-8"))["lines"]
    OUT.mkdir(parents=True, exist_ok=True)
    pipes = {}
    for line in lines:
        code, voice = VOICES[line["lang"]]
        pipe = pipes.setdefault(code, KPipeline(lang_code=code, repo_id=REPO))
        audio = np.concatenate([np.asarray(part.audio) for part in pipe(line["text"].replace("{amount}", spoken_amount(5000, line["lang"])), voice=voice)])
        sf.write(OUT / f"{line['id']}.wav", audio, SR)
        print(f"{line['id']}: {len(audio) / SR:.1f} s", flush=True)
    (OUT / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
