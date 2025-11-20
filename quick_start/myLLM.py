# my_llm.py
import os
from typing import Optional
from openai import OpenAI

from pathlib import Path
import sys
# 添加项目根目录到系统路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root)) # 
from core.llm import HelloAgentsLLM

class MyLLM(HelloAgentsLLM):
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: Optional[str] = "auto",
        **kwargs
    ):
        # 检查provider是否为我们想处理的'modelscope'
        if provider == "siliconflow":
            print("正在使用自定义的 SiliconFlow Provider")
            self.provider = "siliconflow"
            
            # 解析 SiliconFlow 的凭证
            self.api_key = api_key or os.getenv("SILICONFLOW_API_KEY")
            self.base_url = base_url or "https://api.siliconflow.cn/v1/"
            
            # 验证凭证是否存在
            if not self.api_key:
                raise ValueError("SiliconFlow API key not found. Please set SILICONFLOW_API_KEY environment variable.")

            # 设置默认模型和其他参数
            self.model = model or os.getenv("LLM_MODEL_ID") or "Qwen/Qwen2.5-7B-Instruct"
            self.temperature = kwargs.get('temperature', 0.7)
            self.max_tokens = kwargs.get('max_tokens')
            self.timeout = kwargs.get('timeout', 60)
            
            # 使用获取的参数创建OpenAI客户端实例
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)

        else:
            # 如果不是 modelscope, 则完全使用父类的原始逻辑来处理
            super().__init__(model=model, api_key=api_key, base_url=base_url, provider=provider, **kwargs)

if __name__ == "__main__":

    from dotenv import load_dotenv


    # 加载环境变量
    load_dotenv()

    # 实例化我们重写的客户端，并指定provider
    llm = MyLLM(provider="siliconflow") 

    # 准备消息
    messages = [{"role": "user", "content": "你好，请介绍一下你自己。"}]

    # 发起调用，think等方法都已从父类继承，无需重写
    response_stream = llm.think(messages)

    # 打印响应
    print("ModelScope Response:")
    for chunk in response_stream:
        # chunk 已经是文本片段，可以直接使用
        print(chunk, end="", flush=True)
