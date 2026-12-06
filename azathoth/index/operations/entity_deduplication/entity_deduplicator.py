"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现智能实体消歧功能，通过多步骤流程消除重复实体.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from azathoth.language_model.protocol import ChatModel
from azathoth.prompt_tune.prompt.entity_disambiguation import (
    ENTITY_DISAMBIGUATION_PROMPT,
    ENTITY_DISAMBIGUATION_PROMPT_DETAILED
)

logger = logging.getLogger(__name__)


@dataclass
class EntityCandidate:
    """实体候选对象，用于合并确认表"""
    title: str
    type: str
    description: str
    frequency: int
    related_entities: list[str]  # 与该实体有关系的其他实体


@dataclass
class MergeCandidate:
    """合并候选对象，包含需要判断是否合并的实体对"""
    entity1: EntityCandidate
    entity2: EntityCandidate
    shared_relations: list[str]  # 共同的关系节点


@dataclass
class MergeCandidateGroup:
    """合并候选组，包含需要判断是否合并的实体组"""
    entities: list[EntityCandidate]  # 候选实体列表
    entity_type: str  # 实体类型
    shared_relations: list[str]  # 共同的关系节点
    group_id: str  # 组ID，用于标识


@dataclass
class MergeDecision:
    """LLM合并决策，包含详细的判断信息"""
    entity1: str  # 实体1名称
    entity2: str  # 实体2名称
    should_merge: bool  # 是否应该合并
    entity_type: str = ""  # 实体类型
    reason: str = ""  # 判断理由
    confidence: str = ""  # 置信度（高/中/低）


@dataclass
class MergeRule:
    """合并规则，定义哪些实体应该合并"""
    primary_entity: str  # 主实体（保留的实体）
    merged_entities: list[str]  # 被合并的实体列表
    entity_type: str  # 实体类型


