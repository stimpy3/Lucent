# Lucent

Voice-only borrower distress detection for debt-collection calls. Layout: `backend/`, `frontend/`, `docs/`.

This code (built on `demo/soumil`, merged into `main`) is a small demo: an agent on Ollama talks, the voice alone decides its tone or a handoff. Training code and the call desk are at commit `4b29ad2`; the 12 Dec test scripts at `e8f7b1e`.

Read [docs/README.md](../docs/README.md) first; it lists the other docs. All docs go in `docs/`; update an existing one where it fits.

Never commit data or model weights. Never play restricted dataset audio (docs/DEMO.md). Never tune on the test split.
