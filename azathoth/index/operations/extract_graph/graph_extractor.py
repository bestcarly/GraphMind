


"""A module containing 'GraphExtractionResult' and 'GraphExtractor' models."""

import json
import logging
import re
import traceback
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

import networkx as nx

from azathoth.config.defaults import azathoth_config_defaults
from azathoth.index.typing.error_handler import ErrorHandlerFn
from azathoth.index.utils.string import clean_str
from azathoth.language_model.protocol.base import ChatModel
from azathoth.prompts.index.extract_graph import (
    CONTINUE_PROMPT,
    GRAPH_EXTRACTION_PROMPT,
    LOOP_PROMPT,
)
from azathoth.query.llm.text_utils import try_parse_json_object

DEFAULT_TUPLE_DELIMITER = "<|>"
DEFAULT_RECORD_DELIMITER = "##"
DEFAULT_COMPLETION_DELIMITER = "<|COMPLETE|>"
DEFAULT_ENTITY_TYPES = ["organization", "person", "geo", "event"]

log = logging.getLogger(__name__)


class DataFormat(Enum):
    """支持的数据格式枚举."""
    TUPLE = "tuple"
    JSON = "json"
    UNKNOWN = "unknown"


class ParsedEntity:
    """解析后的实体数据结构."""

    def __init__(self, name: str, entity_type: str, description: str):
        self.name = name.upper()  # 统一转换为大写
        self.title = self.name  # 添加title属性以兼容后续处理
        self.type = entity_type.upper()
        self.description = description


class ParsedRelationship:
    """解析后的关系数据结构."""

    def __init__(self, source: str, target: str, description: str, weight: float = 1.0):
        self.source = source.upper()  # 统一转换为大写
        self.target = target.upper()
        self.description = description
        self.weight = weight


class DataParser(ABC):
    """数据解析器抽象基类."""
    
    @abstractmethod
    def can_parse(self, data: str) -> bool:
        """判断是否能解析此格式的数据."""
    
    @abstractmethod
    def parse(self, data: str, source_doc_id: int) -> tuple[list[ParsedEntity], list[ParsedRelationship]]:
        """解析数据并返回实体和关系列表."""


class TupleDataParser(DataParser):
    """元组格式数据解析器."""
    
    def __init__(self, tuple_delimiter: str, record_delimiter: str):
        self.tuple_delimiter = tuple_delimiter
        self.record_delimiter = record_delimiter
    
    def can_parse(self, data: str) -> bool:
        """检测是否为元组格式."""
        # 检查是否包含元组格式的特征
        return (
            self.tuple_delimiter in data 
            and ('"entity"' in data or '"relationship"' in data)
            and not data.strip().startswith('[')
        )
    
    def parse(self, data: str, source_doc_id: int) -> tuple[list[ParsedEntity], list[ParsedRelationship]]:
        """解析元组格式数据."""
        entities = []
        relationships = []
        
        records = [r.strip() for r in data.split(self.record_delimiter)]
        
        for record in records:
            record = re.sub(r"^\(|\)$", "", record.strip())
            record_attributes = record.split(self.tuple_delimiter)
            
            if record_attributes[0] == '"entity"' and len(record_attributes) >= 4:
                entity = ParsedEntity(
                    name=clean_str(record_attributes[1]),
                    entity_type=clean_str(record_attributes[2]),
                    description=clean_str(record_attributes[3])
                )
                entities.append(entity)
            
            elif record_attributes[0] == '"relationship"' and len(record_attributes) >= 5:
                try:
                    weight = float(record_attributes[-1])
                except ValueError:
                    weight = 1.0
                
                relationship = ParsedRelationship(
                    source=clean_str(record_attributes[1]),
                    target=clean_str(record_attributes[2]),
                    description=clean_str(record_attributes[3]),
                    weight=weight
                )
                relationships.append(relationship)
        
        return entities, relationships


