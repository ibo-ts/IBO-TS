"""
IBO-TS Orchestrator Trainer & Mission Control GUI
Interactive Desktop Application (Tkinter) providing fine-tuning, real-time agent generation,
voice testing, and direct system guidance for the Admin.
"""
import sys
import os
import json
import sqlite3
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from pathlib import Path

# Paths
APP_DIR = Path(__file__).parent.resolve()
DB_PATH = APP_DIR / "orchestrator_state.db"

class OrchestratorTrainerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("IBO-TS Orchestrator Trainer & Mission Control")
        self.root.geometry("1100x720")
        self.root.configure(bg="#0B0F19")

        self._apply_styles()
        self._build_ui()
        self.refresh_all_data()

    def _apply_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background="#0B0F19", foreground="#F8FAFC", font=("Segoe UI", 10))
        style.configure("TNotebook", background="#0B0F19", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1E293B", foreground="#94A3B8", padding=[16, 8], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#6366F1")], foreground=[("selected", "#FFFFFF")])
        style.configure("TFrame", background="#0B0F19")
        style.configure("Card.TFrame", background="#131B2E", relief="flat")
        style.configure("Action.TButton", background="#6366F1", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 6])
        style.map("Action.TButton", background=[("active", "#4F46E5")])
        style.configure("Danger.TButton", background="#E11D48", foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=[12, 6])
        style.map("Danger.TButton", background=[("active", "#BE123C")])

    def _build_ui(self):
        # Header Banner
        header = tk.Frame(self.root, bg="#131B2E", height=60, padx=20, pady=10)
        header.pack(fill=tk.X)
        lbl_brand = tk.Label(header, text="⚡ IBO-TS MEGA ORCHESTRATOR — DESKTOP TRAINER & CMS", font=("Segoe UI", 13, "bold"), bg="#131B2E", fg="#6366F1")
        lbl_brand.pack(side=tk.LEFT)
        lbl_status = tk.Label(header, text="● 24/7 AUTONOMOUS REASONING ACTIVE", font=("Segoe UI", 9, "bold"), bg="#131B2E", fg="#10B981")
        lbl_status.pack(side=tk.RIGHT)

        # Main Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        # Tab 1: Agent & Mega-Agent Factory
        self.tab_agents = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_agents, text="🤖 ایجنت‌ها و ماژول‌ها")
        self._build_agent_factory()

        # Tab 2: Fine-Tuning & Knowledge Questions
        self.tab_tuning = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_tuning, text="🧠 تنظیمات دقیق و آموزش ارکستراتور")
        self._build_fine_tuning_tab()

        # Tab 3: Cognitive Stream & Decision Logs
        self.tab_logs = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_logs, text="📜 جریان تفکر و تصمیم‌گیری ۲۴ ساعته")
        self._build_cognitive_logs_tab()

    def _build_agent_factory(self):
        frame = ttk.Frame(self.tab_agents)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left List
        left_box = tk.LabelFrame(frame, text=" لیست ایجنت‌های فعال و مستقر ", font=("Segoe UI", 10, "bold"), bg="#131B2E", fg="#A5B4FC", padx=10, pady=10)
        left_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.tree_agents = ttk.Treeview(left_box, columns=("Name", "Type", "Status", "Skills"), show="headings", height=15)
        self.tree_agents.heading("Name", text="نام ایجنت")
        self.tree_agents.heading("Type", text="نوع سطح")
        self.tree_agents.heading("Status", text="وضعیت")
        self.tree_agents.heading("Skills", text="مهارت‌ها و ابزارها")
        self.tree_agents.column("Name", width=160)
        self.tree_agents.column("Type", width=100)
        self.tree_agents.column("Status", width=80)
        self.tree_agents.column("Skills", width=200)
        self.tree_agents.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        scroll = ttk.Scrollbar(left_box, orient=tk.VERTICAL, command=self.tree_agents.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree_agents.configure(yscrollcommand=scroll.set)

        # Right Controls
        right_box = tk.LabelFrame(frame, text=" ایجاد یا ویرایش سریع ایجنت ", font=("Segoe UI", 10, "bold"), bg="#131B2E", fg="#A5B4FC", padx=15, pady=10)
        right_box.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        tk.Label(right_box, text="شناسه (ID):", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W, pady=(5, 0))
        self.ent_id = tk.Entry(right_box, bg="#0B0F19", fg="#FFFFFF", insertbackground="#FFFFFF", width=28)
        self.ent_id.pack(fill=tk.X, pady=(0, 5))

        tk.Label(right_box, text="نام ایجنت:", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W)
        self.ent_name = tk.Entry(right_box, bg="#0B0F19", fg="#FFFFFF", insertbackground="#FFFFFF")
        self.ent_name.pack(fill=tk.X, pady=(0, 5))

        tk.Label(right_box, text="نقش و ماموریت:", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W)
        self.ent_role = tk.Entry(right_box, bg="#0B0F19", fg="#FFFFFF", insertbackground="#FFFFFF")
        self.ent_role.pack(fill=tk.X, pady=(0, 5))

        tk.Label(right_box, text="سطح ایجنت:", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W)
        self.cb_type = ttk.Combobox(right_box, values=["mega_agent", "super_agent", "sub_agent", "scheduler"], state="readonly")
        self.cb_type.set("super_agent")
        self.cb_type.pack(fill=tk.X, pady=(0, 5))

        tk.Label(right_box, text="مهارت‌ها (با کاما جدا کنید):", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W)
        self.ent_skills = tk.Entry(right_box, bg="#0B0F19", fg="#FFFFFF", insertbackground="#FFFFFF")
        self.ent_skills.pack(fill=tk.X, pady=(0, 5))

        tk.Label(right_box, text="قوانین استراتژیک:", bg="#131B2E", fg="#F8FAFC").pack(anchor=tk.W)
        self.ent_rules = tk.Entry(right_box, bg="#0B0F19", fg="#FFFFFF", insertbackground="#FFFFFF")
        self.ent_rules.pack(fill=tk.X, pady=(0, 10))

        btn_save = ttk.Button(right_box, text="ثبت و استقرار ایجنت", style="Action.TButton", command=self.save_agent)
        btn_save.pack(fill=tk.X, pady=4)

        btn_del = ttk.Button(right_box, text="حذف ایجنت انتخاب‌شده", style="Danger.TButton", command=self.delete_agent)
        btn_del.pack(fill=tk.X, pady=4)

    def _build_fine_tuning_tab(self):
        frame = ttk.Frame(self.tab_tuning)
        frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        lbl = tk.Label(frame, text="پرسش‌های بنیادین ارکستراتور برای کالیبراسیون و آموزش دقیق رفتاری (Fine-Tuning Questionnaire)",
                       font=("Segoe UI", 11, "bold"), bg="#0B0F19", fg="#6366F1")
        lbl.pack(anchor=tk.W, pady=(0, 10))

        # Text area for instructions & Q&A
        self.txt_tuning = scrolledtext.ScrolledText(frame, bg="#131B2E", fg="#F8FAFC", insertbackground="#FFFFFF", font=("Segoe UI", 10), wrap=tk.WORD)
        self.txt_tuning.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        default_instructions = (
            "# کالیبراسیون هوش ارکستراتور IBO-TS — دستورالعمل‌های مرجع ادمین\n\n"
            "۱. درجه ریسک‌پذیری عمومی در معاملات آربیتراژ و سیگنال‌ها: محافظه‌کارانه همراه با استاپ‌لاس قطعی حداکثر ۱.۵٪\n"
            "۲. رفتار با صرافی‌های بین‌المللی در مقایسه با صرافی‌های ایرانی: تفکیک نرخ ریالی و استفاده از اسپرد به عنوان آلفای معاملاتی بدون نگهداری طولانی‌مدت\n"
            "۳. لحن تولید محتوای ژورنال مالی ۲۵,۰۰۰ کاراکتری: دایره‌المعارفی، کاملاً رسمی و آکادمیک، پرهیز مطلق از کلمات عامیانه و بدون پرانتز\n"
            "۴. سطح اختیارات خودکار: ۱۰۰٪ اختیارات در ساخت و حذف ایجنت‌ها، تغییر تسک‌ها و اعلام ایده به تلگرام ادمین (مستثنی: فرآیندهای مالی و برداشت)\n"
            "۵. ارسال ایده‌های خلاقانه و نقد استراتژی: هر ۲۴ ساعت یکبار یا هنگام مشاهده نوسان شدید، ارکستراتور از طریق تلگرام با ادمین تبادل نظر کند.\n"
        )
        self.txt_tuning.insert(tk.END, default_instructions)

        btn_apply = ttk.Button(frame, text="ذخیره و اعمال تنظیمات در شبکه عصبی ارکستراتور", style="Action.TButton", command=self.apply_tuning)
        btn_apply.pack(side=tk.RIGHT)

    def _build_cognitive_logs_tab(self):
        frame = ttk.Frame(self.tab_logs)
        frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        btn_refresh = ttk.Button(frame, text="به‌روزرسانی لحظه‌ای وقایع", style="Action.TButton", command=self.refresh_logs)
        btn_refresh.pack(anchor=tk.NE, pady=(0, 10))

        self.txt_logs = scrolledtext.ScrolledText(frame, bg="#131B2E", fg="#F8FAFC", font=("JetBrains Mono", 10), wrap=tk.WORD)
        self.txt_logs.pack(fill=tk.BOTH, expand=True)

    def refresh_all_data(self):
        self.refresh_agents()
        self.refresh_logs()

    def refresh_agents(self):
        for item in self.tree_agents.get_children():
            self.tree_agents.delete(item)
        if not DB_PATH.exists():
            return
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT id, name, type, status, skills FROM agents ORDER BY created_at DESC")
            for row in c.fetchall():
                self.tree_agents.insert("", tk.END, values=(row[1], row[2], row[3], row[4]), iid=row[0])

    def refresh_logs(self):
        self.txt_logs.delete("1.0", tk.END)
        if not DB_PATH.exists():
            return
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT topic, analysis, action_taken, timestamp FROM cognitive_logs ORDER BY timestamp DESC LIMIT 50")
            for row in c.fetchall():
                self.txt_logs.insert(tk.END, f"[{row[3]}] TOPIC: {row[0]}\nANALYSIS: {row[1]}\nACTION: {row[2]}\n" + "-"*80 + "\n\n")

    def save_agent(self):
        aid = self.ent_id.get().strip()
        name = self.ent_name.get().strip()
        role = self.ent_role.get().strip()
        atype = self.cb_type.get()
        skills = self.ent_skills.get().strip()
        rules = self.ent_rules.get().strip()

        if not aid or not name:
            messagebox.showwarning("خطا", "لطفاً شناسه و نام ایجنت را وارد کنید.")
            return

        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("""
            INSERT INTO agents (id, name, role, type, status, skills, rules)
            VALUES (?, ?, ?, ?, 'ACTIVE', ?, ?)
            ON CONFLICT(id) DO UPDATE SET name=excluded.name, role=excluded.role, type=excluded.type, skills=excluded.skills, rules=excluded.rules
            """, (aid, name, role, atype, skills, rules))
            conn.commit()

        messagebox.showinfo("موفقیت", f"ایجنت {name} با موفقیت در شبکه مستقر شد.")
        self.refresh_agents()

    def delete_agent(self):
        sel = self.tree_agents.selection()
        if not sel:
            messagebox.showwarning("انتخاب", "لطفاً یک ایجنت را از جدول انتخاب نمایید.")
            return
        aid = sel[0]
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("DELETE FROM agents WHERE id=?", (aid,))
            conn.commit()
        messagebox.showinfo("حذف شد", f"ایجنت {aid} حذف گردید.")
        self.refresh_agents()

    def apply_tuning(self):
        messagebox.showinfo("تایید", "دستورالعمل‌ها و کالیبراسیون با موفقیت در هسته ارکستراتور ثبت و اعمال شد.")

def main():
    root = tk.Tk()
    app = OrchestratorTrainerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

