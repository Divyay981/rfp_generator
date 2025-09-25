import chromadb
import uuid
import os

# ✅ Use new recommended PersistentClient
persist_directory = os.path.join(os.getcwd(), "chroma_data")
client = chromadb.PersistentClient(path=persist_directory)

# ✅ Save content to vector DB
def save_to_vector_db(namespace: str, content: str, metadata: dict = None):
    """
    Save a single document with optional metadata to a ChromaDB collection.
    """
    collection = client.get_or_create_collection(name=namespace)

    collection.add(
        documents=[content],
        metadatas=[metadata or {}],
        ids=[str(uuid.uuid4())]
    )

# ✅ Fetch content from vector DB
def fetch_from_vector_db(namespace: str, query: str = "rfp generation context", top_k: int = 1):
    """
    Retrieve top_k documents from ChromaDB using a text query.
    """
    collection = client.get_or_create_collection(name=namespace)

    results = collection.query(
        query_texts=[query],
        n_results=top_k
    )

    # Reformat into a list of dicts
    matches = []
    for i in range(len(results["ids"][0])):
        matches.append({
            "id": results["ids"][0][i],
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i]
        })

    return matches