def try_parse_json_array(input_str: str, verbose: bool = True) -> tuple[str, list]:
    """基于现有工具的JSON数组解析函数."""
    # 先进行基本的清理，复用现有工具的清理逻辑
    cleaned_input = input_str.strip()
    
    # 移除markdown标记
    if cleaned_input.startswith("```json"):
        cleaned_input = cleaned_input[7:]  # 移除 ```json
    elif cleaned_input.startswith("```"):
        cleaned_input = cleaned_input[3:]  # 移除 ```
    
    if cleaned_input.endswith("```"):
        cleaned_input = cleaned_input[:-3]  # 移除末尾的 ```
    
    cleaned_input = cleaned_input.strip()
    
    # 基本的字符串清理
    cleaned_input = (
        cleaned_input.replace("{{", "{")
        .replace("}}", "}")
        .replace('"[{', "[{")
        .replace('}]"', "}]")
        .replace("\\n", " ")
        .replace("\r", "")
    )
    
    # 尝试直接解析为数组
    try:
        result = json.loads(cleaned_input)
        if isinstance(result, list):
            # 对解析成功的数组进行格式标准化
            standardized_result = _standardize_json_format(result, verbose)
            return cleaned_input, standardized_result
        elif isinstance(result, dict):
            # 如果是单个对象，包装成数组
            return cleaned_input, [result]
    except json.JSONDecodeError as e:
        if verbose:
            log.debug("Initial JSON parse failed: %s", e)
    
    # 尝试查找数组模式
    array_pattern = r"\[(.*)\]"
    match = re.search(array_pattern, cleaned_input, re.DOTALL)
    if match:
        array_content = "[" + match.group(1) + "]"
        try:
            result = json.loads(array_content)
            if isinstance(result, list):
                # 对解析成功的数组进行格式标准化
                standardized_result = _standardize_json_format(result, verbose)
                return array_content, standardized_result
        except json.JSONDecodeError:
            if verbose:
                log.debug("Array pattern parse failed")
    
    # 如果都失败了，尝试使用json_repair
    try:
        from json_repair import repair_json
        repaired = str(repair_json(json_str=cleaned_input, return_objects=False))
        result = json.loads(repaired)
        if isinstance(result, list):
            # 对解析成功的数组进行格式标准化
            standardized_result = _standardize_json_format(result, verbose)
            return repaired, standardized_result
        elif isinstance(result, dict):
            return repaired, [result]
    except Exception as e:
        if verbose:
            log.debug("JSON repair failed: %s", e)
    
    return input_str, []


def _standardize_json_format(data: list, verbose: bool = True) -> list:
    """
    标准化JSON格式，将各种可能的格式转换为统一的平铺格式.
    
    支持的输入格式：
    1. 平铺格式：[{entity1}, {relationship1}, {entity2}, ...]
    2. 嵌套格式：[[{entity1}, {entity2}], [{relationship1}, {relationship2}]]
    3. 混合格式：处理各种不规则的嵌套情况
    
    返回统一的平铺格式：[{entity1}, {entity2}, {relationship1}, {relationship2}, ...]
    """
    if not isinstance(data, list) or len(data) == 0:
        return data
    
    # 检查是否为嵌套格式（第一个元素是列表）
    if isinstance(data[0], list):
        if verbose:
            log.debug("检测到嵌套JSON格式，开始扁平化处理")
        
        flattened = []
        entities = []
        relationships = []
        
        # 遍历每个子数组
        for sub_array in data:
            if isinstance(sub_array, list):
                for item in sub_array:
                    if isinstance(item, dict):
                        # 根据字段判断是实体还是关系
                        if 'name' in item and 'type' in item:
                            entities.append(item)
                        elif 'source' in item and 'target' in item:
                            relationships.append(item)
                        else:
                            # 未知格式，直接添加
                            flattened.append(item)
            elif isinstance(sub_array, dict):
                # 如果子元素不是数组而是字典，也处理
                if 'name' in sub_array and 'type' in sub_array:
                    entities.append(sub_array)
                elif 'source' in sub_array and 'target' in sub_array:
                    relationships.append(sub_array)
                else:
                    flattened.append(sub_array)
        
        # 按照实体在前、关系在后的顺序合并
        result = entities + relationships + flattened
        
        if verbose:
            log.debug("扁平化完成：实体 %d 个，关系 %d 个，其他 %d 个", 
                     len(entities), len(relationships), len(flattened))
        
        return result
    
    else:
        # 已经是平铺格式，但可能需要排序优化
        if verbose:
            log.debug("检测到平铺JSON格式，进行排序优化")
        
        entities = []
        relationships = []
        others = []
        
        for item in data:
            if isinstance(item, dict):
                if 'name' in item and 'type' in item:
                    entities.append(item)
                elif 'source' in item and 'target' in item:
                    relationships.append(item)
                else:
                    others.append(item)
            else:
                others.append(item)
        
        # 按照实体在前、关系在后的顺序重新排列
        result = entities + relationships + others
        
        if verbose:
            log.debug("排序优化完成：实体 %d 个，关系 %d 个，其他 %d 个", 
                     len(entities), len(relationships), len(others))
        
        return result


