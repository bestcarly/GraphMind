


"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供配置文件加载和解析的核心功能,支持多种配置格式和环境变量替换.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import os
import re
from pathlib import Path
from string import Template
from typing import Any

import yaml
from dotenv import load_dotenv

from azathoth.config.create_azathoth_config import create_azathoth_config
from azathoth.config.db_api_key_reader import get_api_keys_from_database
from azathoth.config.models.graph_rag_config import GraphRagConfig

# 默认支持的配置文件名列表,按优先级排序
_default_config_files = ["settings.yaml", "settings.yml", "settings.json"]


def _search_for_config_in_root_dir(root: str | Path) -> Path | None:
    """
    在指定根目录中搜索配置文件.
    
    此函数会按照预定义的优先级顺序搜索默认配置文件名.
    优先级: settings.yaml > settings.yml > settings.json
    
    Args:
        root (str | Path): 包含配置文件的根目录路径.
                          函数会在此目录中搜索默认配置文件
    
    Returns :
        Path | None: 如果找到配置文件则返回Path对象,否则返回None
        
    Raises :
        FileNotFoundError: 如果指定的根目录不存在或不是目录
        
    Note:
        - 搜索顺序按照_default_config_files列表中的顺序进行
        - 只返回第一个找到的配置文件
        - 支持的格式: YAML (.yaml, .yml) 和 JSON (.json)
    """
    # 确保路径为Path对象
    root = Path(root)

    # 验证根目录是否存在且为目录
    if not root.is_dir():
        msg = f"Invalid config path: {root} is not a directory"
        raise FileNotFoundError(msg)

    # 按优先级顺序搜索配置文件
    for file in _default_config_files:
        config_file_path = root / file
        if config_file_path.is_file():
            return config_file_path

    # 未找到任何配置文件
    return None


def _is_placeholder_value(value: str) -> bool:
    """
    检查环境变量值是否为占位符.
    
    Args:
        value (str): 环境变量的值
        
    Returns:
        bool: 如果是占位符返回True，否则返回False
        
    Examples:
        _is_placeholder_value("your_openai_api_key_here") -> True
        _is_placeholder_value("your_tongyi_api_key_here") -> True  
        _is_placeholder_value("example_key") -> True
    """
    if not value or not isinstance(value, str):
        return True  # 空值也视为占位符
    
    # 常见的占位符模式
    placeholder_patterns = [
        'your_',           # your_openai_api_key_here
        '_here',           # your_tongyi_api_key_here
        'placeholder',     # placeholder_value
        'replace_me',      # replace_me_with_real_key
        'xxx',            # xxxxx
        'example',        # example_key
        'test_',          # test_key
        'demo_',          # demo_key
        'sample_',        # sample_key
        'fake_',          # fake_key
        'dummy_',         # dummy_key
        'put_your_',      # put_your_key_here
        'enter_your_',    # enter_your_api_key
        'add_your_',      # add_your_key_here
    ]
    
    # 转换为小写进行检查
    value_lower = value.lower()
    
    # 检查是否包含占位符模式
    for pattern in placeholder_patterns:
        if pattern in value_lower:
            return True
    
    # 检查是否全是相同字符（如 xxxxxxxx）
    if len(set(value_lower)) <= 2 and len(value) > 5:
        return True
    
    # 检查长度是否过短（真实API key通常较长）
    if len(value) < 10:
        return True
        
    return False


