import psutil
import os

def kill_process(name: str) -> str:
    try:
        exact_matches = []
        partial_matches = []
        for proc in psutil.process_iter(['name']):
            try:
                proc_name = proc.info['name']
                if not proc_name: continue
                if proc_name.lower() == name.lower() or proc_name.lower() == f"{name.lower()}.exe":
                    exact_matches.append(proc)
                elif name.lower() in proc_name.lower():
                    partial_matches.append(proc_name)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
                
        if exact_matches:
            count = 0
            for proc in exact_matches:
                try:
                    proc.kill()
                    count += 1
                except: pass
            return f"Terminated {count} exact match(es) for '{name}'."
            
        if partial_matches:
            unique_partials = list(set(partial_matches))
            return f"No exact match found for '{name}'. Did you mean one of these: {', '.join(unique_partials[:5])}? Please specify the exact name."
            
        return f"No process found matching '{name}'."
    except Exception as e:
        return f"Failed to terminate process. Error: {str(e)}"

def close_process(name: str) -> str:
    try:
        target = name if name.endswith(".exe") else f"{name}.exe"
        result = os.system(f'taskkill /IM "{target}"')
        if result == 0:
            return f"Requested graceful close for '{name}'."
        else:
            return f"Could not gracefully close '{name}'. It might not be running or requires exact process name."
    except Exception as e:
        return f"Failed to close process. Error: {str(e)}"
