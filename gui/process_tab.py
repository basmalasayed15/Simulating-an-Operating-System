# ==============================================================================
# Create / Terminate / Schedule (Next)
#   - Combobox 
#   - Treeview
# ==============================================================================

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from core.process_manager import ProcessManager
from core.memory_manager  import MemoryManager


STATE_COLORS = {
    "Running":    {"fg": "#10b981", "bg": "#0d2818"},   # أخضر
    "Ready":      {"fg": "#3b82f6", "bg": "#0d1a38"},   # أزرق
    "Waiting":    {"fg": "#f59e0b", "bg": "#2a1a05"},   # برتقالي
    "Terminated": {"fg": "#64748b", "bg": "#111827"},   # رمادي
}

# ألوان الخلفية العامة
BG_DARK   = "#0a0e1a"
BG_PANEL  = "#0d1526"
BG_WIDGET = "#1a2235"
TEXT_DIM  = "#64748b"
TEXT_MAIN = "#e2e8f0"


class ProcessTab(tk.Frame):
    """
    تبويب Process Management الكامل.
    يرث من tk.Frame ليُضاف مباشرةً للـ Notebook في main.py.

    يستقبل مرجعين:
      - process_manager: من core — للعمليات والجدولة
      - memory_manager:  من core — لتخصيص الذاكرة عند إنشاء عملية
      - log_callback: دالة من main.py لإضافة رسائل للـ System Log
    """

    def __init__(self, parent, process_manager: ProcessManager,
                 memory_manager: MemoryManager, log_callback):
        super().__init__(parent, bg=BG_PANEL)

        # حفظ المراجع — نستخدمها في كل عملية
        self.pm  = process_manager
        self.mm  = memory_manager
        self.log = log_callback

        # بناء الواجهة
        self._build_ui()

    # --------------------------------------------------------------------------
    # بناء الواجهة
    # --------------------------------------------------------------------------
    def _build_ui(self):
        """يبني كل عناصر الواجهة المرئية للتبويب."""

        # ── صف الأزرار وخيار الخوارزمية ──────────────────────────────────────
        controls = tk.Frame(self, bg=BG_PANEL)
        controls.pack(fill=tk.X, padx=12, pady=(12, 6))

        # زر إنشاء عملية جديدة
        tk.Button(controls,
            text="➕  Create Process",
            font=("Arial", 10, "bold"),
            bg="#10b981", fg="white",
            relief="flat", padx=12, pady=6,
            cursor="hand2",
            command=self._open_create_dialog
        ).pack(side=tk.LEFT, padx=(0, 6))

        # زر إنهاء العملية المحددة
        tk.Button(controls,
            text="✕  Terminate",
            font=("Arial", 10, "bold"),
            bg="#ef4444", fg="white",
            relief="flat", padx=12, pady=6,
            cursor="hand2",
            command=self._terminate_selected
        ).pack(side=tk.LEFT, padx=(0, 6))

        # زر جدولة الخطوة التالية
        tk.Button(controls,
            text="▶  Schedule (Next)",
            font=("Arial", 10, "bold"),
            bg="#3b82f6", fg="white",
            relief="flat", padx=12, pady=6,
            cursor="hand2",
            command=self._schedule_next
        ).pack(side=tk.LEFT, padx=(0, 18))

        # تسمية الخوارزمية
        tk.Label(controls,
            text="Algorithm:",
            font=("Arial", 10),
            bg=BG_PANEL, fg=TEXT_DIM
        ).pack(side=tk.LEFT, padx=(0, 6))

        # Combobox لاختيار خوارزمية الجدولة
        # StringVar يربط الـ Combobox بمتغير نقرأه عند الاختيار
        self.algo_var = tk.StringVar(value="Round Robin")
        algo_box = ttk.Combobox(controls,
            textvariable=self.algo_var,
            values=["Round Robin", "FIFO", "Priority"],
            state="readonly",   # الاختيار فقط، لا كتابة
            width=14
        )
        algo_box.pack(side=tk.LEFT)
        # عند تغيير الاختيار، أخبر الـ ProcessManager
        algo_box.bind("<<ComboboxSelected>>", self._on_algo_change)

        # ── جدول العمليات (Treeview) ──────────────────────────────────────────
        table_frame = tk.Frame(self, bg=BG_PANEL)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        # تعريف الأعمدة
        columns = ("PID", "Name", "State", "Priority", "Memory (KB)", "Burst", "Remaining")
        self.tree = ttk.Treeview(table_frame,
            columns=columns,
            show="headings",   
            height=12
        )

        # ضبط عرض وعنوان كل عمود
        col_widths = {"PID": 50, "Name": 130, "State": 90,
                      "Priority": 75, "Memory (KB)": 100, "Burst": 70, "Remaining": 90}
        for col in columns:
            self.tree.heading(col, text=col, anchor="center")
            self.tree.column(col, width=col_widths[col], anchor="center")

        # تلوين الصفوف حسب حالة العملية باستخدام tags
        for state, colors in STATE_COLORS.items():
            self.tree.tag_configure(
                state.lower(),
                foreground=colors["fg"],
                background=colors["bg"]
            )

        # Scrollbar عمودي مرتبط بالجدول
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # ── شريط الإحصائيات ───────────────────────────────────────────────────
        self.stats_bar = tk.Frame(self, bg=BG_DARK, height=32)
        self.stats_bar.pack(fill=tk.X, padx=12, pady=(0, 8))
        self.stats_bar.pack_propagate(False)   # يمنع تمدد الـ frame حسب محتواه

        self.stats_label = tk.Label(self.stats_bar,
            text="Total: 0  |  Running: 0  |  Ready: 0  |  Waiting: 0",
            font=("Consolas", 10),
            bg=BG_DARK, fg=TEXT_DIM
        )
        self.stats_label.pack(side=tk.LEFT, padx=10, pady=6)

    # --------------------------------------------------------------------------
    # نافذة إنشاء عملية جديدة
    # --------------------------------------------------------------------------
    def _open_create_dialog(self):
        """
        تفتح نافذة Toplevel لإدخال بيانات العملية الجديدة.
        استخدمنا Toplevel بدلاً من simpledialog للتحكم الكامل في الشكل.
        """
        dialog = tk.Toplevel(self)
        dialog.title("➕ Create New Process")
        dialog.geometry("360x280")
        dialog.configure(bg=BG_PANEL)
        dialog.resizable(False, False)
        dialog.grab_set()

        # ── عنوان الـ dialog ──
        tk.Label(dialog,
            text="New Process",
            font=("Arial", 14, "bold"),
            bg=BG_PANEL, fg="#06b6d4"
        ).grid(row=0, column=0, columnspan=2, pady=(16, 12))

        def make_row(row, label_text, default=""):
            tk.Label(dialog, text=label_text,
                font=("Arial", 10), bg=BG_PANEL, fg=TEXT_MAIN
            ).grid(row=row, column=0, sticky="e", padx=(20, 8), pady=6)
            entry = tk.Entry(dialog,
                font=("Arial", 10),
                bg=BG_WIDGET, fg=TEXT_MAIN,
                insertbackground="white", relief="flat", width=18
            )
            entry.insert(0, default)
            entry.grid(row=row, column=1, sticky="w", padx=(0, 20), pady=6)
            return entry

        name_entry     = make_row(1, "Process Name:", f"Process_{self.pm.next_pid}")
        priority_entry = make_row(2, "Priority (1-5):", "2")
        memory_entry   = make_row(3, "Memory (KB):",   "100")
        burst_entry    = make_row(4, "Burst Time:",    "5")

        # ── زر الإنشاء ──
        def on_create():
            """تُنفَّذ عند الضغط على زر Create — تتحقق من البيانات ثم تُنشئ العملية."""
            try:
                name     = name_entry.get().strip()
                priority = int(priority_entry.get())
                memory   = int(memory_entry.get())
                burst    = int(burst_entry.get())

                # التحقق من صحة البيانات
                if not name:
                    messagebox.showwarning("worning", "please enter the name of the process", parent=dialog)
                    return
                if not (1 <= priority <= 5):
                    messagebox.showwarning("worning", "select a number betwen 1:5", parent=dialog)
                    return
                if memory <= 0 or burst <= 0:
                    messagebox.showwarning("worning", "the time and the memory must be more then 0", parent=dialog)
                    return

                # التحقق من توافر الذاكرة الكافية
                if not self.mm.has_enough_memory(memory):
                    messagebox.showerror("Error", f" the memory is ({memory} KB) avilable.", parent=dialog)
                    return

                # إنشاء العملية في الـ core
                process = self.pm.create_process(name, priority, memory, burst)

                # تخصيص الذاكرة لها
                self.mm.allocate(process.pid, process.name, memory)

                # تحديث الجدول
                self.refresh()

                # إرسال رسالة للـ System Log
                self.log(f"✅ Process '{name}' (PID:{process.pid}) created — {memory}KB allocated.", "success")

                dialog.destroy()

            except ValueError:
                messagebox.showwarning("worning", "Please make sure it is the right data type", parent=dialog)

        tk.Button(dialog,
            text="✅  Create",
            font=("Arial", 11, "bold"),
            bg="#10b981", fg="white",
            relief="flat", padx=20, pady=8,
            cursor="hand2",
            command=on_create
        ).grid(row=5, column=0, columnspan=2, pady=16)

        # السماح بالضغط على Enter لإنشاء العملية
        dialog.bind("<Return>", lambda e: on_create())

    # --------------------------------------------------------------------------
    # إنهاء العملية المحددة
    # --------------------------------------------------------------------------
    def _terminate_selected(self):
        """
        تُنهي العملية المحددة في الجدول.
        تُحرّر ذاكرتها أيضاً من الـ MemoryManager.
        """
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("worning", "select a peocess from the table.")
            return

        # استخراج الـ PID من أول عمود في الصف المحدد
        item = self.tree.item(selected[0])
        pid  = int(item["values"][0])
        name = item["values"][1]

        # تأكيد الإنهاء
        if not messagebox.askyesno("worning", f"end the task  '{name}' (PID: {pid})؟"):
            return

        # إنهاؤها في الـ ProcessManager
        self.pm.terminate_process(pid)

        # تحرير ذاكرتها في الـ MemoryManager
        self.mm.free(pid)

        # تحديث الجدول
        self.refresh()

        self.log(f"🔴 Process '{name}' (PID:{pid}) terminated — memory freed.", "error")

    # --------------------------------------------------------------------------
    # جدولة الخطوة التالية
    # --------------------------------------------------------------------------
    def _schedule_next(self):
        """
        تُنفّذ خطوة جدولة واحدة.
        تستدعي schedule_next() من الـ ProcessManager وتُحدّث الجدول.
        """
        current = self.pm.schedule_next()
        self.refresh()

        if current:
            self.log(
                f"⚙️  [{self.pm.algorithm}] Running: '{current.name}' "
                f"(PID:{current.pid}, Remaining:{current.remaining_time})",
                "info"
            )
        else:
            self.log("⚙️  No processes in queue.", "warn")

    # --------------------------------------------------------------------------
    # تغيير الخوارزمية
    # --------------------------------------------------------------------------
    def _on_algo_change(self, event=None):
        """
        تُستدعى عند تغيير الـ Combobox.
        تُخبر الـ ProcessManager بالخوارزمية الجديدة.
        """
        algo = self.algo_var.get()
        self.pm.set_algorithm(algo)
        self.log(f"🔄 Scheduling algorithm changed to: {algo}", "info")

    # --------------------------------------------------------------------------
    # تحديث الجدول
    # --------------------------------------------------------------------------
    def refresh(self):
        """
        يمسح الجدول ويُعيد تعبئته من بيانات الـ ProcessManager.
        يُستدعى بعد كل عملية إنشاء أو إنهاء أو جدولة.
        """
        # مسح كل الصفوف الحالية
        for row in self.tree.get_children():
            self.tree.delete(row)

        # إعادة التعبئة من قائمة العمليات النشطة
        for p in self.pm.get_all_active():
            # اختيار tag اللون بحسب حالة العملية
            tag = p.state.lower()
            self.tree.insert("", "end",
                values=(
                    p.pid,
                    p.name,
                    p.state,
                    p.priority,
                    p.memory_size,
                    p.burst_time,
                    p.remaining_time
                ),
                tags=(tag,)
            )

        # تحديث شريط الإحصائيات
        stats = self.pm.get_stats()
        self.stats_label.config(
            text=f"Total: {stats['total']}  |  "
                 f"Running: {stats['running']}  |  "
                 f"Ready: {stats['ready']}  |  "
                 f"Waiting: {stats['waiting']}  |  "
                 f"Terminated: {stats['terminated']}"
        )
