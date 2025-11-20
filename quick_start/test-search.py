import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 
from tools.builtin.search_tool import search_tavily
from tools.builtin.search_tool import SearchTool
import os
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    # 测试搜索函数
    # print(search_tavily("Python 3.11 新特性"))

    search = SearchTool(
        backend="tavily",
        tavily_key=os.getenv("TAVILY_API_KEY"),
        # perplexity_key=os.getenv("PERPLEXITY_API_KEY"),
        # serpapi_key=os.getenv("SERPAPI_API_KEY")
    )
    print(search.run(
        {
            "input": "Python 3.11 新特性",
            "mode": "dict",
            "full_page": True,
            "fetch_full_page": True,
            "max_results": 2,
        }
        ))
