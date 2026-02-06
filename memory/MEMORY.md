# Project Memory

## Key Learnings

### Architecture Patterns
- **Import structure**: Use `app.module` imports within the `app/` package, not relative imports
- **Configuration centralization**: All tunable parameters in `config.py` with environment variable support
- **Observability logging**: StepLogger provides structured, step-numbered logs for debugging
- **Separation of concerns**: Clean separation between CLI interface and backend logic

### Implementation Details
- **SQLite memory store**: Uses JSON blobs for embeddings with Python cosine similarity
- **Consent rules**: Explicit (keyword detection) and implicit (repetition counting)
- **Prompt assembly**: Strict order: System → Memories → History → User message → Assistant
- **Error handling**: Graceful degradation when Ollama/DB unavailable
- **Mock testing**: Extensive tests with mocked external dependencies

### Testing Strategy
- **Test organization**: All tests in `.dev/test/` directory
- **Import testing**: Verify all modules can be imported without circular dependencies
- **Docker validation**: Check docker-compose.yml structure and required services
- **Integration tests**: Mock external services (Ollama) for reproducible testing
- **Basic logic tests**: Test core functionality without external dependencies

### Docker Configuration
- **Ollama access**: Use `host.docker.internal:11434` to access host Ollama
- **Volume mounts**: App code and database mounted for development
- **SQLite Web UI**: `coleifer/sqlite-web` image for database inspection
- **Environment variables**: Centralized configuration via docker-compose.yml

## Common Issues & Solutions

### Import Problems
- **Issue**: ModuleNotFoundError for `app.*` imports
- **Solution**: Ensure project root is in `sys.path` when running tests from subdirectories
- **Pattern**: Use `os.path.dirname(os.path.dirname(os.path.dirname(__file__)))` to get project root

### Database Path Issues
- **Issue**: `sqlite3.OperationalError: unable to open database file`
- **Solution**: Use absolute paths or ensure directory exists before connecting
- **Test pattern**: Use temporary files for tests, restore original config after

### Ollama Connection
- **Issue**: Connection refused to `host.docker.internal`
- **Solution**: Ensure Ollama is running on host before starting containers
- **Verification**: Check with `curl http://localhost:11434/api/tags`

### Memory Eviction
- **Pattern**: Run eviction on startup and after memory writes
- **Criteria**: Age (days) and importance threshold
- **Logging**: Log eviction decisions with counts and criteria

## Design Decisions

### Why SQLite not vector DB?
- **Simplicity**: Single file, no external dependencies
- **Educational**: Makes vector operations explicit (cosine similarity in Python)
- **Observability**: Easy to inspect with sqlite-web UI
- **Performance**: Acceptable for demo scale (<1000 memories)

### Why separate chat history from persistent memory?
- **Ephemeral vs durable**: Chat history is conversational context, not long-term facts
- **Privacy**: Chat history never persisted, reduces privacy concerns
- **Performance**: Limited history reduces prompt size
- **Clarity**: Clear separation teaches memory system concepts

### Why strict prompt assembly order?
- **Predictability**: Consistent behavior across conversations
- **Debugging**: Easy to understand what information the LLM sees
- **Educational**: Teaches importance of prompt engineering
- **Production pattern**: Mirrors real-world memory injection patterns

## Performance Considerations

### Embedding Generation
- **Bottleneck**: Sequential calls to Ollama for each embedding
- **Optimization**: Could batch embedding requests
- **Trade-off**: Simplicity over performance for educational demo

### Similarity Search
- **Complexity**: O(n) for n memories with cosine similarity in Python
- **Scale limit**: ~1000 memories acceptable for demo
- **Production alternative**: Use FAISS, HNSW, or SQLite vector extensions

### Memory Extraction
- **Cost**: Additional LLM call after each response
- **Benefit**: Higher quality, structured memories
- **Optimization**: Could run extraction async or batch

## Security Notes

### Privacy Protection
- **Consent rules**: Require explicit or implicit consent before storing
- **No sensitive data**: Extraction prompt explicitly rejects sensitive information
- **Ephemeral chat**: Conversation history not persisted

### Input Validation
- **Memory validation**: Type checking, content validation, importance bounds
- **JSON parsing**: Safe parsing with fallbacks for malformed LLM output
- **Error handling**: Graceful degradation, clear error messages

## Extension Points

### Additional Memory Types
1. Add to `MEMORY_TYPES` in config.py
2. Update extraction prompt in llm_client.py
3. Add validation in memory_extract.py

### Alternative Vector Search
1. Implement `MemoryStore.search_similar` with FAISS
2. Keep same interface, swap implementation
3. Add configuration toggle

### Additional Consent Rules
1. Modify `MemoryExtractor._check_explicit_consent`
2. Add new phrase patterns
3. Update logging to show which rule triggered

### Batch Processing
1. Add batch embedding endpoint support
2. Implement async memory extraction
3. Add background eviction scheduler

## Success Metrics

### Code Quality
- ✅ All imports work without circular dependencies
- ✅ All tests pass (unit, integration, docker validation)
- ✅ Clear separation of concerns
- ✅ Comprehensive error handling

### Educational Value
- ✅ Clear logging shows every step
- ✅ SQLite Web UI shows memory state
- ✅ Configurable demo modes (bad memory, toggle)
- ✅ Walkthrough documentation

### Production Readiness
- ✅ Docker Compose for easy deployment
- ✅ Environment variable configuration
- ✅ Graceful error handling
- ✅ Modular, extensible design