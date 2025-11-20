import sys
from pathlib import Path
import asyncio
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 

from tools.builtin.calculator import CalculatorTool

from tools.registry import ToolRegistry
from core.llm import HelloAgentsLLM


from agents.reflection_agent import ReflectionAgent
from dotenv import load_dotenv
from core.config import Config



load_dotenv()
load_dotenv()
llm = HelloAgentsLLM()

# 使用默认通用提示词
general_agent = ReflectionAgent(name="我的反思助手", llm=llm)

# 使用自定义代码生成提示词（类似第四章）
code_prompts = {
    "initial": "你是Python专家，请编写函数:{task}",
    "reflect": "请审查代码的算法效率:\n任务:{task}\n代码:{content}",
    "refine": "请根据反馈优化代码:\n任务:{task}\n反馈:{feedback}"
}
code_agent = ReflectionAgent(
    name="我的代码生成助手",
    llm=llm,
    custom_prompts=code_prompts
)

# 测试使用
result = code_agent.run("写一个简单的Python函数，实现两个数的加法")
print(f"最终结果: {result}")
print("-" * 20)
result = general_agent.run("写一篇关于人工智能发展历程的简短文章")
print(f"最终结果: {result}")