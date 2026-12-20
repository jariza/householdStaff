from pathlib import Path

from fastembed import TextEmbedding


# Load embedding models and offers an adapter
def _build_embed_fn(model_name: str):
    model = TextEmbedding(model_name=model_name)

    def embed_documents(texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vec.tolist() for vec in model.embed(texts)]

    return embed_documents

# Persistence resources creation
# stack, stack that manages the lifecycle of async resources
# embeddings, embeddings to use in the store
# persis_memory, if True persis to memory
# data_dir, data dir
async def create_persistence_resources(stack, embeddings_model: str, persist_memory: bool, data_dir: Path):
    embed_fn = _build_embed_fn(embeddings_model)

    if persist_memory:
        from langgraph.checkpoint.memory import InMemorySaver
        from langgraph.store.memory import InMemoryStore
        checkpointer = InMemorySaver()

        store = InMemoryStore(
            index={
                "embed": embed_fn.embed_documents,
                "dims": 384,
                "fields": ["texto", "description"]
            }
        )
    else:
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
        from langgraph.store.sqlite.aio import AsyncSqliteStore
        checkpointer = await stack.enter_async_context(
            AsyncSqliteSaver.from_conn_string(
                str(data_dir / "langgraph_checkpoint.db")
            )
        )

        store = await stack.enter_async_context(
            AsyncSqliteStore.from_conn_string(
                str(data_dir / "langgraph_store.db"),
                index={
                    "embed": embed_fn.embed_documents,
                    "dims": 384,
                    "fields": ["texto", "description"]
                }
            )
        )

        await store.setup()

    return checkpointer, store