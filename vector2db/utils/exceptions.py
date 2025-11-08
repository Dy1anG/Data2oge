# 异常定义模块
# 自定义异常类型，便于全局异常处理
# TODO: 定义常见的入库、分析、配置等异常 

class VectorProcessError(Exception):
    """矢量数据处理通用异常"""
    pass

class FileValidationError(VectorProcessError):
    """文件验证异常"""
    pass

class FileAnalyzeError(VectorProcessError):
    """文件分析异常"""
    pass 