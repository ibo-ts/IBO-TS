FROM node:22-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OPENCODE_DISABLE_AUTOUPDATE=true

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

RUN npm install --global @opencode/cli

WORKDIR /worker
COPY worker.py /worker/worker.py
COPY opencode.jsonc /worker/opencode.jsonc

CMD ["python3", "/worker/worker.py"]
