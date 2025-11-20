import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from dotenv import load_dotenv


load_dotenv()


from memory.embedding import _build_embedder


embedder = _build_embedder()

print(embedder.encode("hello world"))
print(embedder.dimension)