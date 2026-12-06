

"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块是Azathoth CLI系统的主入口点,提供命令行界面的参数解析和用户交互功能。

作者: yanguangshun
最后修改时间: 2025-06-22
"""

import os
import re
from collections.abc import Callable
from pathlib import Path

import typer

from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.enums import IndexingMethod, SearchMethod
from azathoth.logger.types import LoggerType
from azathoth.prompt_tune.defaults import LIMIT, MAX_TOKEN_COUNT, N_SUBSET_MAX, K
from azathoth.prompt_tune.types import DocSelectionType

INVALID_METHOD_ERROR = "无效方法"

app = typer.Typer(
    help="Azathoth: 关于关系图谱的信息分析系统",
    no_args_is_help=True,
)


def path_autocomplete(
    file_okay: bool = True,
    dir_okay: bool = True,
    readable: bool = True,
    writable: bool = False,
    match_wildcard: str | None = None,
) -> Callable[[str], list[str]]:
    """自动完成文件和目录路径."""

    def wildcard_match(string: str, pattern: str) -> bool:
        regex = re.escape(pattern).replace(r"\?", ".").replace(r"\*", ".*")
        return re.fullmatch(regex, string) is not None

    from pathlib import Path

    def completer(incomplete: str) -> list[str]:
        # 列出当前目录中的项目作为Path对象
        items = Path().iterdir()
        completions = []

        for item in items:
            # 根据文件/目录属性过滤
            if not file_okay and item.is_file():
                continue
            if not dir_okay and item.is_dir():
                continue
            if readable and not os.access(item, os.R_OK):
                continue
            if writable and not os.access(item, os.W_OK):
                continue

            # 附上匹配项的名称
            completions.append(item.name)

        # 如果需要,应用通配符匹配
        if match_wildcard:
            completions = filter(
                lambda i: wildcard_match(i, match_wildcard)
                if match_wildcard
                else False,
                completions,
            )

        # 返回与给定不完整字符串开头的补全
        return [i for i in completions if i.startswith(incomplete)]

    return completer


CONFIG_AUTOCOMPLETE = path_autocomplete(
    file_okay=True,
    dir_okay=False,
    match_wildcard="*.yaml",
    readable=True,
)

ROOT_AUTOCOMPLETE = path_autocomplete(
    file_okay=False,
    dir_okay=True,
    writable=True,
    match_wildcard="*",
)


@app.command("init")
def _initialize_cli(
    root: Path = typer.Option(
        Path(),
        "--root",
        "-r",
        help="项目根目录.",
        dir_okay=True,
        writable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="强制初始化,即使项目已存在.",
    ),
) -> None:
    """生成默认配置文件."""
    from azathoth.cli.initialize import initialize_project_at

    initialize_project_at(path=root, force=force)


@app.command("index")
def _index_cli(
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="用于配置的设置文件.",
        exists=True,
        file_okay=True,
        readable=True,
        autocompletion=CONFIG_AUTOCOMPLETE,
    ),
    root: Path = typer.Option(
        Path(),
        "--root",
        "-r",
        help="项目根目录.",
        exists=True,
        dir_okay=True,
        writable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    method: IndexingMethod = typer.Option(
        IndexingMethod.Standard.value,
        "--method",
        "-m",
        help="用于索引的方法. Standard | Fast 两种索引方法",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="运行索引管道时使用详细的日志记录",
    ),
    memprofile: bool = typer.Option(
        False,
        "--memprofile",
        help="运行索引管道时使用内存分析",
    ),
    logger: LoggerType = typer.Option(
        LoggerType.RICH.value,
        "--logger",
        help="用于进度日志记录的进度记录器.RICH | PRINT | NONE 三种日志类型",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help=(
            "运行索引管道时,不执行任何步骤 "
            "以检查和验证配置."
        ),
    ),
    cache: bool = typer.Option(
        True,
        "--cache/--no-cache",
        help="使用LLM缓存.",
    ),
    skip_validation: bool = typer.Option(
        False,
        "--skip-validation",
        help="跳过任何预飞行验证. 当不执行任何LLM步骤时, 很有用.",
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help=(
            "索引管道输出目录. "
            "覆盖配置文件中的output.base_dir."
        ),
        dir_okay=True,
        writable=True,
        resolve_path=True,
    ),
) -> None:
    """构建关系图谱索引."""
    from azathoth.cli.index import index_cli

    index_cli(
        root_dir=root,
        verbose=verbose,
        memprofile=memprofile,
        cache=cache,
        logger=LoggerType(logger),
        config_filepath=config,
        dry_run=dry_run,
        skip_validation=skip_validation,
        output_dir=output,
        method=method,
    )


@app.command("update")
def _update_cli(
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="用于配置的设置文件.",
        exists=True,
        file_okay=True,
        readable=True,
        autocompletion=CONFIG_AUTOCOMPLETE,
    ),
    root: Path = typer.Option(
        Path(),
        "--root",
        "-r",
        help="项目根目录.",
        exists=True,
        dir_okay=True,
        writable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    method: IndexingMethod = typer.Option(
        IndexingMethod.Standard.value,
        "--method",
        "-m",
        help="用于索引的方法. Standard | Fast 两种索引方法",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="运行索引管道时使用详细的日志记录",
    ),
    memprofile: bool = typer.Option(
        False,
        "--memprofile",
        help="运行索引管道时使用内存分析",
    ),
    logger: LoggerType = typer.Option(
        LoggerType.RICH.value,
        "--logger",
        help="用于进度日志记录的进度记录器.RICH | PRINT | NONE 三种日志类型",
    ),
    cache: bool = typer.Option(
        True,
        "--cache/--no-cache",
        help="使用LLM缓存.",
    ),
    skip_validation: bool = typer.Option(
        False,
        "--skip-validation",
        help="跳过任何预飞行验证. 当不执行任何LLM步骤时, 很有用.",
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help=(
            "索引管道输出目录. "
            "覆盖配置文件中的output.base_dir."
        ),
        dir_okay=True,
        writable=True,
        resolve_path=True,
    ),
) -> None:
    """
    更新现有关系图谱索引.

    应用默认输出配置(如果未由config提供),将新索引保存到本地文件系统中的`update_output`文件夹.
    """
    from azathoth.cli.index import update_cli

    update_cli(
        root_dir=root,
        verbose=verbose,
        memprofile=memprofile,
        cache=cache,
        logger=LoggerType(logger),
        config_filepath=config,
        skip_validation=skip_validation,
        output_dir=output,
        method=method,
    )


@app.command("prompt-tune")
def _prompt_tune_cli(
    root: Path = typer.Option(
        Path(),
        "--root",
        "-r",
        help="项目根目录.",
        exists=True,
        dir_okay=True,
        writable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="用于配置的设置文件.",
        exists=True,
        file_okay=True,
        readable=True,
        autocompletion=CONFIG_AUTOCOMPLETE,
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="运行提示调优管道时使用详细的日志记录",
    ),
    logger: LoggerType = typer.Option(
        LoggerType.RICH.value,
        "--logger",
        help="用于进度日志记录的进度记录器.RICH | PRINT | NONE 三种日志类型",
    ),
    domain: str | None = typer.Option(
        None,
        "--domain",
        help=(
            "输入数据相关的域. "
            "例如 '空间科学', '微生物学', '环境新闻'. "
            "如果未定义,将根据输入数据推断域."
        ),
    ),
    selection_method: DocSelectionType = typer.Option(
        DocSelectionType.RANDOM.value,
        "--selection-method",
        help="文本块选择方法.",
    ),
    n_subset_max: int = typer.Option(
        N_SUBSET_MAX,
        "--n-subset-max",
        help="当 --selection-method=auto 时,嵌入的文本块数量.",
    ),
    k: int = typer.Option(
        K,
        "--k",
        help="当 --selection-method=auto 时,从每个质心选择的文档的最大数量.",
    ),
    limit: int = typer.Option(
        LIMIT,
        "--limit",
        help="当 --selection-method={random,top} 时,加载的文档数量.",
    ),
    max_tokens: int = typer.Option(
        MAX_TOKEN_COUNT,
        "--max-tokens",
        help="提示生成的最大令牌数.",
    ),
    min_examples_required: int = typer.Option(
        2,
        "--min-examples-required",
        help="在实体提取提示中生成/包含的最小示例数.",
    ),
    chunk_size: int = typer.Option(
        azathoth_config_defaults.chunks.size,
        "--chunk-size",
        help="每个示例文本块的大小. 覆盖配置文件中的chunks.size.",
    ),
    overlap: int = typer.Option(
        azathoth_config_defaults.chunks.overlap,
        "--overlap",
        help="文档分块的overlap大小. 覆盖配置文件中的chunks.overlap.",
    ),
    language: str | None = typer.Option(
        None,
        "--language",
        help="azathoth提示中用于输入和输出的主要语言.",
    ),
    discover_entity_types: bool = typer.Option(
        True,
        "--discover-entity-types/--no-discover-entity-types",
        help="发现和提取未指定的实体类型.",
    ),
    output: Path = typer.Option(
        Path("prompt-tune"),
        "--output",
        "-o",
        help="保存提示的目录,相对于项目根目录.",
        dir_okay=True,
        writable=True,
        resolve_path=True,
    ),
) -> None:
    """使用您自己的数据(即自动模板)生成自定义azathoth提示."""
    import asyncio

    from azathoth.cli.prompt_tune import prompt_tune

    loop = asyncio.get_event_loop()
    loop.run_until_complete(
        prompt_tune(
            root=root,
            config=config,
            domain=domain,
            verbose=verbose,
            logger=logger,
            selection_method=selection_method,
            limit=limit,
            max_tokens=max_tokens,
            chunk_size=chunk_size,
            overlap=overlap,
            language=language,
            discover_entity_types=discover_entity_types,
            output=output,
            n_subset_max=n_subset_max,
            k=k,
            min_examples_required=min_examples_required,
        )
    )


@app.command("query")
def _query_cli(
    method: SearchMethod = typer.Option(
        ...,
        "--method",
        "-m",
        help="用于查询的算法.",
    ),
    query: str = typer.Option(
        ...,
        "--query",
        "-q",
        help="要执行的查询.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="用于配置的设置文件.",
        exists=True,
        file_okay=True,
        readable=True,
        autocompletion=CONFIG_AUTOCOMPLETE,
    ),
    data: Path | None = typer.Option(
        None,
        "--data",
        "-d",
        help="索引输出目录(包含parquet文件).",
        exists=True,
        dir_okay=True,
        readable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    root: Path = typer.Option(
        Path(),
        "--root",
        "-r",
        help="项目根目录.",
        exists=True,
        dir_okay=True,
        writable=True,
        resolve_path=True,
        autocompletion=ROOT_AUTOCOMPLETE,
    ),
    community_level: int = typer.Option(
        2,
        "--community-level",
        help=(
            "从加载社区报告的Leiden层次结构级别. "
            "更高的值表示更小的社区."
        ),
    ),
    dynamic_community_selection: bool = typer.Option(
        False,
        "--dynamic-community-selection/--no-dynamic-selection",
        help="使用全局搜索和动态社区选择.",
    ),
    response_type: str = typer.Option(
        "Multiple Paragraphs",
        "--response-type",
        help=(
            "Free-form description of the desired response format "
            "(e.g. 'Single Sentence', 'List of 3-7 Points', etc.)."
        ),
    ),
    streaming: bool = typer.Option(
        False,
        "--streaming/--no-streaming",
        help="Print the response in a streaming manner.",
    ),
) -> None:
    """Query a knowledge graph index."""
    # 尝试使用新的核心管理器架构进行查询
    try:
        from azathoth.cli.query import search_with_core_cli
        
        # 将SearchMethod转换为字符串
        method_str = method.value.lower()
        
        # 使用新的核心管理器架构
        response, context_data = search_with_core_cli(
            root_dir=root,
            query=query,
            method=method_str,
            config_filepath=config,
            data_dir=data,
            community_level=community_level,
            dynamic_community_selection=dynamic_community_selection,
            response_type=response_type,
            streaming=streaming,
            verbose=True,
        )
        
        # 显示查询结果
        print(f"\n🎯 查询响应:")
        if isinstance(response, str):
            print(response)
        else:
            print(f"响应类型: {type(response)}")
            
    except ImportError as e:
        # 如果核心管理器不可用，回退到旧版本
        print(f"⚠️  核心管理器不可用，使用传统方式: {e}")
        from azathoth.cli.query2 import (
            run_basic_search,
            run_drift_search, 
            run_global_search,
            run_local_search,
        )

        match method:
            case SearchMethod.LOCAL:
                run_local_search(
                    config_filepath=config,
                    data_dir=data,
                    root_dir=root,
                    community_level=community_level,
                    response_type=response_type,
                    streaming=streaming,
                    query=query,
                )
            case SearchMethod.GLOBAL:
                run_global_search(
                    config_filepath=config,
                    data_dir=data,
                    root_dir=root,
                    community_level=community_level,
                    dynamic_community_selection=dynamic_community_selection,
                    response_type=response_type,
                    streaming=streaming,
                    query=query,
                )
            case SearchMethod.DRIFT:
                run_drift_search(
                    config_filepath=config,
                    data_dir=data,
                    root_dir=root,
                    community_level=community_level,
                    streaming=streaming,
                    response_type=response_type,
                    query=query,
                )
            case SearchMethod.BASIC:
                run_basic_search(
                    config_filepath=config,
                    data_dir=data,
                    root_dir=root,
                    streaming=streaming,
                    query=query,
                )
            case _:
                raise ValueError(INVALID_METHOD_ERROR)
