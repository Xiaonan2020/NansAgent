"""搜索工具 - HelloAgents 原生搜索实现。"""
# 搜索工具模块 - 提供多种搜索引擎后端的统一接口，支持结构化和文本化搜索结果

from __future__ import annotations  # 启用类型注解的前向引用，允许在类型定义中使用尚未定义的类

import logging  # 日志记录模块，用于记录运行时的信息和错误
import os  # 操作系统接口模块，用于访问环境变量
from typing import Any, Dict, Iterable, List  # 类型注解模块，提供类型提示支持

import requests  # HTTP请求库，用于发送网络请求获取网页内容

from ..base import Tool, ToolParameter  # 导入基础工具类和工具参数类

try:  # 可选依赖，缺失时降级能力
    from markdownify import markdownify  # 将HTML转换为Markdown格式的库
except Exception:  # pragma: no cover - 可选依赖
    markdownify = None  # type: ignore  # 如果导入失败，设置为None，不影响主要功能

try:
    from ddgs import DDGS  # type: ignore  # DuckDuckGo搜索引擎的Python接口
except Exception:  # pragma: no cover - 可选依赖
    DDGS = None  # type: ignore  # 如果导入失败，设置为None，不影响主要功能

try:
    from tavily import TavilyClient  # type: ignore  # Tavily搜索引擎的Python客户端
except Exception:  # pragma: no cover - 可选依赖
    TavilyClient = None  # type: ignore  # 如果导入失败，设置为None，不影响主要功能

try:
    from serpapi import GoogleSearch  # type: ignore  # SerpApi搜索引擎的Python接口
except Exception:  # pragma: no cover - 可选依赖
    GoogleSearch = None  # type: ignore  # 如果导入失败，设置为None，不影响主要功能

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器

# 常量定义
CHARS_PER_TOKEN = 4  # 每个token平均包含的字符数，用于文本长度限制
DEFAULT_MAX_RESULTS = 5  # 默认最大搜索结果数量
SUPPORTED_RETURN_MODES = {"text", "structured", "json", "dict"}  # 支持的返回模式集合
SUPPORTED_BACKENDS = {  # 支持的搜索引擎后端集合
    "hybrid",      # 混合模式，自动选择最佳搜索引擎
    "advanced",    # 高级模式，尝试多个搜索引擎
    "tavily",      # Tavily搜索引擎
    "serpapi",     # SerpApi搜索引擎
    "duckduckgo",  # DuckDuckGo搜索引擎
    "searxng",     # SearXNG元搜索引擎
    "perplexity",  # Perplexity搜索引擎
}


def _limit_text(text: str, token_limit: int) -> str:
    """
    限制文本长度，根据token限制截断文本
    
    参数:
        text (str): 需要限制长度的原始文本
        token_limit (int): token数量限制
        
    返回值:
        str: 截断后的文本，如果超过限制则添加"[truncated]"标记
        
    异常处理:
        无
        
    实现原理:
        根据CHARS_PER_TOKEN常量计算字符限制，如果文本长度超过限制则截断并添加标记
    """
    char_limit = token_limit * CHARS_PER_TOKEN  # 计算字符数限制
    if len(text) <= char_limit:  # 如果文本长度未超过限制
        return text  # 返回原始文本
    return text[:char_limit] + "... [truncated]"  # 截断文本并添加标记


def _fetch_raw_content(url: str) -> str | None:
    """
    获取网页原始内容并转换为Markdown格式
    
    参数:
        url (str): 要获取内容的网页URL
        
    返回值:
        str | None: 网页内容，如果获取失败则返回None
        
    异常处理:
        捕获所有网络请求异常，记录调试日志并返回None
        
    实现原理:
        1. 使用requests库发送GET请求获取网页内容
        2. 如果安装了markdownify库，将HTML转换为Markdown格式
        3. 如果转换失败，返回原始HTML文本
    """
    try:
        response = requests.get(url, timeout=10)  # 发送GET请求，设置10秒超时
        response.raise_for_status()  # 检查响应状态码，如果非2xx则抛出异常
    except Exception as exc:  # pragma: no cover - 网络环境不稳定
        logger.debug("Failed to fetch raw content for %s: %s", url, exc)  # 记录调试信息
        return None  # 返回None表示获取失败

    if markdownify is not None:  # 如果markdownify库可用
        try:
            return markdownify(response.text)  # type: ignore[arg-type]  # 将HTML转换为Markdown
        except Exception as exc:  # pragma: no cover - 可选依赖失败
            logger.debug("markdownify failed for %s: %s", url, exc)  # 记录调试信息
    return response.text  # 返回原始HTML文本


