"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了空进度日志记录器,为系统提供静默的进度处理选项.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""



from azathoth.logger.base import Progress, ProgressLogger


class NullProgressLogger(ProgressLogger):
    """
    空进度日志记录器,实现静默处理.
    
    该类实现了ProgressLogger接口,但所有方法都是空实现。
    主要用于不需要显示进度信息的场景,如后台处理、自动化脚本等,
    提供零开销的进度处理选项.
    
    Note:
        这是一个单例模式的实现,所有子进度记录器都返回自身实例.
    """

    def __call__(self, update: Progress) -> None:
        """
        更新进度显示.
        
        空实现,不执行任何操作,静默处理进度更新.
        
        Args:
            update: 进度更新对象(在此实现中忽略)
        """
        pass

    def dispose(self) -> None:
        """
        销毁进度日志记录器.
        
        空实现,无需清理任何资源.
        """
        pass

    def child(self, prefix: str, transient: bool = True) -> ProgressLogger:
        """
        创建子进度条.
        
        返回自身实例,实现单例模式。所有子进度记录器都指向同一个空实现.
        
        Args:
            prefix: 子进度条的前缀文本(在此实现中忽略)
            transient: 是否为临时进度条(在此实现中忽略)
            
        Returns:
            NullProgressLogger: 返回自身实例
        """
        return self

    def force_refresh(self) -> None:
        """
        强制刷新显示.
        
        空实现,无需刷新任何显示内容.
        """
        pass

    def stop(self) -> None:
        """
        停止进度日志记录器.
        
        空实现,无需停止任何操作.
        """
        pass

    def error(self, message: str) -> None:
        """
        记录错误消息.
        
        空实现,静默忽略所有错误消息.
        
        Args:
            message: 错误消息文本(在此实现中忽略)
        """
        pass

    def warning(self, message: str) -> None:
        """
        记录警告消息.
        
        空实现,静默忽略所有警告消息.
        
        Args:
            message: 警告消息文本(在此实现中忽略)
        """
        pass

    def info(self, message: str) -> None:
        """
        记录信息消息.
        
        空实现,静默忽略所有信息消息.
        
        Args:
            message: 信息消息文本(在此实现中忽略)
        """
        pass

    def success(self, message: str) -> None:
        """
        记录成功消息.
        
        空实现,静默忽略所有成功消息.
        
        Args:
            message: 成功消息文本(在此实现中忽略)
        """
        pass
