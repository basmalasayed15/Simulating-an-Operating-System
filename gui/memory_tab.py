# ==============================================================================
#   - شريط إحصائيات: Total / Used / Free
#   - Canvas: خريطة الذاكرة البصرية الملوّنة
#   - Treeview: جدول تفصيلي للبلوكات
# ==============================================================================

import tkinter as tk
from tkinter import ttk

from core.memory_manager import MemoryManager


BLOCK_COLORS = [
    "#3b82f6",   
    "#10b981",  
    "#f59e0b",  
    "#8b5cf6",   
    "#ef4444",  
    "#06b6d4",  
    "#ec4899",   
    "#84cc16",  
]
FREE_COLOR   = "#1e2d45"  
BG_DARK      = "#0a0e1a"
BG_PANEL     = "#0d1526"
BG_WIDGET    = "#1a2235"
TEXT_DIM     = "#64748b"
TEXT_MAIN    = "#e2e8f0"


class MemoryTab(tk.Frame):
    """
    تبويب Memory Management الكامل.
    يعرض خريطة الذاكرة بصرياً وجدولاً تفصيلياً.
    """

    def __init__(self, parent, memory_manager: MemoryManager, log_callback):
        super().__init__(parent, bg=BG_PANEL)

        self.mm  = memory_manager
        self.log = log_callback

        # قاموس لتخصيص لون ثابت لكل PID
        # بحيث عملية PID=1 دائماً نفس اللون في الخريطة والجدول
        self._pid_color_map = {}
        self._color_index   = 0

        self._build_ui()
        self.refresh()

#the memory tab GUI
    def _build_ui(self):
        """يبني كل عناصر الواجهة المرئية للتبويب."""

#statistics
        stats_frame = tk.Frame(self, bg=BG_DARK, height=50)
        stats_frame.pack(fill=tk.X, padx=12, pady=(12, 8))
        stats_frame.pack_propagate(False)

        self.lbl_total = tk.Label(stats_frame,
            text="Total: 1024 KB",
            font=("Consolas", 11, "bold"),
            bg=BG_DARK, fg=TEXT_MAIN
        )
        self.lbl_total.pack(side=tk.LEFT, padx=20, pady=12)

        self.lbl_used = tk.Label(stats_frame,
            text="Used: 0 KB",
            font=("Consolas", 11, "bold"),
            bg=BG_DARK, fg="#ef4444"
        )
        self.lbl_used.pack(side=tk.LEFT, padx=20)

        self.lbl_free = tk.Label(stats_frame,
            text="Free: 1024 KB",
            font=("Consolas", 11, "bold"),
            bg=BG_DARK, fg="#10b981"
        )
        self.lbl_free.pack(side=tk.LEFT, padx=20)

        self.lbl_percent = tk.Label(stats_frame,
            text="Usage: 0%",
            font=("Consolas", 11, "bold"),
            bg=BG_DARK, fg="#3b82f6"
        )
        self.lbl_percent.pack(side=tk.LEFT, padx=20)

#memory map
        map_label = tk.Label(self,
            text="Memory Map",
            font=("Arial", 10, "bold"),
            bg=BG_PANEL, fg=TEXT_DIM
        )
        map_label.pack(anchor="w", padx=16)

        self.canvas = tk.Canvas(self,
            height=70,
            bg="#060c18",
            highlightthickness=1,
            highlightbackground="#1e2d45"
        )
        self.canvas.pack(fill=tk.X, padx=12, pady=(2, 10))

        # عند تغيير حجم النافذة، أعِد رسم الخريطة بالنسب الصحيحة
        self.canvas.bind("<Configure>", lambda e: self.refresh())

        detail_label = tk.Label(self,
            text="Memory Details",
            font=("Arial", 10, "bold"),
            bg=BG_PANEL, fg=TEXT_DIM
        )
        detail_label.pack(anchor="w", padx=16)

        table_frame = tk.Frame(self, bg=BG_PANEL)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(2, 12))

        columns = ("Block", "Status", "Process", "PID", "Start (KB)", "Size (KB)")
        self.tree = ttk.Treeview(table_frame,
            columns=columns,
            show="headings",
            height=10
        )

        col_widths = {"Block": 60, "Status": 100, "Process": 130,
                      "PID": 60, "Start (KB)": 100, "Size (KB)": 90}
        for col in columns:
            self.tree.heading(col, text=col, anchor="center")
            self.tree.column(col, width=col_widths[col], anchor="center")

        # tag للبلوكات المستخدمة والحرة
        self.tree.tag_configure("allocated", foreground="#3b82f6", background="#0d1a38")
        self.tree.tag_configure("free",      foreground="#10b981", background="#0d2818")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

