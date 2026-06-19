import psutil

def kill_process(name: str) -> str:
    try:
        killed = 0
        for proc in psutil.process_iter(['name']):
            if name.lower() in proc.info['name'].lower():
                proc.kill()
                killed += 1
        if killed > 0:
            return f"Terminated {killed} process(es) matching '{name}'."
        else:
            return f"No process found matching '{name}'."
    except psutil.AccessDenied:
        return "Permission denied. Administrator rights required."
    except Exception as e:
        return f"Failed to terminate process. Error: {str(e)}"