class EntityDeduplicator:
    """智能实体消歧器"""
    
    def __init__(self, output_dir: Path | None = None, business_logger=None):
        """
        初始化实体消歧器
        
        Args:
            output_dir: 输出目录，用于保存中间结果文件
            business_logger: 业务日志记录器，用于遵守index模块日志规范
        """
        self.output_dir = output_dir or Path("entity_deduplication_output")
        self.output_dir.mkdir(exist_ok=True)
        self.business_logger = business_logger
        
        # 中间结果存储
        self.merge_candidates: list[MergeCandidate] = []
        self.merge_candidate_groups: list[MergeCandidateGroup] = []  # 新增：候选组
        self.merge_decisions: list[MergeDecision] = []  # 新增：LLM判断决策
        self.merge_rules: list[MergeRule] = []
        self.replacement_mapping: dict[str, str] = {}
        self.entity_type_mapping: dict[str, str] = {}  # 存储实体名称到类型的映射
        self.entity_info_mapping: dict[str, dict] = {}  # 存储完整的实体信息
    
    def _log_info(self, message: str) -> None:
        """统一的信息日志记录方法，遵守index模块日志规范"""
        if self.business_logger:
            self.business_logger.log_technical_detail(message)
        else:
            # 如果没有business_logger，使用普通logger作为备用
            logger.info(message)
    
    def _log_warning(self, message: str) -> None:
        """统一的警告日志记录方法，遵守index模块日志规范"""
        if self.business_logger:
            self.business_logger.warning(message)
        else:
            # 如果没有business_logger，使用普通logger作为备用
            logger.warning(message)
    
    def _log_error(self, message: str) -> None:
        """统一的错误日志记录方法，遵守index模块日志规范"""
        if self.business_logger:
            self.business_logger.error(message)
        else:
            # 如果没有business_logger，使用普通logger作为备用
            logger.error(message)
    
    def _log_debug(self, message: str) -> None:
        """统一的调试日志记录方法，遵守index模块日志规范"""
        if self.business_logger:
            self.business_logger.debug(message)
        else:
            # 如果没有business_logger，使用普通logger作为备用
            logger.debug(message)
    
    def _flatten_descriptions(self, descriptions_series):
        """
        扁平化description字段，处理嵌套列表问题
        
        Args:
            descriptions_series: pandas Series，包含description数据
            
        Returns:
            扁平化后的描述列表
        """
        flattened = []
        for desc in descriptions_series:
            if isinstance(desc, list):
                # 如果是列表，递归扁平化
                for item in desc:
                    if isinstance(item, list):
                        flattened.extend(item)
                    else:
                        flattened.append(item)
            else:
                # 如果不是列表，直接添加
                flattened.append(desc)
        
        # 去重并保持顺序
        seen = set()
        result = []
        for item in flattened:
            if item not in seen:
                seen.add(item)
                result.append(item)
        
        return result
    
    def _flatten_text_unit_ids(self, text_unit_ids_series):
        """
        扁平化text_unit_ids字段，处理嵌套列表问题
        
        Args:
            text_unit_ids_series: pandas Series，包含text_unit_ids数据
            
        Returns:
            扁平化后的text_unit_ids列表
        """
        flattened = []
        for ids in text_unit_ids_series:
            if isinstance(ids, list):
                # 如果是列表，递归扁平化
                for item in ids:
                    if isinstance(item, list):
                        flattened.extend(item)
                    else:
                        flattened.append(item)
            else:
                # 如果不是列表，直接添加
                flattened.append(ids)
        
        # 去重并保持顺序，处理numpy数组等不可哈希类型
        import numpy as np
        seen = set()
        result = []
        for item in flattened:
            # 处理numpy数组等不可哈希类型
            if isinstance(item, np.ndarray):
                # 将numpy数组转换为元组用于去重检查
                hashable_item = tuple(item.tolist())
                if hashable_item not in seen:
                    seen.add(hashable_item)
                    # 但结果中存储转换后的列表内容
                    result.extend(item.tolist())
            else:
                if item not in seen:
                    seen.add(item)
                    result.append(item)
        
        return result
    
    def _standardize_field_data(self, field_data, field_name: str):
        """
        全面标准化字段数据，确保后续阶段兼容性
        
        Args:
            field_data: 字段数据（可能是Series、list、numpy数组等）
            field_name: 字段名称
            
        Returns:
            标准化后的数据
        """
        if field_name == "description":
            return self._standardize_description_field(field_data)
        elif field_name == "text_unit_ids":
            return self._standardize_text_unit_ids_field(field_data)
        elif field_name in ["source_id", "target_id", "id"]:
            return self._standardize_id_field(field_data)
        else:
            # 对于其他字段，进行通用标准化
            return self._standardize_generic_field(field_data)
    
    def _standardize_description_field(self, desc_data):
        """标准化描述字段"""
        if hasattr(desc_data, '__iter__') and not isinstance(desc_data, str):
            # 如果是可迭代对象（Series、list等），使用现有的扁平化方法
            return self._flatten_descriptions(desc_data)
        else:
            # 单个值处理
            return self._standardize_single_description(desc_data)
    
    def _standardize_single_description(self, desc):
        """标准化单个描述值"""
        import numpy as np
        
        if isinstance(desc, str):
            return [desc]
        elif isinstance(desc, list):
            # 递归扁平化嵌套列表
            flattened = []
            for item in desc:
                if isinstance(item, list):
                    flattened.extend(self._standardize_single_description(item))
                else:
                    flattened.append(str(item))
            return flattened
        elif isinstance(desc, np.ndarray):
            # 处理numpy数组
            return [str(item) for item in desc.tolist()]
        elif hasattr(desc, 'tolist'):
            # 处理其他类似numpy的对象
            return [str(item) for item in desc.tolist()]
        else:
            return [str(desc)]
    
    def _standardize_text_unit_ids_field(self, ids_data):
        """标准化text_unit_ids字段"""
        if hasattr(ids_data, '__iter__') and not isinstance(ids_data, str):
            # 如果是可迭代对象（Series、list等），使用现有的扁平化方法
            return self._flatten_text_unit_ids(ids_data)
        else:
            # 单个值处理
            return self._standardize_single_text_unit_ids(ids_data)
    
    def _standardize_single_text_unit_ids(self, ids):
        """标准化单个text_unit_ids值"""
        import numpy as np
        
        if isinstance(ids, (list, tuple)):
            # 扁平化嵌套列表
            flattened = []
            for item in ids:
                if isinstance(item, (list, tuple)):
                    # 递归处理嵌套列表
                    for sub_item in item:
                        if isinstance(sub_item, np.ndarray):
                            flattened.extend(sub_item.tolist())
                        else:
                            flattened.append(sub_item)
                elif isinstance(item, np.ndarray):
                    flattened.extend(item.tolist())
                else:
                    flattened.append(item)
            
            # 去重并保持顺序，确保所有元素都是可哈希的
            seen = set()
            result = []
            for item in flattened:
                # 确保item是可哈希的，并转换为原始类型
                if isinstance(item, np.ndarray):
                    # numpy数组转换为其内容
                    for sub_item in item.tolist():
                        if sub_item not in seen:
                            seen.add(sub_item)
                            result.append(sub_item)
                else:
                    hashable_item = self._make_hashable(item)
                    if hashable_item not in seen:
                        seen.add(hashable_item)
                        result.append(hashable_item)
            return result
            
        elif isinstance(ids, np.ndarray):
            # 处理numpy数组
            return ids.tolist()
        elif hasattr(ids, 'tolist'):
            # 处理其他类似numpy的对象
            return ids.tolist()
        else:
            return [ids]
    
    def _standardize_id_field(self, id_data):
        """标准化ID字段"""
        import numpy as np
        
        if isinstance(id_data, (list, tuple)):
            return [str(item) for item in id_data]
        elif isinstance(id_data, np.ndarray):
            return [str(item) for item in id_data.tolist()]
        elif hasattr(id_data, 'tolist'):
            return [str(item) for item in id_data.tolist()]
        else:
            return str(id_data)
    
    def _standardize_generic_field(self, field_data):
        """通用字段标准化"""
        import numpy as np
        
        if isinstance(field_data, np.ndarray):
            # numpy数组转换为列表
            return field_data.tolist()
        elif hasattr(field_data, 'tolist') and callable(getattr(field_data, 'tolist')):
            # 其他类似numpy的对象
            return field_data.tolist()
        else:
            # 保持原样
            return field_data
    
    def _make_hashable(self, item):
        """将项目转换为可哈希的形式"""
        import numpy as np
        
        if isinstance(item, (list, tuple)):
            return tuple(self._make_hashable(x) for x in item)
        elif isinstance(item, np.ndarray):
            return tuple(item.tolist())
        elif isinstance(item, dict):
            return tuple(sorted((k, self._make_hashable(v)) for k, v in item.items()))
        else:
            return item
    
    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        全面标准化DataFrame中的所有字段
        
        Args:
            df: 需要标准化的DataFrame
            
        Returns:
            标准化后的DataFrame
        """
        if df.empty:
            return df
        
        standardized_df = df.copy()
        
        # 标准化已知的问题字段
        problematic_fields = ["description", "text_unit_ids", "source_id", "target_id", "id"]
        
        for field in problematic_fields:
            if field in standardized_df.columns:
                self._log_debug(f"标准化字段: {field}")
                try:
                    standardized_df[field] = standardized_df[field].apply(
                        lambda x: self._standardize_field_data(x, field)
                    )
                except Exception as e:
                    self._log_warning(f"标准化字段 {field} 时出错: {str(e)}")
        
        # 检查并标准化其他可能包含numpy数组的字段
        for column in standardized_df.columns:
            if column not in problematic_fields:
                try:
                    # 检查是否有numpy数组
                    sample_value = standardized_df[column].iloc[0] if len(standardized_df) > 0 else None
                    if sample_value is not None and hasattr(sample_value, 'tolist'):
                        self._log_debug(f"发现numpy数组字段，进行标准化: {column}")
                        standardized_df[column] = standardized_df[column].apply(
                            lambda x: self._standardize_generic_field(x)
                        )
                except Exception as e:
                    self._log_debug(f"检查字段 {column} 时出错: {str(e)}")
        
        return standardized_df
    
    def step1_basic_merge(self, entities_df: pd.DataFrame) -> pd.DataFrame:
        """
        第一步：基础合并逻辑，按 title+type 合并实体
        
        Args:
            entities_df: 原始实体DataFrame
            
        Returns:
            基础合并后的实体DataFrame
        """
        self._log_info("执行第一步：基础实体合并")
        
        if entities_df.empty:
            self._log_warning("实体DataFrame为空，跳过基础合并")
            return entities_df
        
        # 检查必要的列
        required_columns = ["title", "type"]
        missing_columns = [col for col in required_columns if col not in entities_df.columns]
        if missing_columns:
            self._log_error(f"实体DataFrame缺少必要的列: {missing_columns}")
            raise ValueError(f"实体数据缺少必要的列: {missing_columns}")
        
        # 按 title + type 分组合并
        merged_entities = (
            entities_df.groupby(["title", "type"], sort=False)
            .agg({
                "description": lambda x: self._standardize_field_data(x, "description") if "description" in entities_df.columns else [],
                "text_unit_ids": lambda x: self._standardize_field_data(x, "text_unit_ids") if "text_unit_ids" in entities_df.columns else [],
                "frequency": "sum" if "frequency" in entities_df.columns else "count"
            })
            .reset_index()
        )
        
        self._log_info(f"基础合并完成：{len(entities_df)} -> {len(merged_entities)} 个实体")
        
        # 全面标准化数据，确保后续阶段兼容性
        self._log_info("执行全面数据标准化，确保后续阶段兼容性")
        standardized_entities = self._standardize_dataframe(merged_entities)
        
        # 备份实体数据原始内容
        self._save_entity_source_backup(standardized_entities)
        
        return standardized_entities
    
    def _save_entity_source_backup(self, entities_df: pd.DataFrame):
        """保存实体数据原始内容作为备份"""
        output_file = self.output_dir / "entity_source.json"
        
        # 将DataFrame转换为字典列表
        entities_data = entities_df.to_dict('records')
        
        # 保存为JSON文件
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(entities_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"实体数据原始内容已备份到: {output_file}")
    
    def step2_generate_merge_candidates(self, entities_df: pd.DataFrame, relationships_df: pd.DataFrame) -> list[MergeCandidateGroup]:
        """
        第二步：基于关系生成实体合并候选组
        
        优化逻辑：
        1. 基于关系节点B，找到所有与B有关系的实体[A,C,D,Y,Z]
        2. 按类型分组：A(公司), C(公司), Y(公司), Z(公司), D(个人)
        3. 生成候选组：同类型实体组成候选组，如[A,C,Y,Z]公司组
        4. 提高效率：LLM一次性判断整个组内哪些实体可以合并
        
        Args:
            entities_df: 实体DataFrame
            relationships_df: 关系DataFrame
            
        Returns:
            合并候选组列表
        """
        self._log_info("执行第二步：生成实体合并候选组")
        
        if relationships_df.empty:
            self._log_warning("关系DataFrame为空，无法生成合并候选")
            return []
        
        # 构建实体到关系的映射
        entity_relations = {}
        for _, rel in relationships_df.iterrows():
            source = rel.get("source", "")
            target = rel.get("target", "")
            
            if source not in entity_relations:
                entity_relations[source] = set()
            if target not in entity_relations:
                entity_relations[target] = set()
                
            entity_relations[source].add(target)
            entity_relations[target].add(source)
        
        # 构建实体信息映射
        entity_info = {}
        for _, entity in entities_df.iterrows():
            title = entity.get("title", "")
            entity_type = entity.get("type", "")
            entity_data = {
                "type": entity_type,
                "description": entity.get("description", ""),
                "frequency": entity.get("frequency", 0)
            }
            entity_info[title] = entity_data
            
            # 更新实体类型映射和完整信息映射
            self.entity_type_mapping[title] = entity_type
            self.entity_info_mapping[title] = entity_data
        
        # 生成合并候选组
        merge_candidate_groups = []
        processed_groups = set()
        
        # 遍历每个关系节点，找到所有相关的实体
        for relation_node, related_entities in entity_relations.items():
            if relation_node not in entity_info:
                continue
                
            # 按实体类型分组相关实体
            type_groups = {}
            for related_entity in related_entities:
                if related_entity in entity_info:
                    entity_type = entity_info[related_entity]["type"]
                    if entity_type not in type_groups:
                        type_groups[entity_type] = []
                    type_groups[entity_type].append(related_entity)
            
            # 为每个类型组生成候选组
            for entity_type, entities_in_type in type_groups.items():
                if len(entities_in_type) >= 2:  # 至少需要2个同类型实体
                    # 创建组ID，避免重复处理
                    group_key = tuple(sorted(entities_in_type))
                    if group_key in processed_groups:
                        continue
                    processed_groups.add(group_key)
                    
                    # 创建实体候选对象列表
                    entity_candidates = []
                    for entity_title in entities_in_type:
                        entity_relations_set = entity_relations.get(entity_title, set())
                        candidate = EntityCandidate(
                            title=entity_title,
                            type=entity_type,
                            description=entity_info[entity_title]["description"],
                            frequency=entity_info[entity_title]["frequency"],
                            related_entities=list(entity_relations_set)
                        )
                        entity_candidates.append(candidate)
                    
                    # 计算共同关系节点
                    if entity_candidates:
                        shared_relations = set(entity_candidates[0].related_entities)
                        for candidate in entity_candidates[1:]:
                            shared_relations = shared_relations.intersection(set(candidate.related_entities))
                        
                        # 创建候选组
                        candidate_group = MergeCandidateGroup(
                            entities=entity_candidates,
                            entity_type=entity_type,
                            shared_relations=list(shared_relations),
                            group_id=f"{entity_type}_{len(entities_in_type)}_{hash(group_key) % 10000}"
                        )
                        
                        merge_candidate_groups.append(candidate_group)
        
        self.merge_candidate_groups = merge_candidate_groups
        self._log_info(f"生成合并候选组：{len(merge_candidate_groups)} 个候选组")
        
        # 保存合并候选组到文件
        self._save_merge_candidate_groups()
        
        return merge_candidate_groups
    
    def _save_merge_candidates(self):
        """保存合并候选到文件"""
        candidates_data = []
        for candidate in self.merge_candidates:
            candidates_data.append({
                "entity1": {
                    "title": candidate.entity1.title,
                    "type": candidate.entity1.type,
                    "description": candidate.entity1.description,
                    "frequency": candidate.entity1.frequency,
                    "related_entities": candidate.entity1.related_entities
                },
                "entity2": {
                    "title": candidate.entity2.title,
                    "type": candidate.entity2.type,
                    "description": candidate.entity2.description,
                    "frequency": candidate.entity2.frequency,
                    "related_entities": candidate.entity2.related_entities
                },
                "shared_relations": candidate.shared_relations
            })
        
        output_file = self.output_dir / "merge_candidates.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(candidates_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"合并候选已保存到: {output_file}")
    
    def _save_merge_candidate_groups(self):
        """保存合并候选组到文件"""
        groups_data = []
        for group in self.merge_candidate_groups:
            entities_data = []
            for entity in group.entities:
                entities_data.append({
                    "title": entity.title,
                    "type": entity.type,
                    "description": entity.description,
                    "frequency": entity.frequency,
                    "related_entities": entity.related_entities
                })
            
            groups_data.append({
                "group_id": group.group_id,
                "entity_type": group.entity_type,
                "entities": entities_data,
                "shared_relations": group.shared_relations,
                "entity_count": len(group.entities)
            })
        
        output_file = self.output_dir / "merge_candidate_groups.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(groups_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"合并候选组已保存到: {output_file}")
    
    async def step3_llm_entity_disambiguation(self, model: ChatModel, language: str = "简体中文", detailed: bool = False, num_threads: int = 4, callbacks=None) -> list[tuple[str, str]]:
        """
        第三步：使用大模型进行实体消歧判断（优化版）
        
        优化逻辑：
        1. 处理候选组而不是候选对
        2. 一次性判断整个组内哪些实体可以合并
        3. 提高效率，减少LLM调用次数
        
        Args:
            model: 大语言模型
            language: 语言设置
            detailed: 是否使用详细提示词
            num_threads: 并发线程数，默认为4
            callbacks: 工作流回调对象，用于进度跟踪
            
        Returns:
            应该合并的实体对列表 [(entity1, entity2), ...]
        """
        self._log_info("执行第三步：大模型实体消歧判断（优化版）")
        
        if not self.merge_candidate_groups:
            self._log_warning("没有合并候选组，跳过LLM判断")
            return []
        
        # 选择提示词模板
        base_prompt = ENTITY_DISAMBIGUATION_PROMPT_DETAILED if detailed else ENTITY_DISAMBIGUATION_PROMPT
        prompt_type = "详细版" if detailed else "基础版"
        self._log_info(f"使用{prompt_type}实体消歧提示词模板")
        
        # 将候选组转换为DataFrame以使用derive_from_rows框架
        import pandas as pd
        from azathoth.index.utils.derive_from_rows import derive_from_rows
        
        groups_df = pd.DataFrame([
            {
                "group_id": group.group_id,
                "group": group
            }
            for group in self.merge_candidate_groups
        ])
        
        self._log_info(f"开始并发处理 {len(groups_df)} 个候选组，并发数: {num_threads}")
        
        # 设置BusinessLogger进度跟踪
        if self.business_logger:
            self.business_logger.set_llm_progress(
                total_count=len(groups_df),
                operation_name="实体消歧"
            )
        
        # 定义单个组的处理函数
        async def process_group(row: pd.Series) -> list[MergeDecision]:
            """处理单个候选组"""
            group = row["group"]
            group_prompt = self._build_group_prompt(group, base_prompt, language)
            
            try:
                # 调用大模型
                response = await model.achat(group_prompt)
                group_results = self._parse_llm_response(response.output.content)
                
                self._log_info(f"处理候选组完成: {group.group_id}, 解析到 {len(group_results)} 个决策")
                return group_results
                
            except Exception as e:
                self._log_error(f"LLM处理候选组失败: {group.group_id}, 错误: {str(e)}")
                return []
        
        # 使用derive_from_rows进行并发处理
        from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
        effective_callbacks = callbacks or NoopWorkflowCallbacks()
        
        results = await derive_from_rows(
            input=groups_df,
            transform=process_group,
            callbacks=effective_callbacks,
            num_threads=num_threads
        )
        
        # 汇总所有结果
        all_decisions = []
        for result in results:
            if result is not None:
                all_decisions.extend(result)
        
        # 存储完整的决策信息
        self.merge_decisions = all_decisions
        
        # 提取需要合并的实体对（保持向后兼容）
        merge_pairs = []
        for decision in all_decisions:
            if decision.should_merge:
                merge_pairs.append((decision.entity1, decision.entity2))
        
        self._log_info(f"LLM消歧完成：{len(all_decisions)} 个决策，其中 {len(merge_pairs)} 个实体对需要合并")
        
        # 清除BusinessLogger进度跟踪
        if self.business_logger:
            self.business_logger.clear_llm_progress()
        
        # 保存完整的LLM判断结果
        self._save_llm_decisions(all_decisions)
        
        return merge_pairs
    
    
    def _build_batch_prompt(self, candidates: list[MergeCandidate], base_prompt: str, language: str) -> str:
        """构建批次处理提示词"""
        prompt = base_prompt + "\n\n## 需要判断的实体对\n\n"
        
        for i, candidate in enumerate(candidates, 1):
            prompt += f"### 实体对 {i}\n\n"
            
            # 实体1信息
            prompt += f"**实体1**: {candidate.entity1.title}\n"
            prompt += f"- 类型: {candidate.entity1.type}\n"
            prompt += f"- 描述: {self._format_description(candidate.entity1.description)}\n"
            prompt += f"- 频率: {candidate.entity1.frequency}\n"
            prompt += f"- 相关实体: {', '.join(candidate.entity1.related_entities[:5])}\n\n"
            
            # 实体2信息
            prompt += f"**实体2**: {candidate.entity2.title}\n"
            prompt += f"- 类型: {candidate.entity2.type}\n"
            prompt += f"- 描述: {self._format_description(candidate.entity2.description)}\n"
            prompt += f"- 频率: {candidate.entity2.frequency}\n"
            prompt += f"- 相关实体: {', '.join(candidate.entity2.related_entities[:5])}\n\n"
            
            # 共同关系
            prompt += f"**共同关系节点**: {', '.join(candidate.shared_relations[:5])}\n\n"
            prompt += "---\n\n"
        
        prompt += "\n请按照指定格式输出每个实体对的判断结果。"
        return prompt
    
    def _build_group_prompt(self, group: MergeCandidateGroup, base_prompt: str, language: str) -> str:
        """构建候选组处理提示词"""
        prompt = base_prompt + "\n\n## 需要判断的实体组\n\n"
        
        prompt += f"### 候选组 {group.group_id}\n\n"
        prompt += f"**实体类型**: {group.entity_type}\n"
        prompt += f"**实体数量**: {len(group.entities)}\n"
        prompt += f"**共同关系节点**: {', '.join(group.shared_relations[:5])}\n\n"
        
        prompt += "**候选实体列表**:\n\n"
        for i, entity in enumerate(group.entities, 1):
            prompt += f"**实体 {i}**: {entity.title}\n"
            prompt += f"- 类型: {entity.type}\n"
            prompt += f"- 描述: {self._format_description(entity.description)}\n"
            prompt += f"- 频率: {entity.frequency}\n"
            prompt += f"- 相关实体: {', '.join(entity.related_entities[:5])}\n\n"
        
        prompt += "---\n\n"
        prompt += "**任务**: 请分析上述实体组，判断哪些实体应该合并。\n"
        prompt += "**注意**: 这些实体都有共同的关系节点，且类型相同，请仔细判断它们是否指向同一个真实世界的对象。\n\n"
        prompt += "请按照指定格式输出每个应该合并的实体对。"
        
        return prompt
    
    def _format_description(self, description) -> str:
        """格式化描述信息"""
        if not description:
            return "无描述"
        
        if isinstance(description, list):
            if len(description) == 0:
                return "无描述"
            elif len(description) == 1:
                return str(description[0])
            else:
                return f"{description[0]} (共{len(description)}条描述)"
        
        return str(description)
    
    def _parse_llm_response(self, response_content: str) -> list[MergeDecision]:
        """解析LLM响应，提取完整的判断信息"""
        decisions = []
        
        # 记录原始响应用于调试
        self._log_debug(f"LLM原始响应: {response_content[:500]}...")
        
        # 处理可能的代码块格式
        content = response_content.strip()
        if content.startswith("```") and content.endswith("```"):
            # 移除代码块标记
            lines = content.split('\n')[1:-1]
        else:
            lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # 跳过空行和注释
            if not line or line.startswith('#') or line.startswith('//'):
                i += 1
                continue
            
            # 查找MERGE或KEEP_SEPARATE指令
            if "MERGE:" in line or "KEEP_SEPARATE:" in line:
                try:
                    decision = self._parse_decision_block(lines, i)
                    if decision:
                        decisions.append(decision)
                        self._log_debug(f"解析到决策: {decision.entity1} {'-> 合并' if decision.should_merge else '<-> 不合并'} {decision.entity2}")
                except Exception as e:
                    self._log_warning(f"解析决策块失败: {line}, 错误: {str(e)}")
                
                i += 1
            # 也尝试处理不带前缀的格式
            elif "->" in line and not line.startswith("KEEP_SEPARATE"):
                try:
                    decision = self._parse_simple_merge_line(line)
                    if decision:
                        decisions.append(decision)
                        self._log_debug(f"解析到简单合并对: {decision.entity1} -> {decision.entity2}")
                except Exception as e:
                    self._log_warning(f"解析简单合并指令失败: {line}, 错误: {str(e)}")
                
                i += 1
            else:
                i += 1
        
        self._log_info(f"成功解析到 {len(decisions)} 个决策")
        return decisions
    
    def _parse_decision_block(self, lines: list[str], start_idx: int) -> MergeDecision:
        """解析单个决策块，提取实体、理由、置信度等信息"""
        line = lines[start_idx].strip()
        
        # 判断是合并还是分离
        should_merge = "MERGE:" in line
        prefix = "MERGE:" if should_merge else "KEEP_SEPARATE:"
        
        # 提取实体对
        entity_part = line.split(prefix)[1].strip()
        
        # 处理可能的代码块格式
        if entity_part.startswith("```"):
            entity_part = entity_part[3:].strip()
        if entity_part.endswith("```"):
            entity_part = entity_part[:-3].strip()
        
        # 查找箭头符号
        arrow = "->" if should_merge else "<->"
        if arrow not in entity_part:
            return None
        
        parts = entity_part.split(arrow)
        if len(parts) != 2:
            return None
        
        entity1 = parts[0].strip().strip('"').strip("'").strip()
        entity2 = parts[1].strip().strip('"').strip("'").strip()
        
        # 验证实体名称
        if not entity1 or not entity2 or entity1 == entity2:
            return None
        
        # 提取附加信息（类型、理由、置信度）
        entity_type = ""
        reason = ""
        confidence = ""
        
        # 查看后续几行是否包含附加信息
        for i in range(start_idx + 1, min(start_idx + 4, len(lines))):
            if i >= len(lines):
                break
            
            next_line = lines[i].strip()
            if not next_line:
                continue
            
            # 如果遇到新的决策行，停止
            if "MERGE:" in next_line or "KEEP_SEPARATE:" in next_line or "->" in next_line:
                break
            
            # 提取类型信息
            if next_line.startswith("类型:") or next_line.startswith("类型："):
                entity_type = next_line.split(":", 1)[1].strip() if ":" in next_line else next_line.split("：", 1)[1].strip()
            
            # 提取理由信息
            elif next_line.startswith("理由:") or next_line.startswith("理由："):
                reason = next_line.split(":", 1)[1].strip() if ":" in next_line else next_line.split("：", 1)[1].strip()
            
            # 提取置信度信息
            elif next_line.startswith("置信度:") or next_line.startswith("置信度："):
                confidence = next_line.split(":", 1)[1].strip() if ":" in next_line else next_line.split("：", 1)[1].strip()
        
        return MergeDecision(
            entity1=entity1,
            entity2=entity2,
            should_merge=should_merge,
            entity_type=entity_type,
            reason=reason,
            confidence=confidence
        )
    
    def _parse_simple_merge_line(self, line: str) -> MergeDecision:
        """解析简单的合并行（无前缀格式）"""
        parts = line.split("->")
        if len(parts) != 2:
            return None
        
        entity1 = parts[0].strip().strip('"').strip("'").strip()
        entity2 = parts[1].strip().strip('"').strip("'").strip()
        
        if entity1 and entity2 and entity1 != entity2:
            return MergeDecision(
                entity1=entity1,
                entity2=entity2,
                should_merge=True,
                entity_type="",
                reason="简单格式解析，无详细理由",
                confidence=""
            )
        
        return None
    
    def _save_llm_decisions(self, decisions: list[MergeDecision]):
        """保存完整的LLM判断决策"""
        # 分离合并和不合并的决策
        merge_decisions = [d for d in decisions if d.should_merge]
        keep_separate_decisions = [d for d in decisions if not d.should_merge]
        
        results_data = {
            "total_decisions": len(decisions),
            "merge_count": len(merge_decisions),
            "keep_separate_count": len(keep_separate_decisions),
            "merge_decisions": [
                {
                    "entity1": decision.entity1,
                    "entity2": decision.entity2,
                    "entity_type": decision.entity_type,
                    "reason": decision.reason,
                    "confidence": decision.confidence
                }
                for decision in merge_decisions
            ],
            "keep_separate_decisions": [
                {
                    "entity1": decision.entity1,
                    "entity2": decision.entity2,
                    "entity_type": decision.entity_type,
                    "reason": decision.reason,
                    "confidence": decision.confidence
                }
                for decision in keep_separate_decisions
            ],
            # 保持向后兼容性
            "total_pairs": len(merge_decisions),
            "merge_pairs": [
                {"entity1": decision.entity1, "entity2": decision.entity2}
                for decision in merge_decisions
            ]
        }
        
        output_file = self.output_dir / "llm_disambiguation_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"LLM判断结果已保存到: {output_file}")
        self._log_info(f"总决策数: {len(decisions)}, 合并: {len(merge_decisions)}, 不合并: {len(keep_separate_decisions)}")
    
    def _save_llm_results(self, merge_pairs: list[tuple[str, str]]):
        """保存LLM判断结果（向后兼容方法）"""
        results_data = {
            "total_pairs": len(merge_pairs),
            "merge_pairs": [{"entity1": pair[0], "entity2": pair[1]} for pair in merge_pairs]
        }
        
        output_file = self.output_dir / "llm_disambiguation_results_legacy.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"LLM判断结果（兼容格式）已保存到: {output_file}")
    
    def step4_calculate_merge_groups(self, merge_pairs: list[tuple[str, str]]) -> list[MergeRule]:
        """
        第四步：计算合并组，处理传递性合并
        
        Args:
            merge_pairs: LLM判断的合并对列表
            
        Returns:
            合并规则列表
        """
        self._log_info("执行第四步：计算合并组")
        
        if not merge_pairs:
            self._log_warning("没有合并对，跳过合并组计算")
            return []
        
        # 构建合并图
        merge_graph = {}
        for entity1, entity2 in merge_pairs:
            if entity1 not in merge_graph:
                merge_graph[entity1] = set()
            if entity2 not in merge_graph:
                merge_graph[entity2] = set()
            merge_graph[entity1].add(entity2)
            merge_graph[entity2].add(entity1)
        
        # 使用Union-Find算法找到连通分量
        visited = set()
        merge_groups = []
        
        for entity in merge_graph:
            if entity not in visited:
                # 找到包含该实体的连通分量
                group = self._find_connected_component(entity, merge_graph, visited)
                if len(group) > 1:  # 只处理有多个实体的组
                    # 选择频率最高的实体作为主实体
                    primary_entity = self._select_primary_entity(group)
                    merged_entities = [e for e in group if e != primary_entity]
                    
                    # 获取实体类型（这里需要从原始数据中获取）
                    entity_type = self._get_entity_type(primary_entity)
                    
                    merge_rule = MergeRule(
                        primary_entity=primary_entity,
                        merged_entities=merged_entities,
                        entity_type=entity_type
                    )
                    merge_groups.append(merge_rule)
        
        self.merge_rules = merge_groups
        self._log_info(f"计算合并组完成：{len(merge_groups)} 个合并组")
        
        # 保存合并规则
        self._save_merge_rules()
        
        return merge_groups
    
    def _find_connected_component(self, start_entity: str, graph: dict[str, set[str]], visited: set[str]) -> set[str]:
        """使用DFS找到连通分量"""
        component = set()
        stack = [start_entity]
        
        while stack:
            entity = stack.pop()
            if entity not in visited:
                visited.add(entity)
                component.add(entity)
                stack.extend(graph.get(entity, set()))
        
        return component
    
    def _select_primary_entity(self, entities: set[str]) -> str:
        """选择主实体，基于频率和描述质量"""
        if not entities:
            return ""
        
        # 如果只有一个实体，直接返回
        if len(entities) == 1:
            return list(entities)[0]
        
        # 根据频率和描述质量选择主实体
        best_entity = None
        best_score = -1
        
        for entity in entities:
            # 计算实体质量分数
            frequency = self._get_entity_frequency(entity)
            description_quality = self._get_description_quality(entity)
            
            # 综合评分：频率权重0.7，描述质量权重0.3
            score = frequency * 0.7 + description_quality * 0.3
            
            if score > best_score:
                best_score = score
                best_entity = entity
        
        return best_entity or sorted(entities)[0]
    
    def _get_entity_frequency(self, entity_title: str) -> int:
        """获取实体频率"""
        entity_info = self.entity_info_mapping.get(entity_title, {})
        return entity_info.get("frequency", 1)
    
    def _get_description_quality(self, entity_title: str) -> float:
        """获取描述质量分数（0-1）"""
        entity_info = self.entity_info_mapping.get(entity_title, {})
        description = entity_info.get("description", "")
        
        if not description:
            return 0.0
        
        # 基于描述长度和内容质量计算分数
        length_score = min(len(str(description)) / 100, 1.0)  # 长度分数，最多1.0
        
        # 检查描述是否包含有用信息
        content_score = 0.5  # 基础分数
        if isinstance(description, list) and len(description) > 0:
            content_score = min(len(description) / 5, 1.0)  # 描述数量分数
        elif isinstance(description, str) and len(description.strip()) > 10:
            content_score = 0.8  # 有意义的字符串描述
        
        return (length_score + content_score) / 2
    
    def _get_entity_type(self, entity_title: str) -> str:
        """获取实体类型"""
        return self.entity_type_mapping.get(entity_title, "未知类型")
    
    def _save_merge_rules(self):
        """保存合并规则"""
        rules_data = []
        for rule in self.merge_rules:
            rules_data.append({
                "primary_entity": rule.primary_entity,
                "merged_entities": rule.merged_entities,
                "entity_type": rule.entity_type
            })
        
        output_file = self.output_dir / "merge_rules.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(rules_data, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"合并规则已保存到: {output_file}")
    
    def step5_merge_entities(self, entities_df: pd.DataFrame) -> pd.DataFrame:
        """
        第五步：执行实体合并
        
        Args:
            entities_df: 原始实体DataFrame
            
        Returns:
            合并后的实体DataFrame
        """
        self._log_info("执行第五步：实体合并")
        
        if not self.merge_rules:
            self._log_warning("没有合并规则，跳过实体合并")
            return entities_df
        
        # 构建替换映射
        self.replacement_mapping = {}
        for rule in self.merge_rules:
            for merged_entity in rule.merged_entities:
                self.replacement_mapping[merged_entity] = rule.primary_entity
        
        # 应用替换映射
        merged_entities = entities_df.copy()
        merged_entities["title"] = merged_entities["title"].replace(self.replacement_mapping)
        
        # 重新执行基础合并
        final_entities = self.step1_basic_merge(merged_entities)
        
        self._log_info(f"实体合并完成：{len(entities_df)} -> {len(final_entities)} 个实体")
        
        # 保存替换映射
        self._save_replacement_mapping()
        
        return final_entities
    
    def _save_replacement_mapping(self):
        """保存替换映射"""
        output_file = self.output_dir / "replacement_mapping.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.replacement_mapping, f, ensure_ascii=False, indent=2)
        
        self._log_info(f"替换映射已保存到: {output_file}")
    
    def step6_merge_relationships(self, relationships_df: pd.DataFrame) -> pd.DataFrame:
        """
        第六步：合并关系
        
        Args:
            relationships_df: 原始关系DataFrame
            
        Returns:
            合并后的关系DataFrame
        """
        self._log_info("执行第六步：关系合并")
        
        if relationships_df.empty:
            self._log_warning("关系DataFrame为空，跳过关系合并")
            return relationships_df
        
        # 应用实体替换映射到关系
        merged_relationships = relationships_df.copy()
        merged_relationships["source"] = merged_relationships["source"].replace(self.replacement_mapping)
        merged_relationships["target"] = merged_relationships["target"].replace(self.replacement_mapping)
        
        # 执行关系合并
        final_relationships = (
            merged_relationships.groupby(["source", "target"], sort=False)
            .agg({
                "description": lambda x: list(x) if "description" in merged_relationships.columns else [],
                "text_unit_ids": lambda x: list(x) if "text_unit_ids" in merged_relationships.columns else [],
                "weight": "sum" if "weight" in merged_relationships.columns else "count"
            })
            .reset_index()
        )
        
        self._log_info(f"关系合并完成：{len(relationships_df)} -> {len(final_relationships)} 个关系")
        
        # 全面标准化关系数据，确保后续阶段兼容性
        self._log_info("执行关系数据标准化，确保后续阶段兼容性")
        standardized_relationships = self._standardize_dataframe(final_relationships)
        
        return standardized_relationships
    
    async def run_full_deduplication(
        self, 
        entities_df: pd.DataFrame, 
        relationships_df: pd.DataFrame,
        model: ChatModel,
        language: str = "简体中文",
        num_threads: int = 4,
        callbacks=None
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        运行完整的实体消歧流程
        
        Args:
            entities_df: 原始实体DataFrame
            relationships_df: 原始关系DataFrame
            model: 大语言模型
            language: 语言设置
            num_threads: 并发线程数，默认为4
            callbacks: 工作流回调对象，用于进度跟踪
            
        Returns:
            消歧后的实体和关系DataFrame
        """
        self._log_info("开始执行完整实体消歧流程")
        
        # 第一步：基础合并
        step1_entities = self.step1_basic_merge(entities_df)
        
        # 第二步：生成合并候选组
        merge_candidate_groups = self.step2_generate_merge_candidates(step1_entities, relationships_df)
        
        if not merge_candidate_groups:
            self._log_info("没有找到合并候选组，返回基础合并结果")
            return step1_entities, relationships_df
        
        # 第三步：LLM消歧判断
        merge_pairs = await self.step3_llm_entity_disambiguation(model, language, detailed=True, num_threads=num_threads, callbacks=callbacks)
        
        if not merge_pairs:
            self._log_info("LLM判断无需合并，返回基础合并结果")
            return step1_entities, relationships_df
        
        # 第四步：计算合并组
        merge_rules = self.step4_calculate_merge_groups(merge_pairs)
        
        if not merge_rules:
            self._log_info("没有合并规则，返回基础合并结果")
            return step1_entities, relationships_df
        
        # 第五步：合并实体
        final_entities = self.step5_merge_entities(step1_entities)
        
        # 第六步：合并关系
        final_relationships = self.step6_merge_relationships(relationships_df)
        
        # 最终数据标准化检查，确保输出数据完全兼容
        self._log_info("执行最终数据标准化检查")
        final_standardized_entities = self._standardize_dataframe(final_entities)
        final_standardized_relationships = self._standardize_dataframe(final_relationships)
        
        self._log_info("实体消歧流程完成，数据已全面标准化")
        return final_standardized_entities, final_standardized_relationships
