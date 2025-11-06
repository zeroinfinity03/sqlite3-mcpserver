import os
import time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import List, Dict, Any
import google.generativeai as genai
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Load environment variables
load_dotenv()

# Configuration
PROJECT_ROOT = Path(__file__).parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
MCP_SERVER_PATH = PROJECT_ROOT / "src" / "sqlite3_mcp" / "server.py"
LLM_API_KEY = os.environ.get('LLM_API_KEY', None)
SERVER_SESSION_ID = str(int(time.time()))

# MCP session globals
mcp_session = None
mcp_tools_list = []
mcp_exit_stack = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MCP client lifecycle using FastAPI lifespan"""
    global mcp_session, mcp_tools_list, mcp_exit_stack
    
    if LLM_API_KEY:
        # Configure Gemini
        genai.configure(api_key=LLM_API_KEY)
        
        # Define server parameters
        server_params = StdioServerParameters(
            command="python",
            args=[str(MCP_SERVER_PATH)]
        )
        
        # Connect to MCP server using official SDK
        from contextlib import AsyncExitStack
        mcp_exit_stack = AsyncExitStack()
        
        try:
            read, write = await mcp_exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            mcp_session = await mcp_exit_stack.enter_async_context(
                ClientSession(read, write)
            )
            
            # Initialize the session
            await mcp_session.initialize()
            
            # List available tools
            tools_response = await mcp_session.list_tools()
            mcp_tools_list = tools_response.tools
            
            print(f"✅ MCP session initialized with {len(mcp_tools_list)} tools")
            for tool in mcp_tools_list:
                print(f"   - {tool.name}: {tool.description}")
            
            print(f"✅ Gemini API configured (Pure MCP with Official SDK!)")
            
        except Exception as e:
            print(f"❌ Error initializing MCP: {e}")
            raise
    
    yield  # Server runs here
    
    # Cleanup on shutdown
    if mcp_exit_stack:
        await mcp_exit_stack.aclose()
        print("✅ MCP session closed")


app = FastAPI(title="SQLite3 MCP Chat", lifespan=lifespan)


def convert_mcp_tools_to_gemini_format():
    """Convert MCP tools to Gemini function calling format"""
    gemini_tools = []
    
    for tool in mcp_tools_list:
        # Build parameters schema
        parameters = {
            "type_": "OBJECT",
            "properties": {},
        }
        
        # Convert MCP input schema to Gemini format
        if tool.inputSchema:
            schema = tool.inputSchema
            
            if "properties" in schema:
                # Convert each property's type to uppercase
                for prop_name, prop_schema in schema["properties"].items():
                    prop_type = prop_schema.get("type", "string")
                    
                    # Map JSON Schema types to Gemini types
                    type_mapping = {
                        "string": "STRING",
                        "integer": "INTEGER",
                        "number": "NUMBER",
                        "boolean": "BOOLEAN",
                        "array": "ARRAY",
                        "object": "OBJECT"
                    }
                    
                    gemini_prop = {
                        "type_": type_mapping.get(prop_type.lower(), "STRING"),
                        "description": prop_schema.get("description", "")
                    }
                    
                    # Handle array items
                    if prop_type.lower() == "array" and "items" in prop_schema:
                        items_type = prop_schema["items"].get("type", "string")
                        gemini_prop["items"] = {
                            "type_": type_mapping.get(items_type.lower(), "STRING")
                        }
                    
                    parameters["properties"][prop_name] = gemini_prop
            
            # Add required fields
            if "required" in schema:
                parameters["required"] = schema["required"]
        
        function_declaration = {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": parameters
        }
        
        gemini_tools.append(function_declaration)
    
    return gemini_tools


async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> str:
    """Call an MCP tool using official SDK"""
    global mcp_session
    
    print(f"🔵 Calling MCP tool: {tool_name}({arguments})")
    
    try:
        # Call tool using official MCP SDK
        result = await mcp_session.call_tool(tool_name, arguments)
        
        # Extract result from content
        if result.content:
            # Handle different content types
            content_parts = []
            for content in result.content:
                if hasattr(content, 'text'):
                    content_parts.append(content.text)
                elif hasattr(content, 'data'):
                    content_parts.append(str(content.data))
            
            result_text = "\n".join(content_parts) if content_parts else str(result.content)
            print(f"✅ MCP tool result: {result_text[:100]}...")
            return result_text
        
        return str(result)
        
    except Exception as e:
        error_msg = f"Error calling tool {tool_name}: {str(e)}"
        print(f"❌ {error_msg}")
        return error_msg


# Pydantic models
class MessageRequest(BaseModel):
    message: str
    history: List[Dict] = []


class MessageResponse(BaseModel):
    response: str
    status: str


class StatusResponse(BaseModel):
    llm_configured: bool
    mcp_connected: bool
    session_id: str


# Lifespan now handles startup/shutdown


@app.get("/")
async def serve_index():
    """Serve the main chat UI"""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_path)


@app.get("/style.css")
async def serve_css():
    """Serve the CSS file"""
    css_path = FRONTEND_DIR / "style.css"
    if not css_path.exists():
        raise HTTPException(status_code=404, detail="CSS not found")
    return FileResponse(css_path, media_type="text/css")


@app.get("/script.js")
async def serve_js():
    """Serve the JavaScript file"""
    js_path = FRONTEND_DIR / "script.js"
    if not js_path.exists():
        raise HTTPException(status_code=404, detail="JS not found")
    return FileResponse(js_path, media_type="application/javascript")


@app.post("/api/chat", response_model=MessageResponse)
async def chat(request: MessageRequest):
    """Handle chat messages using Gemini with official MCP SDK"""
    try:
        message = request.message
        
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        if not LLM_API_KEY:
            raise HTTPException(
                status_code=500,
                detail="LLM API key not configured. Please add LLM_API_KEY to .env file."
            )
        
        if not mcp_session:
            raise HTTPException(
                status_code=500,
                detail="MCP session not initialized."
            )
        
        # Convert MCP tools to Gemini format
        gemini_tools = convert_mcp_tools_to_gemini_format()
        
        # Create Gemini model with function calling
        model = genai.GenerativeModel(
            model_name='gemini-2.0-flash',
            tools=gemini_tools,
            system_instruction="""You are an expert at answering questions about an IMDB movies database.