def _normalized_result(
    *,
    title: str,
    url: str,
    content: str,
    raw_content: str | None,
) -> Dict[str, str]:
    """
    创建标准化的搜索结果字典
    
    参数:
        title (str): 搜索结果的标题
        url (str): 搜索结果的URL链接
        content (str): 搜索结果的内容摘要
        raw_content (str | None): 搜索结果的完整原始内容，可选
        
    返回值:
        Dict[str, str]: 包含标准化搜索结果的字典
        
    异常处理:
        无
        
    实现原理:
        创建包含title、url、content和可选raw_content字段的字典，
        如果title为空则使用url作为标题，确保关键字段始终有值
    """
    payload: Dict[str, str] = {  # 初始化结果字典
        "title": title or url,  # 标题，如果为空则使用URL
        "url": url,  # URL链接
        "content": content or "",  # 内容摘要，如果为空则使用空字符串
    }
    if raw_content is not None:  # 如果有原始内容
        payload["raw_content"] = raw_content  # 添加原始内容字段
    return payload  # 返回标准化结果


def _structured_payload(
    results: Iterable[Dict[str, Any]],
    *,
    backend: str,
    answer: str | None = None,
    notices: Iterable[str] | None = None,
) -> Dict[str, Any]:
    """
    创建结构化的搜索结果载荷
    
    参数:
        results (Iterable[Dict[str, Any]]): 搜索结果列表
        backend (str): 使用的搜索引擎后端名称
        answer (str | None): 搜索引擎提供的直接答案，可选
        notices (Iterable[str] | None): 搜索过程中的通知信息，可选
        
    返回值:
        Dict[str, Any]: 包含结构化搜索结果的字典
        
    异常处理:
        无
        
    实现原理:
        将搜索结果、后端信息、直接答案和通知信息组合成一个结构化字典，
        便于统一处理不同搜索引擎的返回结果
    """
    return {  # 返回结构化载荷
        "results": list(results),  # 搜索结果列表
        "backend": backend,  # 使用的搜索引擎后端
        "answer": answer,  # 直接答案
        "notices": list(notices or []),  # 通知信息列表
    }


