FROM alpine:3.20

# git = sync, docker-cli + compose plugin = surgical per-service deploys,
# flock = mutual exclusion with tools/ctl.sh.
RUN apk add --no-cache git bash curl docker-cli util-linux ca-certificates

ARG TARGETARCH=amd64
ARG COMPOSE_VERSION=v2.29.7
RUN set -e; \
    case "$TARGETARCH" in \
      amd64) A=x86_64 ;; \
      arm64) A=aarch64 ;; \
      *)     A=x86_64 ;; \
    esac; \
    mkdir -p /usr/local/lib/docker/cli-plugins; \
    curl -fsSL -o /usr/local/lib/docker/cli-plugins/docker-compose \
      "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-linux-${A}"; \
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose; \
    docker compose version

COPY deploy.sh /usr/local/bin/deploy.sh
RUN chmod +x /usr/local/bin/deploy.sh
ENTRYPOINT ["/usr/local/bin/deploy.sh"]
