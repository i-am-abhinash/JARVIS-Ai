import os

def open_folder(path: str) -> str:
    try:
        if not os.path.exists(path):
            if "project folder" in path.lower():
                path = os.getcwd() 
            else:
                return f"Path not found: {path}"
                
        os.startfile(path)
        return f"Opened folder: {path}"
    except Exception as e:
        return f"Failed to open folder. Error: {str(e)}"
