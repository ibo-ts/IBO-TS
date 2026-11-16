import sqlite3

con = sqlite3.connect("data/translation_memory_v3.db")
cur = con.cursor()
cur.execute("SELECT count(id) FROM translations WHERE target_lang='en'")
print("Total English rows in TM:", cur.fetchone()[0])
rows = cur.execute("SELECT source_text, translated_text, category FROM translations WHERE target_lang='en' LIMIT 15").fetchall()
for r in rows:
    print(" ", repr(r[0][:30]), "->", repr(r[1][:30]), f"({r[2]})")
