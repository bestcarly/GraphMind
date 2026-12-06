"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块为项目信息管理，定义info.json的全局对象结构和相关操作方法。

作者: yanguangshun
最后修改时间: 2025-09-07
"""
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional, List


class ProjectInfoManager:
    """
    项目信息管理器，负责info.json的结构定义和操作
    """
    
    # 定义六步结构的状态枚举
    STEP_STATUS = {
        'PENDING': 'pending',    # 等待中
        'RUNNING': 'running',    # 执行中
        'DONE': 'done',          # 已完成
        'ERROR': 'error',        # 错误
        'SKIPPED': 'skipped'     # 跳过
    }
    
    # 定义六步结构
    STEPS = {
        'basicInfo': '基本信息',
        'framework': '项目配置', 
        'dataUpload': '上传数据',
        'prompt': '脚本生成',
        'analysis': '数据分析',
        'result': '分析结果'
    }
    
    @staticmethod
    def create_empty_info_json(storage_name: str) -> Dict[str, Any]:
        """
        创建空的info.json结构
        
        Args:
            storage_name: 项目存储名称
            
        Returns:
            包含六步结构的info.json对象
        """
        return {
            "basicInfo": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            },
            "framework": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            },
            "dataUpload": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            },
            "prompt": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            },
            "analysis": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            },
            "result": {
                "status": ProjectInfoManager.STEP_STATUS['PENDING'],
                "data": {}
            }
        }
    
    @staticmethod
    def create_basic_info_data(name: str, storage_name: str, create_time: str, 
                              subject: str, remark: str, target: str, purpose: str) -> Dict[str, Any]:
        """
        创建基本信息步骤的数据
        
        Args:
            name: 项目名称
            storage_name: 存储名称
            create_time: 创建时间
            subject: 分析领域
            remark: 项目简介
            target: 分析目标
            purpose: 分析用途
            
        Returns:
            基本信息数据对象
        """
        return {
            "name": name,
            "storageName": storage_name,
            "createTime": create_time,
            "subject": subject,
            "remark": remark,
            "target": target,
            "purpose": purpose
        }
    
    @staticmethod
    def create_framework_data(project_root: str, input_dir: str, env_path: str, 
                             settings_path: str) -> Dict[str, Any]:
        """
        创建项目配置步骤的数据
        
        Args:
            project_root: 项目根目录
            input_dir: 输入目录
            env_path: 环境文件路径
            settings_path: 设置文件路径
            
        Returns:
            项目配置数据对象
        """
        return {
            "projectRoot": project_root,
            "inputDir": input_dir,
            "envPath": env_path,
            "settingsPath": settings_path,
            "configStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "initStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "fileTree": [],
            "configContent": ""
        }
    
    @staticmethod
    def create_data_upload_data() -> Dict[str, Any]:
        """
        创建上传数据步骤的数据
        
        Returns:
            上传数据对象
        """
        return {
            "inputFiles": [],
            "uploadTime": None,
            "fileCount": 0,
            "fileSizeTotal": 0,
            "inputDir": ""
        }
    
    @staticmethod
    def create_prompt_data() -> Dict[str, Any]:
        """
        创建脚本生成步骤的数据
        
        Returns:
            脚本生成数据对象
        """
        return {
            "lastPromptParams": {},
            "promptOutputDir": "",
            "promptTuneStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "promptOverwrite": False,
            "reviewFiles": []
        }
    
    @staticmethod
    def create_analysis_data() -> Dict[str, Any]:
        """
        创建数据分析步骤的数据
        
        Returns:
            数据分析数据对象
        """
        return {
            "analysisStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "analysisTime": None,
            "resultPath": "",
            "log": "",
            "metrics": {
                "nodeCount": 0,
                "edgeCount": 0,
                "communityCount": 0
            }
        }
    
    @staticmethod
    def create_result_data() -> Dict[str, Any]:
        """
        创建分析结果步骤的数据
        
        Returns:
            分析结果数据对象
        """
        return {
            "reportList": [],
            "entityList": [],
            "graphPath": "",
            "graphmlPath": ""
        }
    
    @staticmethod
    def load_info_json(project_path: str) -> Optional[Dict[str, Any]]:
        """
        加载info.json文件
        
        Args:
            project_path: 项目路径
            
        Returns:
            info.json对象，如果文件不存在返回None
        """
        info_path = os.path.join(project_path, 'info.json')
        if not os.path.exists(info_path):
            return None
        
        try:
            with open(info_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载info.json失败: {e}")
            return None
    
    @staticmethod
    def save_info_json(project_path: str, info_data: Dict[str, Any]) -> bool:
        """
        保存info.json文件
        
        Args:
            project_path: 项目路径
            info_data: info.json数据对象
            
        Returns:
            保存是否成功
        """
        info_path = os.path.join(project_path, 'info.json')
        try:
            with open(info_path, 'w', encoding='utf-8') as f:
                json.dump(info_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存info.json失败: {e}")
            return False
    
    @staticmethod
    def get_current_analysis_status(info_data: Dict[str, Any]) -> str:
        """
        获取当前项目所处的分析步骤名称
        
        根据各个步骤的状态，确定项目当前所处的分析阶段：
        - basicInfo: 基本信息配置
        - framework: 项目配置  
        - dataUpload: 数据上传
        - prompt: 脚本生成
        - analysis: 数据分析
        - result: 分析结果
        - completed: 全部完成
        
        Args:
            info_data: info.json数据对象
            
        Returns:
            当前所处的步骤名称字符串
        """
        if not info_data or not isinstance(info_data, dict):
            return 'basicInfo'  # 默认从第一步开始
        
        # 定义已完成状态值（兼容各种历史状态值）
        completed_states = ['completed', 'done', 'skipped']
        # 定义未完成状态值（包括ready - 准备就绪但未开始）
        incomplete_states = ['pending', 'running', 'error', 'blocked', 'ready']
        
        # 按顺序检查各个步骤的状态
        step_order = ['basicInfo', 'framework', 'dataUpload', 'prompt', 'analysis', 'result']
        
        for i, step in enumerate(step_order):
            if step not in info_data:
                return step  # 如果步骤不存在，说明还没到这一步
            
            step_status = info_data[step].get('status', 'pending').lower()
            
            # 如果当前步骤未完成，返回当前步骤名
            if step_status in incomplete_states:
                return step
                
            # 如果当前步骤已完成，继续检查下一步骤
            if step_status in completed_states:
                # 检查是否是最后一步
                if i == len(step_order) - 1:
                    return 'completed'  # 最后一步完成，返回completed
                continue
            
            # 如果状态值未知，认为是未完成
            return step
        
        # 所有步骤都已完成
        return 'completed'
    
    @staticmethod
    def update_step_data(info_data: Dict[str, Any], step: str, 
                        status: str = None, data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        更新指定步骤的数据和状态
        
        Args:
            info_data: 当前的info.json对象
            step: 步骤名称 (basicInfo, framework, dataUpload, prompt, analysis, result)
            status: 步骤状态
            data: 步骤数据
            
        Returns:
            更新后的info.json对象
        """
        if step not in ProjectInfoManager.STEPS:
            raise ValueError(f"无效的步骤名称: {step}")
        
        if step not in info_data:
            info_data[step] = {"status": ProjectInfoManager.STEP_STATUS['PENDING'], "data": {}}
        
        if status is not None:
            info_data[step]["status"] = status
        
        if data is not None:
            info_data[step]["data"].update(data)
        
        return info_data
    
    @staticmethod
    def get_step_status(info_data: Dict[str, Any], step: str) -> str:
        """
        获取指定步骤的状态
        
        Args:
            info_data: info.json对象
            step: 步骤名称
            
        Returns:
            步骤状态
        """
        if step not in info_data:
            return ProjectInfoManager.STEP_STATUS['PENDING']
        return info_data[step].get("status", ProjectInfoManager.STEP_STATUS['PENDING'])
    
    @staticmethod
    def get_step_data(info_data: Dict[str, Any], step: str) -> Dict[str, Any]:
        """
        获取指定步骤的数据
        
        Args:
            info_data: info.json对象
            step: 步骤名称
            
        Returns:
            步骤数据
        """
        if step not in info_data:
            return {}
        return info_data[step].get("data", {})
    
    @staticmethod
    def is_new_structure(info_data: Dict[str, Any]) -> bool:
        """
        检查info.json是否为新的六步结构
        
        Args:
            info_data: info.json对象
            
        Returns:
            是否为新的六步结构
        """
        return (info_data and 
                isinstance(info_data, dict) and 
                'basicInfo' in info_data and 
                'framework' in info_data and 
                'dataUpload' in info_data and 
                'prompt' in info_data and 
                'analysis' in info_data and 
                'result' in info_data)
    
    @staticmethod
    def migrate_old_info_json(old_info: Dict[str, Any], storage_name: str) -> Dict[str, Any]:
        """
        将旧的扁平结构info.json迁移到新的六步结构
        
        Args:
            old_info: 旧的info.json对象
            storage_name: 项目存储名称
            
        Returns:
            新的六步结构info.json对象
        """
        # 创建新的六步结构
        new_info = ProjectInfoManager.create_empty_info_json(storage_name)
        
        # 迁移基本信息
        basic_info_data = {
            "name": old_info.get("name", ""),
            "storageName": old_info.get("storageName", storage_name),
            "createTime": old_info.get("createTime", ""),
            "subject": old_info.get("subject", ""),
            "remark": old_info.get("remark", ""),
            "target": old_info.get("target", ""),
            "purpose": old_info.get("purpose", "")
        }
        new_info["basicInfo"]["data"] = basic_info_data
        new_info["basicInfo"]["status"] = ProjectInfoManager.STEP_STATUS['DONE']
        
        # 迁移项目配置
        framework_data = {
            "projectRoot": old_info.get("projectRoot", f"project/{storage_name}"),
            "inputDir": old_info.get("inputDir", f"project/{storage_name}/input"),
            "envPath": old_info.get("envPath", f"project/{storage_name}/.env"),
            "settingsPath": old_info.get("settingsPath", f"project/{storage_name}/settings.yaml"),
            "configStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "initStatus": ProjectInfoManager.STEP_STATUS['PENDING'],
            "fileTree": [],
            "configContent": ""
        }
        new_info["framework"]["data"] = framework_data
        
        # 迁移上传数据
        data_upload_data = {
            "inputFiles": old_info.get("inputFiles", []),
            "uploadTime": None,
            "fileCount": len(old_info.get("inputFiles", [])),
            "fileSizeTotal": 0,
            "inputDir": old_info.get("inputDir", f"project/{storage_name}/input")
        }
        new_info["dataUpload"]["data"] = data_upload_data
        if old_info.get("inputFiles"):
            new_info["dataUpload"]["status"] = ProjectInfoManager.STEP_STATUS['DONE']
        
        # 迁移脚本生成
        prompt_data = {
            "lastPromptParams": old_info.get("lastPromptParams", {}),
            "promptOutputDir": old_info.get("promptOutputDir", f"project/{storage_name}/prompt-tune"),
            "promptTuneStatus": old_info.get("promptTuneStatus", ProjectInfoManager.STEP_STATUS['PENDING']),
            "promptOverwrite": old_info.get("promptOverwrite", False),
            "reviewFiles": []
        }
        new_info["prompt"]["data"] = prompt_data
        if old_info.get("promptTuneStatus") == "done":
            new_info["prompt"]["status"] = ProjectInfoManager.STEP_STATUS['DONE']
        
        # 迁移数据分析
        analysis_data = {
            "analysisStatus": old_info.get("analysisStatus", ProjectInfoManager.STEP_STATUS['PENDING']),
            "analysisTime": old_info.get("analysisTime"),
            "resultPath": "",
            "log": "",
            "metrics": {
                "nodeCount": 0,
                "edgeCount": 0,
                "communityCount": 0
            }
        }
        new_info["analysis"]["data"] = analysis_data
        if old_info.get("analysisStatus") == "done":
            new_info["analysis"]["status"] = ProjectInfoManager.STEP_STATUS['DONE']
        
        # 迁移分析结果
        result_data = {
            "reportList": [],
            "entityList": [],
            "graphPath": "",
            "graphmlPath": ""
        }
        new_info["result"]["data"] = result_data
        
        return new_info 