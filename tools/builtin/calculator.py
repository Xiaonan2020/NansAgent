"""计算器工具"""
# 导入AST（抽象语法树）模块，用于解析和计算数学表达式
import ast
# 导入operator模块，提供Python内置操作符的函数实现
import operator
# 导入math模块，提供数学函数和常量
import math
# 导入类型提示模块，用于类型注解
from typing import Dict, Any

# 导入基类Tool，CalculatorTool将继承自这个基类
from ..base import Tool

class CalculatorTool(Tool):
    """Python计算器工具"""
    
    # 支持的操作符字典：将AST操作符类型映射到对应的Python函数
    # 实现原理：通过AST解析表达式，将操作符节点映射到实际的数学运算函数
    OPERATORS = {
        # 加法操作符：AST的Add类型映射到operator.add函数
        ast.Add: operator.add,
        # 减法操作符：AST的Sub类型映射到operator.sub函数
        ast.Sub: operator.sub,
        # 乘法操作符：AST的Mult类型映射到operator.mul函数
        ast.Mult: operator.mul,
        # 除法操作符：AST的Div类型映射到operator.truediv函数（真除法）
        ast.Div: operator.truediv,
        # 幂运算操作符：AST的Pow类型映射到operator.pow函数
        ast.Pow: operator.pow,
        # 按位异或操作符：AST的BitXor类型映射到operator.xor函数
        ast.BitXor: operator.xor,
        # 一元负号操作符：AST的USub类型映射到operator.neg函数（取负）
        ast.USub: operator.neg,
    }
    
    # 支持的函数字典：将字符串函数名映射到实际的Python函数
    # 实现原理：通过函数名查找对应的实现函数，支持常见数学函数和常量
    FUNCTIONS = {
        # 绝对值函数：返回数字的绝对值
        'abs': abs,
        # 四舍五入函数：对数字进行四舍五入
        'round': round,
        # 最大值函数：返回多个参数中的最大值
        'max': max,
        # 最小值函数：返回多个参数中的最小值
        'min': min,
        # 求和函数：计算所有参数的总和
        'sum': sum,
        # 平方根函数：计算非负数的平方根，参数必须为非负数，否则会抛出ValueError
        'sqrt': math.sqrt,
        # 正弦函数：计算弧度角的正弦值，参数为弧度制
        'sin': math.sin,
        # 余弦函数：计算弧度角的余弦值，参数为弧度制
        'cos': math.cos,
        # 正切函数：计算弧度角的正切值，参数为弧度制，当角度为π/2的奇数倍时会抛出ValueError
        'tan': math.tan,
        # 对数函数：计算自然对数（以e为底），参数必须为正数，否则会抛出ValueError
        'log': math.log,
        # 指数函数：计算e的x次方，其中e是自然对数的底数
        'exp': math.exp,
        # 圆周率常量：π的近似值，约等于3.141592653589793
        'pi': math.pi,
        # 自然常数e：自然对数的底数，约等于2.718281828459045
        'e': math.e,
    }
    
    def __init__(self):
        """
        初始化计算器工具
        实现原理：调用父类Tool的初始化方法，设置工具名称和描述
        """
        # 调用父类Tool的初始化方法，传递工具名称和描述
        super().__init__(
            # 工具名称：用于标识和调用此工具的唯一标识符
            name="python_calculator",
            # 工具描述：说明工具的功能和使用示例
            description="执行数学计算。支持基本运算、数学函数等。例如：2+3*4, sqrt(16), sin(pi/2)等。"
        )
    
    def run(self, parameters: Dict[str, Any]) -> str:
        """
        执行计算
        实现原理：解析数学表达式，通过AST解析并递归计算结果
        
        Args:
            parameters: 包含input参数的字典，类型为Dict[str, Any]
                      - input: 要计算的数学表达式字符串
                      - expression: 可选的参数名，与input功能相同
        
        Returns:
            str: 计算结果的字符串表示，如果出错则返回错误信息
        """
        # 支持两种参数格式：input 和 expression
        # 使用get方法获取参数，如果第一个不存在则尝试第二个，默认值为空字符串
        expression = parameters.get("input", "") or parameters.get("expression", "")
        # 检查表达式是否为空，如果为空则返回错误信息
        if not expression:
            return "错误：计算表达式不能为空"

        # 打印正在计算的表达式，使用emoji增强用户体验
        print(f"🧮 正在计算: {expression}")

        try:
            # 使用AST模块解析表达式，mode='eval'表示解析为表达式而非完整语句
            # 实现原理：将字符串表达式转换为抽象语法树，便于安全地执行计算
            node = ast.parse(expression, mode='eval')
            # 递归计算AST节点的值，从根节点的body开始
            result = self._eval_node(node.body)
            # 将计算结果转换为字符串
            result_str = str(result)
            # 打印计算结果，使用emoji增强用户体验
            print(f"✅ 计算结果: {result_str}")
            # 返回计算结果的字符串表示
            return result_str
        except Exception as e:
            # 捕获所有可能的异常，包括语法错误、数学错误等
            # 构造错误信息，包含具体的异常描述
            error_msg = f"计算失败: {str(e)}"
            # 打印错误信息，使用emoji增强用户体验
            print(f"❌ {error_msg}")
            # 返回错误信息
            return error_msg
    
    def _eval_node(self, node):
        """
        递归计算AST节点
        实现原理：根据节点类型选择相应的计算方法，递归处理复杂表达式
        
        Args:
            node: AST节点，可以是常量、操作符、函数调用等
        
        Returns:
            计算结果，类型可能是int、float等
        
        Raises:
            ValueError: 当遇到不支持的函数、变量或表达式类型时抛出
        """
        # 处理常量节点（Python 3.8+版本使用ast.Constant）
        # 实现原理：直接返回常量值
        if isinstance(node, ast.Constant):  # Python 3.8+
            return node.value
        # 处理数字节点（Python < 3.8版本使用ast.Num）
        # 实现原理：直接返回数字值
        elif isinstance(node, ast.Num):  # Python < 3.8
            return node.n
        # 处理二元操作节点（如加减乘除等）
        # 实现原理：递归计算左右操作数，然后应用对应的操作符函数
        elif isinstance(node, ast.BinOp):
            # 从OPERATORS字典中获取对应的操作函数，递归计算左右操作数并应用操作
            return self.OPERATORS[type(node.op)](
                self._eval_node(node.left),   # 递归计算左操作数
                self._eval_node(node.right)   # 递归计算右操作数
            )
        # 处理一元操作节点（如负号等）
        # 实现原理：递归计算操作数，然后应用对应的一元操作符函数
        elif isinstance(node, ast.UnaryOp):
            # 从OPERATORS字典中获取对应的一元操作函数，递归计算操作数并应用操作
            return self.OPERATORS[type(node.op)](self._eval_node(node.operand))
        # 处理函数调用节点
        # 实现原理：检查函数名是否在支持列表中，递归计算所有参数，然后调用对应函数
        elif isinstance(node, ast.Call):
            # 获取函数名
            func_name = node.func.id
            # 检查函数是否在支持的函数列表中
            if func_name in self.FUNCTIONS:
                # 递归计算所有参数的值
                args = [self._eval_node(arg) for arg in node.args]
                # 调用对应的函数并传入计算好的参数
                return self.FUNCTIONS[func_name](*args)
            else:
                # 如果函数不在支持列表中，抛出ValueError异常
                raise ValueError(f"不支持的函数: {func_name}")
        # 处理名称节点（如变量、常量等）
        # 实现原理：检查名称是否在支持的常量列表中，返回对应的值
        elif isinstance(node, ast.Name):
            # 检查名称是否在支持的函数/常量列表中
            if node.id in self.FUNCTIONS:
                # 返回对应的常量值（如pi、e等）
                return self.FUNCTIONS[node.id]
            else:
                # 如果名称不在支持列表中，抛出ValueError异常
                raise ValueError(f"未定义的变量: {node.id}")
        else:
            # 如果遇到不支持的表达式类型，抛出ValueError异常
            raise ValueError(f"不支持的表达式类型: {type(node)}")
    
    def get_parameters(self):
        """
        获取工具参数定义
        实现原理：定义工具所需的输入参数，包括名称、类型、描述和是否必需
        
        Returns:
            List[ToolParameter]: 工具参数定义列表
        """
        # 导入ToolParameter类用于定义工具参数
        from ..base import ToolParameter
        # 返回参数定义列表
        return [
            ToolParameter(
                # 参数名称：用于标识参数
                name="input",
                # 参数类型：字符串类型
                type="string",
                # 参数描述：说明参数的用途和格式
                description="要计算的数学表达式，支持基本运算和数学函数",
                # 是否必需：设置为True表示此参数必须提供
                required=True
            )
        ]

# 便捷函数：提供简化的接口，无需显式创建CalculatorTool实例
def calculate(expression: str) -> str:
    """
    执行数学计算
    实现原理：创建CalculatorTool实例并调用其run方法
    
    Args:
        expression: 数学表达式字符串，类型为str
                   支持基本运算、数学函数和常量，如"2+3*4"、"sqrt(16)"、"sin(pi/2)"等
    
    Returns:
        str: 计算结果的字符串表示，如果出错则返回错误信息
    
    Raises:
        无显式异常抛出，所有异常被内部处理并转换为错误信息字符串
    """
    # 创建CalculatorTool实例
    tool = CalculatorTool()
    # 调用run方法执行计算，传入包含表达式的字典
    return tool.run({"input": expression})