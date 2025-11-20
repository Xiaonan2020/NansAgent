import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 
from tools.registry import ToolRegistry
from tools.chain import ToolChainManager, ToolChain
from tools.base import tool_action
from dotenv import load_dotenv
from tools.builtin.calculator import CalculatorTool


load_dotenv()
registry = ToolRegistry()
registry.register_tool(CalculatorTool())
print(registry.list_tools())
# print(registry.execute_tool("python_calculator", "1 * 8 + 32"))

def my_search(input: str) -> str:
    """简单的搜索工具"""
    try:
        result = f"1 * 8 + 32"
        return result
    except Exception as e:
        return f"搜索错误: {e}"
registry.register_function("my_search", "简单的搜索工具", my_search)
print(registry.list_tools())
# print(registry.execute_tool("my_search", "搜索一个简单的数学计算表达式"))


chain = ToolChain(
    name="research_and_calculate",
    description="搜索信息并进行相关计算"
)

# 步骤1：搜索信息
chain.add_step(
    tool_name="my_search",
    input_template="{input}",
    output_key="search_result"
)

# 步骤2：基于搜索结果进行计算
chain.add_step(
    tool_name="python_calculator",
    input_template="{search_result}",  # 简单的计算示例
    output_key="calc_result"
)

chain_manager = ToolChainManager(registry)
chain_manager.register_chain(chain)
print(chain_manager.list_chains())
print("="*50)
print(chain_manager.get_chain_info("research_and_calculate"))
print("-"*50)
# 执行工具链
result = chain_manager.execute_chain(
    "research_and_calculate",
    input_data="搜索一个简单的数学计算表达式"
)
print(result)




