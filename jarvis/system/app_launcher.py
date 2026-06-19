import subprocess
import os

def launch_app(app_name: str) -> str:
    """Launches a common application on Windows."""
    app_map = {
        "vs code": "code",
        "vscode": "code",
        "notepad": "notepad",
        "calculator": "calc",
        "browser": "start msedge" 
    }
    
    cmd = app_map.get(app_name.lower(), app_name)
        
    try:
        subprocess.Popen(cmd, shell=True)
        return f"Successfully launched {app_name}."
    except Exception as e:
        return f"Failed to launch {app_name}. Error: {str(e)}"
