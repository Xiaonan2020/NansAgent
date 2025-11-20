import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))


from dotenv import load_dotenv
from core import HelloAgentsLLM
from tools.registry import ToolRegistry
from tools.builtin.calculator import CalculatorTool
from agents.simple_agent import SimpleAgent

# 加载环境变量
load_dotenv()

# 创建LLM实例
llm = HelloAgentsLLM()

# 测试2:带工具的Agent
print("=== 测试2:工具增强对话 ===")
tool_registry = ToolRegistry()

def my_calculate(c: str, b: str, operator: str) -> str:
    """简单的数学计算函数"""
    c = float(c)
    b = float(b)
    if operator == "+":
        return str(c + b)
    elif operator == "-":
        return str(c - b)
    elif operator == "*":
        return str(c * b)
    elif operator == "/":
        return str(c / b)
    elif operator == "sqrt":
        return str(math.sqrt(c))


# 注册计算器函数
tool_registry.register_function(
    name="my_calculate",
    description="简单的数学计算工具，支持基本运算(+,-,*,/)和sqrt函数",
    func=my_calculate
)
print(tool_registry.execute_tool("my_calculate", "10, 5, +"))


enhanced_agent = SimpleAgent(
    name="增强助手",
    llm=llm,
    system_prompt="你是一个智能助手，可以使用工具来帮助用户。",
    tool_registry=tool_registry,
    enable_tool_calling=True
)


# print(f"添加工具后: {enhanced_agent.has_tools()}")
# print(f"可用工具: {enhanced_agent.list_tools()}")


# response1 = enhanced_agent._execute_tool_call("my_calculate", "10, 5, +")
# print(f"工具调用响应: {response1}\n")

# response2 = enhanced_agent.run("请帮我计算 15 * 8")
# print(f"工具增强响应: {response2}\n")
