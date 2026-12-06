"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供项目初始化的核心业务逻辑,不依赖任何UI层。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from azathoth.config.init_content import INIT_DOTENV, INIT_YAML, create_dotenv_with_db_keys
from azathoth.prompts.index.community_report import COMMUNITY_REPORT_PROMPT
from azathoth.prompts.index.community_report_text_units import (
    COMMUNITY_REPORT_TEXT_PROMPT,
)
from azathoth.prompts.index.extract_claims import EXTRACT_CLAIMS_PROMPT
from azathoth.prompts.index.extract_graph import GRAPH_EXTRACTION_PROMPT
from azathoth.prompts.index.summarize_descriptions import SUMMARIZE_PROMPT
from azathoth.prompts.query.basic_search_system_prompt import BASIC_SEARCH_SYSTEM_PROMPT
from azathoth.prompts.query.drift_search_system_prompt import (
    DRIFT_LOCAL_SYSTEM_PROMPT,
    DRIFT_REDUCE_PROMPT,
)
from azathoth.prompts.query.global_search_knowledge_system_prompt import (
    GENERAL_KNOWLEDGE_INSTRUCTION,
)
from azathoth.prompts.query.global_search_map_system_prompt import MAP_SYSTEM_PROMPT
from azathoth.prompts.query.global_search_reduce_system_prompt import (
    REDUCE_SYSTEM_PROMPT,
)
from azathoth.prompts.query.local_search_system_prompt import LOCAL_SEARCH_SYSTEM_PROMPT
from azathoth.prompts.query.question_gen_system_prompt import QUESTION_SYSTEM_PROMPT


@dataclass
class InitializationResult:
    """
    项目初始化结果数据类.

    这个数据类封装了项目初始化过程的完整结果信息.
    包括成功状态、创建的文件列表、已存在的文件以及详细的执行统计。
    
    Attributes :
        success: 初始化是否成功完成,用于快速判断操作结果
        project_path: 项目路径对象,指向初始化的项目目录
        created_files: 本次初始化过程中新创建的文件列表
        existing_files: 初始化前已存在的文件列表,用于状态对比
        error_message: 失败时的错误信息,包含具体的失败原因
        details: 额外的详细信息字典,包含统计数据和执行参数
        
    """
    
    success: bool
    project_path: Path
    created_files: list[str] = None
    existing_files: list[str] = None
    error_message: str | None = None
    details: dict[str, Any] = None
    
    def __post_init__(self):
        """
        数据类初始化后的处理方法.
        
        确保列表和字典字段有默认值,避免None引用错误。
        这是Python dataclass的标准做法,确保对象的安全使用。
        """
        if self.created_files is None:
            self.created_files = []
        if self.existing_files is None:
            self.existing_files = []
        if self.details is None:
            self.details = {}


class ProjectInitializationError(Exception):
    """
    项目初始化相关的异常类.
    
    这是项目初始化模块的基础异常类,用于标识所有与初始化过程相关的错误。
    继承自Python标准的Exception类,提供统一的异常处理机制。
    """


class ProjectAlreadyExistsError(ProjectInitializationError):
    """
    项目已存在的异常类.
    
    当尝试初始化一个已经存在的项目时抛出此异常。
    这是一个特殊的业务异常,通常需要用户确认是否强制重新初始化。
    """


