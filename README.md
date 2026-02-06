# Persistent Memory LLM Demo

> Ollama · Docker Compose · SQLite · Semantic Memory · Full Observability

A hands-on, educational system demonstrating how persistent memory actually works in LLM systems. This demo shows what gets stored, when it gets stored, how it is retrieved, and how it influences responses.

## 🎯 Purpose

- **For Engineers**: Understand the internals of LLM memory systems
- **For Educators**: Teach memory concepts with full observability
- **For Practitioners**: Reference implementation for production-inspired patterns

## ✨ Features

- **Persistent Memory**: Structured, filtered, durable memory in SQLite
- **Semantic Search**: Cosine similarity over embeddings for memory retrieval
- **Observability**: Every backend step logged with SQL queries and decisions
- **Separation of Concerns**: Clean CLI for users, detailed logs for engineers
- **Educational Modes**:
  - Memory on/off toggle
  - Bad memory injection (demonstrates degradation)
  - Memory eviction (age + importance)
  - Memory poisoning demo
  - Consent rules (explicit + implicit)

## 🏗️ Architecture

```
User (CLI)
   │
   ▼
Chat Controller
   │
   ├── Chat History (ephemeral, last 5 messages)
   ├── Memory Search (semantic, SQLite)
   ├── Prompt Assembly (strict order)
   ├── LLM Call (Ollama)
   └── Memory Extraction & Write
   │
   ▼
SQLite Persistent Memory
```

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose** (installed and running)
2. **Ollama** (running locally with at least one model)
   ```bash
   # Install Ollama from https://ollama.com/
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ollama serve  # Keep this running in another terminal
   ```

### 1. Clone and Run

```bash
git clone https://github.com/hzguendi/persistentLLMem.git
cd persistentLLMem/

# Start the system
docker-compose up --build
```

### 2. Start Chatting

Once containers are running, attach to the app container:

```bash
# In another terminal
docker exec -it persistent-memory-app python -m app.main
```

Or run directly:

```bash
docker-compose run --rm app python -m app.main
```

### 3. View Database

Open browser to: http://localhost:8080

This is SQLite Web UI showing all persistent memories.

## ⚙️ Configuration

All configuration is via environment variables in `docker-compose.yml`:

| Variable | Default | Purpose |
|----------|---------|---------|
| `ENABLE_PERSISTENT_MEMORY` | `true` | Toggle memory system on/off |
| `ENABLE_BAD_MEMORY_MODE` | `false` | Inject irrelevant memories |
| `SIMILARITY_THRESHOLD` | `0.75` | Min cosine similarity for retrieval |
| `HISTORY_LENGTH` | `5` | Number of recent messages in prompt |
| `EVICTION_ENABLED` | `true` | Auto-evict old/unimportant memories |
| `MAX_MEMORY_AGE_DAYS` | `30` | Max age before eviction |
| `MIN_IMPORTANCE` | `1` | Min importance to avoid eviction |
| `CONSENT_REQUIRED` | `true` | Require consent for memory storage |
| `MIN_SIGNAL_COUNT` | `2` | Times a signal must appear for implicit consent |
| `LOG_LEVEL` | `INFO` | Control verbosity of logs (DEBUG shows requests/responses, SQL queries, etc.) |
| `LLM_MODEL` | `llama3.2` | Ollama model for chat |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Ollama model for embeddings |

## 🧠 How It Works

### 1. Memory Read (Semantic Search)
- User message → embedding via Ollama
- Cosine similarity search in SQLite
- Logs: SQL query, similarity scores, filtering decisions
- Only memories with similarity ≥ threshold are injected

### 2. Prompt Assembly (Strict Order)
1. System instructions
2. Persistent memory block
3. Chat history (last X messages)
4. Current user message

### 3. Memory Write (Extraction)
- After each assistant response
- Separate LLM call extracts structured memory
- Consent rules applied (explicit phrases or repeated signals)
- Valid memories embedded and stored in SQLite