class SearchTool(Tool):
    """
    支持多后端、可返回结构化结果的搜索工具
    
    继承自Tool基类，提供统一的搜索接口，支持多种搜索引擎后端，
    可以返回结构化或文本化的搜索结果
    
    属性:
        backend (str): 默认搜索引擎后端
        tavily_key (str | None): Tavily API密钥
        serpapi_key (str | None): SerpApi API密钥
        perplexity_key (str | None): Perplexity API密钥
        available_backends (list[str]): 可用的搜索引擎后端列表
        tavily_client (TavilyClient | None): Tavily客户端实例
        
    方法:
        __init__: 初始化搜索工具
        run: 执行搜索操作
        get_parameters: 获取工具参数定义
        _setup_backends: 设置可用的搜索引擎后端
        _structured_search: 执行结构化搜索
        _search_tavily: 使用Tavily搜索引擎
        _search_serpapi: 使用SerpApi搜索引擎
        _search_duckduckgo: 使用DuckDuckGo搜索引擎
        _search_searxng: 使用SearXNG搜索引擎
        _search_perplexity: 使用Perplexity搜索引擎
        _search_advanced: 使用高级混合搜索
        _format_text_response: 格式化文本响应
    """

    def __init__(
        self,
        backend: str = "hybrid",  # 默认搜索引擎后端，默认为"hybrid"混合模式
        tavily_key: str | None = None,  # Tavily API密钥，可选
        serpapi_key: str | None = None,  # SerpApi API密钥，可选
        perplexity_key: str | None = None,  # Perplexity API密钥，可选
    ) -> None:
        """
        初始化搜索工具
        
        参数:
            backend (str): 默认搜索引擎后端，默认为"hybrid"混合模式
            tavily_key (str | None): Tavily API密钥，可选，如果未提供则从环境变量获取
            serpapi_key (str | None): SerpApi API密钥，可选，如果未提供则从环境变量获取
            perplexity_key (str | None): Perplexity API密钥，可选，如果未提供则从环境变量获取
            
        返回值:
            None
            
        异常处理:
            无
            
        实现原理:
            1. 调用父类初始化方法，设置工具名称和描述
            2. 设置搜索引擎后端和API密钥
            3. 初始化可用后端列表和客户端实例
            4. 调用_setup_backends方法设置可用的搜索引擎后端
        """
        super().__init__(  # 调用父类初始化方法
            name="search",  # 工具名称
            description=(  # 工具描述
                "智能网页搜索引擎，支持 Tavily、SerpApi、DuckDuckGo、SearXNG、"
                "Perplexity 等后端，可返回结构化或文本化的搜索结果。"
            ),
        )
        self.backend = (backend or "hybrid").lower()  # 设置默认搜索引擎后端，转为小写
        self.tavily_key = tavily_key or os.getenv("TAVILY_API_KEY")  # 设置Tavily API密钥
        self.serpapi_key = serpapi_key or os.getenv("SERPAPI_API_KEY")  # 设置SerpApi API密钥
        self.perplexity_key = perplexity_key or os.getenv("PERPLEXITY_API_KEY")  # 设置Perplexity API密钥

        self.available_backends: list[str] = []  # 初始化可用后端列表
        self.tavily_client = None  # 初始化Tavily客户端为None
        self._setup_backends()  # 设置可用的搜索引擎后端

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def run(self, parameters: Dict[str, Any]) -> str | Dict[str, Any]:  # type: ignore[override]
        """
        执行搜索操作
        
        参数:
            parameters (Dict[str, Any]): 搜索参数字典，包含以下键:
                - input/query (str): 搜索查询关键词
                - backend (str): 搜索引擎后端，可选
                - mode/return_mode (str): 返回模式，可选
                - fetch_full_page (bool): 是否获取完整页面内容，可选
                - max_results (int): 最大结果数量，可选
                - max_tokens_per_source (int): 每个来源的最大token数，可选
                - loop_count (int): 循环计数，用于高级搜索，可选
                
        返回值:
            str | Dict[str, Any]: 根据返回模式返回格式化的文本或结构化结果
            
        异常处理:
            如果搜索查询为空，返回错误信息
            
        实现原理:
            1. 解析搜索参数，设置默认值
            2. 调用_structured_search方法执行搜索
            3. 根据返回模式格式化结果并返回
        """
        query = (parameters.get("input") or parameters.get("query") or "").strip()  # 获取搜索查询
        if not query:  # 如果查询为空
            return "错误：搜索查询不能为空"  # 返回错误信息

        backend = str(parameters.get("backend", self.backend) or "hybrid").lower()  # 获取搜索引擎后端
        backend = backend if backend in SUPPORTED_BACKENDS else "hybrid"  # 验证后端是否支持

        mode = str(  # 获取返回模式
            parameters.get("mode")
            or parameters.get("return_mode")
            or "text"
        ).lower()
        if mode not in SUPPORTED_RETURN_MODES:  # 验证返回模式是否支持
            mode = "text"  # 不支持则使用默认的文本模式

        fetch_full_page = bool(parameters.get("fetch_full_page", False))  # 是否获取完整页面内容
        max_results = int(parameters.get("max_results", DEFAULT_MAX_RESULTS))  # 最大结果数量
        max_tokens = int(parameters.get("max_tokens_per_source", 2000))  # 每个来源的最大token数
        loop_count = int(parameters.get("loop_count", 0))  # 循环计数

        payload = self._structured_search(  # 执行结构化搜索
            query=query,
            backend=backend,
            fetch_full_page=fetch_full_page,
            max_results=max_results,
            max_tokens=max_tokens,
            loop_count=loop_count,
        )

        if mode in {"structured", "json", "dict"}:  # 如果是结构化返回模式
            return payload  # 返回结构化结果

        return self._format_text_response(query=query, payload=payload)  # 返回格式化文本响应

    def get_parameters(self) -> List[ToolParameter]:
        """
        获取工具参数定义
        
        参数:
            无
            
        返回值:
            List[ToolParameter]: 工具参数列表
            
        异常处理:
            无
            
        实现原理:
            返回工具所需的参数定义，包括名称、类型、描述和是否必需
        """
        return [
            ToolParameter(
                name="input",  # 参数名称
                type="string",  # 参数类型
                description="搜索查询关键词",  # 参数描述
                required=True,  # 是否必需
            ),
        ]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _setup_backends(self) -> None:
        """
        设置可用的搜索引擎后端
        
        参数:
            无
            
        返回值:
            None
            
        异常处理:
            捕获第三方库初始化异常，打印错误信息
            
        实现原理:
            1. 检查Tavily API密钥和库是否可用，如果可用则初始化客户端
            2. 检查SerpApi API密钥和库是否可用，如果可用则添加到可用后端列表
            3. 验证默认后端是否支持，如果不支持则回退到混合模式
            4. 如果是混合模式，打印可用后端信息
        """
        if self.tavily_key and TavilyClient is not None:  # 如果Tavily API密钥存在且库可用
            try:
                self.tavily_client = TavilyClient(api_key=self.tavily_key)  # 初始化Tavily客户端
                self.available_backends.append("tavily")  # 添加到可用后端列表
                print("✅ Tavily 搜索引擎已初始化")  # 打印成功信息
            except Exception as exc:  # pragma: no cover - 第三方库初始化失败
                print(f"⚠️ Tavily 初始化失败: {exc}")  # 打印错误信息
        elif self.tavily_key:  # 如果只有API密钥但库不可用
            print("⚠️ 未安装 tavily-python，无法使用 Tavily 搜索")  # 打印警告信息
        else:  # 如果API密钥不存在
            print("⚠️ TAVILY_API_KEY 未设置")  # 打印警告信息

        if self.serpapi_key:  # 如果SerpApi API密钥存在
            if GoogleSearch is not None:  # 如果库可用
                self.available_backends.append("serpapi")  # 添加到可用后端列表
                print("✅ SerpApi 搜索引擎已初始化")  # 打印成功信息
            else:  # 如果库不可用
                print("⚠️ 未安装 google-search-results，无法使用 SerpApi 搜索")  # 打印警告信息
        else:  # 如果API密钥不存在
            print("⚠️ SERPAPI_API_KEY 未设置")  # 打印警告信息

        if self.backend not in SUPPORTED_BACKENDS:  # 如果默认后端不支持
            print("⚠️ 不支持的搜索后端，将使用 hybrid 模式")  # 打印警告信息
            self.backend = "hybrid"  # 回退到混合模式
        elif self.backend == "tavily" and "tavily" not in self.available_backends:  # 如果默认后端是Tavily但不可用
            print("⚠️ Tavily 不可用，将使用 hybrid 模式")  # 打印警告信息
            self.backend = "hybrid"  # 回退到混合模式
        elif self.backend == "serpapi" and "serpapi" not in self.available_backends:  # 如果默认后端是SerpApi但不可用
            print("⚠️ SerpApi 不可用，将使用 hybrid 模式")  # 打印警告信息
            self.backend = "hybrid"  # 回退到混合模式

        if self.backend == "hybrid":  # 如果是混合模式
            if self.available_backends:  # 如果有可用后端
                print(  # 打印可用后端信息
                    "🔧 混合搜索模式已启用，可用后端: "
                    + ", ".join(self.available_backends)
                )
            else:  # 如果没有可用后端
                print("⚠️ 没有可用的 Tavily/SerpApi 搜索源，将回退到通用模式")  # 打印警告信息

    def _structured_search(
        self,
        *,
        query: str,  # 搜索查询
        backend: str,  # 搜索引擎后端
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
        loop_count: int,  # 循环计数
    ) -> Dict[str, Any]:
        """
        执行结构化搜索
        
        参数:
            query (str): 搜索查询
            backend (str): 搜索引擎后端
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            loop_count (int): 循环计数，用于高级搜索
            
        返回值:
            Dict[str, Any]: 结构化搜索结果
            
        异常处理:
            如果不支持指定的后端，抛出ValueError异常
            
        实现原理:
            根据指定的后端调用相应的搜索方法，统一处理hybrid和advanced模式，
            保持向后兼容的优先级逻辑
        """
        # 统一将 hybrid 视作 advanced，以保持向后兼容的优先级逻辑
        target_backend = "advanced" if backend == "hybrid" else backend

        if target_backend == "tavily":  # 如果是Tavily后端
            return self._search_tavily(  # 调用Tavily搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
            )
        if target_backend == "serpapi":  # 如果是SerpApi后端
            return self._search_serpapi(  # 调用SerpApi搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
            )
        if target_backend == "duckduckgo":  # 如果是DuckDuckGo后端
            return self._search_duckduckgo(  # 调用DuckDuckGo搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
            )
        if target_backend == "searxng":  # 如果是SearXNG后端
            return self._search_searxng(  # 调用SearXNG搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
            )
        if target_backend == "perplexity":  # 如果是Perplexity后端
            return self._search_perplexity(  # 调用Perplexity搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
                loop_count=loop_count,
            )
        if target_backend == "advanced":  # 如果是高级混合后端
            return self._search_advanced(  # 调用高级混合搜索方法
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
                loop_count=loop_count,
            )

        raise ValueError(f"Unsupported search backend: {backend}")  # 抛出不支持的后端异常

    def _search_tavily(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
    ) -> Dict[str, Any]:
        """
        使用Tavily搜索引擎执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            
        返回值:
            Dict[str, Any]: Tavily搜索结果
            
        异常处理:
            如果Tavily客户端未初始化，抛出RuntimeError异常
            
        实现原理:
            1. 使用TavilyClient执行搜索
            2. 处理搜索结果，限制原始内容长度
            3. 标准化结果格式并返回结构化载荷
        """
        if not self.tavily_client:  # 如果Tavily客户端未初始化
            message = "TAVILY_API_KEY 未配置或 tavily 未安装"  # 错误信息
            raise RuntimeError(message)  # 抛出运行时异常

        response = self.tavily_client.search(  # type: ignore[call-arg]  # 执行Tavily搜索
            query=query,  # 搜索查询
            max_results=max_results,  # 最大结果数量
            include_raw_content=fetch_full_page,  # 是否包含原始内容
        )

        results = []  # 初始化结果列表
        for item in response.get("results", [])[:max_results]:  # 遍历搜索结果
            raw = item.get("raw_content") if fetch_full_page else item.get("content")  # 获取原始内容
            if raw and fetch_full_page:  # 如果需要获取完整页面且有原始内容
                raw = _limit_text(raw, max_tokens)  # 限制原始内容长度
            results.append(  # 添加标准化结果
                _normalized_result(
                    title=item.get("title") or item.get("url", ""),  # 标题
                    url=item.get("url", ""),  # URL
                    content=item.get("content") or "",  # 内容
                    raw_content=raw,  # 原始内容
                )
            )

        return _structured_payload(  # 返回结构化载荷
            results,  # 搜索结果
            backend="tavily",  # 后端名称
            answer=response.get("answer"),  # 直接答案
        )

    def _search_serpapi(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
    ) -> Dict[str, Any]:
        """
        使用SerpApi搜索引擎执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            
        返回值:
            Dict[str, Any]: SerpApi搜索结果
            
        异常处理:
            如果SerpApi API密钥未配置或库未安装，抛出RuntimeError异常
            
        实现原理:
            1. 设置SerpApi搜索参数
            2. 使用GoogleSearch执行搜索
            3. 提取答案框和有机搜索结果
            4. 标准化结果格式并返回结构化载荷
        """
        if not self.serpapi_key:  # 如果SerpApi API密钥未配置
            raise RuntimeError("SERPAPI_API_KEY 未配置，无法使用 SerpApi 搜索")  # 抛出运行时异常
        if GoogleSearch is None:  # 如果SerpApi库未安装
            raise RuntimeError("未安装 google-search-results，无法使用 SerpApi")  # 抛出运行时异常

        params = {  # 搜索参数
            "engine": "google",  # 搜索引擎
            "q": query,  # 搜索查询
            "api_key": self.serpapi_key,  # API密钥
            "gl": "cn",  # 地理位置：中国
            "hl": "zh-cn",  # 语言：简体中文
            "num": max_results,  # 结果数量
        }

        response = GoogleSearch(params).get_dict()  # 执行搜索并获取字典响应

        answer_box = response.get("answer_box") or {}  # 获取答案框
        answer = answer_box.get("answer") or answer_box.get("snippet")  # 获取答案

        results = []  # 初始化结果列表
        for item in response.get("organic_results", [])[:max_results]:  # 遍历有机搜索结果
            raw_content = item.get("snippet")  # 获取摘要
            if raw_content and fetch_full_page:  # 如果需要获取完整页面且有摘要
                raw_content = _limit_text(raw_content, max_tokens)  # 限制摘要长度
            results.append(  # 添加标准化结果
                _normalized_result(
                    title=item.get("title") or item.get("link", ""),  # 标题
                    url=item.get("link", ""),  # URL
                    content=item.get("snippet") or "",  # 内容
                    raw_content=raw_content,  # 原始内容
                )
            )

        return _structured_payload(results, backend="serpapi", answer=answer)  # 返回结构化载荷

    def _search_duckduckgo(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
    ) -> Dict[str, Any]:
        """
        使用DuckDuckGo搜索引擎执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            
        返回值:
            Dict[str, Any]: DuckDuckGo搜索结果
            
        异常处理:
            如果DuckDuckGo库未安装，抛出RuntimeError异常
            捕获网络异常并转换为RuntimeError
            
        实现原理:
            1. 使用DDGS客户端执行搜索
            2. 处理搜索结果，获取URL、标题和内容
            3. 如果需要获取完整页面，获取原始内容并限制长度
            4. 标准化结果格式并返回结构化载荷
        """
        if DDGS is None:  # 如果DuckDuckGo库未安装
            raise RuntimeError("未安装 ddgs，无法使用 DuckDuckGo 搜索")  # 抛出运行时异常

        results: List[Dict[str, Any]] = []  # 初始化结果列表
        notices: List[str] = []  # 初始化通知列表

        try:
            with DDGS(timeout=10) as client:  # type: ignore[call-arg]  # 创建DuckDuckGo客户端
                search_results = client.text(query, max_results=max_results, backend="duckduckgo")  # 执行搜索
        except Exception as exc:  # pragma: no cover - 网络异常
            raise RuntimeError(f"DuckDuckGo 搜索失败: {exc}")  # 转换为运行时异常

        for entry in search_results:  # 遍历搜索结果
            url = entry.get("href") or entry.get("url")  # 获取URL
            title = entry.get("title") or url or ""  # 获取标题
            content = entry.get("body") or entry.get("content") or ""  # 获取内容

            if not url or not title:  # 如果URL或标题为空
                notices.append(f"忽略不完整的 DuckDuckGo 结果: {entry}")  # 添加通知
                continue  # 跳过当前结果

            raw_content = content  # 初始化原始内容
            if fetch_full_page and url:  # 如果需要获取完整页面且有URL
                fetched = _fetch_raw_content(url)  # 获取原始内容
                if fetched:  # 如果获取成功
                    raw_content = _limit_text(fetched, max_tokens)  # 限制原始内容长度

            results.append(  # 添加标准化结果
                _normalized_result(
                    title=title,  # 标题
                    url=url,  # URL
                    content=content,  # 内容
                    raw_content=raw_content,  # 原始内容
                )
            )

        return _structured_payload(results, backend="duckduckgo", notices=notices)  # 返回结构化载荷

    def _search_searxng(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
    ) -> Dict[str, Any]:
        """
        使用SearXNG元搜索引擎执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            
        返回值:
            Dict[str, Any]: SearXNG搜索结果
            
        异常处理:
            捕获网络异常并转换为RuntimeError
            
        实现原理:
            1. 从环境变量获取SearXNG服务器URL
            2. 发送HTTP GET请求执行搜索
            3. 解析JSON响应，提取搜索结果
            4. 如果需要获取完整页面，获取原始内容并限制长度
            5. 标准化结果格式并返回结构化载荷
        """
        host = os.getenv("SEARXNG_URL", "http://localhost:8888").rstrip("/")  # 获取SearXNG服务器URL
        endpoint = f"{host}/search"  # 构建搜索端点

        try:
            response = requests.get(  # 发送HTTP GET请求
                endpoint,  # 请求端点
                params={  # 请求参数
                    "q": query,  # 搜索查询
                    "format": "json",  # 响应格式
                    "language": "zh-CN",  # 语言
                    "safesearch": 1,  # 安全搜索
                    "categories": "general",  # 搜索类别
                },
                timeout=10,  # 超时时间
            )
            response.raise_for_status()  # 检查响应状态
            payload = response.json()  # 解析JSON响应
        except Exception as exc:  # pragma: no cover - 网络异常
            raise RuntimeError(f"SearXNG 搜索失败: {exc}")  # 转换为运行时异常

        results = []  # 初始化结果列表
        for entry in payload.get("results", [])[:max_results]:  # 遍历搜索结果
            url = entry.get("url") or entry.get("link")  # 获取URL
            title = entry.get("title") or url or ""  # 获取标题
            if not url or not title:  # 如果URL或标题为空
                continue  # 跳过当前结果
            content = entry.get("content") or entry.get("snippet") or ""  # 获取内容
            raw_content = content  # 初始化原始内容
            if fetch_full_page and url:  # 如果需要获取完整页面且有URL
                fetched = _fetch_raw_content(url)  # 获取原始内容
                if fetched:  # 如果获取成功
                    raw_content = _limit_text(fetched, max_tokens)  # 限制原始内容长度
            results.append(  # 添加标准化结果
                _normalized_result(
                    title=title,  # 标题
                    url=url,  # URL
                    content=content,  # 内容
                    raw_content=raw_content,  # 原始内容
                )
            )

        return _structured_payload(results, backend="searxng")  # 返回结构化载荷

    def _search_perplexity(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
        loop_count: int,  # 循环计数
    ) -> Dict[str, Any]:
        """
        使用Perplexity搜索引擎执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            loop_count (int): 循环计数，用于标识搜索轮次
            
        返回值:
            Dict[str, Any]: Perplexity搜索结果
            
        异常处理:
            如果Perplexity API密钥未配置，抛出RuntimeError异常
            捕获网络异常并转换为RuntimeError
            
        实现原理:
            1. 设置API请求头和载荷
            2. 发送HTTP POST请求到Perplexity API
            3. 解析响应，提取内容和引用
            4. 为每个引用创建标准化结果
            5. 返回结构化载荷
        """
        if not self.perplexity_key:  # 如果Perplexity API密钥未配置
            raise RuntimeError("PERPLEXITY_API_KEY 未配置，无法使用 Perplexity 搜索")  # 抛出运行时异常

        headers = {  # 请求头
            "accept": "application/json",  # 接受JSON响应
            "content-type": "application/json",  # 内容类型为JSON
            "Authorization": f"Bearer {self.perplexity_key}",  # Bearer认证
        }
        payload = {  # 请求载荷
            "model": "sonar-pro",  # 模型名称
            "messages": [  # 消息列表
                {
                    "role": "system",  # 系统角色
                    "content": "Search the web and provide factual information with sources.",  # 系统指令
                },
                {"role": "user", "content": query},  # 用户查询
            ],
        }

        response = requests.post(  # 发送HTTP POST请求
            "https://api.perplexity.ai/chat/completions",  # API端点
            headers=headers,  # 请求头
            json=payload,  # JSON载荷
            timeout=30,  # 超时时间
        )
        response.raise_for_status()  # 检查响应状态
        data = response.json()  # 解析JSON响应

        content = data["choices"][0]["message"]["content"]  # 获取响应内容
        citations = data.get("citations", []) or ["https://perplexity.ai"]  # 获取引用

        results = []  # 初始化结果列表
        for idx, url in enumerate(citations[:max_results], start=1):  # 遍历引用
            snippet = content if idx == 1 else "See main Perplexity response above."  # 摘要
            raw = _limit_text(content, max_tokens) if fetch_full_page and idx == 1 else None  # 原始内容
            results.append(  # 添加标准化结果
                _normalized_result(
                    title=f"Perplexity Source {loop_count + 1}-{idx}",  # 标题
                    url=url,  # URL
                    content=snippet,  # 内容
                    raw_content=raw,  # 原始内容
                )
            )

        return _structured_payload(results, backend="perplexity", answer=content)  # 返回结构化载荷

    def _search_advanced(
        self,
        *,
        query: str,  # 搜索查询
        fetch_full_page: bool,  # 是否获取完整页面内容
        max_results: int,  # 最大结果数量
        max_tokens: int,  # 每个来源的最大token数
        loop_count: int,  # 循环计数
    ) -> Dict[str, Any]:
        """
        使用高级混合搜索执行搜索
        
        参数:
            query (str): 搜索查询
            fetch_full_page (bool): 是否获取完整页面内容
            max_results (int): 最大结果数量
            max_tokens (int): 每个来源的最大token数
            loop_count (int): 循环计数，用于标识搜索轮次
            
        返回值:
            Dict[str, Any]: 高级混合搜索结果
            
        异常处理:
            捕获所有搜索引擎异常，记录通知信息
            
        实现原理:
            1. 按优先级尝试不同的搜索引擎：Tavily -> SerpApi -> DuckDuckGo
            2. 如果某个搜索引擎返回有效结果，立即返回
            3. 如果所有搜索引擎都失败，聚合所有可用的结果
            4. 记录搜索过程中的通知信息
        """
        notices: List[str] = []  # 初始化通知列表
        aggregated: List[Dict[str, Any]] = []  # 初始化聚合结果列表
        answer: str | None = None  # 初始化答案
        backend_used = "advanced"  # 初始化使用的后端名称

        if self.tavily_client:  # 如果Tavily客户端可用
            try:
                tavily_payload = self._search_tavily(  # 尝试Tavily搜索
                    query=query,
                    fetch_full_page=fetch_full_page,
                    max_results=max_results,
                    max_tokens=max_tokens,
                )
                if tavily_payload["results"]:  # 如果有结果
                    return tavily_payload  # 返回Tavily结果
                notices.append("⚠️ Tavily 未返回有效结果，尝试其他搜索源")  # 添加通知
            except Exception as exc:  # pragma: no cover - 第三方库异常
                notices.append(f"⚠️ Tavily 搜索失败：{exc}")  # 添加通知

        if self.serpapi_key and GoogleSearch is not None:  # 如果SerpApi可用
            try:
                serp_payload = self._search_serpapi(  # 尝试SerpApi搜索
                    query=query,
                    fetch_full_page=fetch_full_page,
                    max_results=max_results,
                    max_tokens=max_tokens,
                )
                if serp_payload["results"]:  # 如果有结果
                    serp_payload["notices"] = notices + serp_payload.get("notices", [])  # 合并通知
                    return serp_payload  # 返回SerpApi结果
                notices.append("⚠️ SerpApi 未返回有效结果，回退到通用搜索")  # 添加通知
            except Exception as exc:  # pragma: no cover - 第三方库异常
                notices.append(f"⚠️ SerpApi 搜索失败：{exc}")  # 添加通知

        try:
            ddg_payload = self._search_duckduckgo(  # 尝试DuckDuckGo搜索
                query=query,
                fetch_full_page=fetch_full_page,
                max_results=max_results,
                max_tokens=max_tokens,
            )
            aggregated.extend(ddg_payload["results"])  # 扩展聚合结果
            notices.extend(ddg_payload.get("notices", []))  # 扩展通知
            backend_used = ddg_payload.get("backend", backend_used)  # 更新使用的后端
        except Exception as exc:  # pragma: no cover - 通用兜底
            notices.append(f"⚠️ DuckDuckGo 搜索失败：{exc}")  # 添加通知

        return _structured_payload(  # 返回结构化载荷
            aggregated,  # 聚合结果
            backend=backend_used,  # 使用的后端
            answer=answer,  # 答案
            notices=notices,  # 通知
        )

    def _format_text_response(self, *, query: str, payload: Dict[str, Any]) -> str:
        """
        格式化文本响应
        
        参数:
            query (str): 搜索查询
            payload (Dict[str, Any]): 结构化搜索结果
            
        返回值:
            str: 格式化的文本响应
            
        异常处理:
            无
            
        实现原理:
            1. 从载荷中提取答案、通知、结果和后端信息
            2. 构建格式化的文本响应，包括搜索关键词、使用的搜索源、直接答案
            3. 格式化搜索结果，包括标题、内容和URL
            4. 添加通知信息
            5. 使用换行符连接所有行并返回
        """
        answer = payload.get("answer")  # 获取答案
        notices = payload.get("notices") or []  # 获取通知
        results = payload.get("results") or []  # 获取结果
        backend = payload.get("backend", self.backend)  # 获取后端

        lines = [f"🔍 搜索关键词：{query}", f"🧭 使用搜索源：{backend}"]  # 初始化行列表
        if answer:  # 如果有答案
            lines.append(f"💡 直接答案：{answer}")  # 添加答案行

        if results:  # 如果有结果
            lines.append("")  # 添加空行
            lines.append("📚 参考来源：")  # 添加标题行
            for idx, item in enumerate(results, start=1):  # 遍历结果
                title = item.get("title") or item.get("url", "")  # 获取标题
                lines.append(f"[{idx}] {title}")  # 添加标题行
                if item.get("content"):  # 如果有内容
                    lines.append(f"    {item['content']}")  # 添加内容行
                if item.get("url"):  # 如果有URL
                    lines.append(f"    来源: {item['url']}")  # 添加URL行
                lines.append("")  # 添加空行
        else:  # 如果没有结果
            lines.append("❌ 未找到相关搜索结果。")  # 添加无结果提示

        if notices:  # 如果有通知
            lines.append("⚠️ 注意事项：")  # 添加标题行
            for notice in notices:  # 遍历通知
                if notice:  # 如果通知不为空
                    lines.append(f"- {notice}")  # 添加通知行

        return "\n".join(line for line in lines if line is not None)  # 连接所有行并返回


