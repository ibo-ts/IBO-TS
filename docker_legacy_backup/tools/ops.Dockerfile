FROM python:3.11-slim-bookworm

# One-shot jobs: tools/backup_sources.py (full multi-source backup)
# and tools/run_tests.py (5-level quality gauntlet).
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates git zip unzip jq openssh-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /repo
CMD ["bash"]
