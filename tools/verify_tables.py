import httpx
import re

resp = httpx.get('https://ibo-ts.com/performance', timeout=15.0)
print('STATUS:', resp.status_code)

d_match = re.search(r'<table[^>]*id=["\']dailyPerformanceTable["\'][^>]*>(.*?)</table>', resp.text, re.DOTALL)
if d_match:
    ths = re.findall(r'<th[^>]*>(.*?)</th>', d_match.group(1))
    print('DAILY TABLE HEADERS:', [re.sub(r'<[^>]+>', '', t).strip() for t in ths])
else:
    print('dailyPerformanceTable not found')

t_match = re.search(r'<table[^>]*id=["\']tradesTable["\'][^>]*>(.*?)</table>', resp.text, re.DOTALL)
if t_match:
    ths2 = re.findall(r'<th[^>]*>(.*?)</th>', t_match.group(1))
    print('TRADES TABLE HEADERS:', [re.sub(r'<[^>]+>', '', t).strip() for t in ths2])
else:
    print('tradesTable not found')

