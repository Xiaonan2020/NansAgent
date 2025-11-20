from qdrant_client import QdrantClient
qdrant_client = QdrantClient(
    url="https://5c720094-e21d-4fbb-afcf-d1785adfb0b0.us-east4-0.gcp.cloud.qdrant.io:6333", 
    api_key="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.N7mwrAUFd3EwszqaWE8scNLbs7qBZ-e-X-2FDUEA6m8",
)

print(qdrant_client.get_collections())

