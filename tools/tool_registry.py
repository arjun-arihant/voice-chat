import inspect
from typing import Callable, Any, Dict, List

class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, name: str, description: str, parameters: Dict[str, Any] = None):
        if parameters is None:
            parameters = {"type": "object", "properties": {}}
        def decorator(func: Callable):
            self._tools[name] = {
                "func": func,
                "description": description,
                "parameters": parameters,
            }
            return func
        return decorator

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        schemas = []
        for name, tool in self._tools.items():
            schemas.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool["description"],
                    "parameters": tool["parameters"]
                }
            })
        return schemas

    async def execute(self, name: str, kwargs: Dict[str, Any]) -> Any:
        if name not in self._tools:
            return f"Error: Tool {name} not found."
        func = self._tools[name]["func"]
        if inspect.iscoroutinefunction(func):
            return await func(**kwargs)
        else:
            return func(**kwargs)

registry = ToolRegistry()
