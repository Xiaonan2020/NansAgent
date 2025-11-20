"""LLM服务模块"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent.parent.parent))
sys.path.append(str(Path(__file__).parent.parent))
from core.llm import HelloAgentsLLM
from config import get_settings

# 全局LLM实例
_llm_instance = None


def get_llm() -> HelloAgentsLLM:
    """
    获取LLM实例(单例模式)
    
    Returns:
        HelloAgentsLLM实例
    """
    global _llm_instance
    
    if _llm_instance is None:
        settings = get_settings()
        
        # HelloAgentsLLM会自动从环境变量读取配置
        # 包括OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL等
        _llm_instance = HelloAgentsLLM()
        
        print(f"✅ LLM服务初始化成功")
        print(f"   提供商: {_llm_instance.provider}")
        print(f"   模型: {_llm_instance.model}")
    
    return _llm_instance


def reset_llm():
    """重置LLM实例(用于测试或重新配置)"""
    global _llm_instance
    _llm_instance = None

if __name__ == "__main__":
    
    try:
        llmClient = get_llm()
        
        exampleMessages = [
            {"role": "system", "content": "You are a helpful assistant that writes Python code."},
            {"role": "user", "content": "你好"}
        ]
        
        print("--- 调用LLM ---")
        responseText = llmClient.invoke(exampleMessages)
        print(responseText)
        # 如果think方法返回的是一个迭代器，
        # if isinstance(responseText, Iterator):
        #     for chunk in responseText:
        #         print(chunk, end="", flush=True)
        # else:
        #     print("\n\n--- 完整模型响应 ---")
        #     print(responseText)

    except ValueError as e:
        print(e)