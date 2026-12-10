"""Make the demo's matched pair with AI voices (Indic Parler-TTS, Apache-2.0): the same words in
calm, sad/flat and angry voices. Output is SYNTHETIC and must be labelled so on screen.

Indic Parler-TTS officially supports emotion prompts for 10 languages incl. Marathi; for Hindi and
English emotion "exists but has not been extensively tested" (model card). Listen before using.

Run with the separate TTS environment (torch + parler-tts):
    .venv-tts/Scripts/python -I scripts/tts_matched_pair.py OUT_DIR
"""
import sys
import time
from pathlib import Path

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

MODEL = "ai4bharat/indic-parler-tts"
LINES = {
    "hindi": "हाँ जी... ठीक है। हो जाएगा।",
    "english": "Yes... okay. It will be done.",
    "marathi": "हो... ठीक आहे. होईल.",
}
VOICES = {"hindi": ["Rohit", "Divya"], "english": ["Thoma", "Mary"], "marathi": ["Sanjay", "Sunita"]}
MOODS = {
    "1_calm": "{v} speaks in a calm, neutral, conversational tone at a moderate pace with normal pitch. "
              "The recording is very clear and close, with no background noise.",
    "2_sad_flat": "{v} speaks in a sad, quiet and monotone voice, very slowly, with a low pitch, sounding "
                  "tired and defeated. The recording is very clear and close, with no background noise.",
    "3_angry": "{v} speaks in an angry, loud and forceful voice at a fast pace with a raised pitch. "
               "The recording is very clear and close, with no background noise.",
}


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    model = ParlerTTSForConditionalGeneration.from_pretrained(MODEL).eval()
    tok = AutoTokenizer.from_pretrained(MODEL)
    desc_tok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    sr = model.config.sampling_rate
    for lang, text in LINES.items():
        for voice in VOICES[lang]:
            for mood, d in MOODS.items():
                torch.manual_seed(42)  # repeatable
                t = time.time()
                di = desc_tok(d.format(v=voice), return_tensors="pt")
                pi = tok(text, return_tensors="pt")
                with torch.no_grad():
                    audio = model.generate(input_ids=di.input_ids, attention_mask=di.attention_mask,
                                           prompt_input_ids=pi.input_ids, prompt_attention_mask=pi.attention_mask)
                f = out / f"SYNTHETIC_{lang}_{voice}_{mood}.wav"
                sf.write(f, audio.cpu().numpy().squeeze(), sr)
                print(f"{f.name}  {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