class ProjectInitializer:
    """
    项目初始化器,提供纯业务逻辑,不依赖任何UI层.
    
    这个类是项目初始化功能的核心实现,负责创建完整的Azathoth项目结构:
    1. 目录结构创建: 建立项目根目录和必要的子目录
    2. 配置文件生成: 创建settings.yaml和.env配置文件
    3. 提示词文件创建: 生成所有必需的提示词模板文件
    4. 项目状态验证: 检查初始化结果的完整性
    5. 详细结果报告: 提供初始化过程的详细统计信息
    
    设计原则:
    - 纯业务逻辑,不包含任何UI交互代码
    - 完整性验证,确保所有必需文件都正确创建
    - 灵活的强制模式,支持重新初始化已存在的项目
    - 详细的状态报告,便于诊断和调试
    - 安全的文件操作,避免意外的数据丢失
    
    文件结构:
    project_root/
    ├── settings.yaml          # 主配置文件
    ├── .env                   # 环境变量配置
    ├── prompts/               # 提示词目录
    │   ├── extract_graph.txt          # 图提取提示词
    │   ├── summarize_descriptions.txt # 实体摘要提示词
    │   ├── community_report_graph.txt # 社区报告提示词
    │   └── 其他提示词文件
    ├── input/                 # 输入文档目录,需用户手动创建
    ├── output/                # 输出结果目录,运行时创建
    └── logs/                  # 日志文件目录,运行时创建
    """
    
    # 定义需要创建的提示词文件
    # 这个字典映射了提示词的逻辑名称到具体的模板内容
    # 包含了索引构建和查询所需的所有核心提示词
    PROMPT_TEMPLATES: ClassVar[dict[str, str]] = {
        "extract_graph": GRAPH_EXTRACTION_PROMPT,
        "summarize_descriptions": SUMMARIZE_PROMPT,
        "extract_claims": EXTRACT_CLAIMS_PROMPT,
        "community_report_graph": COMMUNITY_REPORT_PROMPT,
        "community_report_text": COMMUNITY_REPORT_TEXT_PROMPT,
        "drift_search_system_prompt": DRIFT_LOCAL_SYSTEM_PROMPT,
        "drift_reduce_prompt": DRIFT_REDUCE_PROMPT,
        "global_search_map_system_prompt": MAP_SYSTEM_PROMPT,
        "global_search_reduce_system_prompt": REDUCE_SYSTEM_PROMPT,
        "global_search_knowledge_system_prompt": GENERAL_KNOWLEDGE_INSTRUCTION,
        "local_search_system_prompt": LOCAL_SEARCH_SYSTEM_PROMPT,
        "basic_search_system_prompt": BASIC_SEARCH_SYSTEM_PROMPT,
        "question_gen_system_prompt": QUESTION_SYSTEM_PROMPT,
    }
    
    # 定义必需的文件列表,用于验证
    # 这个列表包含了一个完整的Azathoth项目所必需的所有文件
    # 用于项目状态检查和完整性验证
    REQUIRED_FILES: ClassVar[list[str]] = [
        "settings.yaml",
        ".env",
        "prompts/extract_graph.txt",
        "prompts/summarize_descriptions.txt",
        "prompts/extract_claims.txt",
        "prompts/community_report_graph.txt",
        "prompts/community_report_text.txt",
        "prompts/drift_search_system_prompt.txt",
        "prompts/drift_reduce_prompt.txt",
        "prompts/global_search_map_system_prompt.txt",
        "prompts/global_search_reduce_system_prompt.txt",
        "prompts/global_search_knowledge_system_prompt.txt",
        "prompts/local_search_system_prompt.txt",
        "prompts/basic_search_system_prompt.txt",
        "prompts/question_gen_system_prompt.txt",
    ]
    
    def __init__(self, logger=None):
        """
        初始化项目初始化器.

        创建一个新的初始化器实例。由于这是纯业务逻辑类,
        不需要复杂的初始化操作,保持简单和轻量级。
        
        Args:
            logger: 可选的BusinessLogger实例,用于统一的日志记录
        """
        self.logger = logger
    
    def initialize(self, project_path: Path, force: bool = False) -> InitializationResult:
        """
        初始化项目,创建必要的目录结构和配置文件.

        这是初始化器的主要入口方法,执行完整的项目初始化流程。
        支持强制模式来重新初始化已存在的项目,提供灵活的使用方式。
        
        初始化流程:
        1. 项目存在性检查: 判断是否已初始化,处理强制模式
        2. 目录结构创建: 建立项目根目录
        3. 配置文件生成: 创建settings.yaml和.env文件
        4. 提示词文件创建: 生成所有必需的提示词模板
        5. 结果统计整理: 收集创建的文件和执行统计
        
        强制模式说明:
        - force=False: 如果项目已存在则抛出异常,保护已有项目
        - force=True: 覆盖已存在的文件,重新初始化项目
        
        Args:
            project_path: 项目根目录路径,可以是字符串或Path对象
            force: 是否强制初始化,覆盖已存在的文件
            
        Returns
        -------
            InitializationResult: 详细的初始化结果,包含成功状态和文件统计
            
        Raises
        ------
            ProjectAlreadyExistsError: 如果项目已存在且force为False
            ProjectInitializationError: 其他初始化过程中的错误
        """
        # 确保路径是Path对象
        if isinstance(project_path, str):
            project_path = Path(project_path)
        
        # 检查项目是否已存在,在try块外检查
        settings_file = project_path / "settings.yaml"
        if settings_file.exists() and not force:
            error_msg = f"项目已经初始化 at {project_path}"
            if self.logger:
                self.logger.warning(f"项目已存在检查: {settings_file} 已存在, force={force}")
            raise ProjectAlreadyExistsError(error_msg)
        
        if self.logger:
            self.logger.info(f"==========Core层: 开始项目初始化==========")
            self.logger.info(f"目标路径: {project_path}, 强制模式: {force}")
        
        try:
            # 创建项目根目录
            if not project_path.exists():
                if self.logger:
                    self.logger.log_file_operation(f"创建项目根目录: {project_path}")
                project_path.mkdir(parents=True, exist_ok=True)
                if self.logger:
                    self.logger.info(f"✓ 项目根目录创建成功: {project_path}")
            else:
                if self.logger:
                    self.logger.info(f"✓ 项目根目录已存在: {project_path}")
            
            created_files = []
            existing_files = []
            
            # 记录已存在的文件
            # 在开始创建之前记录现有文件,用于对比和统计
            if project_path.exists():
                existing_files = [str(f.relative_to(project_path)) for f in project_path.rglob("*") if f.is_file()]
                if self.logger and existing_files:
                    self.logger.log_technical_detail(f"项目中已存在 {len(existing_files)} 个文件")
            
            # 创建settings.yaml
            if self.logger:
                self.logger.info("开始创建配置文件...")
            created_files.extend(self._create_settings_file(project_path, force))
            
            # 创建.env文件
            created_files.extend(self._create_env_file(project_path, force))
            
            # 创建prompts目录和文件
            if self.logger:
                self.logger.info("开始创建提示词文件...")
            created_files.extend(self._create_prompt_files(project_path, force))
            
            if self.logger:
                self.logger.info(f"==========Core层: 项目初始化完成==========")
                self.logger.info(f"成功创建 {len(created_files)} 个文件")
                for file_name in created_files:
                    self.logger.log_file_operation(f"✓ 已创建: {file_name}")
            
            return InitializationResult(
                success=True,
                project_path=project_path,
                created_files=created_files,
                existing_files=existing_files,
                details={
                    "total_files_created": len(created_files),
                    "force_mode": force,
                }
            )
            
        except ProjectAlreadyExistsError:
            # 重新抛出,让上层处理
            # 这是预期的业务异常,需要特殊处理
            raise
        except (OSError, ValueError) as e:
            # 处理文件操作和值错误相关的异常
            return InitializationResult(
                success=False,
                project_path=project_path,
                error_message=str(e),
                details={"exception_type": type(e).__name__}
            )
    
    def _create_settings_file(self, project_path: Path, force: bool) -> list[str]:
        """
        创建settings.yaml文件.

        生成项目的主配置文件,包含所有必要的设置参数。
        这个文件是Azathoth项目的核心配置,包含了模型设置、
        处理参数、输出配置等关键信息。
        
        文件内容:
        - 使用预定义的INIT_YAML模板
        - 包含默认的LLM配置、分块设置、输出配置等
        - 用户可以根据需要修改这些设置
        
        Args:
            project_path: 项目根目录路径
            force: 是否强制覆盖已存在的文件
            
        Returns
        -------
            list[str]: 创建的文件列表,如果文件已存在且不强制则返回空列表
        """
        settings_file = project_path / "settings.yaml"
        created_files = []
        
        if self.logger:
            self.logger.log_file_operation(f"准备创建配置文件: {settings_file}")
        
        if not settings_file.exists() or force:
            if settings_file.exists() and force:
                if self.logger:
                    self.logger.log_file_operation(f"强制覆盖已存在的文件: settings.yaml")
            
            try:
                with settings_file.open("wb") as file:
                    file.write(INIT_YAML.encode(encoding="utf-8", errors="strict"))
                created_files.append("settings.yaml")
                
                if self.logger:
                    self.logger.log_file_operation(f"✓ settings.yaml 创建成功")
                    self.logger.log_technical_detail(f"文件大小: {settings_file.stat().st_size} 字节")
                    
            except Exception as e:
                if self.logger:
                    self.logger.error(f"创建 settings.yaml 失败: {str(e)}")
                raise
        else:
            if self.logger:
                self.logger.log_file_operation(f"跳过已存在的文件: settings.yaml (force={force})")
        
        return created_files
    
    def _create_env_file(self, project_path: Path, force: bool) -> list[str]:
        """
        创建.env文件,支持从数据库读取API密钥.

        生成环境变量配置文件,用于存储敏感信息如API密钥等。
        这个文件通常不会被版本控制系统跟踪,确保敏感信息的安全。
        
        优化功能:
        - 尝试从数据库系统配置中读取API密钥
        - 如果数据库中存在密钥,则直接填入实际值
        - 如果数据库中没有密钥或连接失败,则使用占位符
        - EMBEDDING_API_KEY自动使用通义千问的密钥
        
        文件内容:
        - 使用动态生成的.env内容(包含真实密钥或占位符)
        - 包含各种LLM服务的API密钥配置
        - 支持OpenAI、通义千问、Google API密钥的自动填充
        
        Args:
            project_path: 项目根目录路径
            force: 是否强制覆盖已存在的文件
            
        Returns
        -------
            list[str]: 创建的文件列表,如果文件已存在且不强制则返回空列表
        """
        env_file = project_path / ".env"
        created_files = []
        
        if self.logger:
            self.logger.log_file_operation(f"准备创建环境变量文件: {env_file}")
        
        if not env_file.exists() or force:
            if env_file.exists() and force:
                if self.logger:
                    self.logger.log_file_operation(f"强制覆盖已存在的文件: .env")
            
            try:
                # 使用新的数据库密钥生成函数
                if self.logger:
                    self.logger.log_technical_detail("尝试从数据库读取API密钥...")
                
                dotenv_content = create_dotenv_with_db_keys()
                
                # 检查是否成功从数据库获取了密钥
                has_real_keys = (
                    'TONGYI_API_KEY=sk-' in dotenv_content or
                    'OPENAI_API_KEY=sk-' in dotenv_content or 
                    'GOOGLE_API_KEY=AIza' in dotenv_content
                )
                
                if self.logger:
                    if has_real_keys:
                        self.logger.log_config_detail("✓ 成功从数据库读取API密钥,生成包含真实密钥的.env文件")
                    else:
                        self.logger.log_config_detail("使用默认模板生成.env文件(数据库中暂无密钥配置)")
                
                with env_file.open("wb") as file:
                    file.write(dotenv_content.encode(encoding="utf-8", errors="strict"))
                created_files.append(".env")
                
                if self.logger:
                    file_size = env_file.stat().st_size
                    self.logger.log_file_operation(f"✓ .env 创建成功")
                    self.logger.log_technical_detail(f"文件大小: {file_size} 字节")
                    if has_real_keys:
                        self.logger.info("🔑 .env文件已包含来自数据库的真实API密钥,可直接使用")
                    
            except Exception as e:
                if self.logger:
                    self.logger.error(f"创建 .env 失败: {str(e)}")
                raise
        else:
            if self.logger:
                self.logger.log_file_operation(f"跳过已存在的文件: .env (force={force})")
        
        return created_files
    
    def _create_prompt_files(self, project_path: Path, force: bool) -> list[str]:
        """
        创建prompts目录和所有提示词文件.

        生成完整的提示词文件集合,这些文件是Azathoth系统的核心组件。
        每个提示词文件都对应特定的处理阶段,如实体提取、关系发现、
        社区分析、查询处理等。
        
        文件分类:
        1. 索引构建相关:
           - extract_graph.txt: 实体关系提取
           - summarize_descriptions.txt: 实体描述摘要
           - community_report_graph.txt: 社区报告生成
           - extract_claims.txt: 声明提取
        
        2. 查询处理相关:
           - local_search_system_prompt.txt: 本地搜索
           - global_search_*_system_prompt.txt: 全局搜索
           - basic_search_system_prompt.txt: 基础搜索
           - drift_search_system_prompt.txt: 漂移搜索
           - question_gen_system_prompt.txt: 问题生成
        
        Args:
            project_path: 项目根目录路径
            force: 是否强制覆盖已存在的文件
            
        Returns
        -------
            list[str]: 创建的文件列表,包含所有新创建的提示词文件路径
        """
        prompts_dir = project_path / "prompts"
        created_files = []
        
        # 创建prompts目录
        if self.logger:
            self.logger.log_file_operation(f"准备创建提示词目录: {prompts_dir}")
        
        if not prompts_dir.exists():
            prompts_dir.mkdir(parents=True, exist_ok=True)
            if self.logger:
                self.logger.log_file_operation(f"✓ prompts 目录创建成功")
        else:
            if self.logger:
                self.logger.log_file_operation(f"✓ prompts 目录已存在")
        
        # 创建所有提示词文件
        total_templates = len(self.PROMPT_TEMPLATES)
        if self.logger:
            self.logger.info(f"开始创建 {total_templates} 个提示词文件...")
        
        for i, (name, content) in enumerate(self.PROMPT_TEMPLATES.items(), 1):
            prompt_file = prompts_dir / f"{name}.txt"
            
            if self.logger:
                self.logger.log_file_operation(f"[{i}/{total_templates}] 处理提示词文件: {name}.txt")
            
            if not prompt_file.exists() or force:
                if prompt_file.exists() and force:
                    if self.logger:
                        self.logger.log_file_operation(f"强制覆盖已存在的提示词文件: {name}.txt")
                
                try:
                    with prompt_file.open("wb") as file:
                        file.write(content.encode(encoding="utf-8", errors="strict"))
                    created_files.append(f"prompts/{name}.txt")
                    
                    if self.logger:
                        file_size = prompt_file.stat().st_size
                        self.logger.log_file_operation(f"✓ {name}.txt 创建成功 ({file_size} 字节)")
                        
                except Exception as e:
                    if self.logger:
                        self.logger.error(f"创建提示词文件 {name}.txt 失败: {str(e)}")
                    raise
            else:
                if self.logger:
                    self.logger.log_file_operation(f"跳过已存在的提示词文件: {name}.txt (force={force})")
        
        if self.logger:
            self.logger.info(f"提示词文件创建完成: 新建 {len(created_files)} 个文件")
        
        return created_files
    
    def check_project_status(self, project_path: Path) -> InitializationResult:
        """
        检查项目初始化状态.

        分析指定路径的项目初始化状态,检查所有必需文件的存在性。
        这个方法不会修改任何文件,仅用于状态诊断和完整性验证。
        
        检查项目:
        1. 文件存在性: 检查REQUIRED_FILES列表中的所有文件
        2. 初始化状态: 基于settings.yaml的存在性判断项目是否已初始化
        3. 完整性分析: 统计缺失的文件和已存在的文件
        4. 状态报告: 提供详细的项目状态信息
        
        用途:
        - 项目状态诊断: 了解项目的完整性
        - 初始化前检查: 确定是否需要重新初始化
        - 故障排除: 识别缺失的必需文件
        - 迁移验证: 确认项目迁移的完整性
        
        Args:
            project_path: 项目根目录路径,可以是字符串或Path对象
            
        Returns
        -------
            InitializationResult: 项目状态信息,包含初始化状态和文件统计
        """
        try:
            if isinstance(project_path, str):
                project_path = Path(project_path)
            
            existing_files = []
            missing_files = []
            
            # 检查所有必需文件
            for file_path in self.REQUIRED_FILES:
                full_path = project_path / file_path
                if full_path.exists():
                    existing_files.append(file_path)
                else:
                    missing_files.append(file_path)
            
            # 项目被认为已初始化,如果settings.yaml存在
            is_initialized = (project_path / "settings.yaml").exists()
            
            return InitializationResult(
                success=is_initialized,
                project_path=project_path,
                created_files=[],  # 这里不是创建操作,所以为空
                existing_files=existing_files,
                details={
                    "initialized": is_initialized,
                    "missing_files": missing_files,
                    "total_required_files": len(self.REQUIRED_FILES),
                    "existing_files_count": len(existing_files),
                    "missing_files_count": len(missing_files),
                }
            )
            
        except (OSError, ValueError) as e:
            # 处理状态检查过程中的异常
            return InitializationResult(
                success=False,
                project_path=project_path,
                error_message=str(e),
                details={"exception_type": type(e).__name__}
            )
    
    def get_required_files(self) -> list[str]:
        """
        获取项目初始化需要的所有文件列表.

        返回REQUIRED_FILES的副本,避免外部代码意外修改内部数据。
        这个方法主要用于外部工具和诊断程序。
        
        Returns
        -------
            list[str]: 必需文件列表的副本
        """
        return self.REQUIRED_FILES.copy()
    
    def get_prompt_templates(self) -> dict[str, str]:
        """
        获取所有提示词模板.

        返回PROMPT_TEMPLATES的副本,包含所有提示词的名称和内容。
        这个方法主要用于外部工具和模板管理。
        
        Returns
        -------
            dict[str, str]: 提示词模板字典的副本,键为模板名称,值为模板内容
        """
        return self.PROMPT_TEMPLATES.copy()