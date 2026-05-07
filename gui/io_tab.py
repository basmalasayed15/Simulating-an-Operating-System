
#input and output GUI

import tkinter as tk
from tkinter import ttk, messagebox

from core.io_manager      import IOManager
from core.process_manager import ProcessManager


BG_DARK   = "#0a0e1a"
BG_PANEL  = "#0d1526"
BG_WIDGET = "#1a2235"
TEXT_DIM  = "#64748b"
TEXT_MAIN = "#e2e8f0"


class IOTab(tk.Frame):
    def __init__(self, parent, io_manager: IOManager,
                 process_manager: ProcessManager, log_callback):
        super().__init__(parent, bg=BG_PANEL)

        self.io  = io_manager
        self.pm  = process_manager
        self.log = log_callback

        # ربط الـ IOManager بالـ ProcessManager
        # عشان لما عملية ترسل طلب I/O، تتغير حالتها لـ Waiting تلقائياً
        self.io.process_manager = self.pm

        self._build_ui()
        self.refresh()


    def _build_ui(self):

        # ── title ─────────────────────────────────────────────────────────────
        tk.Label(self,
            text="I/O Device Management",
            font=("Arial", 13, "bold"),
            bg=BG_PANEL, fg="#8b5cf6"
        ).pack(anchor="w", padx=16, pady=(14, 8))

        # ── جدول الأجهزة ──────────────────────────────────────────────────────
        table_frame = tk.Frame(self, bg=BG_PANEL)
        table_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        columns = ("Device", "Status", "Current Process", "Queue Size", "Queue Contents", "Total Handled")
        self.tree = ttk.Treeview(table_frame,
            columns=columns,
            show="headings",
            height=5        # 4 أجهزة + سطر إضافي
        )

        col_widths = {
            "Device":          100,
            "Status":          100,
            "Current Process": 140,
            "Queue Size":       90,
            "Queue Contents":  160,
            "Total Handled":   110,
        }
        for col in columns:
            self.tree.heading(col, text=col, anchor="center")
            self.tree.column(col, width=col_widths[col], anchor="center")

        # تلوين صفوف الأجهزة حسب حالتها
        self.tree.tag_configure("available", foreground="#10b981", background="#0d2818")
        self.tree.tag_configure("busy",      foreground="#f59e0b", background="#2a1a05")

        self.tree.pack(fill=tk.X)

        # عند اختيار جهاز من الجدول، ضعه في الـ Combobox تلقائياً
        self.tree.bind("<<TreeviewSelect>>", self._on_device_select)

        # ── the requst form ───────────────────────────────────────────────
        form_frame = tk.LabelFrame(self,
            text=" I/O Request ",
            font=("Arial", 10, "bold"),
            bg=BG_PANEL, fg="#8b5cf6",
            bd=1, relief="solid"
        )
        form_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

# active process 
        row1 = tk.Frame(form_frame, bg=BG_PANEL)
        row1.pack(fill=tk.X, padx=12, pady=8)

        tk.Label(row1, text="Process ID:",
            font=("Arial", 10), bg=BG_PANEL, fg=TEXT_MAIN
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.process_var = tk.StringVar()
        self.process_combo = ttk.Combobox(row1,
            textvariable=self.process_var,
            state="readonly",
            width=20
        )
        self.process_combo.pack(side=tk.LEFT, padx=(0, 20))


#choes the device 
        tk.Label(row1, text="Device:",
            font=("Arial", 10), bg=BG_PANEL, fg=TEXT_MAIN
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.device_var = tk.StringVar()
        self.device_combo = ttk.Combobox(row1,
            textvariable=self.device_var,
            values=self.io.get_device_names(),
            state="readonly",
            width=14
        )
        self.device_combo.pack(side=tk.LEFT)

#send and end buttons 
        row2 = tk.Frame(form_frame, bg=BG_PANEL)
        row2.pack(fill=tk.X, padx=12, pady=(0, 10))

        tk.Button(row2,
            text=" Send I/O Request",
            font=("Arial", 10, "bold"),
            bg="#8b5cf6", fg="white",
            relief="flat", padx=14, pady=7,
            cursor="hand2",
            command=self._send_request
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(row2,
            text="  Complete Request",
            font=("Arial", 10, "bold"),
            bg="#10b981", fg="white",
            relief="flat", padx=14, pady=7,
            cursor="hand2",
            command=self._complete_request
        ).pack(side=tk.LEFT)

#statistics 
        self.stats_label = tk.Label(self,
            text="Devices: 4  |  Busy: 0  |  Total Requests: 0",
            font=("Consolas", 10),
            bg=BG_DARK, fg=TEXT_DIM
        )
        self.stats_label.pack(fill=tk.X, padx=12, pady=(0, 10))

#chose a device from the table 
    def _on_device_select(self, event=None):

        selected = self.tree.selection()
        if not selected:
            return
        device_name = self.tree.item(selected[0])["values"][0]
        self.device_var.set(device_name)

#send a requset 
    def _send_request(self):
        process_str = self.process_var.get()
        device_name = self.device_var.get()

        if not process_str:
            messagebox.showwarning("worning", "select a process please ", parent=self)
            return
        if not device_name:
            messagebox.showwarning("worning", "select a device please ", parent=self)
            return

        # استخراج PID والاسم من النص المختار (مثل: "PID:1 - Chrome")
        try:
            pid = int(process_str.split(":")[1].split(" ")[0])
        except (IndexError, ValueError):
            messagebox.showerror("Error", "select the right process", parent=self)
            return

        # الحصول على اسم العملية من الـ ProcessManager
        process_name = "Unknown"
        for p in self.pm.get_all_active():
            if p.pid == pid:
                process_name = p.name
                break

        # إرسال الطلب للـ IOManager
        success, message = self.io.send_request(device_name, pid, process_name)

        if success:
            self.log(f" I/O: '{process_name}' → {device_name}. {message}", "warn")
            self.refresh()
        else:
            messagebox.showerror("Error", message, parent=self)

#end what is working now 
    def _complete_request(self):
        device_name = self.device_var.get()
        if not device_name:
            messagebox.showwarning("worning", "select a device please", parent=self)
            return

        success, message = self.io.complete_request(device_name)

        if success:
            self.log(f" I/O Complete: {message}", "success")
            self.refresh()
        else:
            messagebox.showerror("Error", message, parent=self)

#update all the tabs 
    def refresh(self):
        # ── تحديث جدول الأجهزة ──
        for row in self.tree.get_children():
            self.tree.delete(row)

        for device in self.io.get_all_devices().values():
            queue_list = ", ".join(device.get_queue_list()) or "-"
            tag = "busy" if device.status == "Busy" else "available"

            self.tree.insert("", "end",
                values=(
                    f"{device.icon} {device.name}",
                    device.status,
                    device.current_process_name,
                    device.get_queue_size(),
                    queue_list,
                    device.total_requests,
                ),
                tags=(tag,)
            )

        # ── تحديث قائمة العمليات في الـ Combobox ──
        active = self.pm.get_all_active()
        process_options = [
            f"PID:{p.pid} - {p.name} [{p.state}]"
            for p in active
        ]
        self.process_combo["values"] = process_options

        # ── تحديث شريط الإحصائيات ──
        stats = self.io.get_stats()
        self.stats_label.config(
            text=f"Devices: {stats['total_devices']}  |  "
                 f"Busy: {stats['busy']}  |  "
                 f"Available: {stats['available']}  |  "
                 f"Total Requests: {stats['total_requests']}"
        )
