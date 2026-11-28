# 🏰 Household Staff AI (Pet Project)

A hands-on, experimental sandbox currently built to understand **LLMs, multi-agent orchestrations, long-term memory consolidation, RAG, custom tooling and MCP Integration** from the ground up — while deliberately keeping high-level agent frameworks and abstractions to a minimum.

As I explore the ecosystem, I'll keep adding whatever catches my attention and feels worth investigating.

---

## 💡 About This Project

This is a personal pet project and an experimental learning space. The goal is to explore how LLMs, multi-agent systems, memory management, RAG and other related components work under the hood, by experimenting with their underlying building blocks.

I use AI extensively as a coding partner, but I prefer to handle the actual implementation and troubleshooting myself. The idea is to get hands-on experience and understand the mechanics behind the things I'm building.

*(Full disclosure: this README file itself was 100% written by an AI to summarize my chaotic notes and codebase!)*

### Expect Continuous Iteration (and Creative Disorder!)
Because this is built in spare time between daily life and personal commitments, development happens asynchronously. Ideas are implemented as they come, so expect active `TODO` comments, temporary debug hacks, loose `print()` statements, and occasional refactoring scattered across the codebase!

---

## 🏛️ System Components

The application models a domestic household staff architecture:
- **Telegram Receiver (`tgRecv`)**: The primary user interface layer. Handles interactions via Telegram Bot API, streaming back concatenated SSE (Server-Sent Events) responses from the backend while managing Telegram message limits and security filtering.
- **Telegram Notifier (`tgNotif`)**: Outbound notification module used to trigger automated alerts or async messages directly to the user over Telegram.
- **FastAPI Core (`staff`)**: Houses the central state graph and agent network.
- **Butler Agent**: The primary interface and orchestrator. Evaluates incoming user requests and either fulfills them directly or delegates them to domain specialists.
- **Specialist Agents (e.g., Gardener)**: Domain-specific agents running isolated subgraphs with their own local toolsets and memory loops.
- **Memory Consolidator**: An asynchronous background system analyzing 24-hour interaction windows to extract, structure, and save long-term persistent memory without cluttering short-term state.
- **Custom Extensibility**: Dynamic discovery for custom tools and agents under `./staff/agents/custom/` and `./staff/tools/custom/`.

---

## 🗄️ Store Architecture & Namespaces

Components across the system rely on LangGraph's persistence store to manage state, configuration, and catalogs using a 3-tuple namespace convention:

`(memory_type, user_id, subcategory)`

*(Note: While the architecture supports multi-user isolation via `user_id`, single-user deployments currently default to `1` for user-scoped records and `0` for global system data).*

| `memory_type` | `user_id` | `subcategory` | Purpose & Item Structure |
| :--- | :--- | :--- | :--- |
| **`longterm`** | `<user_id>` | `<agent_name>` (e.g., `butler`, `gardener`) | Persistent conversational facts and context scoped per agent. Each item represents an individual memory entry. |
| **`mcpcatalog`** | `0` | `mcpcatalog` | Global registry of available MCP servers, regenerated dynamically on every application startup. Each item represents an MCP definition. |
| **`toolconfig`** | `<user_id>` | `enc` \| `plain` | Tool-specific settings (API keys, parameters), split between encrypted (`enc`) and plaintext (`plain`) storage. Each item key matches the target tool's name. |
| **`toolconfigschema`** | `0` | `toolconfigschema` | Global registry of configuration schemas (`plain` and `enc` specs) for configurable tools, regenerated dynamically on application startup. Each item key matches the target tool's name. |

---

## 🚀 Getting Started

### 1. Prerequisites & Environment Setup

Ensure you have **Python 3.10+** installed for local execution.

For containerized deployment, Docker Engine and the Docker Compose plugin are required.

