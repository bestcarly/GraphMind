"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义统一的错误处理函数类型别名, 便于在各流程与组件中传递标准化的错误回调.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from collections.abc import Callable

# 错误处理函数类型别名.
# 签名: (error, message, context) -> None
# - error: 异常对象, 无异常时可为None;
# - message: 错误消息文本, 可为None;
# - context: 额外上下文信息字典, 可为None.
ErrorHandlerFn = Callable[[BaseException | None, str | None, dict | None], None]
