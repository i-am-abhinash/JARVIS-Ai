import subprocess
import shutil
import difflib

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
    
    executable = cmd.split()[0]
    if executable != "start" and shutil.which(executable) is None:
        matches = difflib.get_close_matches(app_name.lower(), app_map.keys())
        suggestion = f" Did you mean '{matches[0]}'?" if matches else ""
        return f"Failed to launch {app_name}. Executable '{executable}' not found in PATH.{suggestion}"
        
    try:
        subprocess.Popen(cmd, shell=True)
        return f"Successfully launched {app_name}."
    except Exception as e:
        return f"Failed to launch {app_name}. Error: {str(e)}"
