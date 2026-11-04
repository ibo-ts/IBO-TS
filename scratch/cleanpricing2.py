import pathlib
p = pathlib.Path(r'C:\Users\Administrator\Downloads\IBO-TS\backend\static\pricing.html')
s = p.read_text(encoding='utf-8')

# Remove submitVerify function
start = s.find('  async function submitVerify() {')
end = s.find('  async function refreshLiveRate() {')
if start != -1 and end != -1:
    s = s[:start] + s[end:]
    print('Removed submitVerify')
else:
    print('submitVerify boundaries not found:', start, end)

# Remove refreshLiveRate function
start = s.find('  async function refreshLiveRate() {')
end = s.find('  window.__iboPlansLoaded = false;')
if start != -1 and end != -1:
    end = s.find('};', end) + 2
    s = s[:start] + s[end:]
    print('Removed refreshLiveRate')
else:
    print('refreshLiveRate boundaries not found:', start, end)

# Simplify loadPlans wrapper
start = s.find('  window.__iboPlansLoaded = false;')
end = s.find('});', start)
if start != -1 and end != -1:
    end = end + 2
    s = s[:start] + s[end:]
    print('Removed __iboPlansLoaded wrapper')
else:
    print('__iboPlansLoaded not found:', start, end)

# Remove event listeners for removed elements
nl = chr(10)
old1 = "      document.getElementById('vSubmit').addEventListener('click', submitVerify);" + nl + "      if (!token) document.getElementById('verifyLoginGate').style.display = 'block';" + nl + "      setInterval(refreshLiveRate, 60000);" + nl + "      refreshLiveRate();" + nl
old2 = "    document.getElementById('vSubmit').addEventListener('click', submitVerify);" + nl + "    if (!token) document.getElementById('verifyLoginGate').style.display = 'block';" + nl + "    setInterval(refreshLiveRate, 60000);" + nl + "    refreshLiveRate();" + nl
s = s.replace(old1, "")
s = s.replace(old2, "")

p.write_text(s, encoding='utf-8')
print('done')