"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了基于print的简单进度日志记录器,为系统提供基础的进度输出功能.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""



from azathoth.logger.base import Progress, ProgressLogger


class PrintProgressLogger(ProgressLogger):
    """
    基于print的简单进度日志记录器.
    
    该类实现了ProgressLogger接口,使用标准print函数输出进度信息。
    主要用于调试环境或不需要复杂进度显示的场景,提供最基础的进度反馈.
    
    Attributes :
        prefix: 进度输出的前缀文本,用于标识不同的进度任务
    """

    prefix: str

    def __init__(self, prefix: str):
        """
        创建新的print进度日志记录器.
        
        Args:
            prefix: 进度输出的前缀文本,用于区分不同的进度任务
        """
        self.prefix = prefix
        print(f"\n{self.prefix}", end="")  # noqa T201

    def __call__(self, update: Progress) -> None:
        """
        更新进度显示.
        
        每次调用时输出一个点号(.)来表示进度更新,形成简单的进度指示器.
        
        Args:
            update: 进度更新对象,包含当前进度信息(在此实现中未使用)
        """
        print(".", end="")  # noqa T201

    def dispose(self) -> None:
        """
        销毁进度日志记录器.
        
        在print实现中无需特殊清理操作,此方法为空实现.
        """
        pass

    def child(self, prefix: str, transient: bool = True) -> ProgressLogger:
        """
        创建子进度条.
        
        创建一个新的PrintProgressLogger实例作为子进度记录器.
        
        Args:
            prefix: 子进度条的前缀文本
            transient: 是否为临时进度条(在此实现中未使用)
            
        Returns :
            PrintProgressLogger: 新创建的子进度记录器实例
        """
        return PrintProgressLogger(prefix)

    def stop(self) -> None:
        """
        停止进度日志记录器.
        
        在print实现中无需特殊停止操作,此方法为空实现.
        """
        pass

    def force_refresh(self) -> None:
        """
        强制刷新显示.
        
        在print实现中无需特殊刷新操作,此方法为空实现.
        """
        pass

    def error(self, message: str) -> None:
        """
        记录错误消息.
        
        输出格式化的错误消息到标准输出.
        
        Args:
            message: 错误消息文本
        """
        print(f"\n{self.prefix}ERROR: {message}")  # noqa T201

    def warning(self, message: str) -> None:
        """
        记录警告消息.
        
        输出格式化的警告消息到标准输出.
        
        Args:
            message: 警告消息文本
        """
        print(f"\n{self.prefix}WARNING: {message}")  # noqa T201

    def info(self, message: str) -> None:
        """
        记录信息消息.
        
        输出格式化的信息消息到标准输出.
        
        Args:
            message: 信息消息文本
        """
        print(f"\n{self.prefix}INFO: {message}")  # noqa T201

    def success(self, message: str) -> None:
        """
        记录成功消息.
        
        输出格式化的成功消息到标准输出.
        
        Args:
            message: 成功消息文本
        """
        print(f"\n{self.prefix}SUCCESS: {message}")  # noqa T201