class JSONDataParser(DataParser):
    """JSON格式数据解析器."""
    
    def can_parse(self, data: str) -> bool:
        """检测是否为JSON格式."""
        _, parsed_array = try_parse_json_array(data, verbose=False)
        
        if isinstance(parsed_array, list) and len(parsed_array) > 0:
            first_item = parsed_array[0]
            if isinstance(first_item, dict):
                # 检查是否包含实体或关系的必要字段
                has_entity_fields = "name" in first_item or "type" in first_item
                has_relationship_fields = "source" in first_item or "target" in first_item
                return has_entity_fields or has_relationship_fields
        
        return False
    
    def parse(self, data: str, source_doc_id: int) -> tuple[list[ParsedEntity], list[ParsedRelationship]]:
        """解析JSON格式数据."""
        entities = []
        relationships = []
        
        try:
            # 使用现有工具解析JSON数组
            _, parsed_data = try_parse_json_array(data, verbose=True)
            
            if not isinstance(parsed_data, list):
                return entities, relationships
            
            for item in parsed_data:
                if not isinstance(item, dict):
                    continue
                
                # 解析实体
                if 'name' in item and 'type' in item:
                    entity = ParsedEntity(
                        name=item['name'],
                        entity_type=item['type'],
                        description=item.get('description', '')
                    )
                    entities.append(entity)
                
                # 解析关系
                elif "source" in item and "target" in item:
                    # 支持多种权重字段名
                    weight = item.get("relationship_strength", item.get("weight", 1.0))
                    try:
                        weight = float(weight)
                    except (ValueError, TypeError):
                        weight = 1.0
                    
                    relationship = ParsedRelationship(
                        source=item["source"],
                        target=item["target"],
                        description=item.get("relationship", item.get("description", "")),
                        weight=weight
                    )
                    relationships.append(relationship)
        
        except Exception as e:
            log.warning("JSON parsing error for doc %s: %s", source_doc_id, e)
        
        return entities, relationships