You have access to MCP tools that can discover the database schema and execute queries.

Important: The movies table has a director_id foreign key that links to the directors table's id.

When answering questions:
1. Use the tools to discover the schema if needed
2. Generate and execute correct SQL queries  
3. Present results in a clear, user-friendly format
4. Never show SQL code to the user - only show the results

Be proactive - use the tools immediately without asking for permission."""
        )
        
        # Start chat with history
        chat_history = []
        for msg in request.history[-10:]:  # Last 10 messages
            role = "user" if msg["role"] == "user" else "model"
            chat_history.append({"role": role, "parts": [msg["text"]]})
        
        chat = model.start_chat(history=chat_history)
        
        # Send message and handle tool calls
        response = chat.send_message(message)
        
        # Handle function calling loop
        max_iterations = 10
        iteration = 0
        
        while iteration < max_iterations:
            # Check if there's a function call in the response
            has_function_call = False
            function_call = None
            
            for part in response.candidates[0].content.parts:
                if part.function_call:
                    has_function_call = True
                    function_call = part.function_call
                    break
            
            if not has_function_call:
                break  # No more function calls, we're done
            
            iteration += 1
            
            # Get function call details
            tool_name = function_call.name
            tool_args = dict(function_call.args)
            
            print(f"🔧 Iteration {iteration}: Calling tool {tool_name} with args {tool_args}")
            
            # Call MCP tool using official SDK
            tool_result = await call_mcp_tool(tool_name, tool_args)
            
            # Send result back to Gemini
            response = chat.send_message(
                genai.protos.Content(
                    parts=[genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={'result': tool_result}
                        )
                    )]
                )
            )
        
        # Extract final text response
        response_text = response.text
        print(f"✅ Final response after {iteration} iterations: {response_text}\n")
        
        return MessageResponse(
            response=response_text,
            status="success"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in chat: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status", response_model=StatusResponse)
async def status():
    """Check API configuration status"""
    return StatusResponse(
        llm_configured=bool(LLM_API_KEY),
        mcp_connected=bool(mcp_session),
        session_id=SERVER_SESSION_ID
    )


def main():
    """Run the FastAPI server"""
    import uvicorn
    
    port = int(os.environ.get('PORT', 8000))
    
    print(f"\n🚀 Starting SQLite3 MCP Chat Server (Official MCP Python SDK)...")
    print(f"📍 Server running at: http://localhost:{port}")
    print(f"🔧 MCP Server: {MCP_SERVER_PATH}")
    print(f"💬 Open your browser to start chatting!\n")
    
    if not LLM_API_KEY:
        print("⚠️  Warning: LLM_API_KEY not found in .env")
        print("   Add your Gemini API key to .env file\n")
    else:
        print("✅ Gemini API key configured")
        print(f"🤖 Model: gemini-2.0-flash-exp")
        print(f"🔗 Using Official MCP Python SDK (v1.20.0)\n")
    
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
