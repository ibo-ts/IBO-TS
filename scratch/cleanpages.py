import pathlib
p = pathlib.Path(r'C:\Users\Administrator\Downloads\IBO-TS\pages/pricing.html')
s = p.read_text(encoding='utf-8')
nl = chr(10)
start = s.find('  async function loadWallets() {')
end = s.find('  function renderOrders(list) {')
s = s[:start] + s[end:]
start = s.find('  async function submitVerify() {')
end = s.find('  async function refreshLiveRate() {')
s = s[:start] + s[end:]
start = s.find('  async function refreshLiveRate() {')
end = s.find('  window.__iboPlansLoaded = false;')
end = s.find('};', end)
s = s[:start] + s[end+2:]
old1 = "      document.getElementById('vSubmit').addEventListener('click', submitVerify);" + nl + "      if (!token) document.getElementById('verifyLoginGate').style.display = 'block';" + nl + "      setInterval(refreshLiveRate, 60000);" + nl + "      refreshLiveRate();" + nl
old2 = "    document.getElementById('vSubmit').addEventListener('click', submitVerify);" + nl + "    if (!token) document.getElementById('verifyLoginGate').style.display = 'block';" + nl + "    setInterval(refreshLiveRate, 60000);" + nl + "    refreshLiveRate();" + nl
s = s.replace(old1, "").replace(old2, "")
p.write_text(s, encoding='utf-8')
print('done pages/pricing.html')