class DataFormatDetector:
    """数据格式检测器."""
    
    def __init__(self):
        self.parsers: list[DataParser] = []
    
    def add_parser(self, parser: DataParser):
        """添加解析器."""
        self.parsers.append(parser)
    
    def detect_and_parse(self, data: str, source_doc_id: int) -> tuple[DataFormat, list[ParsedEntity], list[ParsedRelationship]]:
        """检测格式并解析数据."""
        for parser in self.parsers:
            if parser.can_parse(data):
                try:
                    entities, relationships = parser.parse(data, source_doc_id)
                    format_type = DataFormat.JSON if isinstance(parser, JSONDataParser) else DataFormat.TUPLE
                    return format_type, entities, relationships
                except Exception as e:
                    log.warning("Parser %s failed for doc %s: %s", type(parser).__name__, source_doc_id, e)
                    continue
        
        # 详细记录无法解析的数据信息，便于调试分析
        log.warning("No suitable parser found for doc %s", source_doc_id)
        log.warning("=== 原始数据分析 (doc %s) ===", source_doc_id)
        
        # 基本信息
        data_length = len(data)
        lines = data.split('\n')
        line_count = len(lines)
        log.warning("数据长度: %d 字符, 行数: %d", data_length, line_count)
        
        # 数据前后内容预览
        preview_length = 500
        if data_length > preview_length:
            log.warning("数据前 %d 字符: %s", preview_length, repr(data[:preview_length]))
            log.warning("数据后 %d 字符: %s", preview_length, repr(data[-preview_length:]))
        else:
            log.warning("完整数据内容: %s", repr(data))
        
        # 格式特征分析
        features = []
        if data.strip().startswith('['):
            features.append("以方括号开始")
        if data.strip().endswith(']'):
            features.append("以方括号结束")
        if '"entity"' in data:
            features.append("包含entity标记")
        if '"relationship"' in data:
            features.append("包含relationship标记")
        if '<|>' in data:
            features.append("包含元组分隔符<|>")
        if '##' in data:
            features.append("包含记录分隔符##")
        if data.strip().startswith('{'):
            features.append("以大括号开始")
        if '<|COMPLETE|>' in data:
            features.append("包含完成标记")
            
        log.warning("数据特征: %s", '; '.join(features) if features else "无明显特征")
        
        # 各解析器的判断结果
        for i, parser in enumerate(self.parsers):
            parser_name = type(parser).__name__
            can_parse_result = parser.can_parse(data)
            log.warning("解析器 %d (%s): can_parse = %s", i+1, parser_name, can_parse_result)
            
            # 如果是 TupleDataParser，输出更详细的判断信息
            if isinstance(parser, TupleDataParser):
                has_delimiter = parser.tuple_delimiter in data
                has_entity = '"entity"' in data
                has_relationship = '"relationship"' in data
                starts_with_bracket = data.strip().startswith('[')
                log.warning("  - 包含元组分隔符(%s): %s", parser.tuple_delimiter, has_delimiter)
                log.warning("  - 包含entity标记: %s", has_entity)
                log.warning("  - 包含relationship标记: %s", has_relationship)
                log.warning("  - 以[开始: %s", starts_with_bracket)
            
            # 如果是 JSONDataParser，尝试解析看看具体问题
            elif isinstance(parser, JSONDataParser):
                try:
                    _, parsed_array = try_parse_json_array(data, verbose=False)
                    if isinstance(parsed_array, list):
                        log.warning("  - JSON解析成功，数组长度: %d", len(parsed_array))
                        if len(parsed_array) > 0:
                            first_item = parsed_array[0]
                            if isinstance(first_item, dict):
                                log.warning("  - 第一个元素的键: %s", list(first_item.keys()))
                            else:
                                log.warning("  - 第一个元素类型: %s", type(first_item).__name__)
                    else:
                        log.warning("  - JSON解析结果不是数组: %s", type(parsed_array).__name__)
                except Exception as e:
                    log.warning("  - JSON解析失败: %s", str(e))
        
        log.warning("=== 原始数据分析结束 ===")
        return DataFormat.UNKNOWN, [], []


@dataclass
class GraphExtractionResult:
    """Unipartite graph extraction result class definition."""

    output: nx.Graph
    source_docs: dict[Any, Any]


