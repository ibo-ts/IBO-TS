import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "backend", "static")
DST = os.path.join(ROOT, "pages")

print(f"Syncing from {SRC} to {DST}...")

copied_count = 0

for dirpath, dirnames, filenames in os.walk(SRC):
    rel_dir = os.path.relpath(dirpath, SRC)
    
    # 1. Target inside pages/
    target_dir1 = os.path.join(DST, rel_dir) if rel_dir != "." else DST
    os.makedirs(target_dir1, exist_ok=True)
    
    # 2. Target inside pages/static/
    target_dir2 = os.path.join(DST, "static", rel_dir) if rel_dir != "." else os.path.join(DST, "static")
    os.makedirs(target_dir2, exist_ok=True)
    
    for f in filenames:
        src_file = os.path.join(dirpath, f)
        dst_file1 = os.path.join(target_dir1, f)
        dst_file2 = os.path.join(target_dir2, f)
        
        shutil.copy2(src_file, dst_file1)
        shutil.copy2(src_file, dst_file2)
        copied_count += 1

# If template.js is at root of pages/, also update it
if os.path.exists(os.path.join(SRC, "js", "template.js")):
    shutil.copy2(os.path.join(SRC, "js", "template.js"), os.path.join(DST, "template.js"))

print(f"Sync complete! Processed {copied_count} files into pages/ and pages/static/.")
