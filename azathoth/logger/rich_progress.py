"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了基于Rich库的富文本进度日志记录器,为CLI提供美观的进度显示和日志输出.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""



# Print iterations progress
import asyncio

from rich.console import Console, Group
from rich.live import Live
from rich.progress import Progress, TaskID, TimeElapsedColumn
from rich.spinner import Spinner
from rich.tree import Tree

from azathoth.logger.base import ProgressLogger
from azathoth.logger.progress import Progress as GRProgress


# https://stackoverflow.com/a/34325723
class RichProgressLogger(ProgressLogger):
    """
    基于Rich库的富文本进度日志记录器.
    
    该类为CLI提供美观的进度显示功能,包括:
    - 彩色进度条显示
    - 实时更新和刷新
    - 树形结构显示
    - 错误、警告、成功消息的彩色输出
    - 支持子进度条嵌套
    """

    _console: Console
    """Rich控制台对象,用于输出显示."""
    
    _group: Group
    """Rich组对象,用于组织显示内容."""
    
    _tree: Tree
    """Rich树对象,用于显示层级结构."""
    
    _live: Live
    """Rich实时显示对象,用于动态更新."""
    
    _task: TaskID | None = None
    """当前进度任务ID."""
    
    _prefix: str
    """进度条前缀文本."""
    
    _transient: bool
    """是否为临时进度条(完成后自动隐藏)."""
    
    _disposing: bool = False
    """是否正在销毁中."""
    
    _progressbar: Progress
    """Rich进度条对象."""
    
    _last_refresh: float = 0
    """上次刷新时间戳,用于防抖刷新."""

    def dispose(self) -> None:
        """
        销毁进度日志记录器.
        
        停止实时显示并清理资源.
        """
        self._disposing = True
        self._live.stop()

    @property
    def console(self) -> Console:
        """获取Rich控制台对象."""
        return self._console

    @property
    def group(self) -> Group:
        """获取Rich组对象."""
        return self._group

    @property
    def tree(self) -> Tree:
        """获取Rich树对象."""
        return self._tree

    @property
    def live(self) -> Live:
        """获取Rich实时显示对象."""
        return self._live

    def __init__(
        self,
        prefix: str,
        parent: "RichProgressLogger | None" = None,
        transient: bool = True,
    ) -> None:
        """
        创建新的富文本进度日志记录器.
        
        Parameters
        ----------
        prefix : str
            进度条的前缀文本
        parent : RichProgressLogger | None
            父级进度记录器,用于创建嵌套结构
        transient : bool
            是否为临时进度条,完成后自动隐藏
        """
        self._prefix = prefix

        if parent is None:
            # 创建根级进度记录器
            console = Console()
            group = Group(Spinner("dots", prefix), fit=True)
            tree = Tree(group)
            live = Live(
                tree, console=console, refresh_per_second=1, vertical_overflow="crop"
            )
            live.start()

            self._console = console
            self._group = group
            self._tree = tree
            self._live = live
            self._transient = False
        else:
            # 创建子级进度记录器
            self._console = parent.console
            self._group = parent.group
            progress_columns = [*Progress.get_default_columns(), TimeElapsedColumn()]
            self._progressbar = Progress(
                *progress_columns, console=self._console, transient=transient
            )

            tree = Tree(prefix)
            tree.add(self._progressbar)
            tree.hide_root = True

            if parent is not None:
                parent_tree = parent.tree
                parent_tree.hide_root = False
                parent_tree.add(tree)

            self._tree = tree
            self._live = parent.live
            self._transient = transient

        self.refresh()

    def refresh(self) -> None:
        """
        执行防抖刷新.
        
        限制刷新频率,避免过于频繁的更新影响性能.
        """
        now = asyncio.get_event_loop().time()
        duration = now - self._last_refresh
        if duration > 0.1:  # 100ms防抖
            self._last_refresh = now
            self.force_refresh()

    def force_refresh(self) -> None:
        """强制刷新显示."""
        self.live.refresh()

    def stop(self) -> None:
        """停止进度日志记录器."""
        self._live.stop()

    def child(self, prefix: str, transient: bool = True) -> ProgressLogger:
        """
        创建子进度条.
        
        Parameters
        ----------
        prefix : str
            子进度条的前缀文本
        transient : bool
            是否为临时进度条
            
        Returns
        -------
        ProgressLogger
            子进度日志记录器
        """
        return RichProgressLogger(parent=self, prefix=prefix, transient=transient)

    def error(self, message: str) -> None:
        """
        记录错误消息.
        
        Parameters
        ----------
        message : str
            错误消息文本
        """
        self._console.print(f"❌ [red]{message}[/red]")

    def warning(self, message: str) -> None:
        """
        记录警告消息.
        
        Parameters
        ----------
        message : str
            警告消息文本
        """
        self._console.print(f"⚠️ [yellow]{message}[/yellow]")

    def success(self, message: str) -> None:
        """
        记录成功消息.
        
        Parameters
        ----------
        message : str
            成功消息文本
        """
        self._console.print(f"🚀 [green]{message}[/green]")

    def info(self, message: str) -> None:
        """
        记录信息消息.
        
        Parameters
        ----------
        message : str
            信息消息文本
        """
        self._console.print(message)

    def __call__(self, progress_update: GRProgress) -> None:
        """
        更新进度显示.
        
        Parameters
        ----------
        progress_update : GRProgress
            进度更新对象,包含完成状态和描述信息
        """
        if self._disposing:
            return
        progressbar = self._progressbar

        # 创建进度任务,如果不存在
        if self._task is None:
            self._task = progressbar.add_task(self._prefix)

        # 构建进度描述
        progress_description = ""
        if progress_update.description is not None:
            progress_description = f" - {progress_update.description}"

        # 更新进度条
        completed = progress_update.completed_items or progress_update.percent
        total = progress_update.total_items or 1
        progressbar.update(
            self._task,
            completed=completed,
            total=total,
            description=f"{self._prefix}{progress_description}",
        )
        
        # 如果是临时进度条且已完成,则隐藏
        if completed == total and self._transient:
            progressbar.update(self._task, visible=False)

        self.refresh()
