import webbrowser

def search_web(query: str) -> str:
    try:
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching the web for: {query}"
    except Exception as e:
        return f"Failed to search the web. Error: {str(e)}"
