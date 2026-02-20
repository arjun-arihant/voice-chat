import os
import subprocess
from pathlib import Path
from dotenv import load_dotenv

from tools.tool_registry import registry

load_dotenv()
SEARCH_ROOT = os.getenv("SEARCH_ROOT", "./data")

@registry.register(
    name="open_application",
    description="Open an application by its name or executable on the host system.",
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Name or executable of the application (e.g. notepad.exe)."}
        },
        "required": ["name"]
    }
)
async def open_application(name: str) -> str:
    try:
        if os.name == 'nt':
            os.startfile(name)
        else:
            subprocess.Popen([name])
        return f"Application {name} opened successfully."
    except Exception as e:
        return f"Failed to open {name}: {str(e)}"


@registry.register(
    name="run_shell_command",
    description="Run a shell command on the host system.",
    parameters={
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The shell command to run."}
        },
        "required": ["command"]
    }
)
async def run_shell_command(command: str) -> str:
    try:
        result = subprocess.run(command, shell=True, text=True, capture_output=True, timeout=10)
        output = f"STDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        # Keep output bounded
        return output[:2000]
    except subprocess.TimeoutExpired:
        return "Command timed out."
    except Exception as e:
        return f"Error executing command: {str(e)}"


@registry.register(
    name="search_local_files",
    description="Search for files in the designated SEARCH_ROOT directory. Returns relative paths.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The file name or extension to search for."}
        },
        "required": ["query"]
    }
)
async def search_local_files(query: str) -> str:
    try:
        root = Path(SEARCH_ROOT).resolve()
        if not root.exists():
            return f"Search root {SEARCH_ROOT} does not exist."
            
        # Prevent directory traversal in query
        if ".." in query or query.startswith("/") or query.startswith("\\"):
            return "Invalid search query."

        results = []
        for path in root.rglob(f"*{query}*"):
            try:
                # Ensure resolved path is strictly within the root directory
                if str(path.resolve()).startswith(str(root)):
                    results.append(str(path.relative_to(root)))
            except Exception:
                pass
                
        if not results:
            return "No files found."
        return "\n".join(results[:50])
    except Exception as e:
        return f"Search error: {str(e)}"
