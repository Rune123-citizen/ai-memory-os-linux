import json
import requests
from datetime import datetime

APP_ALIASES = {
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "chrome": "google-chrome",
    "google chrome": "google-chrome",
    "powershell": "gnome-terminal", 
    "terminal": "gnome-terminal",
    "konsole": "konsole",           
    "explorer": "nautilus",         
    "files": "nautilus",
    "notepad": "gedit",             
    "text editor": "gedit"
}

# Map conversational activities to the likely applications
"""
ACTIVITY_MAP = {
    "coding": "Code.exe",
    "programming": "Code.exe",
    "debugging": "Code.exe",
    "research": "chrome.exe",
    "reading": "chrome.exe",
    "browsing": "chrome.exe",
    "files": "explorer.exe"
}
"""
def parse_query(query: str) -> dict:
    """
    Parses a natural language query into structured filters using Phi-3.
    """
    print(f"\n[PARSER] Analyzing query: '{query}'")
    
    prompt = f"""You are the routing intelligence for a Personal AI Memory OS.
Analyze this user query: "{query}"

RULES FOR 'requires_database':
-Set to true if thee user asks about their own computer activity, history,files they edited, apps they used, or mentions timeframes like "today" and so on.
-Set to false if the user asks a general knowledge question, asks for a joke/poem, or needs general coding help.

EXAMPLES:
Query: "What was I doing today?"
Output: {{"reasoning": "The user is asking about their personal activity logs today.", "requires_database": true, "activity": null, "app": null, "time_range": "today", "keywords": ["doing", "today"]}}

Query: "Explain quantum computing"
Output: {{"reasoning": "The user is asking a general knowledge question.", "requires_database": false, "activity": null, "app": null, "time_range": null, "keywords": ["quantum", "computing"]}}

Query: "Find the cricket_output file"
Output: {{"reasoning": "The user is looking for a specific file they worked on.", "requires_database": true, "activity": null, "app": null, "time_range": null, "keywords": ["cricket_output", "file", "find"]}}

Output ONLY a valid JSON object with these exact keys in this order:
1. "reasoning": A short sentence explaining why it requires or does not require the database.
2. "activity": The type of task (e.g., "coding", "research", "debugging"). Null if none.
3. "app": The specific software mentioned (e.g., "Chrome", "VS Code"). Null if none.
4. "time_range": Any time expression mentioned (e.g., "today", "yesterday", "last week","recently"). Null if none.
5. "keywords": A list of the most important subject words, removing filler words.
6. "requires_database": boolean (true or false) based strictly on reasoning.

JSON Output:"""

    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "phi3:mini",
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.0 
        }
    }
    
    # Default fallback structure
    parsed_data = {
        "reasoning": "",
        "activity": None,
        "app": None,
        "time_range": None,
        "keywords": [],
        "requires_database": True
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        extracted_json = json.loads(response.json()["response"])

        
        # Merge the LLM's output with our default structure
        parsed_data.update(extracted_json)
        
    except Exception as e:
        print(f"[!] LLM Parsing failed, using basic fallback. Error: {e}")
        parsed_data["keywords"] = query.split() # Fallback to splitting the raw query
        return parsed_data

    # --- Post-Processing & Normalization ---
    
    # 1. Normalize App Names
    if parsed_data["app"]:
        clean_app = parsed_data["app"].lower().strip()
        # Strip hallucinated .exe
        if clean_app.endswith(".exe") and clean_app not in APP_ALIASES.values():
            clean_app = clean_app[:-4].strip()
            
        if clean_app in APP_ALIASES:
            parsed_data["app"] = APP_ALIASES[clean_app]
            
    # 2. Infer App from Activity (if app is null but activity is known)
    """
    if not parsed_data["app"] and parsed_data["activity"]:
        clean_activity = parsed_data["activity"].lower().strip()
        if clean_activity in ACTIVITY_MAP:
            parsed_data["app"] = ACTIVITY_MAP[clean_activity]
            print(f"[PARSER] Inferred app '{parsed_data['app']}' from activity '{clean_activity}'")
    """
            
    # 3. Ensure keywords is a list
    if isinstance(parsed_data["keywords"], str):
        parsed_data["keywords"] = [k.strip() for k in parsed_data["keywords"].split(",")]

    print(f"[PARSER] Structured Output: {json.dumps(parsed_data, indent=2)}")
    return parsed_data