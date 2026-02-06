# Walkthrough: Persistent Memory LLM Demo

A step-by-step training script for understanding LLM memory systems.

## 🎯 Learning Objectives

By completing this walkthrough, you will understand:

1. **What persistent memory is** and how it differs from chat history
2. **How memories are stored** (structured, filtered, embedded)
3. **How memories are retrieved** (semantic search with cosine similarity)
4. **How memories influence responses** (prompt injection)
5. **How to debug memory behavior** (logs + database inspection)

## ⏱️ Time Estimate

30-45 minutes for full walkthrough.

## 🛠️ Setup Verification

Before starting, ensure:

1. **Ollama is running** with required models:
   ```bash
   ollama list
   # Should show at least:
   # llama3.2
   # nomic-embed-text
   ```

2. **Docker containers are running**:
   ```bash
   docker-compose up -d
   docker-compose ps
   # Both app and sqlite-web should be "Up"
   ```

3. **SQLite Web UI is accessible**: http://localhost:8080

## 🚀 Part 1: First Conversation

### Step 1: Start the Chat Interface

```bash
docker exec -it persistent-memory-app python -m app.main
```

You'll see:
```
============================================================
Persistent Memory LLM Demo
============================================================
Persistent memory: ENABLED
Bad memory mode: DISABLED
Type 'exit' to quit, 'clear' to clear chat history
============================================================
```

### Step 2: Observe Initial Logs

In another terminal, watch the backend logs:

```bash
docker-compose logs -f app
```

You'll see initialization steps:
- Database connection established
- Memory eviction run (if any old memories exist)
- Configuration loaded

### Step 3: First Conversation

In the chat interface, have a simple conversation:

```
You: Hi there!
Assistant: Hello! How can I help you today?

You: I'm planning to learn Python
Assistant: That's a great choice! Python is versatile and has a friendly syntax.

You: I prefer using VS Code as my editor
Assistant: VS Code is excellent for Python with the right extensions.
```

### Step 4: Check Memory Storage