def _parse_env_variables(text: str, project_root: str | None = None) -> str:
    """
    解析配置文本中的环境变量占位符，支持数据库回退.
    
    此函数使用Python的Template类来替换配置文件中的环境变量引用.
    支持 ${VAR_NAME} 格式的环境变量占位符.
    
    处理逻辑:
    1. 优先检测API key环境变量是否为占位符（如 your_tongyi_api_key_here）
    2. 如果是占位符，从数据库读取真实值进行替换
    3. 然后进行正常的环境变量替换
    4. 如果环境变量不存在，再次尝试从数据库读取
    
    优先级：占位符检测 > 真实环境变量 > 数据库配置 > 报错
    
    Args:
        text (str): 包含环境变量占位符的配置文本
        project_root (str | None): 项目根目录路径，用于查找数据库配置
        
    Returns :
        str: 环境变量替换后的配置文本
        
    Raises :
        KeyError: 如果配置文件中引用的环境变量不存在且数据库中也没有对应配置
        
    Example:
        "api_key: ${TONGYI_API_KEY}" 会使用已设置的环境变量，
        或在环境变量缺失或为占位符时读取本地数据库配置。

    Note:
        - 第一优先级：检测并替换占位符API key
        - 第二优先级：使用现有的真实环境变量  
        - 第三优先级：从数据库读取缺失的环境变量
        - 从数据库读取的配置会被设置到当前进程的环境变量中
        - 支持标准的Template语法: ${var} 或 $var
        - 占位符检测包括：your_xxx_here, placeholder, example等模式
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # 第一步：检查并替换占位符API key
    if project_root:
        try:
            # 查找配置文本中的所有环境变量（包括已存在的）
            all_vars = _find_all_variables(text)
            api_key_vars = [var for var in all_vars if 'api_key' in var.lower() or 'key' in var.lower()]
            
            if api_key_vars:
                logger.debug(f"发现可能的API key环境变量: {api_key_vars}")
                
                # 检查这些环境变量是否为占位符
                placeholders_found = {}
                for var in api_key_vars:
                    value = os.environ.get(var)
                    if value and _is_placeholder_value(value):
                        placeholders_found[var] = value
                        logger.debug(f"检测到占位符: {var}={value}")
                
                # 如果发现占位符，从数据库读取真实值进行替换
                if placeholders_found:
                    logger.info(f"发现 {len(placeholders_found)} 个占位符API key，尝试从数据库读取真实值")
                    
                    try:
                        api_keys = get_api_keys_from_database(project_root)
                        logger.debug(f"从数据库读取到 {len(api_keys)} 个 API key")
                        
                        replaced_count = 0
                        for var, placeholder in placeholders_found.items():
                            if var in api_keys and api_keys[var]:
                                # 用数据库中的真实值替换占位符
                                os.environ[var] = api_keys[var]
                                replaced_count += 1
                                logger.info(f"已将占位符 {var} 替换为数据库中的真实值")
                            else:
                                logger.warning(f"数据库中没有找到 {var} 的配置")
                        
                        if replaced_count > 0:
                            logger.info(f"成功从数据库替换了 {replaced_count} 个占位符API key")
                        
                    except Exception as db_error:
                        logger.warning(f"从数据库读取API key失败: {db_error}")
                        
        except Exception as check_error:
            logger.debug(f"占位符检查过程中出现错误: {check_error}")
    
    # 第二步：尝试正常的环境变量替换
    try:
        return Template(text).substitute(os.environ)
    except KeyError as e:
        # 环境变量缺失，尝试从数据库读取
        missing_key = str(e).strip("'\"")
        logger.debug(f"环境变量 {missing_key} 不存在，尝试从数据库读取")
        
        if not project_root:
            logger.warning(f"未指定项目根目录，无法从数据库读取 {missing_key}")
            raise
        
        try:
            # 从数据库读取所有 API key 配置
            api_keys = get_api_keys_from_database(project_root)
            logger.debug(f"从数据库读取到 {len(api_keys)} 个 API key")
            
            if missing_key in api_keys:
                # 找到配置，设置到环境变量
                os.environ[missing_key] = api_keys[missing_key]
                logger.info(f"从数据库读取并设置环境变量: {missing_key}")
                
                # 重新尝试替换
                return Template(text).substitute(os.environ)
            else:
                logger.warning(f"数据库中也没有找到配置: {missing_key}")
                
                # 尝试查找其他可能的环境变量
                missing_vars = _find_missing_variables(text)
                available_keys = set(api_keys.keys())
                logger.debug(f"发现配置中的环境变量: {missing_vars}")
                logger.debug(f"数据库中可用的 API key: {list(available_keys)}")
                
                # 批量设置找到的环境变量
                set_count = 0
                for var in missing_vars:
                    if var in available_keys and var not in os.environ:
                        os.environ[var] = api_keys[var]
                        set_count += 1
                        logger.info(f"从数据库批量设置环境变量: {var}")
                
                if set_count > 0:
                    logger.info(f"总共从数据库设置了 {set_count} 个环境变量，重新尝试替换")
                    # 重新尝试替换
                    try:
                        return Template(text).substitute(os.environ)
                    except KeyError as e2:
                        # f-string 中不能使用反斜杠，先定义变量
                        quotes = "\"'"
                        logger.error(f"即使从数据库设置了环境变量，仍然缺少: {str(e2).strip(quotes)}")
                        raise e  # 重新抛出原始的 KeyError
                else:
                    raise e  # 重新抛出原始的 KeyError
                
        except KeyError:
            # 如果是 KeyError，直接重新抛出
            raise
        except Exception as db_error:
            logger.warning(f"从数据库读取 API 密钥失败: {db_error}")
            import traceback
            logger.debug(f"数据库错误详情: {traceback.format_exc()}")
            raise e  # 重新抛出原始的 KeyError


def _find_all_variables(text: str) -> list[str]:
    """
    从配置文本中查找所有环境变量（包括已存在的）.
    
    Args:
        text (str): 配置文本
        
    Returns:
        list[str]: 找到的所有环境变量名列表
    """
    # 查找所有 ${VAR_NAME} 和 $VAR_NAME 模式
    pattern = r'\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)'
    matches = re.findall(pattern, text)
    
    # 合并两种模式的结果
    variables = []
    for match in matches:
        var_name = match[0] if match[0] else match[1]
        if var_name and var_name not in variables:  # 去重
            variables.append(var_name)
    
    return variables


def _find_missing_variables(text: str) -> list[str]:
    """
    从配置文本中查找所有可能缺失的环境变量.
    
    Args:
        text (str): 配置文本
        
    Returns:
        list[str]: 找到的环境变量名列表
    """
    # 查找所有 ${VAR_NAME} 和 $VAR_NAME 模式
    pattern = r'\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)'
    matches = re.findall(pattern, text)
    
    # 合并两种模式的结果
    variables = []
    for match in matches:
        var_name = match[0] if match[0] else match[1]
        if var_name and var_name not in os.environ:
            variables.append(var_name)
    
    return list(set(variables))  # 去重


def _load_dotenv(config_path: Path | str) -> None:
    """
    加载配置文件同目录下的.env环境变量文件.
    
    此函数会在配置文件的同一目录中查找.env文件,如果存在则加载其中的环境变量.
    这允许项目使用.env文件来管理敏感配置信息,如API密钥等.
    
    Args:
        config_path (Path | str): 配置文件的路径,用于确定.env文件的位置
        
    Returns :
        None
        
    Note:
        - .env文件必须与配置文件在同一目录中
        - 如果.env文件不存在,函数会静默返回,不会抛出错误
        - 使用python-dotenv库进行加载
        - 环境变量会被添加到os.environ中
        
    Example:
        配置文件: /path/to/project/settings.yaml
        .env文件: /path/to/project/.env
        .env内容:
            OPENAI_API_KEY=sk-123
            DEBUG=true
    """
    # 确保路径为Path对象
    config_path = Path(config_path)
    
    # 构建.env文件路径,配置文件同目录
    dotenv_path = config_path.parent / ".env"
    
    # 如果.env文件存在,则加载其中的环境变量
    if dotenv_path.exists():
        load_dotenv(dotenv_path)


def _get_config_path(root_dir: Path, config_filepath: Path | None) -> Path:
    """
    获取配置文件的完整路径.
    
    此函数支持两种方式获取配置文件路径:
    1. 如果指定了具体的配置文件路径,则验证并使用该路径
    2. 如果未指定,则在根目录中自动搜索默认配置文件
    
    Args:
        root_dir (Path): 项目根目录,用于搜索配置文件
        config_filepath (Path | None): 指定的配置文件路径.
                                      如果为None,则在根目录中搜索默认配置文件
    
    Returns :
        Path: 验证后的配置文件路径
        
    Raises :
        FileNotFoundError: 在以下情况下抛出:
            - 指定的配置文件不存在
            - 根目录中找不到任何默认配置文件
            
    Note:
        - 如果指定了config_filepath,会使用resolve()获取绝对路径
        - 自动搜索时,按照优先级顺序查找默认配置文件
        - 支持的默认文件名: settings.yaml, settings.yml, settings.json
    """
    if config_filepath:
        # 如果指定了配置文件路径,验证其存在性
        config_path = config_filepath.resolve()
        if not config_path.exists():
            msg = f"Specified Config file not found: {config_path}"
            raise FileNotFoundError(msg)
    else:
        # 在根目录中自动搜索默认配置文件
        config_path = _search_for_config_in_root_dir(root_dir)

    # 验证最终是否找到了配置文件
    if not config_path:
        msg = f"Config file not found in root directory: {root_dir}"
        raise FileNotFoundError(msg)

    return config_path


def _apply_overrides(data: dict[str, Any], overrides: dict[str, Any]) -> None:
    """
    将CLI命令行覆盖参数应用到原始配置数据中.
    
    此函数支持使用点号分隔的路径来覆盖嵌套配置项.
    例如: "llm.model" 可以覆盖配置中的 data["llm"]["model"] 值.
    
    Args:
        data (dict[str, Any]): 原始配置数据字典,会被就地修改
        overrides (dict[str, Any]): 覆盖参数字典,键为点号分隔的路径,值为新值
        
    Returns :
        None: 函数就地修改data字典
        
    Raises :
        TypeError: 如果尝试覆盖的路径中包含非字典类型的中间节点
        
    Example:
        data = {"llm": {"model": "gpt-3.5", "temperature": 0.7}}
        overrides = {"llm.model": "gpt-4", "llm.temperature": 0.9}
        _apply_overrides(data, overrides)
        # data 变为: {"llm": {"model": "gpt-4", "temperature": 0.9}}
        
    Note:
        - 支持任意深度的嵌套路径
        - 如果中间路径不存在,会自动创建空字典
        - 不支持覆盖非字典类型的中间节点
        - 最终的叶子节点可以是任意类型
    """
    # 遍历所有覆盖参数
    for key, value in overrides.items():
        # 按点号分割路径
        keys = key.split(".")
        target = data
        current_path = keys[0]
        
        # 遍历路径中的所有中间节点,除了最后一个
        for k in keys[:-1]:
            current_path += f".{k}"
            target_obj = target.get(k, {})
            
            # 验证中间节点必须是字典类型
            if not isinstance(target_obj, dict):
                msg = f"Cannot override non-dict value: data[{current_path}] is not a dict."
                raise TypeError(msg)
                
            # 确保中间节点存在,如果不存在则创建空字典
            target[k] = target_obj
            target = target[k]
            
        # 设置最终的叶子节点值
        target[keys[-1]] = value


def _parse(file_extension: str, contents: str) -> dict[str, Any]:
    """
    根据文件扩展名解析配置文件内容.
    
    此函数支持多种配置文件格式的解析,根据文件扩展名自动选择合适的解析器.
    
    Args:
        file_extension (str): 文件扩展名,用于确定解析方式
        contents (str): 配置文件的文本内容
        
    Returns :
        dict[str, Any]: 解析后的配置数据字典
        
    Raises :
        ValueError: 如果文件扩展名不受支持
        yaml.YAMLError: 如果YAML格式解析失败
        json.JSONDecodeError: 如果JSON格式解析失败
        
    Supported formats:
        - .yaml, .yml: YAML格式配置文件
        - .json: JSON格式配置文件
        
    Note:
        - 使用yaml.safe_load()确保YAML解析的安全性
        - 使用json.loads()进行JSON解析
        - 不支持其他格式的配置文件
    """
    match file_extension:
        case ".yaml" | ".yml":
            # 使用安全的YAML解析器
            return yaml.safe_load(contents)
        case ".json":
            # 使用标准JSON解析器
            return json.loads(contents)
        case _:
            # 不支持的文件格式
            msg = (
                f"Unable to parse config. Unsupported file extension: {file_extension}"
            )
            raise ValueError(msg)


def load_config(
    root_dir: Path,
    config_filepath: Path | None = None,
    cli_overrides: dict[str, Any] | None = None,
) -> GraphRagConfig:
    """
    从文件加载并解析Azathoth配置.
    
    此函数是Azathoth系统的主要配置加载入口,支持多种配置格式、环境变量替换、
    命令行参数覆盖等功能.完整的加载流程包括:
    1. 确定配置文件路径(自动搜索或指定路径)
    2. 加载.env环境变量文件
    3. 读取并解析配置文件
    4. 替换环境变量占位符
    5. 应用命令行覆盖参数
    6. 创建并验证配置对象
    
    Args:
        root_dir (Path): 项目根目录.用于搜索配置文件和确定相对路径
        config_filepath (Path | None, optional): 指定的配置文件路径.
                                               如果为None,则在根目录中自动搜索默认配置文件
        cli_overrides (dict[str, Any] | None, optional): CLI命令行覆盖参数.
                                                        使用点号分隔的路径格式,如 {'llm.model': 'gpt-4'}
    
    Returns :
        GraphRagConfig: 完全解析和验证后的配置对象
        
    Raises :
        FileNotFoundError: 配置文件不存在时抛出
        ValueError: 配置文件格式不支持时抛出
        TypeError: 应用CLI覆盖参数失败时抛出
        KeyError: 配置文件引用了不存在的环境变量时抛出
        ValidationError: Pydantic验证配置对象失败时抛出
        
    Example:
        # 基本用法
        config = load_config(Path("/path/to/project"))
        
        # 指定配置文件
        config = load_config(
            root_dir=Path("/path/to/project"),
            config_filepath=Path("/path/to/custom.yaml")
        )
        
        # 使用CLI覆盖参数
        config = load_config(
            root_dir=Path("/path/to/project"),
            cli_overrides={
                "llm.model": "gpt-4",
                "output.base_dir": "/custom/output"
            }
        )
        
    Note:
        - 支持的配置文件格式: YAML (.yaml, .yml), JSON (.json)
        - 自动搜索优先级: settings.yaml > settings.yml > settings.json
        - 环境变量格式: ${VAR_NAME} 或 $VAR_NAME
        - .env文件必须与配置文件在同一目录
        - CLI覆盖参数支持嵌套路径,如 "parent.child.key"
    """
    # 解析根目录绝对路径
    root = root_dir.resolve()
    
    # 确定配置文件路径,自动搜索或使用指定路径
    config_path = _get_config_path(root, config_filepath)
    
    # 加载配置文件同目录下的.env环境变量文件
    _load_dotenv(config_path)
    
    # 获取文件扩展名用于确定解析方式
    config_extension = config_path.suffix
    
    # 读取配置文件文本内容
    config_text = config_path.read_text(encoding="utf-8")
    
    # 替换配置文本中的环境变量占位符，支持数据库回退
    config_text = _parse_env_variables(config_text, str(root))
    
    # 根据文件格式解析配置内容
    config_data = _parse(config_extension, config_text)
    
    # 应用CLI命令行覆盖参数,如果提供
    if cli_overrides:
        _apply_overrides(config_data, cli_overrides)
    
    # 创建并返回验证后的配置对象
    return create_azathoth_config(config_data, root_dir=str(root))