### 4. Memory Eviction
- Runs on startup and after writes
- Evicts memories older than `MAX_MEMORY_AGE_DAYS` with importance < `MIN_IMPORTANCE`
- Logs eviction decisions

## 📊 Observability

All backend operations are logged with step numbers. Set `LOG_LEVEL=DEBUG` to see detailed request/response payloads, SQL queries, and embedding vectors.

```
[STEP 1] Initialization: Starting chat controller
[STEP 2] Embedding generation: Generating embedding for...
[STEP 3] Memory search: Searching memories for query...
SQL: SELECT id, content, memory_type, score FROM memories...
Result:
- score=0.89 | preference | User prefers Python
[STEP 4] Prompt assembly: Building final prompt
...
```

View logs: `docker-compose logs -f app`

## 🧪 Demo Scenarios

### 1. Normal Operation
- Chat naturally about preferences, goals, facts
- Watch memories appear in SQLite Web UI
- Observe similarity scores in logs

### 2. Memory Toggle
Set `ENABLE_PERSISTENT_MEMORY=false` and restart:
- No memory reads/writes
- Logs show "Persistent memory bypassed"

### 3. Bad Memory Injection
Set `ENABLE_BAD_MEMORY_MODE=true` and restart:
- Irrelevant memories injected into prompts
- Observe degraded response quality
- Logs show "BAD MEMORY MODE ACTIVE"

### 4. Memory Poisoning
Via SQLite Web UI (http://localhost:8080):
- Manually insert contradictory memory
- Observe conflicting responses
- Delete to restore normal operation

### 5. Consent Rules
- Say "I like coffee" once → no storage (need explicit consent or repetition)
- Say "Remember that I prefer tea" → stored immediately (explicit)
- Say "I use Python" twice → stored on second occurrence (implicit)

## 🗂️ Project Structure

```
persistent-memory-ollama-demo/
├── app/
│   ├── main.py                 # CLI entrypoint
│   ├── llm_client.py           # Ollama wrapper
│   ├── chat_history.py         # ephemeral history
│   ├── embeddings.py           # embedding generation
│   ├── memory_store.py         # SQLite access
│   ├── memory_search.py        # semantic search
│   ├── memory_extract.py       # extraction with consent
│   ├── memory_eviction.py      # eviction policy
│   ├── prompt_builder.py       # strict prompt assembly
│   ├── config.py               # all tunables
│   ├── logger.py               # structured logs
│   └── utils.py                # helpers
├── db/                         # SQLite database (mounted volume)
├── docker/
│   └── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md                   # This file
└── walkthrough.md              # Step-by-step training
```

## 🔧 Development

### Running Tests

#### Setup Test Environment
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Adding New Memory Types
Edit `MEMORY_TYPES` in `app/config.py` and update:
- `app/memory_store.py` schema validation
- `app/llm_client.py` extraction prompt
- `app/memory_extract.py` validation
- `app/utils.py` validation function

Current memory types: `preference`, `profile`, `goal`, `project`, `fact`, `name`

### Extending Consent Rules
Modify `MemoryExtractor._check_explicit_consent()` in `app/memory_extract.py` to add new consent phrases.

## 🛡️ Safety & Limitations

- **No Authentication**: Single-user demo only
- **Local Only**: Ollama must run on host machine
- **Memory Limits**: No automatic memory size limits (manual eviction)
- **Error Handling**: Graceful degradation on Ollama/DB failures
- **Privacy**: No sensitive data filtering beyond consent rules

## 📚 Learn More

- [Walkthrough](walkthrough.md) - Step-by-step training script
- [Ollama Documentation](https://ollama.com/)
- [SQLite Web UI](https://github.com/coleifer/sqlite-web)
- [Cosine Similarity](https://en.wikipedia.org/wiki/Cosine_similarity)