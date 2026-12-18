"""Connects Al-Noor Assistant to MCP servers."""
import os
import sys
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import AsyncExitStack

from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BASE = os.path.dirname(os.path.abspath(__file__))

# ---- 1. MCP servers to connect to. Add more here later. ----
MCP_SERVERS = {
    "alnoor": StdioServerParameters(
        command=sys.executable,
        args=[os.path.join(BASE, "price_server.py")],
    ),
    "other": StdioServerParameters(command=sys.executable, args=[os.path.join(BASE, "other_server.py")]),
}


# ---- 2. Local tools (math, and a backup if MCP is down) ----
def _get_course_price(course_name: str) -> str:
    prices = {"python": 15000, "ai engineering": 40000, "web development": 25000}
    key = course_name.strip().lower()
    return f"{prices[key]} rupees" if key in prices else "Course not found"


def _divide(a: float, b: float) -> str:
    return "Error: cannot divide by zero" if b == 0 else str(a / b)


def _multiply(a: float, b: float) -> str:
    return str(a * b)


_TWO_NUMBERS = {
    "type": "object",
    "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
    "required": ["a", "b"],
}

LOCAL_TOOLS = {
    "get_course_price": (
        _get_course_price,
        "Get the price of a course. Courses: Python, AI Engineering, Web Development.",
        {
            "type": "object",
            "properties": {"course_name": {"type": "string"}},
            "required": ["course_name"],
        },
    ),
    "divide": (_divide, "Divide number a by number b.", _TWO_NUMBERS),
    "multiply": (_multiply, "Multiply two numbers.", _TWO_NUMBERS),
}


# ---- 3. The main function the app calls ----
async def ask(client, model, system_instruction, history, question, max_steps=6):
    """Answer one question. Returns (answer, tools_used, warnings)."""
    tools_used = []
    warnings = []

    async with AsyncExitStack() as stack:
        # Connect to every MCP server and collect its tools
        mcp_tools = {}  # tool name -> (session, description, schema)
        for server_name, params in MCP_SERVERS.items():
            try:
                read, write = await stack.enter_async_context(stdio_client(params))
                session = await stack.enter_async_context(ClientSession(read, write))
                await session.initialize()
                listing = await session.list_tools()
                for tool in listing.tools:
                    mcp_tools[tool.name] = (session, tool.description or "", tool.inputSchema)
            except Exception as error:
                warnings.append(f"MCP server '{server_name}' could not start ({type(error).__name__}).")

        # MCP tools win. Local tools fill in only if the name is not already taken.
        declarations = []
        for name, (_, description, schema) in mcp_tools.items():
            declarations.append(types.FunctionDeclaration(
                name=name, description=description, parameters_json_schema=schema))
        for name, (_, description, schema) in LOCAL_TOOLS.items():
            if name not in mcp_tools:
                declarations.append(types.FunctionDeclaration(
                    name=name, description=description, parameters_json_schema=schema))

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[types.Tool(function_declarations=declarations)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

        # Old messages + the new question
        contents = []
        for message in history:
            role = "user" if message["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=message["text"])]))
        contents.append(types.Content(role="user", parts=[types.Part(text=question)]))

        # Let Gemini use tools until it has a final answer
        for _ in range(max_steps):
            response = await client.aio.models.generate_content(
                model=model, contents=contents, config=config)

            calls = response.function_calls
            if not calls:
                return response.text, tools_used, warnings

            contents.append(response.candidates[0].content)
            result_parts = []
            for call in calls:
                args = dict(call.args or {})
                source = "MCP" if call.name in mcp_tools else "local"
                tools_used.append(f"{call.name}({args}) via {source}")
                try:
                    if call.name in mcp_tools:
                        session = mcp_tools[call.name][0]
                        result = await session.call_tool(call.name, args)
                        text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
                        output = {"error": text} if result.isError else {"result": text}
                    elif call.name in LOCAL_TOOLS:
                        output = {"result": LOCAL_TOOLS[call.name][0](**args)}
                    else:
                        output = {"error": f"Unknown tool: {call.name}"}
                except Exception as error:
                    output = {"error": str(error)}
                result_parts.append(types.Part.from_function_response(name=call.name, response=output))
            contents.append(types.Content(role="user", parts=result_parts))

        return "Sorry, I could not finish this request. Please try again.", tools_used, warnings


# ---- 4. Run async code safely inside Streamlit ----
def run_async(coroutine):
    """Streamlit is not async, and on Windows its default event loop cannot
    start programs. So we run the work in a small thread with its own loop."""
    def runner():
        if sys.platform == "win32":
            loop = asyncio.ProactorEventLoop()
        else:
            loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coroutine)
        finally:
            loop.close()

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(runner).result()