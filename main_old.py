from typing import List, Dict, Any, Optional, Union, Tuple, AsyncGenerator, TypedDict, cast, Callable
import os
import json
import re
import asyncio
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_deepseek import ChatDeepSeek
from langchain_core.messages import AIMessage
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableSerializable
from prompts import letter_correction_prompt, ERROR_PATTERNS
from logger import setup_logger
from dotenv import load_dotenv

# 配置日志
logger = setup_logger(__name__)
# 加载 .env 文件
load_dotenv()  

class ModelConfig:
    """模型配置类，用于存储和管理LLM模型的配置参数"""
    api_key: str
    model_name: str
    base_url: str
    temperature: float
    max_tokens: Optional[int]
    request_timeout: int

    def __init__(
        self, 
        api_key: str, 
        model_name: str, 
        base_url: str, 
        temperature: float = 0.0, 
        max_tokens: Optional[int] = None, 
        request_timeout: int = 120
    ) -> None:
        """
        初始化模型配置
        
        Args:
            api_key: API密钥
            model_name: 模型名称
            base_url: API基础URL
            temperature: 温度参数，控制随机性，默认0.0
            max_tokens: 最大生成token数，默认None
            request_timeout: 请求超时时间(秒)，默认120
        """
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.request_timeout = request_timeout

    @classmethod
    def from_env(cls, model_type: str = "deepseek") -> "ModelConfig":
        """
        从环境变量加载模型配置

        Args:
            model_type: 模型类型，支持 "deepseek" 或 "openai"

        Returns:
            ModelConfig: 模型配置对象

        Raises:
            ValueError: 当环境变量未设置或模型类型不支持时抛出异常
        """
        if model_type.lower() == "deepseek":
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                raise ValueError("环境变量 DEEPSEEK_API_KEY 未设置")

            return cls(
                api_key=api_key,
                model_name="deepseek-chat",
                base_url="https://api.deepseek.com/v1",
                temperature=0.0,
                request_timeout=120
            )
        elif model_type.lower() == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("环境变量 OPENAI_API_KEY 未设置")

            return cls(
                api_key=api_key,
                model_name="gpt-4o",
                base_url="https://api.openai.com/v1",
                temperature=0.0,
                request_timeout=120
            )
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")

    @classmethod
    def from_config(cls, config_path: str = "config.json") -> "ModelConfig":
        """
        从JSON配置文件加载模型配置

        Args:
            config_path: 配置文件路径，默认为 "config.json"

        Returns:
            ModelConfig: 模型配置对象

        Raises:
            FileNotFoundError: 当配置文件不存在时抛出异常
            ValueError: 当配置文件格式错误或缺少必要字段时抛出异常
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件 {config_path} 不存在")

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            model_config = config.get('model', {})
            provider = model_config.get('provider', 'deepseek').lower()

            if provider not in model_config:
                raise ValueError(f"配置文件中缺少 {provider} 的配置信息")

            provider_config = model_config[provider]

            # 根据provider获取对应的API密钥
            if provider == "deepseek":
                api_key = os.getenv("DEEPSEEK_API_KEY")
                if not api_key:
                    raise ValueError("环境变量 DEEPSEEK_API_KEY 未设置")
            elif provider == "openai":
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError("环境变量 OPENAI_API_KEY 未设置")
            else:
                # 对于其他provider，使用OpenAI兼容格式
                logger.warning(f"使用未预定义的provider: {provider}，将采用OpenAI兼容格式")
                # 尝试从环境变量获取API密钥，格式为 {PROVIDER}_API_KEY
                api_key_env = f"{provider.upper()}_API_KEY"
                api_key = os.getenv(api_key_env)
                if not api_key:
                    # 如果没有特定的环境变量，尝试使用通用的API_KEY
                    api_key = os.getenv("API_KEY")
                    if not api_key:
                        raise ValueError(f"环境变量 {api_key_env} 或 API_KEY 未设置")
                    logger.info(f"使用通用环境变量 API_KEY 作为 {provider} 的密钥")

            return cls(
                api_key=api_key,
                model_name=provider_config.get('model_name'),
                base_url=provider_config.get('base_url'),
                temperature=provider_config.get('temperature', 0.0),
                max_tokens=provider_config.get('max_tokens'),
                request_timeout=provider_config.get('request_timeout', 120)
            )
        except json.JSONDecodeError as e:
            raise ValueError(f"配置文件格式错误: {e}")
        except KeyError as e:
            raise ValueError(f"配置文件缺少必要字段: {e}")

    def create_model(self) -> BaseChatModel:
        """
        根据配置创建对应的模型实例
        
        Returns:
            BaseChatModel: 大语言模型实例
        """
        if "deepseek" in self.model_name.lower():
            return ChatDeepSeek(
                model=self.model_name,
                api_key=self.api_key,
                base_url=self.base_url,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                request_timeout=self.request_timeout
            )
        else:
            return ChatOpenAI(
                model=self.model_name,
                api_key=self.api_key,
                base_url=self.base_url,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                request_timeout=self.request_timeout
            )

class ErrorPosition(TypedDict):
    """错误位置类型定义"""
    start: int
    end: int

class ErrorInfo(TypedDict):
    """错误信息类型定义"""
    错误文本: str
    错误位置: List[int]
    错误说明: str
    修改建议: str
    模糊匹配: Optional[bool]

class ErrorAnalysis(TypedDict):
    """错误分析类型定义"""
    语法错误: List[ErrorInfo]
    拼写错误: List[ErrorInfo]
    标点错误: List[ErrorInfo]
    用词错误: List[ErrorInfo]
    其他错误: List[ErrorInfo]

class ScoreInfo(TypedDict):
    """评分信息类型定义"""
    分数: str

class CorrectionResult(TypedDict):
    """批改结果类型定义"""
    评分: ScoreInfo
    错误分析: ErrorAnalysis
    亮点分析: Dict[str, List[str]]
    写作建议: str

class StreamResult(TypedDict):
    """流式结果类型定义"""
    status: str
    partial_result: Optional[Dict[str, Any]]
    result: Optional[CorrectionResult]
    error: Optional[str]

def log_llm_response(response: Dict[str, Any], log_type: str = "response") -> None:
    """
    将LLM的响应保存到日志文件中，并打印到主日志
    
    Args:
        response: LLM的响应数据
        log_type: 日志类型，用于文件名
    """
    try:
        # 确保日志目录存在
        log_dir = os.path.join(os.getcwd(), 'logs')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建日志文件名
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f'llm_{log_type}_{timestamp}.json')
        
        # 以美化格式写入日志
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(response, f, ensure_ascii=False, indent=2)
        
        # 打印响应体到主日志
        logger.info(f"LLM {log_type} 已保存到 {log_file}")
        logger.info(f"LLM 响应体: {json.dumps(response, ensure_ascii=False)}")
        
    except Exception as e:
        logger.error(f"保存LLM {log_type}失败: {str(e)}")


class BaseTask:
    """通用任务基类，用于构建提示模板"""
    
    def __init__(self, prompt: str, input_variables: List[str], format_instruction: str) -> None:
        """
        初始化任务
        
        Args:
            prompt: 提示模板字符串
            input_variables: 输入变量列表
            format_instruction: 格式说明
        """
        self.prompt_template = prompt
        self.input_variables = input_variables
        self.format_instruction = format_instruction

    def get_prompt(self) -> PromptTemplate:
        """
        构造 PromptTemplate 对象
        
        Returns:
            PromptTemplate: 构造好的提示模板
        """
        return PromptTemplate(
            template=self.prompt_template,
            input_variables=self.input_variables,
            partial_variables={"format_instructions": self.format_instruction}
        )
    
class TaskHandler:
    """任务处理器，负责执行LLM调用和结果处理"""
    
    def __init__(self, model: BaseChatModel, parser: JsonOutputParser) -> None:
        """
        初始化任务处理器
        
        Args:
            model: 大语言模型实例
            parser: JSON输出解析器
        """
        self.model = model
        self.parser = parser
        self.validator = ErrorAnalysisValidator()

    def process_task(self, task: BaseTask, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        通用任务处理方法
        
        Args:
            task: 任务对象
            inputs: 输入数据的字典
            
        Returns:
            Dict[str, Any]: 任务处理结果
            
        Raises:
            Exception: 任务处理失败时抛出异常
        """
        prompt = task.get_prompt()
        chain: RunnableSerializable = prompt | self.model | self.parser
        
        # 记录处理开始
        logger.info(f"开始处理任务: {task.__class__.__name__}")
        if 'essay' in inputs:
            logger.info(f"作文长度: {len(inputs['essay'])} 字符")
        
        try:
            # 执行LLM调用
            result = chain.invoke(inputs)
            
            # 记录原始结果
            logger.info("LLM调用成功")
            
            # 如果有essay输入，进行错误位置验证
            if 'essay' in inputs:
                result = self.validator.validate_error_positions(inputs['essay'], result)
                
            return result
        except Exception as e:
            logger.error(f"任务处理失败: {str(e)}")
            raise
    
    async def process_task_async(self, task: BaseTask, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        异步处理任务方法
        
        Args:
            task: 任务对象
            inputs: 输入数据的字典
            
        Returns:
            Dict[str, Any]: 任务处理结果
            
        Raises:
            Exception: 任务处理失败时抛出异常
        """
        prompt = task.get_prompt()
        chain: RunnableSerializable = prompt | self.model | self.parser
        
        # 记录处理开始
        logger.info(f"开始异步处理任务: {task.__class__.__name__}")
        if 'essay' in inputs:
            logger.info(f"作文长度: {len(inputs['essay'])} 字符")
        
        try:
            # 执行LLM调用
            result = await chain.ainvoke(inputs)
            
            # 记录原始结果
            logger.info("异步LLM调用成功")
            
            # 如果有essay输入，进行错误位置验证
            if 'essay' in inputs:
                result = self.validator.validate_error_positions(inputs['essay'], result)
                
            return result
        except Exception as e:
            logger.error(f"异步任务处理失败: {str(e)}")
            raise

    def _is_balanced_json(self, text: str) -> bool:
        """
        检查JSON文本是否平衡（括号、引号等匹配）
        
        Args:
            text: 要检查的JSON文本
            
        Returns:
            bool: 如果JSON文本平衡则返回True，否则返回False
        """
        # 检查括号是否平衡
        stack = []
        in_string = False
        escape_next = False
        
        for char in text:
            if escape_next:
                escape_next = False
                continue
                
            if char == '\\':
                escape_next = True
                continue
                
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
                
            if not in_string:
                if char in '{[(':
                    stack.append(char)
                elif char in '}])':
                    if not stack:
                        return False
                    
                    top = stack.pop()
                    if (char == '}' and top != '{') or (char == ']' and top != '[') or (char == ')' and top != '('):
                        return False
        
        # 如果栈为空且不在字符串中，则JSON平衡
        return len(stack) == 0 and not in_string
    

# 初始化模型配置和模型
# 优先尝试从config.json加载配置，如果失败则使用环境变量

try:
    model_config = ModelConfig.from_config("config.json")
    logger.info("从config.json加载模型配置成功")
except (FileNotFoundError, ValueError) as e:
    logger.warning(f"从config.json加载配置失败: {e}, 尝试从环境变量加载")
    
    # 回退到环境变量加载，默认使用deepseek
    model_config = ModelConfig.from_env("deepseek")
    logger.info("从环境变量加载模型配置成功")

model = model_config.create_model()
logger.info(f"使用模型: {model_config.model_name}")
parser = JsonOutputParser()
task_handler = TaskHandler(model, parser)

# 具体任务定义
task_letter = BaseTask(
    prompt=letter_correction_prompt,
    input_variables=["essay"],
    format_instruction="""
输出格式为如下 json 格式，请确保包含所有必需字段：
{
"评分": {"分数": "xx"},
"错误分析": {...},
"亮点分析": {...},
"写作建议": "xxxxxxxx"
}
"""
)


# 任务处理函数
def handler_letter_correct(essay: str) -> CorrectionResult:
    """
    处理书信作文批改任务
    
    Args:
        essay: 待批改文章
        
    Returns:
        CorrectionResult: 批改结果，包含评分、错误分析、亮点分析和写作建议
    """
    logger.info(f"收到作文批改请求，作文长度: {len(essay)} 字符")
    result = task_handler.process_task(task_letter, {"essay": essay})
    
    # 直接打印完整响应到主日志
    logger.info(f"作文批改完成，结果: {json.dumps(result, ensure_ascii=False)}")
    
    return cast(CorrectionResult, result)

# 异步任务处理函数
async def handler_letter_correct_async(essay: str) -> CorrectionResult:
    """
    异步处理书信作文批改任务
    
    Args:
        essay: 待批改文章
        
    Returns:
        CorrectionResult: 批改结果，包含评分、错误分析、亮点分析和写作建议
    """
    logger.info(f"收到异步作文批改请求，作文长度: {len(essay)} 字符")
    result = await task_handler.process_task_async(task_letter, {"essay": essay})
    
    # 直接打印完整响应到主日志
    logger.info(f"异步作文批改完成，结果: {json.dumps(result, ensure_ascii=False)}")
    
    return cast(CorrectionResult, result)

# 流式处理函数
async def handler_letter_correct_stream(essay: str) -> AsyncGenerator[StreamResult, None]:
    """
    流式处理书信作文批改任务
    
    Args:
        essay: 待批改文章
        
    Yields:
        StreamResult: 流式处理的部分或完整结果
    """
    logger.info(f"收到流式作文批改请求，作文长度: {len(essay)} 字符")
    
    async for part_result in task_handler.stream_task(task_letter, {"essay": essay}):
        yield part_result
    
    logger.info("流式作文批改完成")
