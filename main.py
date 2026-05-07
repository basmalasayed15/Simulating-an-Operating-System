import tkinter as tk
from tkinter import ttk
import datetime

from core.process_manager import ProcessManager
from core.memory_manager  import MemoryManager
from core.file_system     import FileSystem
from core.io_manager      import IOManager
from gui.process_tab    import ProcessTab
from gui.memory_tab     import MemoryTab
from gui.filesystem_tab import FileSystemTab
from gui.io_tab         import IOTab


#colors 
BG_MAIN   = "#14111f"
BG_TOPBAR = "#312e81"
BG_LOG    = "#0f0c1a"
TEXT_DIM  = "#c4b5fd"
TEXT_MAIN = "#ede9fe"

#the main class
class OSSimulator:
    def __init__(self):
        #create the main GUI
        self.root = tk.Tk()
        self.root.title("OS Simulator")
        self.root.geometry("1280x750")
        self.root.minsize(1000, 650)
        self.root.configure(bg=BG_MAIN)

        #call the logic
        self.pm = ProcessManager()   
        self.mm = MemoryManager()   
        self.fs = FileSystem()      
        self.io = IOManager()        

        #create the style 
        self._apply_style()         
        self._build_topbar()         
        self._build_notebook()       
        self._build_log()            

        #update the time 
        self._update_clock()

        #comments 
        self._log(" OS Simulator started. Welcome!", "success")
        self._log(" Create processes, manage memory, files, and I/O devices.", "info")

        #run the program until i close it 
        self.root.mainloop()

    #the style 
    def _apply_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Treeview",
            background="#0d1526",
            foreground=TEXT_MAIN,
            rowheight=30,
            fieldbackground="#0d1526",
            borderwidth=0,
            font=("Consolas", 10)
        )
        style.configure("Treeview.Heading",
            background="#1a2235",
            foreground=TEXT_DIM,
            font=("Arial", 9, "bold"),
            relief="flat"
        )
        style.map("Treeview",
            background=[("selected", "#1e3a5f")],
            foreground=[("selected", "white")]
        )
        style.configure("TCombobox",
            fieldbackground="#1a2235",
            background="#1a2235",
            foreground=TEXT_MAIN,
            selectbackground="#1e3a5f"
        )
        style.configure("TScrollbar",
            background="#1a2235",
            troughcolor="#0d1526",
            borderwidth=0
        )

    #the header
    def _build_topbar(self):
        topbar = tk.Frame(self.root, bg=BG_TOPBAR, height=48)
        topbar.pack(fill=tk.X)
        topbar.pack_propagate(False)   

        tk.Label(topbar,
            text="OS Simulator",
            font=("Arial", 14, "bold"),
            bg=BG_TOPBAR, fg="#06b6d4"
        ).pack(side=tk.LEFT, padx=18, pady=10)

        tk.Label(topbar,
            text="|",
            font=("Arial", 12),
            bg=BG_TOPBAR, fg=TEXT_DIM
        ).pack(side=tk.LEFT)


        tk.Label(topbar,
            text="System Running",
            font=("Arial", 9),
            bg=BG_TOPBAR, fg="#10b981"
        ).pack(side=tk.LEFT, padx=20)

        self.clock_label = tk.Label(topbar,
            text="",
            font=("Consolas", 11),
            bg=BG_TOPBAR, fg="#10b981"
        )
        self.clock_label.pack(side=tk.RIGHT, padx=18)

    #the tabs
    def _build_notebook(self):
        self.tab_bar = tk.Frame(self.root, bg="#0d1526", height=44)
        self.tab_bar.pack(fill=tk.X)
        self.tab_bar.pack_propagate(False)

        content_area = tk.Frame(self.root, bg=BG_MAIN)
        content_area.pack(fill=tk.BOTH, expand=True)

        self.process_tab = ProcessTab(
            parent=content_area,
            process_manager=self.pm,
            memory_manager=self.mm,
            log_callback=self._log
        )
        self.process_tab.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.memory_tab = MemoryTab(
            parent=content_area,
            memory_manager=self.mm,
            log_callback=self._log
        )
        self.memory_tab.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.fs_tab = FileSystemTab(
            parent=content_area,
            file_system=self.fs,
            log_callback=self._log
        )
        self.fs_tab.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.io_tab = IOTab(
            parent=content_area,
            io_manager=self.io,
            process_manager=self.pm,
            log_callback=self._log
        )
        self.io_tab.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.tabs = {
            "process": self.process_tab,
            "memory":  self.memory_tab,
            "fs":      self.fs_tab,
            "io":      self.io_tab,
        }

        tab_defs = [
            ("process", "    Process Management",  "#3b82f6"),
            ("memory",  "    Memory Management",   "#10b981"),
            ("fs",      "    File System",          "#f59e0b"),
            ("io",      "    I/O Devices",          "#8b5cf6"),
        ]

        self._tab_buttons = {}

        for key, label, active_color in tab_defs:
            btn = tk.Button(
                self.tab_bar,
                text=label,
                font=("Arial", 10, "bold"),
                bg="#0d1526",
                fg=TEXT_DIM,
                relief="flat",
                bd=0,
                padx=20, pady=10,
                cursor="hand2",
                command=lambda k=key, c=active_color: self._show_tab(k, c)
            )
            btn.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
            self._tab_buttons[key] = (btn, active_color)

        self._show_tab("process", "#3b82f6")
    
    #hide and show tabs
    def _show_tab(self, key, active_color):
        for k, tab in self.tabs.items():
            if k == key:
                tab.lift()
                tab.refresh()
            else:
                tab.lower()

        for k, (btn, color) in self._tab_buttons.items():
            if k == key:
                btn.config(bg=active_color, fg="white")
            else:
                btn.config(bg="#0d1526", fg=TEXT_DIM)

    #the log section
    def _build_log(self):
        log_frame = tk.Frame(self.root, bg=BG_LOG, height=130)
        log_frame.pack(fill=tk.X, padx=10, pady=(0, 8))
        log_frame.pack_propagate(False)

        log_header = tk.Frame(log_frame, bg=BG_TOPBAR, height=26)
        log_header.pack(fill=tk.X)
        log_header.pack_propagate(False)

        tk.Label(log_header,
            text="  System Log",
            font=("Arial", 9, "bold"),
            bg=BG_TOPBAR, fg=TEXT_DIM
        ).pack(side=tk.LEFT, pady=4)

        tk.Button(log_header,
            text="Clear",
            font=("Arial", 8),
            bg=BG_TOPBAR, fg=TEXT_DIM,
            relief="flat", cursor="hand2",
            command=self._clear_log
        ).pack(side=tk.RIGHT, padx=8)

        self.log_text = tk.Text(log_frame,
            font=("Consolas", 9),
            bg=BG_LOG, fg=TEXT_DIM,
            relief="flat", bd=6,
            state="disabled",
            wrap=tk.WORD,
            height=6
        )

        self.log_text.tag_configure("success", foreground="#10b981")
        self.log_text.tag_configure("error",   foreground="#ef4444")
        self.log_text.tag_configure("info",    foreground="#3b82f6")
        self.log_text.tag_configure("warn",    foreground="#f59e0b")
        self.log_text.tag_configure("time",    foreground="#64748b")

        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)

        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

#update time with message on the log section 
    def _log(self, message, level="success"):
        now = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, f"[{now}] ", "time")
        self.log_text.insert(tk.END, f"{message}\n", level)
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
    #clear log
    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")
        self._log("Log cleared.", "info")

    #the date time update
    def _update_clock(self):
        now = datetime.datetime.now().strftime("%H:%M:%S   %Y-%m-%d")
        self.clock_label.config(text=now)
        self.root.after(1000, self._update_clock)


if __name__ == "__main__":
    OSSimulator()