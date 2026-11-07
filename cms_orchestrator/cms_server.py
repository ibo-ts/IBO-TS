"""
IBO-TS Orchestrator Web CMS & API Service
Runs on port 8090 (internal) with a premier glassmorphism UI for 24/7 autonomous monitoring.
"""
import os
import json
import asyncio
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from cms_orchestrator.orchestrator_core import orchestrator

app = FastAPI(title="IBO-TS Mega Orchestrator CMS", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CMS_HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>IBO-TS Mega Orchestrator CMS — پنل مدیریت و هدایت ارکستراتور هوشمند</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap">
  <style>
    :root {
      --bg: #090D16;
      --card-bg: rgba(18, 24, 38, 0.85);
      --border: rgba(255, 255, 255, 0.08);
      --primary: #6366F1;
      --primary-glow: rgba(99, 102, 241, 0.35);
      --accent: #10B981;
      --text: #F8FAFC;
      --text-muted: #94A3B8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Vazirmatn', sans-serif;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    header {
      background: rgba(15, 23, 42, 0.9);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 1.2rem 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.8rem;
      font-size: 1.25rem;
      font-weight: 900;
      color: #fff;
    }
    .brand i { color: var(--primary); font-size: 1.5rem; }
    .status-badge {
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid var(--accent);
      color: var(--accent);
      padding: 0.35rem 0.8rem;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 800;
      display: flex;
      align-items: center;
      gap: 0.4rem;
    }
    .pulse {
      width: 8px; height: 8px; background: var(--accent);
      border-radius: 50%; box-shadow: 0 0 10px var(--accent);
      animation: pulse 1.5s infinite;
    }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
    main {
      flex: 1;
      padding: 2rem;
      max-width: 1400px;
      margin: 0 auto;
      width: 100%;
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 1.5rem;
    }
    .card {
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 1.5rem;
      backdrop-filter: blur(16px);
      box-shadow: 0 15px 35px rgba(0, 0, 0, 0.4);
    }
    .card-title {
      font-size: 1.05rem;
      font-weight: 800;
      margin-bottom: 1.2rem;
      display: flex;
      align-items: center;
      gap: 0.6rem;
      color: #fff;
    }
    .card-title i { color: var(--primary); }
    .agent-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 1rem;
    }
    .agent-item {
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1rem;
      transition: all 0.2s ease;
    }
    .agent-item:hover {
      border-color: var(--primary);
      transform: translateY(-2px);
    }
    .agent-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.5rem;
    }
    .agent-name { font-weight: 800; font-size: 0.95rem; color: #fff; }
    .agent-type {
      font-size: 0.72rem;
      background: rgba(99, 102, 241, 0.2);
      color: #A5B4FC;
      padding: 0.2rem 0.5rem;
      border-radius: 6px;
      font-family: 'JetBrains Mono', monospace;
    }
    .agent-role { font-size: 0.8rem; color: var(--text-muted); line-height: 1.6; margin-bottom: 0.7rem; }
    .agent-tags { display: flex; flex-wrap: wrap; gap: 0.35rem; }
    .tag {
      font-size: 0.7rem;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid var(--border);
      padding: 0.15rem 0.45rem;
      border-radius: 4px;
      color: #CBD5E1;
    }
    .log-stream {
      display: flex;
      flex-direction: column;
      gap: 0.8rem;
      max-height: 550px;
      overflow-y: auto;
      padding-left: 0.3rem;
    }
    .log-entry {
      background: rgba(0, 0, 0, 0.25);
      border-right: 3px solid var(--primary);
      padding: 0.8rem 1rem;
      border-radius: 0 10px 10px 0;
      font-size: 0.83rem;
      line-height: 1.7;
    }
    .log-topic { font-weight: 800; color: #E2E8F0; margin-bottom: 0.25rem; }
    .log-time { font-size: 0.72rem; color: var(--text-muted); font-family: 'JetBrains Mono', monospace; }
    .input-box {
      margin-top: 1.5rem;
      display: flex;
      gap: 0.8rem;
    }
    .input-box input {
      flex: 1;
      background: rgba(0, 0, 0, 0.4);
      border: 1px solid var(--border);
      padding: 0.8rem 1.2rem;
      border-radius: 12px;
      color: #fff;
      font-family: 'Vazirmatn', sans-serif;
      font-size: 0.9rem;
    }
    .input-box button {
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 0.8rem 1.4rem;
      border-radius: 12px;
      font-weight: 800;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 0.5rem;
      font-family: 'Vazirmatn', sans-serif;
    }
    @media (max-width: 900px) {
      main { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <i class="bi bi-cpu-fill"></i>
      <span>IBO-TS MEGA ORCHESTRATOR CMS</span>
    </div>
    <div class="status-badge">
      <span class="pulse"></span>
      <span>ارکستراتور فعال و در حال پایش ۲۴ ساعته</span>
    </div>
  </header>

  <main>
    <div class="card">
      <div class="card-title">
        <i class="bi bi-diagram-3-fill"></i>
        <span>شبکه ایجنت‌های کوانتومی و سوپر-ایجنت‌ها (Super & Sub Agents)</span>
      </div>
      <div class="agent-grid" id="agentsGrid">
        <!-- Dynamic loaded via JS -->
      </div>

      <div style="margin-top: 2rem;">
        <div class="card-title">
          <i class="bi bi-mic-fill"></i>
          <span>ارسال دستور صوتی یا متنی مستقیم به ارکستراتور</span>
        </div>
        <div class="input-box">
          <input type="text" id="adminCommandInput" placeholder="دستور، ایده یا جهت‌گیری جدید را بنویسید (مثال: رصد آربیتراژ صرافی‌ها را تشدید کن)...">
          <button onclick="sendCommand()"><i class="bi bi-send-fill"></i> اجرا و همگام‌سازی</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <i class="bi bi-journal-text"></i>
        <span>جریان تصمیم‌گیری و تفکر زنده (Cognitive Stream)</span>
      </div>
      <div class="log-stream" id="logsStream">
        <!-- Dynamic loaded via JS -->
      </div>
    </div>
  </main>

  <script>
    async function loadData() {
      try {
        const res = await fetch('/api/orchestrator/state');
        const data = await res.json();
        renderAgents(data.agents || []);
        renderLogs(data.logs || []);
      } catch (e) {
        console.error("Failed to load orchestrator data", e);
      }
    }

    function renderAgents(agents) {
      const container = document.getElementById('agentsGrid');
      container.innerHTML = agents.map(a => `
        <div class="agent-item">
          <div class="agent-header">
            <span class="agent-name">${a.name}</span>
            <span class="agent-type">${a.type}</span>
          </div>
          <div class="agent-role">${a.role}</div>
          <div class="agent-tags">
            ${(a.skills || '').split(',').map(s => `<span class="tag">${s}</span>`).join('')}
          </div>
        </div>
      `).join('');
    }

    function renderLogs(logs) {
      const container = document.getElementById('logsStream');
      container.innerHTML = logs.map(l => `
        <div class="log-entry">
          <div class="log-topic">${l.topic}</div>
          <div style="color: #CBD5E1; margin-bottom: 0.3rem;">${l.analysis}</div>
          <div class="log-time"><i class="bi bi-clock"></i> ${l.timestamp}</div>
        </div>
      `).join('');
    }

    async function sendCommand() {
      const input = document.getElementById('adminCommandInput');
      const val = (input.value || '').trim();
      if (!val) return;
      input.value = '';
      try {
        const res = await fetch('/api/orchestrator/command', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ command: val })
        });
        const out = await res.json();
        alert(out.human_response_fa || 'دستور با موفقیت به ارکستراتور ابلاغ شد.');
        loadData();
      } catch (e) {
        alert('خطا در برقراری ارتباط با ارکستراتور.');
      }
    }

    loadData();
    setInterval(loadData, 5000);
  </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def serve_cms_dashboard():
    static_file = Path(__file__).parent.parent / "backend" / "static" / "orchestrator.html"
    if static_file.exists():
        return static_file.read_text(encoding="utf-8")
    return CMS_HTML_TEMPLATE

@app.get("/api/orchestrator/state")
async def get_orchestrator_state():
    agents = orchestrator.get_all_agents()
    logs = orchestrator.get_recent_cognitive_logs(30)
    from cms_orchestrator.llm_provider_pool import ai_pool
    telemetry = ai_pool.get_telemetry()
    return {"status": "ok", "agents": agents, "logs": logs, "ai_telemetry": telemetry}

@app.get("/api/orchestrator/ai-pool")
async def get_ai_pool_status():
    from cms_orchestrator.llm_provider_pool import ai_pool, AGENT_MODEL_ROUTES
    return {
        "status": "ok",
        "telemetry": ai_pool.get_telemetry(),
        "routes": AGENT_MODEL_ROUTES
    }

@app.post("/api/orchestrator/run-agent-task")
async def run_agent_task_endpoint(req: Request):
    body = await req.json()
    agent_id = body.get("agent_id", "agent_seo_aeo_titan")
    task_prompt = body.get("task_prompt") or body.get("prompt") or "ارزیابی و تحلیل وضعیت سیستم"
    result = orchestrator.run_live_task_for_agent(agent_id, task_prompt)
    return result

@app.post("/api/orchestrator/command")
@app.post("/api/orchestrator/voice-command")
async def receive_admin_command(req: Request):
    body = await req.json()
    cmd = body.get("command", "")
    result = orchestrator.execute_admin_voice_command(cmd)
    return result

@app.post("/api/orchestrator/voice")
async def receive_admin_voice(file: UploadFile = File(...)):
    contents = await file.read()
    transcription = orchestrator.transcribe_and_understand_persian_voice(contents)
    result = orchestrator.execute_admin_voice_command(transcription)
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("cms_orchestrator.cms_server:app", host="127.0.0.1", port=8090, reload=False)

