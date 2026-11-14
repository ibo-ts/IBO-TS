#!/usr/bin/env bash
# Shared per-component state helpers for start-stack.sh (host) and
# tools/deployer/deploy.sh (container). Both run with cwd = repo root.
# State files live in .cfgstate/*.h (gitignored) and let ANY deployer
# restart exactly one component instead of cycling the whole stack.

IBO_STATE_DIR="${IBO_STATE_DIR:-.cfgstate}"

ibohash() { md5sum "$1" | cut -d' ' -f1; }

# Stable hash of a directory tree (contents of matching files).
# $1 = dir, remaining args = find-style exclusions passed through.
tree_hash() {
    local dir="$1"; shift
    [ -d "$dir" ] || { echo "missing:$dir"; return 0; }
    find "$dir" -type f "$@" -print0 2>/dev/null \
        | sort -z \
        | xargs -0 md5sum 2>/dev/null \
        | md5sum | cut -d' ' -f1
}

state_get() { cat "$IBO_STATE_DIR/$1.h" 2>/dev/null || true; }
state_put() { mkdir -p "$IBO_STATE_DIR"; printf '%s' "$2" > "$IBO_STATE_DIR/$1.h"; }

# Compute current hashes for every deployable component into IBO_H_* vars.
ibohash_compute() {
    IBO_H_BACKEND=$(tree_hash backend \
        ! -path 'backend/static/*' \
        ! -path '*__pycache__*' ! -name '*.pyc' \
        ! -name '.env' ! -name '*.db')
    IBO_H_SCANNER=$(tree_hash scanner \
        ! -path 'scanner/data/*' \
        ! -path '*__pycache__*' ! -name '*.pyc' \
        ! -name '.env' ! -name 'smart_analyzer_config.json')
    IBO_H_NGINXCONF=$( (md5sum nginx/nginx.conf nginx/security_headers.conf 2>/dev/null || true) | md5sum | cut -d' ' -f1 )
    IBO_H_SCONF=$(ibohash scanner/smart_analyzer_config.json)
    IBO_H_COMPOSE=$(ibohash docker-compose.yml)
    IBO_H_BENV=$(ibohash backend/.env 2>/dev/null || echo missing)
    IBO_H_SENV=$(ibohash scanner/.env 2>/dev/null || echo missing)
    IBO_H_ROOTENV=$(ibohash .env 2>/dev/null || echo missing)
    IBO_H_TOOLS=$(tree_hash tools ! -name '*.pyc')
    IBO_H_NGINXSSL=$(tree_hash nginx/ssl 2>/dev/null | head -c 32)
}

# Persist every current hash (deployers call this AFTER a successful deploy;
# start-stack calls it after its boot-time compose up).
ibohash_sync() {
    ibohash_compute
    state_put backend      "$IBO_H_BACKEND"
    state_put scanner      "$IBO_H_SCANNER"
    state_put nginxconf    "$IBO_H_NGINXCONF"
    state_put sconf        "$IBO_H_SCONF"
    state_put compose      "$IBO_H_COMPOSE"
    state_put benv         "$IBO_H_BENV"
    state_put senv         "$IBO_H_SENV"
    state_put rootenv      "$IBO_H_ROOTENV"
    state_put tools        "$IBO_H_TOOLS"
    state_put nginxssl     "$IBO_H_NGINXSSL"
}

# Compare current hashes against state; print changed component names.
# (backend/scanner env+code changes collapse to their service name;
#  a service name printed once = one rebuild/recreate cycle max.)
ibohash_changed() {
    ibohash_compute
    local out=""
    [ "$(state_get backend)"   != "$IBO_H_BACKEND"    ] && out+="backend "
    [ "$(state_get scanner)"   != "$IBO_H_SCANNER"    ] && out+="scanner "
    [ "$(state_get nginxconf)" != "$IBO_H_NGINXCONF"  ] && out+="nginx "
    [ "$(state_get sconf)"     != "$IBO_H_SCONF"      ] && out+="scanner "
    [ "$(state_get compose)"   != "$IBO_H_COMPOSE"    ] && out+="compose "
    [ "$(state_get benv)"      != "$IBO_H_BENV"       ] && out+="backend "
    [ "$(state_get senv)"      != "$IBO_H_SENV"       ] && out+="scanner "
    [ "$(state_get rootenv)"   != "$IBO_H_ROOTENV"    ] && out+="rootenv "
    [ "$(state_get tools)"     != "$IBO_H_TOOLS"      ] && out+="tools "
    [ "$(state_get nginxssl)"  != "$IBO_H_NGINXSSL"   ] && out+="nginxssl "
    printf '%s\n' "$out" | tr ' ' '\n' | sort -u | sed '/^$/d'
}

ibohash_state_exists() { [ -n "$(state_get backend)$(state_get scanner)" ]; }