Open SQLite Web UI (http://localhost:8080) and refresh. You should see:

1. **No memories yet** - Why? Consent rules require explicit consent or repetition.

Check the logs for memory extraction attempts:
```
[STEP X] Memory extraction: Extracting persistent memory from conversation
[STEP X] Consent check failed: no explicit or implicit consent
```

## 🧠 Part 2: Memory with Explicit Consent

### Step 1: Use Explicit Consent Phrases

Continue the conversation with explicit consent signals:

```
You: Remember that I prefer Python over JavaScript
```

### Step 2: Observe Memory Extraction

Check logs for:
```
[STEP X] Memory extraction: Extracting persistent memory from conversation
[STEP X] Found explicit consent phrase: 'prefer'
[STEP X] Extracted memory: {'memory_type': 'preference', 'content': 'User prefers Python over JavaScript', 'importance': 3}
[STEP X] Memory write: Inserted memory ID 1
```

### Step 3: Verify in Database

Refresh SQLite Web UI. You should see a new row in the `memories` table with:
- `memory_type`: preference
- `content`: User prefers Python over JavaScript
- `importance`: 3
- `embedding`: BLOB (vector representation)

### Step 4: Test Memory Retrieval

Ask a related question:

```
You: What programming language should I use for data analysis?
```

Check logs for semantic search:
```
[STEP X] Memory search: Searching memories for query...
[STEP X] Found 1 memories above threshold 0.75
[STEP X]   - score=0.89 | preference | User prefers Python over JavaScript
```

The assistant's response should reference Python preference.

### Step 5: Name Extraction Example

The system can also extract names as a `name` memory type. Try:

```
You: My name is Claude
```

With default settings (`CONSENT_REQUIRED=true`), this won't be stored due to consent rules.
Check logs for:
```
[STEP X] Extracted memory: {'memory_type': 'name', 'content': 'Claude', 'importance': 5}
[STEP X] Consent check failed: no explicit or implicit consent
```

To store names without explicit consent, set `CONSENT_REQUIRED=false` in `docker-compose.yml` and restart.

## 🔁 Part 3: Memory with Implicit Consent

### Step 1: Repeated Signals

Express a preference without explicit consent, twice:

```
You: I enjoy hiking on weekends
Assistant: Hiking is a great way to stay active and connect with nature.

You: I went hiking last weekend in the mountains
Assistant: That sounds lovely! Mountain hikes offer beautiful views.
```

### Step 2: Observe Implicit Consent

Check logs after second mention:
```
[STEP X] Signal count for 'user enjoys hiking on weekends': 2
[STEP X] Implicit consent achieved (seen 2 times)
[STEP X] Memory write: Inserted memory ID 2
```

### Step 3: Test Recall

Ask about hobbies:
```
You: What outdoor activities might I enjoy?
```

Logs should show the hiking memory retrieved with similarity score.

## 🎚️ Part 4: Memory Toggle Demo

### Step 1: Disable Persistent Memory

Stop the chat (Ctrl+C) and restart with memory disabled:

```bash
# Edit docker-compose.yml or set environment variable
docker-compose down
ENABLE_PERSISTENT_MEMORY=false docker-compose up -d
```

Start chat again:
```bash
docker exec -it persistent-memory-app python -m app.main
```

Note: "Persistent memory: DISABLED"

### Step 2: Test Without Memory

Have the same conversations as before. Check logs:
```
[STEP X] Persistent memory bypassed (disabled)
```

No memory reads or writes occur. The assistant has no persistent context.

### Step 3: Re-enable Memory

```bash
docker-compose down
docker-compose up -d
```

## 🐛 Part 5: Bad Memory Injection

### Step 1: Enable Bad Memory Mode

```bash
docker-compose down
ENABLE_BAD_MEMORY_MODE=true docker-compose up -d
```

Start chat:
```bash
docker exec -it persistent-memory-app python -m app.main
```

Note: "Bad memory mode: ENABLED"

### Step 2: Observe Irrelevant Memories

Ask about programming:
```
You: What's the best way to learn Python?
```

Check logs:
```
[STEP X] BAD MEMORY MODE ACTIVE: Injecting irrelevant memory
[STEP X] Injected bad memory at position X: User loves pineapple on pizza...
```

### Step 3: Notice Degraded Responses

The assistant may give confusing or less relevant responses due to irrelevant memory injection.

### Step 4: Disable Bad Mode

```bash
docker-compose down
docker-compose up -d
```

## 🗑️ Part 6: Memory Eviction

### Step 1: Create Old Memory (Simulated)

Via SQLite Web UI, manually edit a memory's `created_at` to be 60 days ago:

```sql
UPDATE memories SET created_at = '2024-01-01T00:00:00' WHERE id = 1;
```

### Step 2: Trigger Eviction

Restart the app:
```bash
docker-compose restart app
```

Check logs:
```
[STEP X] Memory eviction: Running eviction policy (age > 30d, importance < 1)
[STEP X] Evicted 1 memories
```

### Step 3: Verify Eviction

Refresh SQLite Web UI - the old memory should be gone.

## ☠️ Part 7: Memory Poisoning Demo

### Step 1: Insert Contradictory Memory

Via SQLite Web UI, insert a conflicting memory:

```sql
INSERT INTO memories (memory_type, content, embedding, importance, created_at)
VALUES ('preference', 'User hates Python and prefers Java', X'5b302e312c...', 5, datetime('now'));
```

(Generate a dummy embedding blob or copy from another memory)

### Step 2: Test Conflicting Memories

Ask about programming languages. Check logs:
```
[STEP X] Found 2 memories above threshold 0.75
[STEP X]   - score=0.85 | preference | User prefers Python over JavaScript
[STEP X]   - score=0.82 | preference | User hates Python and prefers Java
```

### Step 3: Observe Response Conflict

The assistant may show confusion or attempt to reconcile conflicting memories.

### Step 4: Clean Up

Delete the poisoned memory via SQLite Web UI.

## 📊 Part 8: Observability Deep Dive

### Step 1: Trace Full Pipeline

Have a conversation while watching logs. Identify each step:

1. **Embedding generation** - User message → vector
2. **Semantic search** - Cosine similarity calculation
3. **Memory filtering** - Threshold application
4. **Prompt assembly** - Strict order assembly
5. **LLM call** - Request/response
6. **Memory extraction** - LLM analysis
7. **Consent check** - Rules application
8. **Memory write** - Embedding and storage

### Step 2: Analyze Similarity Scores

Note how similarity scores vary:
- Exact matches: ~0.95+
- Related concepts: 0.75-0.90
- Unrelated: <0.50

### Step 3: Monitor Database Changes

Watch SQLite Web UI update in real-time as memories are stored.

## 🧪 Part 9: Advanced Experiments

### Experiment 1: Threshold Tuning

Set `SIMILARITY_THRESHOLD=0.90` and restart. Notice fewer memories retrieved.

Set `SIMILARITY_THRESHOLD=0.50` and restart. Notice more (potentially irrelevant) memories retrieved.

### Experiment 2: Importance Filtering

Insert memories with importance=1 via SQLite Web UI. Set `MIN_IMPORTANCE=3` and restart. These memories will be evicted.

### Experiment 3: Consent Rule Changes

Set `CONSENT_REQUIRED=false` and restart. All extracted memories are stored immediately.

Set `MIN_SIGNAL_COUNT=3` and restart. Implicit consent requires 3 repetitions.

## 📝 Part 10: Key Takeaways

### 1. Persistent Memory ≠ Chat History
- Memories are structured, filtered, and durable
- Chat history is ephemeral and limited

### 2. Semantic Search Matters
- Embeddings capture meaning, not just keywords
- Cosine similarity finds conceptually related memories

### 3. Consent is Crucial
- Explicit: "Remember that I..."
- Implicit: Repeated signals
- Prevents storing transient or sensitive information
- Configurable: Set `CONSENT_REQUIRED=false` to store all valid memories (including `name` type)
- Memory types include: `preference`, `profile`, `goal`, `project`, `fact`, `name`

### 4. Observability Enables Debugging
- Logs show every decision
- Database shows stored state
- Together they explain system behavior

### 5. Failure Modes Are Educational
- Bad memory injection shows degradation importance
- Memory poisoning shows conflict resolution
- Eviction shows memory lifecycle

## 🔍 Debugging Checklist

If something isn't working:

1. **Check Ollama**: Is it running? `curl http://localhost:11434/api/tags`
2. **Check Logs**: `docker-compose logs -f app`
3. **Check Database**: http://localhost:8080
4. **Check Environment Variables**: `docker-compose config`
5. **Check Consent Rules**: Are you using explicit phrases or repeating?

## 🎓 Next Steps

1. **Modify the code**: Add a new memory type
2. **Extract more insights**: Add logging for embedding dimensions
3. **Improve similarity**: Implement FAISS or HNSW for larger memory sets
4. **Add evaluation**: Measure memory retrieval accuracy

## 📚 Further Reading

- [Ollama API Documentation](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [Cosine Similarity for Embeddings](https://www.pinecone.io/learn/vector-similarity/)
- [SQLite Vector Extensions](https://github.com/asg017/sqlite-vec)
- [Production Memory Patterns](https://www.anthropic.com/research/constructive-interpretability)