import os
import re
import sys
import time
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root))

from tools.translator.deep_engine import DeepHybridTranslator
from tools.translator.sync_daemon import MultiDomainSyncDaemon

STATIC_FA = repo_root / "backend" / "static"
STATIC_EN = repo_root / "backend" / "static" / "en"
PAGES_FA = repo_root / "pages"
PAGES_EN = repo_root / "pages" / "en"

def main():
    print("=" * 80)
    print("STARTING FULL RE-TRANSLATION AND MULTI-DOMAIN ENGLISH SYNCHRONIZATION")
    print("=" * 80)

    daemon = MultiDomainSyncDaemon()
    all_pages = daemon._collect_html_files(STATIC_FA)
    print(f"Total pages to synchronize to English: {len(all_pages)}")

    success_count = 0
    for idx, page in enumerate(all_pages, 1):
        print(f"[{idx}/{len(all_pages)}] Translating: {page} ...", end=" ", flush=True)
        t0 = time.time()
        # Force clear cached file hash for this sync run
        daemon.file_hashes.pop(f"fa:{page}", None)
        ok = daemon.sync_file_fa_to_en(page)
        duration = time.time() - t0
        if ok:
            # Check Persian remaining
            en_file = STATIC_EN / page
            fa_count = 0
            if en_file.exists():
                txt = en_file.read_text(encoding="utf-8", errors="ignore")
                fa_count = len(re.findall(r"[\u0600-\u06FF]+", txt))
            print(f"DONE in {duration:.2f}s (Remaining Persian words: {fa_count})")
            success_count += 1
        else:
            print(f"FAILED or SKIPPED in {duration:.2f}s")

    print("=" * 80)
    print(f"COMPLETED FULL ENGLISH SYNC: {success_count}/{len(all_pages)} pages updated successfully.")
    print("=" * 80)

if __name__ == "__main__":
    main()
