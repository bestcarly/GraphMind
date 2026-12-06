"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供基于真实时间分布的精准进度管理.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-17
"""

from dataclasses import dataclass
from typing import Optional, Callable, Dict, Any
import time
import threading
import logging

logger = logging.getLogger(__name__)

@dataclass
class WorkflowProgress:
    """工作流进度状态"""
    name: str
    index: str  # "3/10"
    total_weight: float
    start_at: float  
    end_at: float
    has_sub_progress: bool = False
    current_llm_calls: int = 0
    estimated_llm_calls: int = 0
    sub_modules: Dict[str, Any] = None

class PreciseProgressManager:
    """
    基于真实时间分布的精准进度管理器.
    
    根据FMWSDZ项目(2590.30s)的真实数据构建进度映射,
    提供工作流级别和子模块级别的精准进度计算.
    支持每次LLM调用完成后立即推进细粒度进度.
    """
    
    def __init__(self, progress_callback: Optional[Callable] = None):
        """
        初始化精准进度管理器.
        
        Args:
            progress_callback: 进度回调函数, 接收进度更新字典
        """
        self.progress_callback = progress_callback
        self.current_workflow: Optional[WorkflowProgress] = None
        self.current_sub_module: Optional[str] = None
        self.api_phase_active = False
        
        # 基于真实数据的工作流进度映射 (FMWSDZ项目 2590.30s)
        self.workflow_map = {
            'create_base_text_units': WorkflowProgress(
                name='create_base_text_units', index='1/10',
                total_weight=0.00005, start_at=0.150, end_at=0.150043,
                has_sub_progress=False
            ),
            'create_final_documents': WorkflowProgress(
                name='create_final_documents', index='2/10', 
                total_weight=0.0000065, start_at=0.150043, end_at=0.150049,
                has_sub_progress=False
            ),
            'extract_graph': WorkflowProgress(
                name='extract_graph', index='3/10',
                total_weight=0.608, start_at=0.150049, end_at=0.758049,
                has_sub_progress=True,
                sub_modules={
                    'entity_extraction': {
                        'weight': 0.65, 'start_at': 0.150049, 'end_at': 0.544249
                    },
                    'entity_deduplication': {
                        'weight': 0.30, 'start_at': 0.544249, 'end_at': 0.726649  
                    },
                    'description_summary': {
                        'weight': 0.05, 'start_at': 0.726649, 'end_at': 0.758049
                    }
                }
            ),
            'merge_graph': WorkflowProgress(
                name='merge_graph', index='4/10',
                total_weight=0.004, start_at=0.758049, end_at=0.762049,
                has_sub_progress=False
            ),
            'create_communities': WorkflowProgress(
                name='create_communities', index='5/10', 
                total_weight=0.00004, start_at=0.762049, end_at=0.762089,
                has_sub_progress=False
            ),
            'create_final_text_units': WorkflowProgress(
                name='create_final_text_units', index='6/10',
                total_weight=0.000013, start_at=0.762089, end_at=0.762102,
                has_sub_progress=False
            ),
            'create_community_reports': WorkflowProgress(
                name='create_community_reports', index='7/10',
                total_weight=0.214, start_at=0.762102, end_at=0.976102,
                has_sub_progress=True
            ),
            'generate_text_embeddings': WorkflowProgress(
                name='generate_text_embeddings', index='8/10',
                total_weight=0.019, start_at=0.976102, end_at=0.995102, 
                has_sub_progress=True
            ),
            'index_statistics': WorkflowProgress(
                name='index_statistics', index='9/10',
                total_weight=0.000013, start_at=0.995102, end_at=0.995115,
                has_sub_progress=False
            ),
            'generate_reports': WorkflowProgress(
                name='generate_reports', index='10/10', 
                total_weight=0.0045, start_at=0.995115, end_at=1.000000,
                has_sub_progress=False
            )
        }
        
        self.lock = threading.Lock()
        logger.info("PreciseProgressManager initialized")
    
    def start_api_phase(self) -> None:
        """开始API初始化阶段 (0%-15%)"""
        with self.lock:
            self.api_phase_active = True
            self._emit_progress_immediately(0.0, "API初始化开始...")
            logger.info("API phase started")
    
    def update_api_progress(self, progress: float, message: str) -> None:
        """更新API阶段进度 (0.0-0.15)"""
        with self.lock:
            if self.api_phase_active and 0.0 <= progress <= 0.15:
                self._emit_progress_immediately(progress, message)
                logger.debug(f"API progress updated: {progress:.1%} - {message}")
    
    def end_api_phase(self) -> None:
        """结束API阶段, 准备进入工作流执行"""
        with self.lock:
            self.api_phase_active = False
            self._emit_progress_immediately(0.15, "API初始化完成, 开始执行工作流...")
            logger.info("API phase completed, ready for workflows")
    
    def start_workflow(self, workflow_name: str) -> None:
        """开始执行指定工作流"""
        with self.lock:
            if workflow_name in self.workflow_map:
                self.current_workflow = self.workflow_map[workflow_name]
                self.current_workflow.current_llm_calls = 0
                self.current_sub_module = None
                self._emit_progress_immediately(
                    self.current_workflow.start_at, 
                    f"开始 {self.current_workflow.index}: {workflow_name}"
                )
                logger.info(f"Workflow started: {workflow_name}")
            else:
                logger.warning(f"Unknown workflow: {workflow_name}")
    
    def set_workflow_llm_estimation(self, estimated_calls: int) -> None:
        """设置当前工作流的LLM调用估算"""
        with self.lock:
            if self.current_workflow:
                self.current_workflow.estimated_llm_calls = max(1, estimated_calls)
                logger.info(f"LLM estimation set: {estimated_calls} calls for {self.current_workflow.name}")
    
    def start_sub_module(self, module_name: str) -> None:
        """开始执行子模块"""
        with self.lock:
            if self.current_workflow and self.current_workflow.has_sub_progress:
                if self.current_workflow.sub_modules and module_name in self.current_workflow.sub_modules:
                    self.current_sub_module = module_name
                    sub_config = self.current_workflow.sub_modules[module_name]
                    self._emit_progress_immediately(
                        sub_config['start_at'], 
                        f"开始子模块: {module_name}"
                    )
                    logger.info(f"Sub-module started: {module_name}")
                else:
                    logger.warning(f"Unknown sub-module: {module_name} for workflow: {self.current_workflow.name}")
    
    def update_llm_progress(self, completed_calls: int = 1) -> None:
        """
        每次LLM调用完成后立即计算并推送新进度.
        这是实现实时细粒度更新的核心方法.
        """
        with self.lock:
            if not self.current_workflow:
                return
                
            # 立即更新计数
            self.current_workflow.current_llm_calls += completed_calls
            
            # 立即计算新的精确进度值
            new_progress = self._calculate_current_exact_progress()
            
            # 立即推送进度更新（无延迟、无批量）
            message = self._build_progress_message()
            self._emit_progress_immediately(new_progress, message)
    
    def _calculate_current_exact_progress(self) -> float:
        """计算当前的精确进度值"""
        if not self.current_workflow:
            return 0.0
            
        if self.current_workflow.has_sub_progress and self.current_sub_module:
            return self._calculate_sub_module_exact_progress()
        else:
            return self._calculate_simple_workflow_exact_progress()
    
    def _calculate_sub_module_exact_progress(self) -> float:
        """计算子模块的精确进度"""
        if not self.current_sub_module or not self.current_workflow.sub_modules:
            return self.current_workflow.start_at
            
        sub_config = self.current_workflow.sub_modules[self.current_sub_module]
        
        # 使用总工作流进度来估算子模块进度
        if self.current_workflow.estimated_llm_calls > 0:
            total_progress = min(1.0, self.current_workflow.current_llm_calls / 
                               self.current_workflow.estimated_llm_calls)
        else:
            total_progress = 1.0
        
        # 根据子模块权重计算当前应该在哪个子模块的什么位置
        entity_weight, dedup_weight, summary_weight = 0.65, 0.30, 0.05
        
        if self.current_sub_module == "entity_extraction":
            sub_progress = min(1.0, total_progress / entity_weight)
        elif self.current_sub_module == "entity_deduplication":  
            if total_progress <= entity_weight:
                sub_progress = 0.0
            else:
                sub_progress = min(1.0, (total_progress - entity_weight) / dedup_weight)
        else:  # description_summary
            if total_progress <= (entity_weight + dedup_weight):
                sub_progress = 0.0  
            else:
                sub_progress = min(1.0, (total_progress - entity_weight - dedup_weight) / summary_weight)
        
        # 映射到子模块的进度范围
        progress_range = sub_config['end_at'] - sub_config['start_at']
        return sub_config['start_at'] + progress_range * sub_progress
    
    def _calculate_simple_workflow_exact_progress(self) -> float:
        """计算简单工作流的精确进度"""
        if self.current_workflow.estimated_llm_calls > 0:
            workflow_progress = min(1.0, self.current_workflow.current_llm_calls / 
                                  self.current_workflow.estimated_llm_calls)
        else:
            workflow_progress = 1.0  # 无LLM调用的工作流直接完成
        
        progress_range = self.current_workflow.end_at - self.current_workflow.start_at
        return self.current_workflow.start_at + progress_range * workflow_progress
    
    def complete_workflow(self, workflow_name: str) -> None:
        """完成指定工作流"""
        with self.lock:
            if self.current_workflow and self.current_workflow.name == workflow_name:
                self._emit_progress_immediately(
                    self.current_workflow.end_at, 
                    f"完成 {self.current_workflow.index}: {workflow_name}"
                )
                logger.info(f"Workflow completed: {workflow_name}")
                self.current_workflow = None
                self.current_sub_module = None
    
    def complete_all(self) -> None:
        """完成所有任务, 进度到达100%"""
        with self.lock:
            self._emit_progress_immediately(1.0, "所有任务完成!")
            self.current_workflow = None
            self.current_sub_module = None
            self.api_phase_active = False
            logger.info("All tasks completed")
    
    def _build_progress_message(self) -> str:
        """构建详细的进度消息"""
        if not self.current_workflow:
            return "准备中..."
            
        calls_info = f"({self.current_workflow.current_llm_calls}/{self.current_workflow.estimated_llm_calls})"
        
        if self.current_workflow.has_sub_progress and self.current_sub_module:
            return f"{self.current_workflow.index} {self.current_sub_module} {calls_info}"
        else:
            return f"{self.current_workflow.index} {self.current_workflow.name} {calls_info}"
    
    def _emit_progress_immediately(self, progress: float, message: str) -> None:
        """立即发出进度更新, 无任何延迟或批量处理"""
        if self.progress_callback:
            progress_percent = min(100.0, max(0.0, progress * 100))  # 确保在0-100范围内
            
            progress_data = {
                "progress": progress_percent,
                "message": message,
                "timestamp": time.time(),
                "workflow": self.current_workflow.name if self.current_workflow else None,
                "sub_module": self.current_sub_module,
                "llm_calls": f"{self.current_workflow.current_llm_calls}/{self.current_workflow.estimated_llm_calls}" if self.current_workflow else None
            }
            
            try:
                self.progress_callback(progress_data)
            except Exception as e:
                logger.error(f"Progress callback error: {e}")
    
    def get_current_status(self) -> Dict[str, Any]:
        """获取当前进度状态信息"""
        with self.lock:
            return {
                "api_phase_active": self.api_phase_active,
                "current_workflow": self.current_workflow.name if self.current_workflow else None,
                "current_sub_module": self.current_sub_module,
                "llm_calls": f"{self.current_workflow.current_llm_calls}/{self.current_workflow.estimated_llm_calls}" if self.current_workflow else None
            }
