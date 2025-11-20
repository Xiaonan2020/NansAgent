import sys
from pathlib import Path
import asyncio
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 

from tools.async_executor import demo_parallel_execution
print(asyncio.run(demo_parallel_execution()))


