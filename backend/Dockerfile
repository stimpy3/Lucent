# The backend API, CPU only. No data or weights go into the image: compose.yaml mounts them.
FROM python:3.11-slim

# libsndfile: reading audio. PortAudio: only so `sounddevice` imports; a container has no microphone.
RUN apt-get update && apt-get install -y --no-install-recommends libsndfile1 libportaudio2 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
# The CPU build of torch first, or pip would fetch the CUDA one (several GB).
RUN pip install --no-cache-dir torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

COPY api api
COPY lucent lucent
COPY scripts scripts
COPY voice_lines.json .
COPY customers.json .
COPY db db

ENV PYTHONUNBUFFERED=1
EXPOSE 8765
# 0.0.0.0 inside the container; compose publishes the port to this machine only.
ENTRYPOINT ["python", "-m", "api", "--host", "0.0.0.0", "--cpu"]
CMD ["--engine", "e2v-base"]
