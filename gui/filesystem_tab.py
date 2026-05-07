
#    Create / Delete / Refresh
#   - Listbox
#   - Text Widget
#   - شريط إحصائيات: عدد الملفات والحجم الكلي

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from core.file_system import FileSystem


BG_DARK   = "#0a0e1a"
BG_PANEL  = "#0d1526"
BG_WIDGET = "#1a2235"
TEXT_DIM  = "#64748b"
TEXT_MAIN = "#e2e8f0"


class FileSystemTab(tk.Frame):
#the main file system tab class
    def __init__(self, parent, file_system: FileSystem, log_callback):
        super().__init__(parent, bg=BG_PANEL)

        self.fs              = file_system
        self.log             = log_callback
        self.selected_file   = None  

        self._build_ui()
        self.refresh()

#the GUI foe the file system tab 
    def _build_ui(self):

        btn_frame = tk.Frame(self, bg=BG_PANEL)
        btn_frame.pack(fill=tk.X, padx=12, pady=(12, 6))

        buttons = [
            ("➕  Create File",  "#10b981", self._create_file),
            ("🗑   Delete File",  "#ef4444", self._delete_file),
            ("💾   Save File",    "#3b82f6", self._save_file),
            ("🔄  Refresh",       "#64748b", self.refresh),
        ]
        for text, color, cmd in buttons:
            tk.Button(btn_frame,
                text=text,
                font=("Arial", 10, "bold"),
                bg=color, fg="white",
                relief="flat", padx=12, pady=6,
                cursor="hand2",
                command=cmd
            ).pack(side=tk.LEFT, padx=(0, 6))

        main_area = tk.Frame(self, bg=BG_PANEL)
        main_area.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        left_panel = tk.Frame(main_area, bg=BG_PANEL)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        tk.Label(left_panel,
            text="📁  Directory /",
            font=("Arial", 10, "bold"),
            bg=BG_PANEL, fg="#f59e0b"
        ).pack(anchor="w", pady=(0, 4))

        listbox_frame = tk.Frame(left_panel, bg=BG_WIDGET)
        listbox_frame.pack(fill=tk.BOTH, expand=True)

        self.listbox = tk.Listbox(listbox_frame,
            width=22,
            font=("Consolas", 11),
            bg=BG_WIDGET, fg=TEXT_MAIN,
            selectbackground="#1e3a5f",
            selectforeground="white",
            activestyle="none",   
            relief="flat",
            bd=0,
            selectmode=tk.SINGLE
        )

        lb_scroll = ttk.Scrollbar(listbox_frame, orient="vertical",
                                  command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=lb_scroll.set)

        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        lb_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # عند اختيار ملف من القائمة، اعرض محتواه تلقائياً
        self.listbox.bind("<<ListboxSelect>>", self._on_file_select)

        # ─── الجانب الأيمن: محتوى الملف ──────────────────────────────────────
        right_panel = tk.Frame(main_area, bg=BG_PANEL)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # رأس المنطقة: اسم الملف الحالي
        self.file_header = tk.Label(right_panel,
            text="File Content",
            font=("Arial", 10, "bold"),
            bg=BG_PANEL, fg=TEXT_DIM
        )
        self.file_header.pack(anchor="w", pady=(0, 4))

        # Text widget: منطقة قراءة وكتابة محتوى الملف
        # undo=True: يُفعّل Ctrl+Z للتراجع عن الكتابة
        content_frame = tk.Frame(right_panel, bg=BG_WIDGET,
                                  highlightthickness=1,
                                  highlightbackground="#1e2d45")
        content_frame.pack(fill=tk.BOTH, expand=True)

        self.content_text = tk.Text(content_frame,
            font=("Consolas", 11),
            bg=BG_WIDGET, fg="#c3e88d",          # أخضر فاتح لمحتوى الكود
            insertbackground="white",
            selectbackground="#1e3a5f",
            relief="flat", bd=8,
            wrap=tk.WORD,                         # تغليف الكلمات عند نهاية السطر
            undo=True
        )

        content_scroll = ttk.Scrollbar(content_frame, orient="vertical",
                                        command=self.content_text.yview)
        self.content_text.configure(yscrollcommand=content_scroll.set)

        self.content_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        content_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # ── شريط الإحصائيات السفلي ────────────────────────────────────────────
        self.stats_label = tk.Label(self,
            text="Files: 0  |  Total Size: 0 bytes",
            font=("Consolas", 10),
            bg=BG_DARK, fg=TEXT_DIM
        )
        self.stats_label.pack(fill=tk.X, padx=12, pady=(0, 8))

#chose a file from a list 
    def _on_file_select(self, event=None):

        selection = self.listbox.curselection()
        if not selection:
            return

        filename = self.listbox.get(selection[0])
        self.selected_file = filename

        self.file_header.config(text=f"  File Content — {filename}")

        success, content = self.fs.read_file(filename)

        self.content_text.delete("1.0", tk.END)  
        if success:
            self.content_text.insert("1.0", content)
        else:
            self.content_text.insert("1.0", f"Error: {content}")

 #create a new file 
    def _create_file(self):
 
        name = simpledialog.askstring(
            "create a new file",
            "enter the file name:",
            parent=self
        )
        if not name:
            return  

        success, message = self.fs.create_file(name)

        if success:
            self.refresh()
            files = self.fs.list_files()
            actual_name = name if name in files else (name + ".txt" if name + ".txt" in files else name)
            self.log(f"📄 File '{actual_name}' created.", "success")
        else:
            messagebox.showerror("Error", message, parent=self)

#delete a file 
    def _delete_file(self):

        if not self.selected_file:
            messagebox.showwarning("please chose a file from the list", parent=self)
            return

        if not messagebox.askyesno("confirmation", f"delete the file'{self.selected_file}'؟", parent=self):
            return

        success, message = self.fs.delete_file(self.selected_file)
        if success:
            self.log(f" File '{self.selected_file}' deleted.", "error")
            self.selected_file = None
            self.content_text.delete("1.0", tk.END)
            self.file_header.config(text="File Content")
            self.refresh()
        else:
            messagebox.showerror("Error", message, parent=self)

#save the file 
    def _save_file(self):
        if not self.selected_file:
            messagebox.showwarning("warning", "PLease choose a file:", parent=self)
            return

        content = self.content_text.get("1.0", tk.END).rstrip("\n")

        success, message = self.fs.write_file(self.selected_file, content)
        if success:
            self.log(f" File '{self.selected_file}' saved ({len(content)} chars).", "info")
            self.refresh()
        else:
            messagebox.showerror("Error", message, parent=self)

#update
    def refresh(self):
        current_selection = self.selected_file

        self.listbox.delete(0, tk.END)
        for filename in self.fs.list_files():
            self.listbox.insert(tk.END, filename)

        if current_selection and self.fs.file_exists(current_selection):
            files = self.fs.list_files()
            if current_selection in files:
                idx = files.index(current_selection)
                self.listbox.selection_set(idx)

        count = len(self.fs.list_files())
        size  = self.fs.get_total_size()
        self.stats_label.config(
            text=f"Files: {count}  |  Total Size: {size} bytes"
        )