#get a fixed color
    def _get_pid_color(self, pid):
        """
        يعطي كل PID لوناً ثابتاً ومميزاً.
        إذا ظهر PID جديد، يأخذ اللون التالي من BLOCK_COLORS.
        """
        if pid not in self._pid_color_map:
            color = BLOCK_COLORS[self._color_index % len(BLOCK_COLORS)]
            self._pid_color_map[pid] = color
            self._color_index += 1
        return self._pid_color_map[pid]

#map
    def _draw_memory_map(self):
        """
        يرسم خريطة الذاكرة البصرية على الـ Canvas.
        كل بلوك مستطيل بعرض نسبي حسب حجمه.
        يُستدعى في كل refresh.
        """
        # امسح الرسم القديم
        self.canvas.delete("all")

        # انتظر حتى يُحدَّث الـ Canvas ونعرف عرضه الفعلي
        self.canvas.update_idletasks()
        canvas_width  = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width <= 1:
            return  

        total_memory = self.mm.TOTAL_MEMORY
        blocks       = self.mm.get_blocks()
        padding      = 2    

        x = 0  
        for block in blocks:
            # حساب عرض المستطيل نسبةً للذاكرة الكلية
            block_width = (block.size / total_memory) * canvas_width

            if block_width < 1:
                continue  
            # لون البلوك: حسب الـ PID أو اللون الحر
            if block.is_free:
                color = FREE_COLOR
                label = f"Free\n{block.size}KB"
            else:
                color = self._get_pid_color(block.pid)
                label = f"P{block.pid}\n{block.size}KB"

            # رسم المستطيل
            self.canvas.create_rectangle(
                x + padding, 4,
                x + block_width - padding, canvas_height - 4,
                fill=color,
                outline="#0a0e1a",
                width=1
            )

            # كتابة النص فوق المستطيل — فقط إذا العرض كافٍ
            if block_width > 40:
                self.canvas.create_text(
                    x + block_width / 2,
                    canvas_height / 2,
                    text=label,
                    fill="white" if not block.is_free else TEXT_DIM,
                    font=("Arial", 8, "bold"),
                    justify="center"
                )

            x += block_width

#update all the tabs 
    def refresh(self):
        """
        يُحدّث الإحصائيات + خريطة الذاكرة + جدول التفاصيل.
        يُستدعى من الـ main.py بعد كل تغيير في الذاكرة.
        """
        # ── تحديث الإحصائيات ──
        stats = self.mm.get_stats()
        self.lbl_total.config(text=f"Total: {stats['total']} KB")
        self.lbl_used.config(text=f"Used: {stats['used']} KB")
        self.lbl_free.config(text=f"Free: {stats['free']} KB")
        self.lbl_percent.config(text=f"Usage: {stats['usage_percent']}%")

        # ── إعادة رسم خريطة الذاكرة ──
        self._draw_memory_map()

        # ── تحديث جدول التفاصيل ──
        for row in self.tree.get_children():
            self.tree.delete(row)

        for i, block in enumerate(self.mm.get_blocks(), start=1):
            tag = "free" if block.is_free else "allocated"
            self.tree.insert("", "end",
                values=(
                    i,
                    "Free" if block.is_free else "Allocated",
                    block.process_name if not block.is_free else "-",
                    block.pid if block.pid else "-",
                    block.start,
                    block.size
                ),
                tags=(tag,)
            )
