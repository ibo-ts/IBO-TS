import sqlite3
conn = sqlite3.connect('../data/vault.db')
cursor = conn.cursor()
# Check integrity
cursor.execute('PRAGMA integrity_check')
result = cursor.fetchone()
print('Integrity check:', result)
# Check WAL mode
cursor.execute('PRAGMA journal_mode')
print('Journal mode:', cursor.fetchone())
# List tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Tables:', tables)
# Check each table row count
for table in tables:
    cursor.execute(f'SELECT COUNT(*) FROM {table[0]}')
    count = cursor.fetchone()
    print(f'  {table[0]}: {count[0]} rows')
conn.close()