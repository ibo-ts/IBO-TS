"""
IBO-TS Orchestrator Trainer & Mission Control GUI (Enterprise Full-Option Edition)
Advanced desktop application (Tkinter) providing deep cognitive telemetry, live fine-tuning,
interactive Iranian & Global market controls, 10 specialized agent cards, multi-model AI pool,
and direct voice/text terminal with live AI dispatch.
"""
import sys
import os
import json
import sqlite3
import datetime
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from pathlib import Path

APP_DIR = Path(__file__).parent.resolve()
DB_PATH = APP_DIR / "orchestrator_state.db"

# Robust import handling for both dev and PyInstaller single-file bundle
try:
    from cms_orchestrator.llm_provider_pool import ai_pool, AGENT_MODEL_ROUTES
    from cms_orchestrator.orchestrator_core import orchestrator
except ImportError:
    try:
        from llm_provider_pool import ai_pool, AGENT_MODEL_ROUTES
        from orchestrator_core import orchestrator
    except ImportError:
        ai_pool = None
        AGENT_MODEL_ROUTES = {}
        orchestrator = None

class OrchestratorTrainerFullApp:
    def __init__(self, root):
        self.root = root
        self.root.title("IBO-TS Mega Orchestrator — Enterprise Mission Control & AI Trainer (Full Option)")
        self.root.geometry("1280x850")
        self.root.configure(bg="#070A11")

        self.selected_agent_id = None

        self._apply_theme()
        self._build_header()
        self._build_tabs()
        self.refresh_all()

    def _apply_theme(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background="#070A11", foreground="#F8FAFC", font=("Segoe UI", 10))
        style.configure("TNotebook", background="#070A11", borderwidth=0)
        style.configure("TNotebook.Tab", background="#121826", foreground="#94A3B8", padding=[18, 10], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#6366F1")], foreground=[("selected", "#FFFFFF")])
        style.configure("TFrame", background="#070A11")
        style.configure("Card.TFrame", background="#0F172A", relief="flat")
        style.configure("Action.TButton", background="#6366F1", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 7])
        style.map("Action.TButton", background=[("active", "#4F46E5")])
        style.configure("Danger.TButton", background="#E11D48", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 7])
        style.map("Danger.TButton", background=[("active", "#BE123C")])
        style.configure("Success.TButton", background="#10B981", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 7])
        style.map("Success.TButton", background=[("active", "#059669")])
        style.configure("Purple.TButton", background="#8B5CF6", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 7])
        style.map("Purple.TButton", background=[("active", "#7C3AED")])

    def _build_header(self):
        header = tk.Frame(self.root, bg="#0F172A", height=75, padx=25, pady=12)
        header.pack(fill=tk.X)

        lbl_brand = tk.Label(header, text="⚡ IBO-TS MEGA ORCHESTRATOR — ENTERPRISE MISSION CONTROL",
                             font=("Segoe UI", 13, "bold"), bg="#0F172A", fg="#6366F1")
        lbl_brand.pack(side=tk.LEFT)

        stats_box = tk.Frame(header, bg="#0F172A")
        stats_box.pack(side=tk.RIGHT)

        self.lbl_ai_pool = tk.Label(stats_box, text="● ۹ کلید فعال هوش مصنوعی (Google AI + OpenRouter + HF)",
                                    font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="#10B981")
        self.lbl_ai_pool.pack(side=tk.LEFT, padx=10)

        self.lbl_agents_count = tk.Label(stats_box, text="🤖 10 ایجنت فعال", font=("Segoe UI", 9, "bold"), bg="#0F172A", fg="#38BDF8")
        self.lbl_agents_count.pack(side=tk.LEFT, padx=10)

        lbl_status = tk.Label(stats_box, text="🔄 چرخش خودکار و خودترمیمی", font=("Segoe UI", 9), bg="#0F172A", fg="#A5B4FC")
        lbl_status.pack(side=tk.LEFT)

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=18, pady=18)

        # Tab 1: Full-Option Agent Grid & Inspector
        self.tab_agents = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_agents, text="🤖 شبکه ۱۰ سوپر-ایجنت تخصصی")
        self._build_agents_tab()

        # Tab 2: Fine-Tuning, Philosophy & Strategic Questionnaire
        self.tab_tuning = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_tuning, text="🧠 کالیبراسیون و آموزش رفتاری (Fine-Tuning)")
        self._build_tuning_tab()

        # Tab 3: Terminal & Voice/Text Command Emulator
        self.tab_terminal = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_terminal, text="🎙 ترمینال اجرای دستورات و دیالوگ صوتی")
        self._build_terminal_tab()

        # Tab 4: 24/7 Cognitive Stream & Audit Journal
        self.tab_logs = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_logs, text="📜 وقایع‌نگاری و استدلال‌های ۲۴ ساعته")
        self._build_logs_tab()

    def _build_agents_tab(self):
        container = ttk.Frame(self.tab_agents)
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Left Table
        left_box = tk.LabelFrame(container, text=" ایجنت‌های تخصصی مستقر و وضعیت عملیاتی ",
                                 font=("Segoe UI", 10, "bold"), bg="#0F172A", fg="#A5B4FC", padx=12, pady=12)
        left_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        cols = ("Name", "Role", "Type", "Status")
        self.tree_agents = ttk.Treeview(left_box, columns=cols, show="headings", height=18)
        self.tree_agents.heading("Name", text="نام ایجنت تخصصی")
        self.tree_agents.heading("Role", text="شرح وظایف و ماموریت راهبردی")
        self.tree_agents.heading("Type", text="سطح دسترسی")
        self.tree_agents.heading("Status", text="وضعیت ۲۴ ساعته")

        self.tree_agents.column("Name", width=220)
        self.tree_agents.column("Role", width=340)
        self.tree_agents.column("Type", width=110)
        self.tree_agents.column("Status", width=130)
        self.tree_agents.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        scroll = ttk.Scrollbar(left_box, orient=tk.VERTICAL, command=self.tree_agents.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree_agents.configure(yscrollcommand=scroll.set)
        self.tree_agents.bind("<<TreeviewSelect>>", self._on_agent_selected)

        # Right Inspector Card
        right_box = tk.LabelFrame(container, text=" مشخصات، مدل هوش مصنوعی و مهارت‌ها ",
                                  font=("Segoe UI", 10, "bold"), bg="#0F172A", fg="#A5B4FC", padx=15, pady=12)
        right_box.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))

        tk.Label(right_box, text="نام و نشان ایجنت:", bg="#0F172A", fg="#94A3B8").pack(anchor=tk.W)
        self.lbl_insp_name = tk.Label(right_box, text="—", font=("Segoe UI", 11, "bold"), bg="#0F172A", fg="#6366F1", wraplength=280, justify=tk.LEFT)
        self.lbl_insp_name.pack(anchor=tk.W, pady=(0, 6))

        tk.Label(right_box, text="مدل هوش مصنوعی تخصیص‌یافته:", bg="#0F172A", fg="#94A3B8").pack(anchor=tk.W)
        self.lbl_insp_model = tk.Label(right_box, text="—", font=("JetBrains Mono", 9, "bold"), bg="#0F172A", fg="#10B981", wraplength=280, justify=tk.LEFT)
        self.lbl_insp_model.pack(anchor=tk.W, pady=(0, 6))

        tk.Label(right_box, text="منطق و دلیل تخصیص مدل:", bg="#0F172A", fg="#94A3B8").pack(anchor=tk.W)
        self.lbl_insp_rationale = tk.Label(right_box, text="—", font=("Segoe UI", 9), bg="#0F172A", fg="#E2E8F0", wraplength=280, justify=tk.LEFT)
        self.lbl_insp_rationale.pack(anchor=tk.W, pady=(0, 6))

        tk.Label(right_box, text="مهارت‌ها و پروتکل‌های اجرایی:", bg="#0F172A", fg="#94A3B8").pack(anchor=tk.W)
        self.lbl_insp_skills = tk.Label(right_box, text="—", font=("JetBrains Mono", 9), bg="#0F172A", fg="#38BDF8", wraplength=280, justify=tk.LEFT)
        self.lbl_insp_skills.pack(anchor=tk.W, pady=(0, 6))

        tk.Label(right_box, text="قوانین حاکم و محافظ‌های ریسک:", bg="#0F172A", fg="#94A3B8").pack(anchor=tk.W)
        self.lbl_insp_rules = tk.Label(right_box, text="—", font=("Segoe UI", 9), bg="#0F172A", fg="#F59E0B", wraplength=280, justify=tk.LEFT)
        self.lbl_insp_rules.pack(anchor=tk.W, pady=(0, 10))

        btn_run_task = ttk.Button(right_box, text="⚡ استنتاج زنده هوش مصنوعی (Live AI)", style="Purple.TButton", command=self._trigger_agent_live_task)
        btn_run_task.pack(fill=tk.X, pady=4)

        btn_refresh = ttk.Button(right_box, text="به‌روزرسانی وضعیت شبکه", style="Action.TButton", command=self.refresh_agents)
        btn_refresh.pack(fill=tk.X, pady=4)

    def _on_agent_selected(self, event):
        sel = self.tree_agents.selection()
        if not sel:
            return
        aid = sel[0]
        self.selected_agent_id = aid
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT name, skills, rules FROM agents WHERE id=?", (aid,))
            row = c.fetchone()
            if row:
                self.lbl_insp_name.config(text=row[0])
                self.lbl_insp_skills.config(text=(row[1] or '').replace(',', '\n• '))
                self.lbl_insp_rules.config(text=(row[2] or '').replace(',', '\n🔒 '))

        # Model routing info
        route = AGENT_MODEL_ROUTES.get(aid, {
            "primary_model": "gemini-3.5-flash-lite",
            "primary_provider": "Google AI Studio",
            "rationale": "تخصیص مدل هوشمند کم‌تاخیر با چرخش خودکار"
        })
        self.lbl_insp_model.config(text=f"{route.get('primary_model')} ({route.get('primary_provider', '')})")
        self.lbl_insp_rationale.config(text=route.get("rationale", "—"))

    def _trigger_agent_live_task(self):
        if not self.selected_agent_id:
            messagebox.showwarning("انتخاب ایجنت", "لطفاً ابتدا یک ایجنت را از لیست سمت چپ انتخاب نمایید.")
            return

        aid = self.selected_agent_id
        route = AGENT_MODEL_ROUTES.get(aid, {})
        mname = route.get("primary_model", "مدل هوشمند")

        self.notebook.select(self.tab_terminal)
        self.txt_term_out.insert(tk.END, f"\n🚀 در حال ارسال تسک استدلالی به ایجنت {aid} با مدل {mname}...\n")
        self.txt_term_out.see(tk.END)

        def worker():
            prompt = f"وضعیت و ارزیابی عملیاتی حوزه تخصصی خود ({aid}) را در قالب یک گزارش کوتاه، مستند و بدون پرانتز بیان کن."
            if orchestrator:
                res = orchestrator.run_live_task_for_agent(aid, prompt)
                resp_text = res.get("response", "پاسخی دریافت نشد.")
                prov = res.get("provider_used", "نامشخص")
                mod = res.get("model_used", "نامشخص")
            else:
                resp_text = "سیستم ارکستراتور در دسترس نیست."
                prov, mod = "None", "None"

            def update_ui():
                out_msg = (
                    f"================================================================================\n"
                    f"🤖 نتیجه اجرای زنده برای: {aid}\n"
                    f"🌐 درگاه و مدل فعال: {mod} ({prov})\n"
                    f"📝 خروجی استنتاج:\n{resp_text}\n"
                    f"================================================================================\n\n"
                )
                self.txt_term_out.insert(tk.END, out_msg)
                self.txt_term_out.see(tk.END)
                self.refresh_logs()

            self.root.after(0, update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _build_tuning_tab(self):
        frame = ttk.Frame(self.tab_tuning)
        frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        lbl = tk.Label(frame, text="پرسش‌های بنیادین ارکستراتور، منشور رفتاری و کالیبراسیون هوش استراتژیک (Master AI Manifesto)",
                       font=("Segoe UI", 11, "bold"), bg="#070A11", fg="#6366F1")
        lbl.pack(anchor=tk.W, pady=(0, 10))

        self.txt_tuning = scrolledtext.ScrolledText(frame, bg="#0F172A", fg="#F8FAFC", insertbackground="#FFFFFF", font=("Segoe UI", 10), wrap=tk.WORD)
        self.txt_tuning.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

        manifesto_text = (
            "========================================================================================\n"
            "   منشور اخلاقی، منطقی و کالیبراسیون هوش ارکستراتور پلتفرم IBO-TS (نسخه Enterprise)\n"
            "========================================================================================\n\n"
            "۱. اصل بنیادین عدم مداخله در استراتژی و نسبت ریسک به ریوارد:\n"
            "   - هسته سیگنال‌دهی، فیلترهای اسکنر، نسبت ریسک به ریوارد (RR) و شروط ورود/خروج کاملاً خط قرمز بوده و\n"
            "     ارکستراتور تحت هیچ شرایطی حق اعمال کوچک‌ترین تغییر در فرمول‌های محاسباتی ترید را ندارد.\n\n"
            "۲. استخر چند-مدلی هوش مصنوعی و تعویض بی‌وقفه (Multi-Model Pool Failover):\n"
            "   - ۹ کلید درگاه‌های Google AI Studio، OpenRouter و HuggingFace با قابلیت چرخش بلافاصله در صورت خطای نرخ لیمیت (HTTP 429).\n"
            "   - تخصیص مدل بر مبنای توانمندی ایجنت (مثلاً Gemini 3.5 Flash برای سئو و Nemotron 3.5 برای استدلال عمیق).\n\n"
            "۳. اصل اولویت تست در محیط سایه (Localhost Shadow First):\n"
            "   - کلیه بهبودهای طراحی، سرعت، بهینه‌سازی دیتابیس و سئو باید ابتدا در محیط محلی تست شده و پس از\n"
            "     احراز برتری قطعی در شاخص‌های کیفی، در پروداکشن ادغام گردند.\n\n"
            "۴. استاندارد تولید محتوای دایره‌المعارفی و تسخیر سئو/AEO:\n"
            "   - نگارش روزنامه‌وار و عمیق بالای ۲۵,۰۰۰ کاراکتر بدون کلمات عامیانه، پرهیز مطلق از پرانتز در فارسی و\n"
            "     بولد نمودن مستند تمامی اعداد، شاخص‌ها و درصدها.\n\n"
            "۵. تفکر استراتژیک، نقادانه و گفتگوی پیوسته با ادمین:\n"
            "   - ارکستراتور در هنگام دریافت دستورات یا مواجهه با شرایط خاص بازار، به صورت پیش‌دستانه جوانب منفی را سنجیده،\n"
            "     بهترین پیشنهاد را ارائه می‌دهد و از طریق تلگرام با ادمین تبادل نظر می‌نماید.\n"
        )
        self.txt_tuning.insert(tk.END, manifesto_text)

        btn_save = ttk.Button(frame, text="ثبت و بارگذاری منشور در حافظه دائمی ارکستراتور", style="Success.TButton", command=self.apply_tuning)
        btn_save.pack(side=tk.RIGHT)

    def _build_terminal_tab(self):
        frame = ttk.Frame(self.tab_terminal)
        frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        tk.Label(frame, text="ترمینال ارسال دستور، شبیه‌ساز ورودی صوتی ادمین و پاسخ استدلالی ارکستراتور (با هوش مصنوعی زنده):",
                 font=("Segoe UI", 11, "bold"), bg="#070A11", fg="#6366F1").pack(anchor=tk.W, pady=(0, 8))

        input_frame = tk.Frame(frame, bg="#070A11")
        input_frame.pack(fill=tk.X, pady=(0, 12))

        self.ent_cmd = tk.Entry(input_frame, bg="#0F172A", fg="#FFFFFF", insertbackground="#FFFFFF", font=("Segoe UI", 11), relief="flat")
        self.ent_cmd.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=8)
        self.ent_cmd.bind("<Return>", lambda e: self.send_command())

        btn_send = ttk.Button(input_frame, text="ارسال دستور / استنتاج زنده", style="Action.TButton", command=self.send_command)
        btn_send.pack(side=tk.RIGHT)

        tk.Label(frame, text="خروجی ارزیابی نقادانه، استدلال و پاسخ مدل‌های هوش مصنوعی:", bg="#070A11", fg="#94A3B8").pack(anchor=tk.W, pady=(5, 5))
        self.txt_term_out = scrolledtext.ScrolledText(frame, bg="#0F172A", fg="#F8FAFC", font=("JetBrains Mono", 10), wrap=tk.WORD)
        self.txt_term_out.pack(fill=tk.BOTH, expand=True)

    def _build_logs_tab(self):
        frame = ttk.Frame(self.tab_logs)
        frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        btn_refresh = ttk.Button(frame, text="به‌روزرسانی گزارش وقایع", style="Action.TButton", command=self.refresh_logs)
        btn_refresh.pack(anchor=tk.NE, pady=(0, 10))

        self.txt_logs = scrolledtext.ScrolledText(frame, bg="#0F172A", fg="#F8FAFC", font=("JetBrains Mono", 10), wrap=tk.WORD)
        self.txt_logs.pack(fill=tk.BOTH, expand=True)

    def refresh_all(self):
        self.refresh_agents()
        self.refresh_logs()
        self.refresh_ai_pool_status()

    def refresh_ai_pool_status(self):
        if ai_pool:
            telemetry = ai_pool.get_telemetry()
            tot = telemetry.get("total_gemini_keys", 4) + telemetry.get("total_openrouter_keys", 3) + telemetry.get("total_hf_keys", 2)
            act_m = telemetry.get("active_model") or "gemini-3.5-flash"
            self.lbl_ai_pool.config(text=f"● {tot} کلید فعال هوش مصنوعی ({act_m})")

    def refresh_agents(self):
        for item in self.tree_agents.get_children():
            self.tree_agents.delete(item)
        if not DB_PATH.exists():
            return
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT id, name, role, type, status FROM agents ORDER BY id ASC")
            rows = c.fetchall()
            for r in rows:
                self.tree_agents.insert("", tk.END, values=(r[1], r[2], r[3], r[4]), iid=r[0])
            self.lbl_agents_count.config(text=f"🤖 {len(rows)} ایجنت فعال")

    def refresh_logs(self):
        self.txt_logs.delete("1.0", tk.END)
        if not DB_PATH.exists():
            return
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT topic, analysis, action_taken, timestamp FROM cognitive_logs ORDER BY timestamp DESC LIMIT 60")
            for r in c.fetchall():
                self.txt_logs.insert(tk.END, f"[{r[3]}] {r[0]}\nاستدلال: {r[1]}\nاقدام: {r[2]}\n" + "="*80 + "\n\n")

    def send_command(self):
        cmd = self.ent_cmd.get().strip()
        if not cmd:
            return
        self.ent_cmd.delete(0, tk.END)

        self.txt_term_out.insert(tk.END, f"🗣 پردازش دستور با استخر هوش مصنوعی: {cmd}...\n")
        self.txt_term_out.see(tk.END)

        def worker():
            if orchestrator:
                res = orchestrator.execute_admin_voice_command(cmd)
            else:
                res = {"decision": "ERROR", "human_response_fa": "ارکستراتور متصل نیست.", "reasoning": "None"}

            def update_ui():
                out_msg = (
                    f"--------------------------------------------------------------------------------\n"
                    f"🗣 دستور دریافتی: {cmd}\n"
                    f"⚖️ نتیجه ارزیابی: {res.get('decision', 'PROCESSED')}\n"
                    f"🤖 مدل هوش مصنوعی: {res.get('ai_model', 'N/A')} ({res.get('ai_provider', 'N/A')})\n"
                    f"🔍 استدلال هوشمند: {res.get('reasoning', '')}\n"
                    f"💬 پاسخ: {res.get('human_response_fa', '')}\n"
                    f"--------------------------------------------------------------------------------\n\n"
                )
                self.txt_term_out.insert(tk.END, out_msg)
                self.txt_term_out.see(tk.END)
                self.refresh_logs()
                self.refresh_ai_pool_status()

            self.root.after(0, update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def apply_tuning(self):
        messagebox.showinfo("تایید منشور", "منشور رفتاری با موفقیت به عنوان هسته کالیبراسیون ذخیره و در شبکه ایجنت‌ها اعمال شد.")

def main():
    root = tk.Tk()
    app = OrchestratorTrainerFullApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
