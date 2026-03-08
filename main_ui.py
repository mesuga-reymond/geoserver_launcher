# main_ui.py
import os
import zipfile
import urllib.request
import shutil
import threading
import time
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

# Import our custom modules
import config
import server_manager

class GeoServerManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GeoServer Environment Manager")
        self.root.geometry("650x550") # Slightly taller to fit the new log console
        self.root.resizable(False, False)
        
        self.style = ttk.Style()
        if "vista" in self.style.theme_names():
            self.style.theme_use("vista")
            
        self.create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.tab_install = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_install, text=" 1. Setup & Installation ")
        self.build_install_tab()
        
        self.tab_launch = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_launch, text=" 2. Server Dashboard ")
        self.build_launch_tab()

    # ==========================================
    #             INSTALLATION TAB
    # ==========================================
    def build_install_tab(self):
        header_frame = ttk.Frame(self.tab_install, padding="10")
        header_frame.pack(fill=tk.X)

        theme_frame = ttk.Frame(header_frame)
        theme_frame.pack(side=tk.RIGHT, anchor=tk.N)
        
        ttk.Label(theme_frame, text="Theme:").pack(side=tk.LEFT, padx=5)
        self.theme_var = tk.StringVar()
        
        available_themes = self.style.theme_names()
        self.theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var, values=available_themes, state="readonly", width=10)
        self.theme_combo.pack(side=tk.LEFT)
        self.theme_combo.set(self.style.theme_use())
        self.theme_combo.bind("<<ComboboxSelected>>", self.change_theme)
        
        ttk.Label(header_frame, text="Environment Setup", font=("Segoe UI", 14, "bold")).pack(anchor=tk.W)
        ttk.Label(header_frame, text="Modular installer: Skips components you choose not to overwrite.", font=("Segoe UI", 10)).pack(anchor=tk.W)

        console_frame = ttk.Frame(self.tab_install, padding="10")
        console_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_area = scrolledtext.ScrolledText(console_frame, wrap=tk.WORD, height=12, font=("Consolas", 9), state=tk.DISABLED, bg="#1e1e1e", fg="#26ff00")
        self.log_area.pack(fill=tk.BOTH, expand=True)
        
        footer_frame = ttk.Frame(self.tab_install, padding="10")
        footer_frame.pack(fill=tk.X)
        
        self.progress = ttk.Progressbar(footer_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=(0, 10))
        
        self.btn_install = ttk.Button(footer_frame, text="Start Installation", command=self.start_installation)
        self.btn_install.pack(pady=5, ipadx=10, ipady=2)
        
        self.log("Ready to install. Awaiting user input...\n")

    def log(self, message):
        def append():
            self.log_area.config(state=tk.NORMAL)
            self.log_area.insert(tk.END, message + "\n")
            self.log_area.see(tk.END)
            self.log_area.config(state=tk.DISABLED)
        self.root.after(0, append)

    def check_overwrite(self, path, name):
        if os.path.exists(path):
            msg = f"The folder {path} already exists.\n\nDo you want to overwrite it?\n(WARNING: This will delete all existing data inside it!)"
            return messagebox.askyesno(f"{name} Exists", msg, icon='warning')
        return True

    def start_installation(self):
        if not server_manager.is_admin():
            messagebox.showerror("Admin Required", "Please run this script as an Administrator.")
            return

        self.install_gs = True
        self.overwrite_gs = False
        self.install_java = True
        self.overwrite_java = False

        if os.path.exists(config.GEOSERVER_DIR):
            if self.check_overwrite(config.GEOSERVER_DIR, "GeoServer"):
                self.overwrite_gs = True
            else:
                self.log("[-] Skipping GeoServer installation.")
                self.install_gs = False

        if os.path.exists(config.JAVA_BASE_DIR):
            if self.check_overwrite(config.JAVA_BASE_DIR, "Java"):
                self.overwrite_java = True
            else:
                self.log("[-] Skipping Java installation.")
                self.install_java = False

        if not self.install_gs and not self.install_java:
            self.log("\n[-] Both installations were skipped. Nothing to do.")
            return

        self.btn_install.config(state=tk.DISABLED)
        self.progress.start(15)
        self.log("\n--- Starting Setup ---")
        
        threading.Thread(target=self.installation_worker, daemon=True).start()

    def installation_worker(self):
        try:
            commands = []

            if self.install_java:
                if self.overwrite_java:
                    self.log("[*] Deleting old Java directory...")
                    shutil.rmtree(config.JAVA_BASE_DIR)
                if not os.path.exists(config.JAVA_BASE_DIR):
                    os.makedirs(config.JAVA_BASE_DIR)

                java_zip_path = os.path.join(config.JAVA_BASE_DIR, "java17.zip")
                self.log(f"\n[*] Downloading Java 17...")
                
                req = urllib.request.Request(config.JAVA_URL, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req) as response, open(java_zip_path, 'wb') as out_file:
                    out_file.write(response.read())
                
                self.log("[*] Extracting Java...")
                with zipfile.ZipFile(java_zip_path, 'r') as zip_ref:
                    zip_ref.extractall(config.JAVA_BASE_DIR)
                os.remove(java_zip_path)

                java_subdirs = [d for d in os.listdir(config.JAVA_BASE_DIR) if os.path.isdir(os.path.join(config.JAVA_BASE_DIR, d))]
                java_home_path = os.path.join(config.JAVA_BASE_DIR, java_subdirs[0])
                commands.append(f'setx /M JAVA_HOME "{java_home_path}"')

            if self.install_gs:
                if self.overwrite_gs:
                    self.log("[*] Deleting old GeoServer directory...")
                    shutil.rmtree(config.GEOSERVER_DIR)
                if not os.path.exists(config.GEOSERVER_DIR):
                    os.makedirs(config.GEOSERVER_DIR)

                gs_zip_path = os.path.join(config.GEOSERVER_DIR, "geoserver.zip")
                self.log(f"\n[*] Downloading GeoServer {config.GEOSERVER_VERSION}...")
                
                urllib.request.urlretrieve(config.GEOSERVER_URL, gs_zip_path)
                
                self.log("[*] Extracting GeoServer...")
                with zipfile.ZipFile(gs_zip_path, 'r') as zip_ref:
                    zip_ref.extractall(config.GEOSERVER_DIR)
                os.remove(gs_zip_path)

                commands.append(f'setx /M GEOSERVER_HOME "{config.GEOSERVER_DIR}"')
                commands.append(f'setx /M GEOSERVER_DATA_DIR "{os.path.join(config.GEOSERVER_DIR, "data_dir")}"')

            if commands:
                self.log("\n[*] Configuring Environment Variables...")
                for cmd in commands:
                    os.system(cmd)
            
            self.log("\n" + "="*45)
            self.log("SUCCESS: Installation Tasks Complete!")
            self.log("="*45)
            messagebox.showinfo("Complete", "Installation finished successfully!\nCheck the Dashboard tab.")

        except Exception as e:
            self.log(f"\n![ERROR] A critical error occurred: {e}")
            messagebox.showerror("Error", f"Installation failed:\n{e}")
        finally:
            self.progress.stop()
            self.btn_install.config(state=tk.NORMAL)

    # ==========================================
    #              LAUNCHER TAB
    # ==========================================
    def build_launch_tab(self):
        header_frame = ttk.Frame(self.tab_launch, padding="20")
        header_frame.pack(fill=tk.X)
        
        ttk.Label(header_frame, text="Server Dashboard", font=("Segoe UI", 16, "bold")).pack(anchor=tk.CENTER)
        ttk.Label(header_frame, text="Control panel and live logs.", font=("Segoe UI", 10)).pack(anchor=tk.CENTER)

        control_frame = ttk.Frame(self.tab_launch)
        control_frame.pack(fill=tk.X, pady=(10, 5))

        self.lbl_status = ttk.Label(control_frame, text="Status: Checking server...", font=("Segoe UI", 11), foreground="#555555")
        self.lbl_status.pack(pady=5)

        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=5)

        self.btn_launch = ttk.Button(button_frame, text="🚀 Launch GeoServer", command=self.launch_geoserver)
        self.btn_launch.pack(side=tk.LEFT, padx=5, ipadx=10, ipady=8)

        self.btn_web = ttk.Button(button_frame, text="🌐 Open Web UI", command=self.open_browser)
        self.btn_web.pack(side=tk.LEFT, padx=5, ipadx=10, ipady=8)

        self.btn_shutdown = ttk.Button(button_frame, text="🛑 Shutdown Server", command=self.shutdown_geoserver)
        self.btn_shutdown.pack(side=tk.LEFT, padx=5, ipadx=10, ipady=8)

        # --- NEW: Live Server Logs Console ---
        ttk.Label(self.tab_launch, text="Live Server Logs:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, padx=20)
        self.server_log_area = scrolledtext.ScrolledText(self.tab_launch, wrap=tk.WORD, height=12, font=("Consolas", 8), state=tk.DISABLED, bg="#1e1e1e", fg="#26ff00")
        self.server_log_area.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        # -------------------------------------

        # Start the background status monitor
        self.poll_server_status()

    def server_log(self, message):
        """Safely pushes live server text to the console window."""
        def append():
            self.server_log_area.config(state=tk.NORMAL)
            self.server_log_area.insert(tk.END, message)
            self.server_log_area.see(tk.END)
            self.server_log_area.config(state=tk.DISABLED)
        self.root.after(0, append)

    def read_server_output(self, process):
        """Background thread that reads the live output from GeoServer."""
        try:
            # Read the output line by line as it is generated
            for line in iter(process.stdout.readline, ''):
                if line:
                    self.server_log(line)
        except Exception as e:
            pass

    def poll_server_status(self):
        running = server_manager.is_server_running()
        
        if running:
            self.btn_launch.config(state=tk.DISABLED)
            self.btn_shutdown.config(state=tk.NORMAL)
            self.btn_web.config(state=tk.NORMAL)
            if "running" not in self.lbl_status.cget("text"):
                self.lbl_status.config(text="Status: Server is currently running (Port 8080).", foreground="#009e3a")
        else:
            self.btn_launch.config(state=tk.NORMAL)
            self.btn_shutdown.config(state=tk.DISABLED)
            self.btn_web.config(state=tk.DISABLED)
            if "running" in self.lbl_status.cget("text") or "Checking" in self.lbl_status.cget("text") or "stopped" in self.lbl_status.cget("text"):
                self.lbl_status.config(text="Status: Server is offline. Waiting to launch...", foreground="#555555")
        
        self.root.after(2000, self.poll_server_status)

    def open_browser(self):
        webbrowser.open("http://localhost:8080/geoserver")

    def launch_geoserver(self):
        self.lbl_status.config(text="Status: Starting server... (Waiting for port 8080)", foreground="#005fb8")
        
        # Clear previous logs
        self.server_log_area.config(state=tk.NORMAL)
        self.server_log_area.delete(1.0, tk.END)
        self.server_log_area.config(state=tk.DISABLED)
        
        threading.Thread(target=self.launch_worker, daemon=True).start()

    def launch_worker(self):
        try:
            # Capture the running process from server_manager
            process = server_manager.launch_geoserver_process()
            
            # Start the log-reading thread
            threading.Thread(target=self.read_server_output, args=(process,), daemon=True).start()
            
            for _ in range(30):
                if server_manager.is_server_running():
                    self.open_browser()
                    break
                time.sleep(1)
                
        except Exception as e:
            messagebox.showerror("Launch Error", f"Failed to start server:\n{e}")
            self.lbl_status.config(text="Status: Launch failed.", foreground="red")

    def shutdown_geoserver(self):
        self.lbl_status.config(text="Status: Shutting down server...", foreground="#e81123")
        threading.Thread(target=self.shutdown_worker, daemon=True).start()

    def shutdown_worker(self):
        try:
            server_manager.shutdown_geoserver_process()
            self.lbl_status.config(text="Status: Server successfully stopped.", foreground="#555555")
            self.server_log("\n--- GeoServer was safely shut down ---\n")
        except Exception as e:
            messagebox.showerror("Shutdown Error", f"Failed to stop server:\n{e}")

    def on_closing(self):
        if server_manager.is_server_running():
            msg = "GeoServer is still running invisibly in the background.\n\nDo you want to shut it down before exiting?"
            if messagebox.askyesno("Exit Manager", msg, icon='warning'):
                server_manager.shutdown_geoserver_process()
        self.root.destroy()

    def change_theme(self, event=None):
        selected_theme = self.theme_var.get()
        self.style.theme_use(selected_theme)

if __name__ == "__main__":
    root = tk.Tk()
    app = GeoServerManagerApp(root)
    root.mainloop()