import os
import json
import asyncio
from typing import AsyncGenerator, List, Dict, Any
from groq import AsyncGroq
from dotenv import load_dotenv

from core.interrupt_manager import interrupt_manager
from tools.tool_registry import registry
from tools.system_tools import * # ensure they are imported so they register

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

class GroqLLM:
    def __init__(self, model: str = "llama-3.3-70b-versatile", temperature: float = 0.7):
        self.client = AsyncGroq(api_key=GROQ_API_KEY)
        self.model = model
        self.temperature = temperature
        self.system_prompt = ""
        
    async def generate_stream(self, messages: List[Dict[str, Any]]) -> AsyncGenerator[str, None]:
        tools = registry.get_tool_schemas()
        
        while not interrupt_manager.is_interrupted():
            try:
                # Call Groq Chat Completions API with streaming and tools
                stream = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    stream=True,
                    tools=tools,
                    tool_choice="auto"
                )
                
                tool_calls = []
                
                async for chunk in stream:
                    if interrupt_manager.is_interrupted():
                        break
                        
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield delta.content
                        
                    if delta.tool_calls:
                        for tc in delta.tool_calls:
                            if len(tool_calls) <= tc.index:
                                tool_calls.append({"id": "", "function": {"name": "", "arguments": ""}})
                            
                            if tc.id:
                                tool_calls[tc.index]["id"] = tc.id
                            if tc.function and tc.function.name:
                                tool_calls[tc.index]["function"]["name"] += tc.function.name
                            if tc.function and tc.function.arguments:
                                tool_calls[tc.index]["function"]["arguments"] += tc.function.arguments

                if interrupt_manager.is_interrupted():
                    break
                    
                if not tool_calls:
                    break # Loop ends if no tools called
                
                # Append assistant reply with tool_calls context
                assistant_msg = {"role": "assistant", "tool_calls": []}
                for tc in tool_calls:
                    assistant_msg["tool_calls"].append({
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["function"]["name"],
                            "arguments": tc["function"]["arguments"]
                        }
                    })
                messages.append(assistant_msg)
                
                # Execute tools
                for tc in tool_calls:
                    name = tc["function"]["name"]
                    args_str = tc["function"]["arguments"]
                    try:
                        args = json.loads(args_str) if args_str else {}
                        result = await registry.execute(name, args)
                    except Exception as e:
                        result = f"Error executing tool: {str(e)}"
                        
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": name,
                        "content": str(result)
                    })
                
                # Loop back to generate response based on tool output
            except Exception as e:
                yield f" [Error: {str(e)}]"
                break
