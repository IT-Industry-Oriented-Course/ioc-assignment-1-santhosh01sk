from huggingface_hub import InferenceClient
import json
from langchain_core.messages import HumanMessage, AIMessage
from agent.prompts import SYSTEM_PROMPT

class SimpleHFAgent:
    def __init__(self, model_id, api_key, tools):
        self.client = InferenceClient(model=model_id, token=api_key)
        self.tools = {t.name: t for t in tools}
        self.model_id = model_id
        
    def _format_tools(self):
        tool_descs = []
        for name, tool in self.tools.items():
            schema = tool.args_schema.model_json_schema()
            tool_descs.append({
                "name": name,
                "description": tool.description,
                "parameters": schema
            })
        return json.dumps(tool_descs, indent=2)

    def invoke(self, inputs):
        user_input = inputs.get("input")
        chat_history = inputs.get("chat_history", [])
        
        # Construct Messages
        # NOTE: We replace double braces {{ with single { because SimpleHFAgent doesn't use LangChain templating
        clean_prompt = SYSTEM_PROMPT.replace("{{", "{").replace("}}", "}")
        messages = [{"role": "system", "content": clean_prompt + f"\n\nAVAILABLE TOOLS (JSON Format):\n{self._format_tools()}\n\nTo use a tool, output valid JSON strictly like: {{\"tool\": \"tool_name\", \"args\": {{...}}}}"}]
        
        for msg in chat_history:
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            messages.append({"role": role, "content": msg.content})
            
        messages.append({"role": "user", "content": user_input})

        # ReAct Loop (Simplified max 5 turns)
        for _ in range(5):
            try:
                response = self.client.chat_completion(
                    messages=messages,
                    max_tokens=512,
                    temperature=0.01
                )
                content = response.choices[0].message.content
                
                # Check for tool call (Basic JSON extraction)
                if "{" in content and "tool" in content and "args" in content:
                    try:
                        # Extract JSON (naively finding first { and last })
                        start = content.find("{")
                        end = content.rfind("}") + 1
                        json_str = content[start:end]
                        tool_call = json.loads(json_str)
                        
                        tool_name = tool_call.get("tool")
                        tool_args = tool_call.get("args")
                        
                        if tool_name in self.tools:
                            # Execute Tool
                            messages.append({"role": "assistant", "content": content})
                            print(f"Executing {tool_name} with {tool_args}")
                            result = self.tools[tool_name].invoke(tool_args)
                            
                            # Append result
                            messages.append({"role": "user", "content": f"Tool Result: {result}. Continue."})
                            continue
                    except:
                        pass # JSON parse fail, treat as text
                
                return {"output": content}
                
            except Exception as e:
                print(f"[ERROR] HF Call Failed. Messages: {json.dumps(messages, default=str)}")
                return {"output": f"Error: {e}"}
        
        return {"output": "Agent loop limit reached."}