The application can be run either locally (installing each module's dependencies) or as a complete stack using the provided Dockerfiles and `docker-compose.yml`.

#### Step 1: Clone and set up virtual environment
```bash
cd householdStaff
python3 -m venv venv
source venv/bin/activate
```

#### Step 2: Install dependencies
Each module manages its dependencies. Install all required packages:
```bash
pip install -r staff/requirements.txt
pip install -r tgRecv/requirements.txt
pip install -r tgNotif/requirements.txt
```

#### Step 3: Directory Structure (`CONFIG_DIR` & `DATA_DIR`)
Configuration and runtime persistence are decoupled from the source directories via environment variables.
- **`CONFIG_DIR`** *(default: `config`)*: Supported by `staff`, `tgRecv`, and `tgNotif`. Specifies where `.env` and YAML configuration files are read from. By default, each module looks for its configuration under its own directory.
- **`DATA_DIR`** *(default: `data`)*: Supported by `staff`. Specifies where persistence files are stored. By default, the directory is relative to the `staff` module.

For Docker deployments, both paths are explicitly set inside the containers and mapped to directories on the host.

#### Step 4: Configure Environment Variables & Tool Mappings
Create the `config` directories (or your custom `CONFIG_DIR` paths) and copy the provided `.dist` templates into them:

```bash
mkdir -p staff/config tgRecv/config tgNotif/config

cp staff/.env.dist staff/config/.env
cp staff/agents_tools.yaml.dist staff/config/agents_tools.yaml
cp staff/mcp_servers.yaml.dist staff/config/mcp_servers.yaml
cp tgRecv/.env.dist tgRecv/config/.env
cp tgNotif/.env.dist tgNotif/config/.env
```

1. **`staff/.env`**:
   - `DEBUG`: Set to `true` for offline testing or `false` to use live LLMs.
   - `GOOGLE_API_KEY`: Your Gemini API key (required when `DEBUG=false`).
   - `LOCAL_OLLAMA_URL`: URL for local Ollama service (e.g., `http://localhost:11434`), used for background memory deduplication and merging via `qwen2.5:1.5b`.
   - `NOTIFIER_URL` *(default: `http://tgnotif:8001/notify`)*: Webhook URL for outbound notifications (e.g., `http://127.0.0.1:8001/notify`).
   - `STORE_EMBEDDINGS_MODEL` *(default: `sentence-transformers/all-MiniLM-L6-v2`)*: FastEmbed model name (e.g., `sentence-transformers/all-MiniLM-L6-v2`).

2. **`tgRecv/.env`**:
   - `TELEGRAM_BOT_TOKEN`: Your Telegram Bot API token from `@BotFather`.
   - `ALLOWED_USER_ID`: Your numeric Telegram User ID for authorization.
   - `BUTLER_API_URL` *(default: `http://staff:8000/chat`)*: Backend endpoint URL (e.g., `http://127.0.0.1:8000/chat`).

3. **`tgNotif/.env`**:
   - `TELEGRAM_BOT_TOKEN`: Same Telegram Bot API token.
   - `DESTINATION_CHAT_ID`: Telegram Chat ID where notifications should be sent.

4. **`staff/config/agents_tools.yaml`**:
   - Dynamically binds additional tools to specific agents, on top of the core tools already hardcoded per agent in the source code.

5. **`staff/mcp_servers.yaml`**:
   - Configures the list of MCP servers to be initialized at startup. You can specify standalone servers or pass specific arguments/timezones (e.g., `mcp_server_time` with timezone arguments).

---

## 🛠️ Execution Modes

The core application (`staff`) supports two distinct execution modes controlled via the `DEBUG` environment variable in `staff/.env`.

### 1. Debug Mode (`DEBUG=true`)
* **Purpose**: Local testing without external API dependency or token cost.
* **Engine**: Uses `DebugEngine`, which responds with pre-determined responses based on keyword triggers (`base`, `jardinero`, `tool`, `memoriaB`, `memoriaG`, etc.).
* **Storage**: Volatile in-memory store (`InMemorySaver` and `InMemoryStore`).

### 2. Gemini / Live Mode (`DEBUG=false`)
* **Purpose**: Full agent orchestration using Google's Gemini models.
* **Engine**: Uses `LLMEngine` with multi-tier model fallbacks (`gemini-3.6-flash`, `gemini-3.5-flash`, etc. for Butler, and lighter flash models for specialists).
* **Storage**: Persistent SQLite databases (`langgraph_checkpoint.db` for execution threads, `langgraph_store.db` for namespaced long-term memories, tool configs, and MCP catalog).
* **Background Processing**: Integrates with local Ollama running `qwen2.5:1.5b` to automatically consolidate and merge long-term memories without blocking conversation turns.

---

## 🏃 Running the Application

To run the complete system, start the services in separate terminal sessions:

### Step 1: Start Ollama (Required for Memory Merging in Live Mode)
Ensure Ollama is running with the required model:
```bash
ollama run qwen2.5:1.5b
```

### Step 2 – Docker Deployment: Run with Docker Compose
Each module has its own `Dockerfile`, orchestrated through the root-level `docker-compose.yml`.

The Docker deployment uses the following host directory structure:

```text
householdStaff/
├── docker-compose.yml
├── config/
│   ├── staff/
│   ├── tgNotif/
│   └── tgRecv/
├── data/
│   └── staff/
├── staff/
├── tgNotif/
└── tgRecv/
```

Configuration files are mounted read-only, while persistent data is stored in the host directories.

From the project root, build and start the stack:

```bash
docker compose up -d --build
```

The three services communicate through the Docker Compose network using their service names (`staff`, `tgnotif`, `tgRecv`). The default `NOTIFIER_URL` and `BUTLER_API_URL` values are already configured accordingly.

Configuration files are stored under `config/<service>/`, while persistent data for `staff` is stored under `data/staff/`.

### Step 2 – Local Execution: Start modules individually
To run the complete system without Docker, start the services in separate terminal sessions:

##### Start Core Backend (`staff`)
```bash
cd staff
uvicorn main:app --reload --port 8000
```

##### Start Telegram Outbound Notifier (`tgNotif`)
```bash
cd tgNotif
uvicorn main:app --reload --port 8001
```

##### Start Telegram Bot Receiver (`tgRecv`)
```bash
cd tgRecv
python main.py
```

---

## 📡 API Endpoints Summary

The backend (`staff`) exposes endpoints for interacting with the multi-agent system and persistence store.

### Multiagent System Endpoints

* **`POST /chat`**: Main SSE streaming endpoint for conversing with the `Butler` agent.
  * **Body:** `user_input` (`str`, required) — text sent by the user. `user_id` (`int`, optional, default `1`) — ID of the user using the service.
* **`POST /alert`**: Triggers proactive notifications from background processes.
  * **Body:** `alert_rcpt` (`str`, required) — target agent for the alert (must exist in `graph.builder.nodes` and allowed in `ValidAlertAgents`). `user_input` (`str`, required) — message or context. `user_id` (`int`, optional, default `1`) — ID of the affected user.
* **`POST /consolidate-memory`**: Runs the `MemoryConsolidator` agent to review conversations older than 24 hours and extract long-term memories.
  * **Body:** `user_id` (`int`, optional, default `1`) — ID of the user whose memory is consolidated.

### Store CRUD Endpoints

* **`GET /store/namespaces`**: Returns the list of namespaces present in the store, joined with `/`.
  * **Parameters:** none.
* **`GET /store/all`**: Full/paginated listing of items across namespaces in the store.
  * **Query (optional):** `limit` (`1`–`100`, default `20`), `offset` (greater than or equal to `0`, default `0`).
* **`GET /store/item`**: Fetches a single item from the store by namespace and key (redacting protected tool config values).
  * **Query (required):** `namespace` (list of three `str`), `key` (key within the store namespace).
* **`PUT /store`**: Creates or updates an item in the store (encrypting string values when the 3rd namespace segment matches the protected subnamespace).
  * **Body (required):** `namespace` (list of three `str`), `texto` — text content to store.
  * **Body (optional):** `key` (key within the store namespace; auto-generates UUIDv4 if omitted).
* **`DELETE /store/item`**: Deletes a specific item from the store by namespace and key.
  * **Query (required):** `namespace` (list of three `str`), `key` (key within the store namespace).

### Telegram Notifier Endpoint (`tgNotif`)

The outbound notification service (`tgNotif`) exposes a single endpoint to push messages to Telegram:

* **`POST /notify`**: Sends a notification message to the configured `DESTINATION_CHAT_ID`.
  * **Body:**
    * `message` (`str`, required) — notification text to send.
    * `silent_notification` (`bool`, optional, default `false`) — sends the message silently (`disable_notification` in Telegram) when set to `true`.

---

## 🧪 Testing

Nothing fancy here yet—just a set of API integration tests written with [Hurl](https://hurl.dev) located under `staff/tests/`. They hit the FastAPI endpoints to ensure routing, mock payloads, and state graph responses are behaving correctly.

> ⚠️ **Prerequisite:** The backend (`staff`) **must be running in Debug Mode** (`DEBUG=true` in `staff/.env`) when executing these tests so it uses the deterministic `DebugEngine` instead of hitting live LLM APIs.

### Running the tests

1. Ensure the `staff` service is running in terminal 1 with `DEBUG=true`:
   ```bash
   cd staff
   uvicorn main:app --reload --port 8000
   ```

2. In a separate terminal, execute the Hurl test suite:
   ```bash
   cd staff
   hurl --test tests/*.hurl
   ```

---

## 🧩 Extending Agents & Tools

Adding new capabilities is modular and requires zero changes to core graph files:

* **Custom Agents**: Drop a Python module in `./staff/agents/custom/` with a class inheriting from `BaseAgent` and implementing a `process()` method. It will be dynamically registered and accessible via delegation.
* **Custom Tools**: Place tool modules inside `./staff/tools/custom/`.
* **Dynamic Tool Mapping (`agents_tools.yaml`)**: You can dynamically attach custom tools to specific agents using `staff/agents_tools.yaml` (see `staff/agents_tools.yaml.dist` for reference):
  ```yaml
  butler:
    - custom_weather_tool
  gardener:
    - custom_irrigation_tool
  ```
* **Dynamic MCP Servers (`mcp_servers.yaml`)**: MCP servers are discovered automatically on startup, but loaded lazily on demand. Define them in `staff/mcp_servers.yaml` (see `staff/mcp_servers.yaml.dist` for reference):
  ```yaml
  mcp_servers:
    - mcp_server_fetch
    - server: mcp_server_time
      args: ["--local-timezone", "Europe/Madrid"]
    - mcp_weather_server
  ```

### Configurable Tools (`@tool_config_spec`)

Tools requiring user-supplied settings (credentials, endpoints, parameters) declare their metadata via `@tool_config_spec(...)`, which is synced to ("toolconfigschema", "0", "toolconfigschema") at startup so external UIs can dynamically render configuration forms:

* **Top-level keys:** `plain` (stored in `("toolconfig", <user_id>, "plain")`) and/or `enc` (encrypted at rest in `("toolconfig", <user_id>, "enc")`).
* **Value shapes per namespace:**
  * **Single-value field:** A field descriptor (`{"required": bool, "label": str}`) directly under plain or enc when the namespace stores a single scalar value.
  * **Multi-field object:** A dictionary mapping parameter names to field descriptors (`{<field_name>: {"required": bool, "label": str}}`) when the namespace stores a JSON object.

**Example decorator & resulting store entry (`key: "read_imap"`):**

```python
@tool
@tool_config_spec({
    "plain": {
        "host": {"required": True, "label": "IMAP server host"},
        "port": {"required": True, "label": "IMAP server port"},
        "user": {"required": True, "label": "IMAP user"},
    },
    "enc": {"required": True, "label": "IMAP user password"},
})
async def read_imap(...):
    ...
```

```json
{
  "name": "read_imap",
  "description": "Tool description exposed to the LLM.",
  "tool_config_spec": {
    "plain": {
      "host": { "required": true, "label": "IMAP server host" },
      "port": { "required": true, "label": "IMAP server port" },
      "user": { "required": true, "label": "IMAP user" }
    },
    "enc": { "required": true, "label": "IMAP user password" }
  }
}
```

## 🙈 Elephant in the Room (Technical Debt)

Yes, I know...
- Yes, I know there are values in the code that should be living in config files.
- Yes, I know I'm mixing python code and system prompts in the same place.

I'll get around to refactoring all of that at some point... I suppose!