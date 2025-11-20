import sys
from pathlib import Path
import asyncio
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 

from tools.builtin.calculator import CalculatorTool

from tools.registry import ToolRegistry
from core.llm import HelloAgentsLLM

from core.message import Message
from agents.react_agent import ReActAgent
from dotenv import load_dotenv
from core.config import Config



load_dotenv()
config = Config.from_env()
print(config.to_dict())
registry = ToolRegistry()
registry.register_tool(CalculatorTool())

react_agent = ReActAgent(
    name="ReAct Agent",
    config=config,
    llm=HelloAgentsLLM(),
    tool_registry=registry,
    max_steps=3,
)

print(react_agent.run("分两步调用工具计算：先计算5的平方得出结果，把结果再加上3"))