class GraphExtractor:
    """Unipartite graph extractor class definition."""

    _model: ChatModel
    _join_descriptions: bool
    _tuple_delimiter_key: str
    _record_delimiter_key: str
    _entity_types_key: str
    _input_text_key: str
    _completion_delimiter_key: str
    _entity_name_key: str
    _input_descriptions_key: str
    _extraction_prompt: str
    _summarization_prompt: str
    _max_gleanings: int
    _on_error: ErrorHandlerFn

    def __init__(
        self,
        model_invoker: ChatModel,
        tuple_delimiter_key: str | None = None,
        record_delimiter_key: str | None = None,
        input_text_key: str | None = None,
        entity_types_key: str | None = None,
        completion_delimiter_key: str | None = None,
        prompt: str | None = None,
        join_descriptions=True,
        max_gleanings: int | None = None,
        on_error: ErrorHandlerFn | None = None,
    ):
        """Init method definition."""
        # TODO: streamline construction
        self._model = model_invoker
        self._join_descriptions = join_descriptions
        self._input_text_key = input_text_key or "input_text"
        self._tuple_delimiter_key = tuple_delimiter_key or "tuple_delimiter"
        self._record_delimiter_key = record_delimiter_key or "record_delimiter"
        self._completion_delimiter_key = (
            completion_delimiter_key or "completion_delimiter"
        )
        self._entity_types_key = entity_types_key or "entity_types"
        self._extraction_prompt = prompt or GRAPH_EXTRACTION_PROMPT
        self._max_gleanings = (
            max_gleanings
            if max_gleanings is not None
            else azathoth_config_defaults.extract_graph.max_gleanings
        )
        self._on_error = on_error or (lambda _e, _s, _d: None)
        
        # 初始化数据格式检测器
        self._format_detector = DataFormatDetector()
        # 添加JSON解析器（优先级高）
        self._format_detector.add_parser(JSONDataParser())
        # 添加元组解析器（兼容性后备）
        self._format_detector.add_parser(TupleDataParser(
            tuple_delimiter=DEFAULT_TUPLE_DELIMITER,
            record_delimiter=DEFAULT_RECORD_DELIMITER
        ))

    async def __call__(
        self, texts: list[str], prompt_variables: dict[str, Any] | None = None
    ) -> GraphExtractionResult:
        """Call method definition."""
        if prompt_variables is None:
            prompt_variables = {}
        all_records: dict[int, str] = {}
        source_doc_map: dict[int, str] = {}


        # Wire defaults into the prompt variables
        prompt_variables = {
            **prompt_variables,
            self._tuple_delimiter_key: prompt_variables.get(self._tuple_delimiter_key)
            or DEFAULT_TUPLE_DELIMITER,
            self._record_delimiter_key: prompt_variables.get(self._record_delimiter_key)
            or DEFAULT_RECORD_DELIMITER,
            self._completion_delimiter_key: prompt_variables.get(
                self._completion_delimiter_key
            )
            or DEFAULT_COMPLETION_DELIMITER,
            self._entity_types_key: ",".join(
                prompt_variables[self._entity_types_key] or DEFAULT_ENTITY_TYPES
            ),
        }

        for doc_index, text in enumerate(texts):
            try:
                # Invoke the entity extraction
                result = await self._process_document(text, prompt_variables)
                source_doc_map[doc_index] = text
                all_records[doc_index] = result
            except Exception as e:
                log.exception("error extracting graph")
                self._on_error(
                    e,
                    traceback.format_exc(),
                    {
                        "doc_index": doc_index,
                        "text": text,
                    },
                )

        output = await self._process_results(
            all_records,
            prompt_variables.get(self._tuple_delimiter_key, DEFAULT_TUPLE_DELIMITER),
            prompt_variables.get(self._record_delimiter_key, DEFAULT_RECORD_DELIMITER),
        )

        return GraphExtractionResult(
            output=output,
            source_docs=source_doc_map,
        )

    async def _process_document(
        self, text: str, prompt_variables: dict[str, str]
    ) -> str:
        # 安全地格式化提示词，避免JSON示例中的大括号被误解
        format_vars = {
            **prompt_variables,
            self._input_text_key: text,
        }
        
        # 使用更安全的格式化方式
        formatted_prompt = self._extraction_prompt
        for key, value in format_vars.items():
            placeholder = "{" + key + "}"
            if placeholder in formatted_prompt:
                formatted_prompt = formatted_prompt.replace(placeholder, str(value))
        
        response = await self._model.achat(formatted_prompt)
        results = response.output.content or ""

        # if gleanings are specified, enter a loop to extract more entities
        # there are two exit criteria: (a) we hit the configured max, (b) the model says there are no more entities
        if self._max_gleanings > 0:
            for i in range(self._max_gleanings):
                response = await self._model.achat(
                    CONTINUE_PROMPT,
                    name=f"extract-continuation-{i}",
                    history=response.history,
                )
                results += response.output.content or ""

                # if this is the final glean, don't bother updating the continuation flag
                if i >= self._max_gleanings - 1:
                    break

                response = await self._model.achat(
                    LOOP_PROMPT,
                    name=f"extract-loopcheck-{i}",
                    history=response.history,
                )
                if response.output.content != "Y":
                    break

        return results

    async def _process_results(
        self,
        results: dict[int, str],
        tuple_delimiter: str,
        record_delimiter: str,
    ) -> nx.Graph:
        """Parse the result string to create an undirected unipartite graph.

        Args:
            - results - dict of results from the extraction chain
            - tuple_delimiter - delimiter between tuples in an output record, default is '<|>'
            - record_delimiter - delimiter between records, default is '##'
        Returns:
            - output - unipartite graph in graphML format
        """
        graph = nx.Graph()
        format_stats = {DataFormat.JSON: 0, DataFormat.TUPLE: 0, DataFormat.UNKNOWN: 0}
        
        # 更新解析器的分隔符设置
        for parser in self._format_detector.parsers:
            if isinstance(parser, TupleDataParser):
                parser.tuple_delimiter = tuple_delimiter
                parser.record_delimiter = record_delimiter
        
        for source_doc_id, extracted_data in results.items():
            try:
                # 使用格式检测器解析数据
                detected_format, entities, relationships = self._format_detector.detect_and_parse(
                    extracted_data, source_doc_id
                )
                
                format_stats[detected_format] += 1
                
                # 处理实体
                for entity in entities:
                    self._add_entity_to_graph(graph, entity, source_doc_id)
                
                # 处理关系
                for relationship in relationships:
                    self._add_relationship_to_graph(graph, relationship, source_doc_id)
            
            except Exception as e:
                log.exception("Error processing document %s", source_doc_id)
                self._on_error(e, traceback.format_exc(), {"doc_index": source_doc_id, "text": extracted_data})
        
        return graph
    
    def _add_entity_to_graph(self, graph: nx.Graph, entity: ParsedEntity, source_doc_id: int):
        """将实体添加到图中."""
        entity_name = entity.name
        
        if entity_name in graph.nodes():
            node = graph.nodes[entity_name]
            if self._join_descriptions:
                entity_desc = entity.description if entity.description is not None else ""
                node["description"] = "\n".join(
                    list({
                        *_unpack_descriptions(node),
                        entity_desc,
                    })
                )
            else:
                entity_desc = entity.description if entity.description is not None else ""
                if len(entity_desc) > len(node["description"]):
                    node["description"] = entity_desc
            node["source_id"] = ", ".join(
                list({
                    *_unpack_source_ids(node),
                    str(source_doc_id),
                })
            )
            node["type"] = (
                entity.type if entity.type else node["type"]
            )
        else:
            graph.add_node(
                entity_name,
                type=entity.type if entity.type is not None else "UNKNOWN",
                description=entity.description if entity.description is not None else "",
                source_id=str(source_doc_id),
            )
    
    def _add_relationship_to_graph(self, graph: nx.Graph, relationship: ParsedRelationship, source_doc_id: int):
        """将关系添加到图中."""
        source = relationship.source
        target = relationship.target
        edge_description = relationship.description
        edge_source_id = str(source_doc_id)
        weight = relationship.weight
        
        # 确保源和目标节点存在
        if source not in graph.nodes():
            graph.add_node(
                source,
                type="UNKNOWN",
                description="",
                source_id=edge_source_id,
            )
        if target not in graph.nodes():
            graph.add_node(
                target,
                type="UNKNOWN",
                description="",
                source_id=edge_source_id,
            )
        
        # 处理边
        if graph.has_edge(source, target):
            edge_data = graph.get_edge_data(source, target)
            if edge_data is not None:
                weight += edge_data["weight"]
                if self._join_descriptions:
                    edge_description = "\n".join(
                        list({
                            *_unpack_descriptions(edge_data),
                            edge_description,
                        })
                    )
                edge_source_id = ", ".join(
                    list({
                        *_unpack_source_ids(edge_data),
                        str(source_doc_id),
                    })
                )
        
        graph.add_edge(
            source,
            target,
            weight=weight if weight is not None else 1.0,
            description=edge_description if edge_description is not None else "",
            source_id=edge_source_id,
        )


def _unpack_descriptions(data: Mapping) -> list[str]:
    value = data.get("description", None)
    return [] if value is None else value.split("\n")


def _unpack_source_ids(data: Mapping) -> list[str]:
    value = data.get("source_id", None)
    return [] if value is None else value.split(", ")