# 便捷函数

def search(query: str, backend: str = "hybrid") -> str:
    """
    便捷搜索函数，使用默认混合模式
    
    参数:
        query (str): 搜索查询
        backend (str): 搜索引擎后端，默认为"hybrid"
        
    返回值:
        str: 搜索结果文本
        
    异常处理:
        无
        
    实现原理:
        创建SearchTool实例并执行搜索，返回文本结果
    """
    tool = SearchTool(backend=backend)  # 创建搜索工具实例
    return tool.run({"input": query, "backend": backend})  # type: ignore[return-value]  # 执行搜索


def search_tavily(query: str) -> str:
    """
    便捷Tavily搜索函数
    
    参数:
        query (str): 搜索查询
        
    返回值:
        str: Tavily搜索结果文本
        
    异常处理:
        无
        
    实现原理:
        创建SearchTool实例并使用Tavily后端执行搜索，返回文本结果
    """
    tool = SearchTool(backend="tavily")  # 创建搜索工具实例
    return tool.run({"input": query, "backend": "tavily"})  # type: ignore[return-value]  # 执行搜索


def search_serpapi(query: str) -> str:
    """
    便捷SerpApi搜索函数
    
    参数:
        query (str): 搜索查询
        
    返回值:
        str: SerpApi搜索结果文本
        
    异常处理:
        无
        
    实现原理:
        创建SearchTool实例并使用SerpApi后端执行搜索，返回文本结果
    """
    tool = SearchTool(backend="serpapi")  # 创建搜索工具实例
    return tool.run({"input": query, "backend": "serpapi"})  # type: ignore[return-value]  # 执行搜索


def search_hybrid(query: str) -> str:
    """
    便捷混合搜索函数
    
    参数:
        query (str): 搜索查询
        
    返回值:
        str: 混合搜索结果文本
        
    异常处理:
        无
        
    实现原理:
        创建SearchTool实例并使用混合后端执行搜索，返回文本结果
    """
    tool = SearchTool(backend="hybrid")  # 创建搜索工具实例
    return tool.run({"input": query, "backend": "hybrid"})  # type: ignore[return-value]  # 执行搜索


