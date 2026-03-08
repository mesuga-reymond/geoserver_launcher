# server_manager.py
import os
import subprocess
import socket
import ctypes
import config

def is_admin():
    """Checks if the script has administrative privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def is_server_running():
    """Silently checks if port 8080 is currently in use."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', 8080)) == 0

def launch_geoserver_process():
    """Starts GeoServer completely invisibly."""
    bin_path = os.path.join(config.GEOSERVER_DIR, "bin", "startup.bat")
    if not os.path.exists(bin_path):
        raise FileNotFoundError(f"Cannot find startup.bat at {bin_path}")
    
    # --- THE NUCLEAR OPTION FOR HIDING WINDOWS ---
    # 1. Tell the Windows Shell to hide the window
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE  # 0 = Hide

    # 2. Prevent a new console from being allocated
    CREATE_NO_WINDOW = 0x08000000
    
    process = subprocess.Popen(
        bin_path, 
        cwd=os.path.dirname(bin_path), 
        creationflags=CREATE_NO_WINDOW,
        startupinfo=si,
        shell=True,
        stdout=subprocess.PIPE, 
        stderr=subprocess.STDOUT, # Merge errors into standard output
        text=True,                # Decode raw bytes into strings automatically
        bufsize=1,                # Line-buffered (so it updates in real-time)
        encoding='utf-8',
        errors='replace'
    )
    return process

def shutdown_geoserver_process():
    """Stops GeoServer completely invisibly."""
    bin_path = os.path.join(config.GEOSERVER_DIR, "bin", "shutdown.bat")
    if not os.path.exists(bin_path):
        raise FileNotFoundError(f"Cannot find shutdown.bat at {bin_path}")
    
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    
    CREATE_NO_WINDOW = 0x08000000
    
    subprocess.run(
        bin_path, 
        cwd=os.path.dirname(bin_path), 
        creationflags=CREATE_NO_WINDOW,
        startupinfo=si,
        shell=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )