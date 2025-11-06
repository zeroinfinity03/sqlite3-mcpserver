# SQLite3 MCP Chat - IMDB Movie Database Query System

An intelligent chat interface that allows users to query an IMDB movies database using natural language. Powered by the **Official Model Context Protocol (MCP) Python SDK** and **Google Gemini 2.0 Flash**, this application demonstrates how to build production-ready AI systems that connect LLMs to external data sources.

## 🎯 Project Overview

This project implements a **complete AI-powered database query system** where users can ask questions in plain English, and the AI automatically:
1. Discovers the database schema dynamically
2. Generates correct SQL queries (including JOINs)
3. Executes queries safely
4. Formats results in a user-friendly way

**No SQL knowledge required** - just ask questions naturally!

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔗 **Official MCP SDK** | Uses the standard `mcp` Python package for protocol-compliant communication |
| 🎯 **Gemini Native Function Calling** | Direct integration with Gemini's function calling API - **no frameworks** like LangChain |
| 🔍 **Dynamic Schema Discovery** | AI explores database structure on-the-fly using MCP tools |
| 🔄 **Session-Based History** | Automatically clears chat history on server restart |
| 💬 **Modern UI** | Beautiful, responsive chat interface with typing indicators |
| 🔐 **Secure by Default** | Read-only database connections, parameterized queries, API key protection |
| ⚡ **Production-Ready** | Proper async context management, error handling, type safety |

## 🎬 Example Interactions

### Simple Schema Discovery
```
You: "What tables are in the database?"

AI internally:
1. Calls list_tables() → ["movies", "directors"]
2. Returns formatted response

AI: "The database contains two tables: `movies` and `directors`."
```

### Complex Query with JOIN
```
You: "Who are the top 5 directors by number of movies?"

AI internally:
1. Calls list_tables() → ["movies", "directors"]
2. Calls describe_table("movies") → sees director_id column
3. Calls describe_table("directors") → sees id column
4. Generates SQL:
   SELECT d.name, COUNT(*) as count 
   FROM movies m 
   JOIN directors d ON m.director_id = d.id 
   GROUP BY d.id 
   ORDER BY count DESC 
   LIMIT 5
5. Calls run_select(sql) → gets results
6. Formats output

AI: "The top 5 directors by number of movies are:
     1. Steven Spielberg (27 movies)
     2. Woody Allen (21 movies)
     3. Clint Eastwood (20 movies)
     4. Martin Scorsese (20 movies)
     5. Spike Lee (16 movies)"
```

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                            USER                                   │
│              Browser: http://localhost:8000                       │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           │ User types:
                           │ "Who directed Inception?"
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│                  FRONTEND (Vanilla JS + HTML/CSS)                 │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  • Modern chat UI with message bubbles                       │ │
│ │  • localStorage for chat history persistence                 │ │
│ │  • Session restart detection via serverSessionId            │ │
│ │  • Typing indicators, error handling                         │ │
│ └──────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  POST /api/chat                                                    │
│  {                                                                 │
│    "message": "Who directed Inception?",                          │
│    "history": [...previous messages...]                           │
│  }                                                                 │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│             BACKEND (FastAPI - main.py)                           │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  Startup (lifespan context manager):                         │ │
│ │  1. Load LLM_API_KEY from .env                              │ │
│ │  2. Configure Gemini API                                     │ │
│ │  3. Create StdioServerParameters                             │ │
│ │  4. Launch MCP server as subprocess via stdio_client        │ │
│ │  5. Establish ClientSession with AsyncExitStack             │ │
│ │  6. Initialize MCP session (handshake)                       │ │
│ │  7. Fetch available tools via list_tools()                   │ │
│ │  8. Store 8 tools globally: ping, db_path, list_tables,    │ │
│ │     describe_table, preview, run_select, run_exec, explain  │ │
│ └──────────────────────────────────────────────────────────────┘ │
│                                                                    │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  /api/chat endpoint processing:                              │ │
│ │  1. Validate message and API key                             │ │
│ │  2. Convert MCP tools → Gemini function declarations        │ │
│ │     (JSON Schema → Gemini Schema format)                     │ │
│ │  3. Create GenerativeModel with tools + system prompt       │ │
│ │  4. Start chat with history (last 10 messages)              │ │
│ │  5. Send user message to Gemini                              │ │
│ │  6. Enter function calling loop (max 10 iterations):        │ │
│ │     a. Check all response.parts for function_call           │ │
│ │     b. If found: extract tool_name and arguments            │ │
│ │     c. Call MCP tool via mcp_session.call_tool()           │ │
│ │     d. Send result back to Gemini as function_response      │ │
│ │     e. Repeat until no more function calls                   │ │
│ │  7. Extract final text response                              │ │
│ │  8. Return to frontend                                       │ │
│ └──────────────────────────────────────────────────────────────┘ │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│                  GEMINI 2.0 FLASH (Google AI)                     │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  Receives:                                                    │ │
│ │  • User message: "Who directed Inception?"                   │ │
│ │  • Available functions: list_tables, describe_table, etc.   │ │
│ │  • System instruction: "You are an expert at querying      │ │
│ │    IMDB database. Use tools to discover schema. Never       │ │
│ │    show SQL code to user. Be proactive."                    │ │
│ │  • Chat history (for context)                                │ │
│ │                                                               │ │
│ │  Decides:                                                     │ │
│ │  "I need to query the database. First, let me check         │ │
│ │   the schema to understand the structure."                   │ │
│ │                                                               │ │
│ │  Returns function_call:                                       │ │
│ │  {                                                            │ │
│ │    "name": "describe_table",                                 │ │
│ │    "arguments": {"table": "movies"}                          │ │
│ │  }                                                            │ │
│ └──────────────────────────────────────────────────────────────┘ │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           │ function_call detected
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│           MCP CLIENT (Official Python SDK - mcp package)          │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  • ClientSession - Manages protocol communication           │ │
│ │  • stdio_client - stdio transport for subprocess            │ │
│ │  • StdioServerParameters - Server configuration             │ │
│ │  • AsyncExitStack - Proper async resource management        │ │
│ │                                                               │ │
│ │  await mcp_session.call_tool("describe_table",              │ │
│ │                               {"table": "movies"})           │ │
│ │                                                               │ │
│ │  Behind the scenes (SDK handles):                            │ │
│ │  1. Serialize to JSON-RPC format                             │ │
│ │  2. Write to server's stdin                                  │ │
│ │  3. Read from server's stdout                                │ │
│ │  4. Deserialize JSON-RPC response                            │ │
│ │  5. Extract tool result content                              │ │
│ └──────────────────────────────────────────────────────────────┘ │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           │ JSON-RPC over stdin/stdout
                           │ (stdio transport)
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│         MCP SERVER (server.py - Built with FastMCP)               │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  8 MCP Tools (decorated with @app.tool()):                  │ │
│ │                                                               │ │
│ │  1. ping() → "pong"                                          │ │
│ │     Health check                                              │ │
│ │                                                               │ │
│ │  2. db_path() → "/path/to/movies.sqlite"                    │ │
│ │     Returns database file path                               │ │
│ │                                                               │ │
│ │  3. list_tables() → ["movies", "directors"]                 │ │
│ │     Lists all tables in database                             │ │
│ │                                                               │ │
│ │  4. describe_table(table) → [column info...]                │ │
│ │     Returns schema for a specific table                      │ │
│ │     (name, type, notnull, default, primary_key)             │ │
│ │                                                               │ │
│ │  5. preview(table, limit, offset) → [rows...]               │ │
│ │     Preview data from a table                                │ │
│ │                                                               │ │
│ │  6. run_select(sql, params, limit) → [rows...]              │ │
│ │     Execute SELECT query (read-only)                         │ │
│ │     Validates SQL starts with SELECT                         │ │
│ │                                                               │ │
│ │  7. run_exec(sql, params) → {rows_affected, last_row_id}   │ │
│ │     Execute write operations (INSERT/UPDATE/DELETE)          │ │
│ │                                                               │ │
│ │  8. explain(sql, params) → [query plan...]                  │ │
│ │     Returns SQLite query execution plan                      │ │
│ └──────────────────────────────────────────────────────────────┘ │
│                                                                    │
│  Each tool:                                                        │
│  • Opens SQLite connection (read-only by default)                 │
│  • Executes operation                                              │
│  • Returns result as JSON-serializable data                       │
│  • Handles errors                                                  │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           │ SQL Query Execution
                           ↓
┌──────────────────────────────────────────────────────────────────┐
│                  SQLITE DATABASE (movies.sqlite)                  │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │  Table: movies                                                │ │
│ │  ┌────────────────┬──────────┬─────────────────────────────┐ │ │
│ │  │ Column         │ Type     │ Description                 │ │ │
│ │  ├────────────────┼──────────┼─────────────────────────────┤ │ │
│ │  │ id             │ INTEGER  │ Primary key                 │ │ │
│ │  │ title          │ TEXT     │ Movie title                 │ │ │
│ │  │ original_title │ VARCHAR  │ Original title              │ │ │
│ │  │ release_date   │ TEXT     │ Release date                │ │ │
│ │  │ budget         │ INTEGER  │ Budget in dollars           │ │ │
│ │  │ revenue        │ INTEGER  │ Revenue in dollars          │ │ │
│ │  │ popularity     │ INTEGER  │ Popularity score            │ │ │
│ │  │ vote_average   │ REAL     │ Average rating              │ │ │
│ │  │ vote_count     │ INTEGER  │ Number of votes             │ │ │
│ │  │ overview       │ TEXT     │ Movie description           │ │ │
│ │  │ tagline        │ TEXT     │ Movie tagline               │ │ │
│ │  │ director_id    │ INTEGER  │ FK → directors.id           │ │ │
│ │  │ uid            │ INTEGER  │ Unique identifier           │ │ │
│ │  └────────────────┴──────────┴─────────────────────────────┘ │ │
│ │                                                                │ │
│ │  Table: directors                                              │ │
│ │  ┌────────────┬──────────┬──────────────────────────────────┐ │ │
│ │  │ Column     │ Type     │ Description                      │ │ │
│ │  ├────────────┼──────────┼──────────────────────────────────┤ │ │
│ │  │ id         │ INTEGER  │ Primary key                      │ │ │
│ │  │ name       │ TEXT     │ Director name                    │ │ │
│ │  │ gender     │ INTEGER  │ Gender (0=female, 1=male, etc.) │ │ │
│ │  │ uid        │ INTEGER  │ Unique identifier                │ │ │
│ │  │ department │ TEXT     │ Department (usually "Directing") │ │ │
│ │  └────────────┴──────────┴──────────────────────────────────┘ │ │
│ │                                                                │ │
│ │  Relationship: movies.director_id → directors.id (JOIN)       │ │
│ └──────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

## 🔧 Complete Lifecycle Explanation

### Phase 1: Server Startup

When you run `uv run main.py`, here's exactly what happens:

#### Step 1.1: FastAPI Initialization
```python
# main.py (lines 1-22)
load_dotenv()  # Load .env file
PROJECT_ROOT = Path(__file__).parent
MCP_SERVER_PATH = PROJECT_ROOT / "src" / "sqlite3_mcp" / "server.py"
LLM_API_KEY = os.environ.get('LLM_API_KEY', None)
SERVER_SESSION_ID = str(int(time.time()))  # Unix timestamp for restart detection

app = FastAPI(title="SQLite3 MCP Chat", lifespan=lifespan)
```

#### Step 1.2: Lifespan Context Manager Execution
```python
# main.py (lines 30-79)
@asynccontextmanager
async def lifespan(app: FastAPI):
    global mcp_session, mcp_tools_list, mcp_exit_stack
    
    # Configure Gemini with API key
    genai.configure(api_key=LLM_API_KEY)
    
    # Define how to start the MCP server subprocess
    server_params = StdioServerParameters(
        command="python",
        args=[str(MCP_SERVER_PATH)]
    )
    
    # Use AsyncExitStack for proper async context management
    mcp_exit_stack = AsyncExitStack()
    
    # Connect to MCP server via stdio (stdin/stdout)
    read, write = await mcp_exit_stack.enter_async_context(
        stdio_client(server_params)
    )
    
    # Create MCP client session
    mcp_session = await mcp_exit_stack.enter_async_context(
        ClientSession(read, write)
    )
    
    # MCP handshake - establish protocol version, capabilities
    await mcp_session.initialize()
    
    # Fetch all available tools from the server
    tools_response = await mcp_session.list_tools()
    mcp_tools_list = tools_response.tools  # List of 8 tools
    
    print(f"✅ MCP session initialized with {len(mcp_tools_list)} tools")
    
    yield  # FastAPI server runs here
    
    # Cleanup on shutdown (Ctrl+C)
    await mcp_exit_stack.aclose()
```

**What's happening behind the scenes:**
1. `stdio_client(server_params)` spawns a subprocess: `python server.py`
2. The subprocess runs the MCP server, listening on stdin/stdout
3. `ClientSession(read, write)` establishes bidirectional communication
4. `initialize()` sends this JSON-RPC message:
   ```json
   {
     "jsonrpc": "2.0",
     "method": "initialize",
     "params": {
       "protocolVersion": "2024-11-05",
       "capabilities": {},
       "clientInfo": {"name": "mcp-client", "version": "1.0.0"}
     }
   }
   ```
5. `list_tools()` sends:
   ```json
   {
     "jsonrpc": "2.0",
     "method": "tools/list",
     "params": {}
   }
   ```
6. Server responds with 8 tool definitions

#### Step 1.3: Server Ready
```
✅ MCP session initialized with 8 tools
   - ping: Quick health check
   - db_path: Return database path
   - list_tables: List all user tables
   - describe_table: Describe table columns
   - preview: Preview table rows
   - run_select: Execute SELECT query
   - run_exec: Execute write statement
   - explain: Query execution plan
✅ Gemini API configured (Pure MCP with Official SDK!)
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Phase 2: User Interaction

#### Step 2.1: Frontend Initialization
```javascript
// script.js (lines 26-37)
async function init() {
    setupEventListeners();  // Bind click handlers
    adjustTextareaHeight(); // Set textarea height
    
    // Check if server restarted by comparing session IDs
    const wasRestarted = await checkServerRestart();
    
    // Only load old chat if server didn't restart
    if (!wasRestarted) {
        loadChatHistory();  // Load from localStorage
    }
}
```

#### Step 2.2: Session Restart Detection
```javascript
// script.js (lines 40-98)
async function checkServerRestart() {
    // Fetch current server session ID
    const response = await fetch('/api/status');
    const data = await response.json();
    const serverSessionId = data.session_id;  // e.g., "1762468389"
    
    // Get previously stored session ID
    const storedSessionId = localStorage.getItem('serverSessionId');
    
    // If they don't match, server was restarted
    if (storedSessionId && storedSessionId !== serverSessionId) {
        // Clear localStorage
        state.messageHistory = [];
        localStorage.removeItem('chatHistory');
        
        // Clear UI (remove all messages except welcome)
        const messages = elements.chatMessages.querySelectorAll('.message, .error-message');
        messages.forEach(msg => msg.remove());
        
        // Show restart notification
        showRestartNotification();
        
        // Store new session ID
        localStorage.setItem('serverSessionId', serverSessionId);
        
        return true;  // Restart detected
    }
    
    // Store session ID for next check
    localStorage.setItem('serverSessionId', serverSessionId);
    return false;  // No restart
}
```

**Why this matters:**
- Server restart = new MCP session = fresh state
- Old chat history might reference stale tool calls
- Clearing history prevents confusion

#### Step 2.3: User Sends Message
```
User types: "Who are the top 5 directors by number of movies?"
Clicks send button (or presses Enter)
```

```javascript
// script.js (lines 151-211)
async function handleSendMessage() {
    const message = elements.messageInput.value.trim();
    
    // Check for server restart before sending
    await checkServerRestart();
    
    // Clear input and show user message in UI
    elements.messageInput.value = '';
    addMessage(message, 'user');
    
    // Show typing indicator
    const typingId = showTypingIndicator();
    
    // Send to backend
    const response = await sendToLLM(message);
    
    // Remove typing indicator
    removeTypingIndicator(typingId);
    
    // Show AI response
    addMessage(response, 'assistant');
}
```

```javascript
// script.js (lines 313-338)
async function sendToLLM(message) {
    const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            message: message,
            history: state.messageHistory  // Last 10 messages
        })
    });
    
    const data = await response.json();
    return data.response;
}
```

### Phase 3: Backend Processing

#### Step 3.1: Receive Request
```python
# main.py (lines 223-242)
@app.post("/api/chat", response_model=MessageResponse)
async def chat(request: MessageRequest):
    message = request.message  # "Who are the top 5 directors..."
    
    # Validate
    if not message:
        raise HTTPException(400, "Message is required")
    if not LLM_API_KEY:
        raise HTTPException(500, "LLM API key not configured")
    if not mcp_session:
        raise HTTPException(500, "MCP session not initialized")
```

#### Step 3.2: Convert MCP Tools to Gemini Format
```python
# main.py (lines 85-141)
def convert_mcp_tools_to_gemini_format():
    gemini_tools = []
    
    for tool in mcp_tools_list:  # 8 tools from MCP server
        parameters = {
            "type_": "OBJECT",  # Gemini requires type_ with UPPERCASE
            "properties": {},
        }
        
        # Convert each parameter from MCP JSON Schema to Gemini Schema
        if tool.inputSchema:
            for prop_name, prop_schema in tool.inputSchema["properties"].items():
                prop_type = prop_schema.get("type", "string")
                
                # MCP: "string" → Gemini: "STRING"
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
                
                parameters["properties"][prop_name] = gemini_prop
        
        function_declaration = {
            "name": tool.name,
            "description": tool.description,
            "parameters": parameters
        }
        
        gemini_tools.append(function_declaration)
    
    return gemini_tools
```

**Example conversion:**
```python
# MCP Tool Definition (from server.py)
{
  "name": "describe_table",
  "description": "Describe a table's columns",
  "inputSchema": {
    "type": "object",
    "properties": {
      "table": {
        "type": "string",
        "description": "Table name"
      }
    },
    "required": ["table"]
  }
}

# Gemini Function Declaration (after conversion)
{
  "name": "describe_table",
  "description": "Describe a table's columns",
  "parameters": {
    "type_": "OBJECT",
    "properties": {
      "table": {
        "type_": "STRING",
        "description": "Table name"
      }
    },
    "required": ["table"]
  }
}
```

#### Step 3.3: Create Gemini Model with Tools
```python
# main.py (lines 244-264)
model = genai.GenerativeModel(
    model_name='gemini-2.0-flash',
    tools=gemini_tools,  # Our 8 MCP tools converted to Gemini format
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
```

**Why this system prompt?**
1. **Domain Knowledge**: Tells AI about `movies.director_id → directors.id` relationship (can't be discovered by tools)
2. **Behavior**: "Be proactive" = don't ask permission, just use tools
3. **Output Format**: "Never show SQL" = user-friendly responses only
4. **Workflow**: Guides tool usage (discover → query → format)

#### Step 3.4: Start Chat with History
```python
# main.py (lines 266-272)
chat_history = []
for msg in request.history[-10:]:  # Last 10 messages only
    role = "user" if msg["role"] == "user" else "model"
    chat_history.append({"role": role, "parts": [msg["text"]]})

chat = model.start_chat(history=chat_history)
```

#### Step 3.5: Send Message to Gemini
```python
# main.py (line 275)
response = chat.send_message(message)
# Sends: "Who are the top 5 directors by number of movies?"
```

### Phase 4: Gemini Processing

Gemini receives:
- User message: "Who are the top 5 directors by number of movies?"
- Available functions: 8 MCP tools
- System instruction: Use tools proactively, don't show SQL
- Chat history: Previous messages for context

Gemini analyzes and decides:
```
"To answer this question, I need to:
1. Understand the database structure
2. Query the data with proper JOIN
3. Format the results

Let me start by checking the schema."
```

Gemini returns a **function_call** (not text):
```python
response.candidates[0].content.parts[0].function_call = {
    "name": "describe_table",
    "args": {"table": "movies"}
}
```

### Phase 5: Function Calling Loop

#### Step 5.1: Detect Function Call
```python
# main.py (lines 277-293)
while iteration < max_iterations:  # max 10 iterations
    # Check ALL parts for function calls (robust checking)
    has_function_call = False
    function_call = None
    
    for part in response.candidates[0].content.parts:
        if part.function_call:
            has_function_call = True
            function_call = part.function_call
            break
    
    if not has_function_call:
        break  # No more function calls - we're done!
    
    iteration += 1
```

**Why check all parts?**
- Gemini response can have multiple parts
- Function call might not be at `parts[0]`
- Checking only `parts[0]` causes `ValueError: Could not convert part.function_call to text`

#### Step 5.2: Extract Function Details
```python
# main.py (lines 297-301)
tool_name = function_call.name  # "describe_table"
tool_args = dict(function_call.args)  # {"table": "movies"}

print(f"🔧 Iteration {iteration}: Calling tool {tool_name} with args {tool_args}")
```

#### Step 5.3: Call MCP Tool via Official SDK
```python
# main.py (lines 144-173)
async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> str:
    print(f"🔵 Calling MCP tool: {tool_name}({arguments})")
    
    # Official SDK handles all JSON-RPC communication
    result = await mcp_session.call_tool(tool_name, arguments)
    
    # Extract text content from result
    if result.content:
        content_parts = []
        for content in result.content:
            if hasattr(content, 'text'):
                content_parts.append(content.text)
            elif hasattr(content, 'data'):
                content_parts.append(str(content.data))
        
        result_text = "\n".join(content_parts)
        print(f"✅ MCP tool result: {result_text[:100]}...")
        return result_text
    
    return str(result)
```

**Behind the scenes (SDK handles this):**
```json
// Client → Server (stdin)
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "describe_table",
    "arguments": {"table": "movies"}
  }
}

// Server → Client (stdout)
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [{
      "type": "text",
      "text": "[{\"cid\": 0, \"name\": \"id\", \"type\": \"INTEGER\", ...}]"
    }]
  }
}
```

#### Step 5.4: MCP Server Executes Tool
```python
# server.py (lines 78-96)
@app.tool()
def describe_table(table: str) -> List[Dict[str, Any]]:
    """Describe a table's columns"""
    _ensure_db_exists()
    
    # Open read-only SQLite connection
    with _connect(readonly=True) as conn:
        # SQLite PRAGMA for table schema
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    
    # Format as list of dicts
    return [
        {
            "cid": r["cid"],
            "name": r["name"],
            "type": r["type"],
            "notnull": bool(r["notnull"]),
            "default_value": r["dflt_value"],
            "primary_key": bool(r["pk"]),
        }
        for r in rows
    ]
```

**SQLite connection:**
```python
# server.py (lines 24-36)
def _connect(readonly: bool = True) -> sqlite3.Connection:
    if readonly:
        # Read-only URI connection (security!)
        uri = f"file:{DB_PATH.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    else:
        conn = sqlite3.connect(DB_PATH.as_posix(), check_same_thread=False)
    
    conn.row_factory = sqlite3.Row  # Dict-like row access
    return conn
```

#### Step 5.5: Send Result Back to Gemini
```python
# main.py (lines 304-316)
tool_result = await call_mcp_tool(tool_name, tool_args)
# Returns: "[{\"name\": \"id\", \"type\": \"INTEGER\", ...}]"

# Send function response back to Gemini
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
```

#### Step 5.6: Gemini Decides Next Action

Gemini now knows the `movies` table schema. It decides:
```
"Good! I see director_id column. Now let me check the directors table."
```

Returns another **function_call**:
```python
{
    "name": "describe_table",
    "args": {"table": "directors"}
}
```

**Loop continues** (iteration 2):
- Call `describe_table("directors")`
- Get directors schema
- Send back to Gemini

Gemini now has both schemas. It decides:
```
"Perfect! I can now write a SQL query with JOIN.
movies.director_id → directors.id
Need to COUNT grouped by director, ORDER BY count, LIMIT 5."
```

Returns another **function_call**:
```python
{
    "name": "run_select",
    "args": {
        "sql": "SELECT d.name, COUNT(*) as movie_count FROM movies m JOIN directors d ON m.director_id = d.id GROUP BY d.id, d.name ORDER BY movie_count DESC LIMIT 5",
        "limit": 100
    }
}
```

**Loop continues** (iteration 3):
- Call `run_select(sql, limit=100)`
- Execute query in SQLite
- Get results: `[{"name": "Steven Spielberg", "movie_count": 27}, ...]`
- Send back to Gemini

Gemini now has the data. It decides:
```
"Great! I have the results. Now I can format them nicely for the user."
```

Returns **text** (no function_call):
```
response.text = "The top 5 directors by number of movies are:
1. Steven Spielberg (27 movies)
2. Woody Allen (21 movies)
3. Clint Eastwood (20 movies)
4. Martin Scorsese (20 movies)
5. Spike Lee (16 movies)"
```

#### Step 5.7: Exit Loop
```python
# main.py (lines 281-293)
for part in response.candidates[0].content.parts:
    if part.function_call:
        has_function_call = True
        break

if not has_function_call:
    break  # EXIT LOOP - no more function calls!
```

#### Step 5.8: Extract Final Response
```python
# main.py (lines 318-320)
response_text = response.text  # Safe now - no function_call parts!
print(f"✅ Final response after {iteration} iterations: {response_text}\n")

return MessageResponse(
    response=response_text,
    status="success"
)
```

### Phase 6: Return to Frontend

Backend returns JSON:
```json
{
  "response": "The top 5 directors by number of movies are:\n1. Steven Spielberg (27 movies)\n2. Woody Allen (21 movies)\n3. Clint Eastwood (20 movies)\n4. Martin Scorsese (20 movies)\n5. Spike Lee (16 movies)",
  "status": "success"
}
```

Frontend receives and displays:
```javascript
// script.js (lines 183-189)
const response = await sendToLLM(message);
removeTypingIndicator(typingId);
addMessage(response, 'assistant');  // Show in UI
updateStatus('success', 'Ready');
```

### Phase 7: Chat History Persistence
```javascript
// script.js (lines 242-247)
state.messageHistory.push({ role, text, timestamp: Date.now() });
saveChatHistory();

function saveChatHistory() {
    localStorage.setItem('chatHistory', JSON.stringify(state.messageHistory));
}
```

**Complete interaction logged:**
```javascript
state.messageHistory = [
  {
    "role": "user",
    "text": "Who are the top 5 directors by number of movies?",
    "timestamp": 1762468389000
  },
  {
    "role": "assistant",
    "text": "The top 5 directors by number of movies are:\n1. Steven Spielberg (27 movies)...",
    "timestamp": 1762468392000
  }
]
```

## 📁 Project Structure

```
sqlite3-mcp/
├── main.py                          # FastAPI backend + Gemini + MCP client
│   ├── lifespan()                   # Startup/shutdown management
│   ├── convert_mcp_tools_to_gemini_format()
│   ├── call_mcp_tool()              # MCP SDK wrapper
│   ├── /api/chat                    # Main chat endpoint
│   ├── /api/status                  # Health check + session ID
│   └── Static file serving          # HTML/CSS/JS
│
├── src/sqlite3_mcp/
│   └── server.py                    # MCP Server (FastMCP)
│       ├── 8 @app.tool() decorators # MCP tool definitions
│       ├── _connect()               # SQLite connection manager
│       └── _ensure_db_exists()      # Validation
│
├── frontend/
│   ├── index.html                   # Chat UI structure
│   ├── style.css                    # Beautiful gradients, animations
│   └── script.js                    # State management, API calls
│       ├── init()                   # Initialization
│       ├── checkServerRestart()     # Session detection
│       ├── handleSendMessage()      # Message handling
│       ├── sendToLLM()              # API communication
│       └── Chat history management  # localStorage
│
├── movies.sqlite                    # IMDB database
│   ├── movies table (13 columns)
│   └── directors table (5 columns)
│
├── pyproject.toml                   # Dependencies
│   ├── mcp>=1.20.0                 # Official MCP SDK ⭐
│   ├── fastapi>=0.121.0
│   ├── uvicorn>=0.38.0
│   ├── google-generativeai>=0.8.0   # Gemini SDK
│   └── python-dotenv>=1.0.0
│
├── .env                             # Environment variables
│   ├── LLM_API_KEY=<your-gemini-key>
│   └── PORT=8000
│
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## 🔑 Technology Stack Deep Dive

### 1. Model Context Protocol (MCP) - Official SDK

**Package:** `mcp>=1.20.0`

The official Python implementation of the Model Context Protocol standard.

**What we use:**
- `mcp.ClientSession` - Manages MCP protocol communication
- `mcp.client.stdio.stdio_client` - stdio transport for subprocess communication
- `mcp.StdioServerParameters` - Configuration for server startup
- `contextlib.AsyncExitStack` - Proper async resource management

**Why the official SDK?**
| Aspect | Official SDK | Manual JSON-RPC |
|--------|-------------|-----------------|
| Correctness | ✅ Spec-compliant | ❌ Easy to get wrong |
| Type Safety | ✅ Pydantic models | ❌ Raw dicts |
| Error Handling | ✅ Built-in | ❌ Manual |
| Maintenance | ✅ Updated with spec | ❌ You maintain it |
| Async | ✅ Proper context mgmt | ❌ Resource leaks |

**Learn more:**
- https://github.com/modelcontextprotocol/python-sdk
- https://spec.modelcontextprotocol.io/

### 2. Google Gemini 2.0 Flash

**Package:** `google-generativeai>=0.8.0`

Google's latest fast LLM with native function calling support.

**What we use:**
- `genai.GenerativeModel` - Model with function calling
- `genai.protos.FunctionDeclaration` - Tool definitions
- `genai.protos.Content / Part` - Message structures
- `genai.protos.FunctionResponse` - Tool result format

**Why Gemini's native function calling?**
- ✅ No framework overhead (no LangChain!)
- ✅ Direct control over function calling loop
- ✅ Fast response times (~500-1000ms per call)
- ✅ Simple integration with clear API

**Function calling flow:**
```python
# 1. Create model with tools
model = genai.GenerativeModel(model_name='gemini-2.0-flash', tools=tools)

# 2. Send message
response = chat.send_message("Who directed Inception?")

# 3. Check for function call
if response.candidates[0].content.parts[0].function_call:
    function_call = response.candidates[0].content.parts[0].function_call
    
    # 4. Execute tool
    result = execute_tool(function_call.name, function_call.args)
    
    # 5. Send result back
    response = chat.send_message(function_response=result)

# 6. Get final text
final_answer = response.text
```

**Learn more:** https://ai.google.dev/gemini-api/docs/function-calling

### 3. FastAPI

**Package:** `fastapi>=0.121.0` + `uvicorn>=0.38.0`

Modern Python web framework with async support.

**What we use:**
- `@asynccontextmanager` - lifespan events for startup/shutdown
- `@app.get/post` - Route decorators
- `BaseModel` - Pydantic models for request/response
- `FileResponse` - Static file serving
- `HTTPException` - Error handling

**Why FastAPI?**
- ✅ Native async support (perfect for MCP/Gemini calls)
- ✅ Automatic API documentation (Swagger UI)
- ✅ Type safety with Pydantic
- ✅ Fast performance (Starlette + uvicorn)

**Lifespan pattern (modern FastAPI):**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code
    print("Starting up...")
    yield
    # Shutdown code
    print("Shutting down...")

app = FastAPI(lifespan=lifespan)
```

**Old pattern (deprecated):**
```python
@app.on_event("startup")  # ❌ Deprecated!
async def startup():
    ...
```

### 4. FastMCP (MCP Server SDK)

**Package:** `mcp>=1.20.0` (includes FastMCP)

Built into the MCP Python SDK for creating servers.

**What we use:**
```python
from mcp.server.fastmcp import FastMCP

app = FastMCP("sqlite3-mcp")

@app.tool()
def my_tool(param: str) -> dict:
    """Tool description"""
    return {"result": "data"}

if __name__ == "__main__":
    app.run()  # Starts stdio server
```

**Features:**
- ✅ Automatic JSON-RPC protocol handling
- ✅ Tool discovery (`tools/list`)
- ✅ Tool execution (`tools/call`)
- ✅ Input/output validation
- ✅ Error handling

### 5. SQLite3

**Built-in Python module** - No separate package needed!

**What we use:**
```python
import sqlite3

# Read-only connection (security!)
uri = f"file:{path}?mode=ro"
conn = sqlite3.connect(uri, uri=True)

# Dict-like row access
conn.row_factory = sqlite3.Row

# Execute queries
cursor = conn.execute("SELECT * FROM movies WHERE year = ?", (1995,))
rows = cursor.fetchall()
for row in rows:
    print(row["title"])  # Dict-like access
```

**Security features:**
- ✅ Read-only mode (`?mode=ro`)
- ✅ Parameterized queries (`:param` syntax)
- ✅ Connection context managers (auto-close)

## 🚀 Setup and Run

### Prerequisites

- **Python 3.10+** (tested with 3.13)
- **uv** package manager (or pip)
- **Google Gemini API key** (free tier available)

### Step 1: Install Dependencies

**Using uv (recommended):**
```bash
cd sqlite3-mcp
uv sync
```

**Using pip:**
```bash
pip install -e .
```

**Dependencies installed:**
```
mcp>=1.20.0                 # Official MCP Python SDK
fastapi>=0.121.0            # Web framework
uvicorn>=0.38.0             # ASGI server
google-generativeai>=0.8.0  # Gemini SDK
python-dotenv>=1.0.0        # Environment variables
```

### Step 2: Get Gemini API Key

1. Go to https://aistudio.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key (starts with `AIza...`)

### Step 3: Create `.env` File

Create a file named `.env` in the project root:

```bash
# .env
LLM_API_KEY=AIzaSy...your-gemini-api-key-here...
PORT=8000
```

**Note:** The `.env` file is gitignored for security!

### Step 4: Run the Server

```bash
uv run main.py
```

**Expected output:**
```
🚀 Starting SQLite3 MCP Chat Server (Official MCP Python SDK)...
📍 Server running at: http://localhost:8000
🔧 MCP Server: /path/to/src/sqlite3_mcp/server.py
💬 Open your browser to start chatting!

✅ Gemini API key configured
🤖 Model: gemini-2.0-flash-exp
🔗 Using Official MCP Python SDK (v1.20.0)

✅ MCP session initialized with 8 tools
   - ping: Quick health check
   - db_path: Return the absolute path of the SQLite database file
   - list_tables: List all user tables in the SQLite database
   - describe_table: Describe a table's columns
   - preview: Preview rows from a table
   - run_select: Run a read-only SELECT
   - run_exec: Execute a write statement
   - explain: Run EXPLAIN QUERY PLAN for a SELECT
✅ Gemini API configured (Pure MCP with Official SDK!)

INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### Step 5: Open in Browser

Navigate to: **http://localhost:8000**

You should see a beautiful chat interface with:
- Welcome message
- Suggestion buttons
- Text input area
- Connection status indicator (green dot)

### Step 6: Try Example Queries

**Database Exploration:**
```
"What tables are in the database?"
"Describe the movies table"
"Show me 5 random movies"
```

**Simple Queries:**
```
"How many movies are there?"
"Find movies from 1995"
"List movies with 'love' in the title"
```

**Complex Queries (JOIN required):**
```
"Who are the top 5 directors by number of movies?"
"Which directors made more than 10 movies?"
"Show me movies directed by Christopher Nolan"
"Find the most popular director"
```

**Aggregations:**
```
"How many movies per year?"
"What's the average movie rating?"
"Show me directors with highest average ratings"
```

### Step 7: Kill the Server

**Method 1:** Press `CTRL+C` in the terminal

**Method 2:** Kill the process
```bash
lsof -ti:8000 | xargs kill -9
```

**Method 3:** Find and kill manually
```bash
ps aux | grep "uv run main.py"
kill <PID>
```

## 💡 Example Questions Library

### Beginner Queries
- "What tables are available?"
- "Show me the structure of the movies table"
- "How many movies are in the database?"
- "Give me 5 random movie titles"

### Intermediate Queries
- "Find all movies from 1995"
- "List movies with revenue over 100 million"
- "Show me the highest rated movies"
- "What are the most popular movies?"
- "Find movies with 'Star' in the title"

### Advanced Queries (Automatic JOINs!)
- "Who directed the most movies?"
- "Show me the top 10 directors by average movie rating"
- "Which directors have made movies in the 1990s?"
- "Find Christopher Nolan's filmography"
- "Who are the most prolific female directors?"

### Analytical Queries
- "What's the average budget of movies per year?"
- "Show me the trend in movie ratings over time"
- "Which decade had the most movies released?"
- "What's the correlation between budget and revenue?"
- "Find directors who consistently make high-rated films"

### Creative Queries
- "Tell me about movies with space themes"
- "What are some hidden gems (high rating, low popularity)?"
- "Find blockbusters (high revenue, high budget)"
- "Show me indie films (low budget, high rating)"

## 🔐 Security Features

### 1. Read-Only Database (Default)
```python
# server.py
def _connect(readonly: bool = True):
    if readonly:
        uri = f"file:{DB_PATH.as_posix()}?mode=ro"  # Read-only!
        conn = sqlite3.connect(uri, uri=True)
```

**Benefits:**
- ✅ Cannot accidentally modify data
- ✅ Cannot drop tables
- ✅ Cannot create new tables
- ✅ Only SELECT queries in `run_select()`

**Note:** `run_exec()` tool uses write mode, but requires explicit intent

### 2. SQL Injection Protection
```python
# server.py
@app.tool()
def run_select(sql: str, params: Optional[Dict] = None, limit: int = 1000):
    # Parameterized queries - SQLite handles escaping
    cursor = conn.execute(sql, params or {})
```

**Safe usage:**
```python
# ✅ SAFE - parameterized
sql = "SELECT * FROM movies WHERE year = :year"
params = {"year": 1995}
run_select(sql, params)
```

**Unsafe usage (don't do this!):**
```python
# ❌ DANGEROUS - SQL injection!
year = "1995 OR 1=1; DROP TABLE movies; --"
sql = f"SELECT * FROM movies WHERE year = {year}"
run_select(sql)  # Could drop table!
```

### 3. API Key Security
```python
# main.py
load_dotenv()  # Load from .env file
LLM_API_KEY = os.environ.get('LLM_API_KEY', None)
```

**Security measures:**
- ✅ API key stored in `.env` file (gitignored)
- ✅ Never exposed to frontend
- ✅ Only used server-side
- ✅ Not logged in output

### 4. MCP Protocol Isolation
```python
# MCP server runs as subprocess
subprocess: python server.py
stdin/stdout communication only
```

**Benefits:**
- ✅ Server runs in separate process
- ✅ Cannot access main process memory
- ✅ Limited to defined tools only
- ✅ Crashes don't affect main server

### 5. Input Validation
```python
# Pydantic models
class MessageRequest(BaseModel):
    message: str
    history: List[Dict] = []
```

**Automatic validation:**
- ✅ Type checking
- ✅ Required fields
- ✅ Field constraints
- ✅ Prevents malformed requests

### 6. Rate Limiting (Gemini)
- Google enforces API rate limits
- Free tier: ~60 requests/minute
- Consider implementing server-side rate limiting for production

## 🐛 Troubleshooting

### "LLM API key not configured"

**Symptoms:**
```
⚠️  Warning: LLM_API_KEY not found in .env
```

**Solutions:**
1. Check `.env` file exists in project root
2. Verify variable name is `LLM_API_KEY` (case-sensitive!)
3. Verify no quotes around the key: `LLM_API_KEY=AIzaSy...`
4. Restart the server after changing `.env`

**Test:**
```bash
cat .env  # Should show: LLM_API_KEY=AIza...
```

### "MCP session not initialized"

**Symptoms:**
```
❌ Error initializing MCP: [error details]
ERROR:    Application startup failed. Exiting.
```

**Common causes:**
1. **Python version too old** - Need Python 3.10+
   ```bash
   python --version  # Should be 3.10+
   ```

2. **MCP server path wrong**
   ```bash
   ls src/sqlite3_mcp/server.py  # Should exist
   ```

3. **Database file missing**
   ```bash
   ls movies.sqlite  # Should exist
   ```

4. **Dependencies not installed**
   ```bash
   uv sync  # or pip install -e .
   ```

### "anyio.BrokenResourceError"

**Symptoms:**
```
anyio.BrokenResourceError
ERROR:    Application startup failed.
```

**Cause:** Improper async context management

**Solution:** This should be fixed in the current code! We use `AsyncExitStack`:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    mcp_exit_stack = AsyncExitStack()
    
    read, write = await mcp_exit_stack.enter_async_context(
        stdio_client(server_params)
    )
    mcp_session = await mcp_exit_stack.enter_async_context(
        ClientSession(read, write)
    )
    
    yield
    
    await mcp_exit_stack.aclose()  # Proper cleanup!
```

If you see this error, ensure you're using the latest code.

### "429 Resource exhausted" (Gemini)

**Symptoms:**
```
Error: 429 Resource exhausted. Please try again later.
```

**Cause:** Hit Gemini API rate limits

**Solutions:**
1. **Wait 60 seconds** and try again
2. **Check your quota** at https://aistudio.google.com/
3. **Upgrade to paid tier** for higher limits

**Free tier limits:**
- 60 requests per minute
- 1,500 requests per day

### "ValueError: Could not convert part.function_call to text"

**Symptoms:**
```
ValueError: Could not convert `part.function_call` to text.
```

**Cause:** Trying to get `.text` when response still has function calls

**Solution:** This should be fixed in the current code! We check all parts:
```python
while iteration < max_iterations:
    has_function_call = False
    
    # Check ALL parts (not just parts[0])
    for part in response.candidates[0].content.parts:
        if part.function_call:
            has_function_call = True
            break
    
    if not has_function_call:
        break  # Safe to call response.text now!

response_text = response.text  # Only after loop exits
```

If you see this error, ensure you're using the latest code.

### Tools Not Being Called

**Symptoms:**
- AI responds conversationally but doesn't use tools
- No "🔧 Iteration X: Calling tool..." in logs

**Solutions:**
1. **Check Gemini model supports function calling**
   ```python
   model_name='gemini-2.0-flash'  # ✅ Supports function calling
   # Not 'gemini-pro' (older model)
   ```

2. **Check system prompt is clear**
   ```python
   system_instruction="...Be proactive - use the tools immediately..."
   ```

3. **Try more explicit questions**
   ```
   ❌ "Tell me about movies"  # Too vague
   ✅ "List the tables in the database"  # Clear intent
   ```

4. **Check server logs** for MCP communication errors

### AI Showing SQL Code

**Symptoms:**
- AI response includes SQL queries
- User sees: `SELECT * FROM movies...`

**Cause:** System prompt not strong enough or AI ignoring instructions

**Solutions:**
1. **Update system prompt** (already done in current code):
   ```python
   system_instruction="...Never show SQL code to the user - only show the results..."
   ```

2. **Re-phrase question:**
   ```
   ❌ "Write a query to find..."
   ✅ "Show me the..."
   ```

3. **Check AI is actually calling tools** (check logs for `🔧 Iteration`)

### Incorrect SQL Queries

**Symptoms:**
```
Error: no such column: director
Error: no such table: movie
```

**Cause:** AI doesn't understand schema or relationships

**Solutions:**
1. **System prompt includes relationship hints** (already done):
   ```python
   system_instruction="...The movies table has a director_id foreign key 
                         that links to the directors table's id..."
   ```

2. **Check AI is calling schema discovery tools:**
   - Should call `list_tables()`
   - Should call `describe_table()` before `run_select()`

3. **Verify database schema matches prompt:**
   ```bash
   sqlite3 movies.sqlite ".schema"
   ```

### Chat History Not Clearing on Restart

**Symptoms:**
- Server restarts but old chat history persists
- No "🔄 Server restart detected" message

**Solution:** This should be fixed in the current code!

**How it works:**
```javascript
// Frontend checks session ID on every interaction
async function checkServerRestart() {
    const data = await fetch('/api/status').json();
    const serverSessionId = data.session_id;
    const storedSessionId = localStorage.getItem('serverSessionId');
    
    if (storedSessionId && storedSessionId !== serverSessionId) {
        // Clear history!
        clearChatHistory();
        showRestartNotification();
    }
    
    localStorage.setItem('serverSessionId', serverSessionId);
}
```

**Manual fix:**
1. Open browser console (F12)
2. Run: `localStorage.clear()`
3. Refresh page

### Port 8000 Already in Use

**Symptoms:**
```
ERROR:    [Errno 48] Address already in use
```

**Solutions:**
1. **Kill process on port 8000:**
   ```bash
   lsof -ti:8000 | xargs kill -9
   ```

2. **Change port in `.env`:**
   ```
   PORT=8001
   ```

3. **Find and kill manually:**
   ```bash
   lsof -i:8000  # Find process ID
   kill <PID>
   ```

## 📚 Learn More

### Official Documentation
- **MCP Specification:** https://spec.modelcontextprotocol.io/
- **MCP Python SDK:** https://github.com/modelcontextprotocol/python-sdk
- **MCP Overview:** https://modelcontextprotocol.io/
- **Gemini Function Calling:** https://ai.google.dev/gemini-api/docs/function-calling
- **FastAPI Documentation:** https://fastapi.tiangolo.com/

### Tutorials & Guides
- **MCP Quickstart:** https://modelcontextprotocol.io/quickstart
- **Building MCP Servers:** https://modelcontextprotocol.io/docs/concepts/servers
- **Building MCP Clients:** https://modelcontextprotocol.io/docs/concepts/clients
- **FastAPI Lifespan Events:** https://fastapi.tiangolo.com/advanced/events/

### Related Projects
- **Claude Desktop MCP:** https://modelcontextprotocol.io/docs/tools/desktop
- **MCP Server Registry:** https://github.com/modelcontextprotocol/servers
- **Awesome MCP:** Community-curated list of MCP resources

## 🎓 Key Design Decisions

### Why No LangChain?

**LangChain is excellent for:**
- Rapid prototyping
- Complex agent workflows with multiple steps
- Chain-of-thought reasoning
- Many out-of-the-box integrations

**We chose not to use it because:**
1. **Simpler Architecture** - Fewer abstraction layers, easier to understand
2. **Direct Control** - Full control over function calling loop
3. **Learning** - Better understanding of MCP protocol and Gemini API
4. **Performance** - No framework overhead
5. **Dependencies** - Fewer packages to manage (4 vs 10+)

**Our approach:**
```python
# ✅ Our way: Direct Gemini + MCP SDK
model = genai.GenerativeModel(tools=mcp_tools)
response = chat.send_message(message)
if response.function_call:
    result = await mcp_session.call_tool(name, args)
    response = chat.send_message(function_response=result)
```

**LangChain way:**
```python
# ❌ LangChain way: More abstraction
from langchain.agents import create_agent
from langchain_mcp_adapters import MultiServerMCPClient

mcp_client = MultiServerMCPClient(...)
tools = await mcp_client.get_tools()
agent = create_agent(model, tools)
result = await agent.ainvoke(message)
```

**When to use LangChain:**
- Building complex agents with memory, planning, reflection
- Need many integrations (vector stores, document loaders, etc.)
- Rapid prototyping without caring about internals

**When to use our approach:**
- Want to understand how it works
- Need maximum control
- Building production systems with specific requirements
- Learning MCP protocol

### Why Official MCP SDK?

**We initially implemented manual JSON-RPC:**
```python
# ❌ Manual JSON-RPC (our first attempt)
request = {"jsonrpc": "2.0", "method": "tools/call", ...}
mcp_process.stdin.write(json.dumps(request) + "\n")
response = json.loads(mcp_process.stdout.readline())
```

**Then moved to official SDK:**
```python
# ✅ Official SDK (current implementation)
result = await mcp_session.call_tool(name, args)
```

**Why we switched:**
| Aspect | Official SDK | Manual JSON-RPC |
|--------|-------------|-----------------|
| **Correctness** | ✅ Spec-compliant | ❌ Easy to get wrong |
| **Type Safety** | ✅ Pydantic models | ❌ Raw dicts |
| **Error Handling** | ✅ Built-in | ❌ Manual try/except |
| **Maintenance** | ✅ Updated with spec | ❌ You maintain it |
| **Async** | ✅ AsyncExitStack | ❌ Resource leaks |
| **Documentation** | ✅ Well-documented | ❌ DIY docs |

**When to use manual JSON-RPC:**
- Learning how MCP protocol works
- Debugging protocol issues
- Implementing custom transport

**When to use official SDK:**
- Production systems (always!)
- Want reliability and correctness
- Need good error messages
- Want type safety

### Why AsyncExitStack?

**Problem we faced:**
```python
# ❌ Manual context managers (caused BrokenResourceError)
read, write = await stdio_client(server_params).__aenter__()
mcp_session = await ClientSession(read, write).__aenter__()
# No proper cleanup! Resources leak!
```

**Solution:**
```python
# ✅ AsyncExitStack (proper resource management)
mcp_exit_stack = AsyncExitStack()

read, write = await mcp_exit_stack.enter_async_context(
    stdio_client(server_params)
)
mcp_session = await mcp_exit_stack.enter_async_context(
    ClientSession(read, write)
)

yield  # Server runs

await mcp_exit_stack.aclose()  # Guaranteed cleanup!
```

**Benefits:**
- ✅ Proper resource cleanup (always runs)
- ✅ No `BrokenResourceError`
- ✅ Handles exceptions gracefully
- ✅ Standard Python pattern

### Why Session-Based History Reset?

**Problem:**
- User chats with AI about database
- Server restarts (code changes, crashes, etc.)
- Old chat history still in localStorage
- User continues conversation, AI is confused (fresh MCP session!)

**Solution:**
```python
# Backend: Generate unique session ID on startup
SERVER_SESSION_ID = str(int(time.time()))  # Unix timestamp

@app.get("/api/status")
async def status():
    return {"session_id": SERVER_SESSION_ID, ...}
```

```javascript
// Frontend: Check session ID on every interaction
const serverSessionId = await fetch('/api/status').session_id;
const storedSessionId = localStorage.getItem('serverSessionId');

if (storedSessionId !== serverSessionId) {
    clearChatHistory();  // Server restarted!
}
```

**Benefits:**
- ✅ No stale data after restart
- ✅ User knows server restarted (visual notification)
- ✅ Fresh start, no confusion
- ✅ Works automatically (no user action needed)

## 📊 Performance Considerations

### Typical Response Times

For query: "Who are the top 5 directors by number of movies?"

**Breakdown:**
1. **Frontend → Backend:** ~50ms (network)
2. **Tool Calls:**
   - `list_tables()`: ~50ms (SQLite query)
   - `describe_table("movies")`: ~100ms (PRAGMA query)
   - `describe_table("directors")`: ~100ms
   - `run_select(sql)`: ~150ms (JOIN query)
3. **Gemini Processing:** ~500-1000ms per call
   - Call 1: Decide to use `list_tables()`
   - Call 2: Analyze, use `describe_table()`
   - Call 3: Analyze, use `describe_table()`
   - Call 4: Generate SQL, use `run_select()`
   - Call 5: Format results (no tool call)
4. **Backend → Frontend:** ~50ms (network)

**Total:** 2-4 seconds for complex multi-tool queries
**Simple queries (no tools):** < 1 second

### Optimization Opportunities

**1. Schema Caching**
```python
# Current: Call describe_table() every time
schema = await mcp_session.call_tool("describe_table", {"table": "movies"})

# Optimization: Cache in memory
schema_cache = {}
if table not in schema_cache:
    schema_cache[table] = await mcp_session.call_tool(...)
schema = schema_cache[table]
```

**Trade-off:**
- ✅ Faster responses (no repeated PRAGMA queries)
- ❌ Stale data if schema changes

**2. Connection Pooling**
```python
# Current: New connection per tool call
with _connect(readonly=True) as conn:
    rows = conn.execute(sql)

# Optimization: Reuse connections
conn_pool = []  # Pool of connections
conn = conn_pool.pop() or _connect()
rows = conn.execute(sql)
conn_pool.append(conn)
```

**Trade-off:**
- ✅ Reduced connection overhead
- ❌ More complex code
- ❌ Need connection health checks

**3. Prompt Engineering**
```python
# Current: Generic system prompt
system_instruction = "Use tools to discover schema..."

# Optimization: Provide common patterns
system_instruction = """
Common queries:
- Top directors: SELECT d.name, COUNT(*) FROM movies m JOIN directors d ...
- Find director: SELECT m.title FROM movies m JOIN directors d WHERE d.name LIKE :name
...
"""
```

**Trade-off:**
- ✅ AI makes fewer tool calls
- ❌ Less dynamic, might not work for all queries
- ❌ Longer prompts = higher costs

**4. Streaming Responses**
```python
# Current: Wait for full response
response = chat.send_message(message)
return response.text

# Optimization: Stream as AI generates
for chunk in chat.send_message_stream(message):
    yield chunk.text
```

**Trade-off:**
- ✅ Better UX (user sees response incrementally)
- ✅ Perceived faster
- ❌ More complex frontend code
- ❌ Can't easily interrupt for function calls

**5. Pre-loading Schema in Prompt**
```python
# Optimization: Include schema in system prompt
system_instruction = f"""
Database schema:
- movies table: {schema_movies}
- directors table: {schema_directors}
...
"""
```

**Trade-off:**
- ✅ No need for `describe_table()` calls
- ❌ Longer prompts = higher costs
- ❌ Against MCP philosophy (dynamic discovery)
- ❌ Stale if schema changes

**Our choice:** We prioritize **correctness and MCP philosophy** over performance. The current implementation is fast enough for most use cases (2-4s for complex queries).

## 🤝 Contributing

Contributions welcome! Here are some ideas:

### Easy Tasks
- [ ] Add more example queries to README
- [ ] Improve error messages
- [ ] Add loading states in UI
- [ ] Add keyboard shortcuts

### Medium Tasks
- [ ] Implement schema caching
- [ ] Add rate limiting
- [ ] Add unit tests for tools
- [ ] Support other databases (Postgres, MySQL)

### Hard Tasks
- [ ] Add streaming responses
- [ ] Add authentication
- [ ] Deploy to production (Docker, cloud)
- [ ] Add chat export/import
- [ ] Multi-user support

**How to contribute:**
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Test thoroughly
5. Commit: `git commit -m 'Add amazing feature'`
6. Push: `git push origin feature/amazing-feature`
7. Open a Pull Request

## 📄 License

MIT License - Feel free to use, modify, and distribute!

## 🙏 Acknowledgments

Built with ❤️ using:

- **Model Context Protocol (MCP)** - Anthropic's open standard for AI-tool communication
- **Official MCP Python SDK** - Model Context Protocol team
- **Google Gemini 2.0 Flash** - Google's latest fast LLM with function calling
- **FastAPI** - Sebastián Ramírez (@tiangolo) for the amazing web framework
- **FastMCP** - Part of the official MCP SDK for building servers
- **SQLite** - D. Richard Hipp for the incredible embedded database

Special thanks to the open-source community for making this possible!

---

## 📞 Support & Questions

- **Issues:** Open an issue on GitHub
- **Questions:** Read the troubleshooting section first
- **Documentation:** https://modelcontextprotocol.io/

---

## 🎯 Quick Commands Reference

```bash
# Install dependencies
uv sync

# Run server
uv run main.py

# Kill server
lsof -ti:8000 | xargs kill -9

# Check if server is running
curl http://localhost:8000/api/status

# Test chat endpoint
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What tables are in the database?", "history": []}'

# Run MCP server standalone (for testing)
python src/sqlite3_mcp/server.py

# Check database schema
sqlite3 movies.sqlite ".schema"

# Check database tables
sqlite3 movies.sqlite "SELECT name FROM sqlite_master WHERE type='table';"

# Count movies
sqlite3 movies.sqlite "SELECT COUNT(*) FROM movies;"

# List dependencies
uv pip list

# Check Python version
python --version
```

---

**Last Updated:** January 2025  
**MCP SDK Version:** 1.20.0+  
**Gemini Model:** gemini-2.0-flash  
**FastAPI Version:** 0.121.0+  

---

**Built with Pure MCP + Gemini Native Function Calling**

✨ No LangChain • No Frameworks • Direct Protocol • Production Ready ✨

**Understanding > Abstraction**
