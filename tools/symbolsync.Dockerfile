FROM python:3.11-slim-bookworm

# Symbol logo sync daemon: daily Bitunix spot+futures market discovery
# (tools/sync_symbol_logos.py) -> official per-market logo library.
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir requests pillow

WORKDIR /repo
CMD ["python3", "tools/sync_symbol_logos.py", "--loop", "--interval", "86400"]
