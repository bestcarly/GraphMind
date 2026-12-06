import warnings
# 过滤第三方库的语法警告
warnings.filterwarnings("ignore", category=SyntaxWarning, module="graspologic.*")
warnings.filterwarnings("ignore", category=SyntaxWarning, module="ot.*")
warnings.filterwarnings("ignore", category=SyntaxWarning, module="hyppo.*")

import asyncio
import hashlib
import json
import logging
import os
import subprocess
import time
from datetime import timedelta
from pathlib import Path
from shutil import copy2
from typing import Optional

import numpy as np
import pandas as pd
import yaml
from auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    get_password_hash,
    init_user_config,
    verify_token,
    verify_user,
)
from system_config_api import (
    UserService,
    SystemConfigService,
    UserResponse,
    UserUpdate,
    SystemConfigResponse,
    SystemConfigUpdate,
    verify_user_db,
    get_db,
)
from database import Base, SessionLocal, engine
from fastapi import (
    BackgroundTasks,
    Body,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, HTMLResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from models import Project, User, SystemConfig, AnalysisTask
from neo4j_import_service import import_all_to_neo4j
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from azathoth.api.index import build_index
from azathoth.config.models.graph_rag_config import GraphRagConfig
from project_info import ProjectInfoManager
from database_migration import migrate_database, create_tables_from_models
from task_api import (
    TaskSubmissionRequest,
    TaskResponse,
    TaskListResponse,
    SchedulerStatusResponse,
    APIResponse,
    submit_task_api,
    get_task_status_api,
    get_project_tasks_api,
    cancel_task_api,
    get_scheduler_status_api,
    get_all_tasks_api,
    cleanup_old_tasks_api
)
from background_scheduler import (
    start_background_scheduler,
    stop_background_scheduler,
    get_scheduler_status
)

# 配置Web层专用日志记录器，只记录FastAPI后端服务本身的日志
# 不使用全局 basicConfig，避免拦截 BusinessLogger 的业务日志
web_logger = logging.getLogger(__name__)
web_logger.setLevel(logging.INFO)

# 清除可能存在的处理器，避免重复日志
web_logger.handlers.clear()

# 创建Web API专用的文件处理器
web_handler = logging.FileHandler('api_access.log', mode='a', encoding='utf-8')
web_handler.setLevel(logging.INFO)
web_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s [%(name)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))

# 添加处理器到Web logger
web_logger.addHandler(web_handler)

# 关键：不向上级logger传播，保持日志范围隔离
web_logger.propagate = False

# 使用Web专用logger
logger = web_logger

app = FastAPI(
    title="Azathoth Web API",
    description="Web interface for Azathoth system",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc", 
    openapi_url="/api/openapi.json"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# 数据模型
class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    username: str

class UserInDB(UserResponse):
    hashed_password: str

class UserInitRequest(BaseModel):
    username: str
    password: str

class ProjectCreateRequest(BaseModel):
    name: str
    storage_name: str
    create_time: str
    subject: str
    remark: str
    target: str
    purpose: str

class ProjectUpdateRequest(BaseModel):
    name: str
    create_time: str
    subject: str
    remark: str
    target: str
    purpose: str

class ProjectInitRequest(BaseModel):
    projectName: str
    description: Optional[str] = None

class ProjectFileConfigRequest(BaseModel):
    configPath: str
    configContent: str

# 依赖函数
async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """获取当前用户信息（从数据库验证）"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = verify_token(token)
        username: str = payload.get("sub")
        user_id: int = payload.get("user_id")
        
        if username is None or user_id is None:
            raise credentials_exception
            
        # 从数据库验证用户是否仍然存在且激活
        user = UserService.get_user_by_id(db, user_id)
        if not user or not user.is_active or user.username != username:
            raise credentials_exception
            
        return UserResponse(username=username)
    except HTTPException:
        raise credentials_exception
    except Exception:
        raise credentials_exception

# 路由
@app.post("/api/auth/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = verify_user_db(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": form_data.username, "user_id": user.id}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserResponse)
async def read_users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@app.post("/api/auth/init")
async def init_user(req: UserInitRequest, db: Session = Depends(get_db)):
    """初始化用户账户（使用数据库存储）"""
    # 检查用户是否已存在
    existing_user = UserService.get_user_by_username(db, req.username)
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="用户名已存在"
        )
    
    # 创建新用户
    hashed_password = get_password_hash(req.password)
    user_created = UserService.create_user(
        db, 
        username=req.username, 
        hashed_password=hashed_password
    )
    
    if not user_created:
        raise HTTPException(
            status_code=500,
            detail="用户创建失败"
        )
    
    return {"message": "用户初始化成功", "username": req.username}

# 根路径删除，由前端静态文件处理
# @app.get("/")
# async def root():
#     return {"message": "Welcome to Azathoth Web API"}

@app.get("/api/health")
async def health_check():
    """健康检查端点，用于 Docker 容器健康检查"""
    return {"status": "healthy", "message": "Azathoth Web API is running"}

@app.get("/api/docs/simple", response_class=JSONResponse)
async def get_api_docs():
    """
    获取简化的API文档 - 当Swagger UI无法使用时的备用方案
    """
    return {
        "title": "Azathoth Web API",
        "version": "1.0.0",
        "description": "Azathoth 智能分析系统 API 文档",
        "server": "http://localhost:8000",
        "endpoints": {
            "认证相关": {
                "POST /token": "获取访问令牌",
                "GET /users/me": "获取当前用户信息",
                "POST /init-user": "初始化用户"
            },
            "项目管理": {
                "POST /api/projects/create": "创建新项目",
                "PUT /api/projects/update": "更新项目信息",
                "GET /api/projects/all": "获取所有项目",
                "GET /api/projects/info": "获取项目详情",
                "POST /api/projects/info": "更新项目状态"
            },
            "项目配置": {
                "POST /api/projects/init-framework": "初始化项目框架",
                "GET /api/projects/config-file": "读取配置文件",
                "POST /api/projects/config-file": "保存配置文件"
            },
            "数据管理": {
                "POST /api/projects/upload-data": "上传数据文件",
                "GET /api/projects/input-files": "获取输入文件列表",
                "POST /api/projects/delete-input-file": "删除输入文件",
                "GET /api/projects/download-input-file": "下载输入文件"
            },
            "分析处理": {
                "POST /api/projects/prompt-tune": "提示词调优",
                "GET /api/projects/analyze/stream": "流式分析处理",
                "POST /api/projects/query": "智能查询"
            },
            "结果管理": {
                "GET /api/projects/community-reports": "获取社区报告",
                "GET /api/projects/entity-reports": "获取实体报告",
                "GET /api/projects/graph-graph-json": "获取图数据",
                "GET /api/projects/download-graphml": "下载GraphML文件",
                "GET /api/projects/analysis-report": "获取全局分析报告HTML",
                "POST /api/projects/generate-analysis-report": "重新生成分析报告"
            }
        },
        "documentation": {
            "swagger_ui": "http://localhost:8000/docs",
            "redoc": "http://localhost:8000/redoc",
            "openapi_json": "http://localhost:8000/openapi.json"
        },
        "status": "运行正常",
        "note": "如果Swagger UI无法加载，请检查网络连接或使用此简化文档"
    }

@app.get("/api/docs/local", response_class=HTMLResponse)
async def get_local_docs():
    """
    本地 HTML API 文档 - 不依赖任何外部资源
    """
    html_file = Path(__file__).parent / "api_docs.html"
    if html_file.exists():
        return HTMLResponse(content=html_file.read_text(encoding='utf-8'))
    else:
        return HTMLResponse(content="""
        <html><body>
        <h1>API 文档文件未找到</h1>
        <p>请确保 api_docs.html 文件在正确位置</p>
        <p><a href="/api/docs/simple">点击查看 JSON 格式文档</a></p>
        </body></html>
        """)

@app.post('/api/projects/create')
def create_project(req: ProjectCreateRequest):
    db = SessionLocal()
    try:
        # 以项目存储名称的sha256哈希作为主键id
        hash_id = hashlib.sha256(req.storage_name.encode('utf-8')).hexdigest()
        project = Project(
            id=hash_id,
            name=req.name,
            storage_name=req.storage_name,
            create_time=req.create_time,
            subject=req.subject,
            remark=req.remark,
            target=req.target,
            purpose=req.purpose
        )
        db.add(project)
        db.commit()
        
        # 生成项目目录及input子目录
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_root = os.path.join(base_dir, 'project', req.storage_name)
        input_dir = os.path.join(project_root, 'input')
        os.makedirs(input_dir, exist_ok=True)
        
        # 使用ProjectInfoManager创建新的六步结构info.json
        info_data = ProjectInfoManager.create_empty_info_json(req.storage_name)
        
        # 设置基本信息步骤为已完成状态
        basic_info_data = ProjectInfoManager.create_basic_info_data(
            req.name, req.storage_name, req.create_time,
            req.subject, req.remark, req.target, req.purpose
        )
        info_data = ProjectInfoManager.update_step_data(
            info_data, "basicInfo",
            status=ProjectInfoManager.STEP_STATUS['DONE'],
            data=basic_info_data
        )
        
        # 设置项目配置步骤的基础数据
        framework_data = ProjectInfoManager.create_framework_data(
            f"project/{req.storage_name}",
            f"project/{req.storage_name}/input",
            f"project/{req.storage_name}/.env",
            f"project/{req.storage_name}/settings.yaml"
        )
        info_data = ProjectInfoManager.update_step_data(
            info_data, "framework",
            data=framework_data
        )
        
        # 设置上传数据步骤的基础数据
        data_upload_data = ProjectInfoManager.create_data_upload_data()
        data_upload_data["inputDir"] = f"project/{req.storage_name}/input"
        info_data = ProjectInfoManager.update_step_data(
            info_data, "dataUpload",
            data=data_upload_data
        )
        
        # 设置脚本生成步骤的基础数据
        prompt_data = ProjectInfoManager.create_prompt_data()
        prompt_data["promptOutputDir"] = f"project/{req.storage_name}/prompt-tune"
        info_data = ProjectInfoManager.update_step_data(
            info_data, "prompt",
            data=prompt_data
        )
        
        # 设置数据分析步骤的基础数据
        analysis_data = ProjectInfoManager.create_analysis_data()
        info_data = ProjectInfoManager.update_step_data(
            info_data, "analysis",
            data=analysis_data
        )
        
        # 设置分析结果步骤的基础数据
        result_data = ProjectInfoManager.create_result_data()
        info_data = ProjectInfoManager.update_step_data(
            info_data, "result",
            data=result_data
        )
        
        # 保存info.json文件
        success = ProjectInfoManager.save_info_json(project_root, info_data)
        if not success:
            return {"success": False, "msg": "保存info.json失败"}
        
        # 同步分析状态到数据库
        current_status = ProjectInfoManager.get_current_analysis_status(info_data)
        project.analysis_status = current_status
        db.commit()
            
        return {"success": True, "id": hash_id}
    except IntegrityError:
        db.rollback()
        return {"success": False, "msg": "项目存储名称已存在"}
    finally:
        db.close()

@app.put('/api/projects/update')
def update_project(projectName: str = Query(...), req: ProjectUpdateRequest = Body(...)):
    """
    更新项目基本信息
    """
    db = SessionLocal()
    try:
        # 查找项目
        hash_id = hashlib.sha256(projectName.encode('utf-8')).hexdigest()
        project = db.query(Project).filter(Project.id == hash_id).first()
        
        if not project:
            return {"success": False, "msg": "项目不存在"}
        
        # 更新项目信息（除了storage_name，因为这是项目的唯一标识）
        project.name = req.name
        project.create_time = req.create_time
        project.subject = req.subject
        project.remark = req.remark
        project.target = req.target
        project.purpose = req.purpose
        
        db.commit()
        
        return {"success": True, "msg": "项目信息更新成功"}
    except Exception as e:
        db.rollback()
        logger.error(f"更新项目失败: {str(e)}")
        return {"success": False, "msg": f"更新项目失败: {str(e)}"}
    finally:
        db.close()

@app.post('/api/projects/init-framework')
async def init_project_framework(req: ProjectInitRequest):
    """
    项目初始化API，通过API适配器层调用核心业务层.
    
    Args:
        req: 项目初始化请求
        
    Returns:
        dict: 初始化结果，支持友好错误提示
    """
    try:
        project_name = req.projectName
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_path = os.path.join(base_dir, 'project', project_name)
        
        # 日志记录初始化开始 (Web层日志)
        logger.info(f"🌐 Web API 项目初始化请求: {project_path}")
        
        # 通过API适配器层调用核心业务层
        from azathoth.api.init import init_project_with_core
        
        # 调用API适配器函数
        result = await init_project_with_core(
            project_path=project_path,
            force=False
        )
        
        logger.info(f"✅ Web API 项目初始化结果: success={result.get('success')}")
        
        if not result.get('success'):
            # 友好错误处理 - API层返回用户友好的错误信息
            error_message = result.get('error_message', '项目初始化过程中发生未知错误，请联系管理员')
            execution_time = result.get('execution_time', 0.0)
            details = result.get('details', {})
            
            logger.error(f"❌ Web API 项目初始化失败: {error_message}")
            
            return {
                "success": False, 
                "msg": f"❌ 项目初始化失败: {error_message}",
                "errorDetails": {
                    "error_code": details.get('error_type', 'ERR_unknown'),
                    "friendly_message": error_message,
                    "execution_time": execution_time
                }
            }
            
        # 生成文件树
        file_tree = generate_file_tree(project_path)
        
        # 构建成功消息，包含创建的文件信息
        created_files = result.get('created_files', [])
        created_files_msg = f"创建了 {len(created_files)} 个文件: {', '.join(created_files)}"
        success_msg = f"✅ 项目初始化成功！{created_files_msg}"
        
        execution_time = result.get('execution_time', 0.0)
        logger.info(f"✅ Web API 项目初始化成功: 耗时 {execution_time:.2f} 秒")
        
        return {
            "success": True, 
            "fileTree": file_tree, 
            "msg": success_msg,
            "data": {
                "created_files": created_files,
                "project_path": project_path,
                "execution_time": execution_time,
                "details": result.get('details', {})
            }
        }
    except Exception as e:
        logger.error(f"❌ Web API 项目初始化异常: {str(e)}")
        return {
            "success": False, 
            "msg": f"❌ 服务器内部错误，请联系管理员，错误代码 ERR_web_api_init_exception"
        }

@app.post('/api/projects/reinit-framework')
async def reinit_project_framework(req: ProjectInitRequest):
    """
    项目重新初始化API，通过API适配器层调用核心业务层.
    
    Args:
        req: 项目重新初始化请求
        
    Returns:
        dict: 重新初始化结果，支持友好错误提示
    """
    try:
        project_name = req.projectName
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_path = os.path.join(base_dir, 'project', project_name)
        
        # 日志记录重新初始化开始 (Web层日志)
        logger.info(f"🌐 Web API 项目重新初始化请求: {project_path}")
        
        # 通过API适配器层调用核心业务层
        from azathoth.api.init import init_project_with_core
        
        # 调用API适配器函数 (强制覆盖模式)
        result = await init_project_with_core(
            project_path=project_path,
            force=True  # 重新初始化需要强制覆盖
        )
        
        logger.info(f"✅ Web API 项目重新初始化结果: success={result.get('success')}")
        
        if not result.get('success'):
            # 友好错误处理 - API层返回用户友好的错误信息
            error_message = result.get('error_message', '项目重新初始化过程中发生未知错误，请联系管理员')
            execution_time = result.get('execution_time', 0.0)
            details = result.get('details', {})
            
            logger.error(f"❌ Web API 项目重新初始化失败: {error_message}")
            
            return {
                "success": False, 
                "msg": f"❌ 项目重新初始化失败: {error_message}",
                "errorDetails": {
                    "error_code": details.get('error_type', 'ERR_unknown'),
                    "friendly_message": error_message,
                    "execution_time": execution_time
                }
            }
            
        # 生成文件树
        file_tree = generate_file_tree(project_path)
        
        # 构建成功消息，包含创建的文件信息
        created_files = result.get('created_files', [])
        created_files_msg = f"重新创建了 {len(created_files)} 个文件: {', '.join(created_files)}"
        success_msg = f"✅ 项目重新初始化成功！{created_files_msg}"
        
        execution_time = result.get('execution_time', 0.0)
        logger.info(f"✅ Web API 项目重新初始化成功: 耗时 {execution_time:.2f} 秒")
        
        return {
            "success": True, 
            "fileTree": file_tree, 
            "msg": success_msg,
            "data": {
                "created_files": created_files,
                "project_path": project_path,
                "execution_time": execution_time,
                "details": result.get('details', {})
            }
        }
    except Exception as e:
        logger.error(f"❌ Web API 项目重新初始化异常: {str(e)}")
        return {
            "success": False, 
            "msg": f"❌ 服务器内部错误，请联系管理员，错误代码 ERR_web_api_reinit_exception"
        }

def generate_file_tree(path):
    tree = []
    for item in os.listdir(path):
        item_path = os.path.join(path, item)
        if os.path.isdir(item_path):
            tree.append({
                "title": item,
                "key": item_path,
                "children": generate_file_tree(item_path)
            })
        else:
            tree.append({
                "title": item,
                "key": item_path
            })
    return tree

@app.post('/api/projects/config-files')
def config_project_files(req: ProjectFileConfigRequest):
    try:
        # 这里实现项目文件配置逻辑，例如写入配置文件
        # 示例：在指定路径写入配置内容
        with open(req.configPath, 'w') as f:
            f.write(req.configContent)
        return {"success": True, "msg": "项目文件配置成功"}
    except Exception as e:
        return {"success": False, "msg": f"项目文件配置失败: {str(e)}"}

@app.get('/api/projects/config-file')
def get_config_file(projectName: str = Query(...), file: str = Query(...)):
    file_map = {
        'env': '.env',
        'settings': 'settings.yaml'
    }
    file_name = file_map.get(file)
    if not file_name:
        return {"success": False, "msg": "不支持的文件类型"}
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, file_name)
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"success": True, "content": content}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.post('/api/projects/config-file')
def save_config_file(data: dict):
    projectName = data.get('projectName')
    file = data.get('file')
    content = data.get('content')
    file_map = {
        'env': '.env',
        'settings': 'settings.yaml'
    }
    file_name = file_map.get(file)
    if not file_name:
        return {"success": False, "msg": "不支持的文件类型"}
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, file_name)
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"success": True}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.post('/api/projects/upload-data')
async def upload_data(projectName: str = Form(...), file: UploadFile = File(...)):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    input_dir = os.path.join(base_dir, 'project', projectName, 'input')
    os.makedirs(input_dir, exist_ok=True)
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.txt', '.csv', '.json']:
        return {"success": False, "msg": "仅支持txt、csv、json文件"}
    file_path = os.path.join(input_dir, file.filename)
    with open(file_path, 'wb') as f:
        f.write(await file.read())
    return {"success": True, "filename": file.filename}

@app.get('/api/projects/input-files')
def list_input_files(projectName: str = Query(...)):
    import csv
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    input_dir = os.path.join(base_dir, 'project', projectName, 'input')
    if not os.path.exists(input_dir):
        return {"success": True, "files": [], "totalSize": 0, "fileCount": 0}
    files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
    file_infos = []
    total_size = 0
    for fname in files:
        fpath = os.path.join(input_dir, fname)
        ftype = fname.split('.')[-1].lower()
        fsize = os.path.getsize(fpath)
        total_size += fsize
        created_at = os.path.getctime(fpath)
        created_at_str = None
        try:
            from datetime import datetime
            created_at_str = datetime.fromtimestamp(created_at).isoformat()
        except Exception:
            created_at_str = str(created_at)
        # 计算数据量
        pages = None
        try:
            if ftype == 'txt':
                with open(fpath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    pages = len(content)
            elif ftype == 'csv':
                with open(fpath, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    pages = sum(1 for _ in reader) - 1  # 减去表头
                    if pages < 0:
                        pages = 0
            elif ftype == 'json':
                import json
                with open(fpath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        pages = len(data)
                    elif isinstance(data, dict):
                        pages = len(data.keys())
                    else:
                        pages = 1
        except Exception:
            pages = None
        file_infos.append({
            'name': fname,
            'type': ftype,
            'size': fsize,
            'pages': pages,
            'createdAt': created_at_str
        })
    return {"success": True, "files": file_infos, "totalSize": total_size, "fileCount": len(file_infos)}

@app.post('/api/projects/delete-input-file')
def delete_input_file(data: dict):
    projectName = data.get('projectName')
    filename = data.get('filename')
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, 'input', filename)
    if not os.path.exists(file_path):
        return {"success": False, "msg": "文件不存在"}
    try:
        os.remove(file_path)
        return {"success": True}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.get('/api/projects/download-input-file')
def download_input_file(projectName: str = Query(...), filename: str = Query(...)):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, 'input', filename)
    if not os.path.exists(file_path):
        return {"success": False, "msg": "文件不存在"}
    return FileResponse(file_path, filename=filename)

@app.get('/api/projects/list-dir')
def list_project_dir_files(projectName: str = Query(...), subDir: str = Query(...)):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    project_dir = os.path.join(base_dir, 'project', projectName, subDir)
    if not os.path.exists(project_dir):
        return {"success": True, "fileTree": []}
    def generate_file_tree(path):
        tree = []
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            if os.path.isdir(item_path):
                tree.append({
                    "title": item,
                    "key": item_path,
                    "children": generate_file_tree(item_path)
                })
            else:
                tree.append({
                    "title": item,
                    "key": item_path
                })
        return tree
    file_tree = generate_file_tree(project_dir)
    return {"success": True, "fileTree": file_tree}

@app.get('/api/projects/read-file')
def read_project_file(projectName: str = Query(...), subDir: str = Query(...), filename: str = Query(...)):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, subDir, filename)
    if not os.path.exists(file_path):
        return {"success": False, "msg": "文件不存在"}
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"success": True, "content": content}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.post('/api/projects/save-file')
def save_project_file(data: dict = Body(...)):
    projectName = data.get('projectName')
    subDir = data.get('subDir')
    filename = data.get('filename')
    content = data.get('content')
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, subDir, filename)
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"success": True}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.post('/api/projects/prompt-tune')
async def prompt_tune_api(params: dict = Body(...), projectName: str = Query(None)):
    """
    提示词调优API，通过API适配器层调用核心业务层.
    
    Args:
        params: 包含调优参数的字典
        projectName: 项目名称（从查询参数或请求体获取）
        
    Returns:
        dict: 调优结果，支持友好错误提示
    """
    import os
    
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # 构建参数
        # 优先从查询参数获取projectName，如果没有则从请求体获取
        project_name = projectName or params.get('projectName')
        
        # root 参数 (支持新的 projectRoot 字段名，保持向后兼容)
        root = params.get('projectRoot') or params.get('root')
        
        # 如果没有提供root，则根据projectName构建
        if not root:
            if not project_name:
                return {"success": False, "msg": "缺少必需参数: projectName 或 root"}
            root = f"project/{project_name}"
        
        abs_root = root if os.path.isabs(root) else os.path.join(base_dir, root)
        
        # config 参数
        config = params.get('config')
        abs_config = None
        if config:
            abs_config = config if os.path.isabs(config) else os.path.join(base_dir, config)
        
        # output 参数
        output = params.get('output')
        abs_output = None
        if output:
            abs_output = output if os.path.isabs(output) else os.path.join(base_dir, output)
        
        # 选择方法参数转换
        selection_method_str = params.get('selectionMethod', 'random')
        from azathoth.prompt_tune.types import DocSelectionType
        try:
            selection_method = DocSelectionType(selection_method_str)
        except ValueError:
            selection_method = DocSelectionType.RANDOM
        
        # 日志记录调优开始 (Web层日志)
        logger.info(f"🌐 Web API 提示词调优请求: root={abs_root}, domain={params.get('domain')}")
        
        # 通过API适配器层调用核心业务层 (已更新为使用PromptTuneManager)
        from azathoth.api.prompt_tune import tune_prompts_with_core
        
        # 调用API适配器函数
        result = await tune_prompts_with_core(
            root=abs_root,
            config_path=abs_config,
            domain=params.get('domain'),
            language=params.get('language'),
            selection_method=selection_method,
            limit=params.get('limit', 15),
            max_tokens=params.get('maxTokens', 2000),
            chunk_size=params.get('chunkSize', 1200),
            overlap=params.get('overlap', 100),
            discover_entity_types=params.get('discoverEntityTypes', True),
            output_path=abs_output,
            n_subset_max=params.get('nSubsetMax', 300),
            k=params.get('k', 15),
            min_examples_required=params.get('minExamplesRequired', 2),
        )
        
        # 处理结果
        if result.get('success'):
            logger.info(f"✅ Web API 提示词调优成功: 耗时 {result.get('execution_time', 0.0):.2f} 秒")
            
            # 构建成功响应 - 与原有格式保持兼容
            domain = result.get('domain', 'N/A')
            language = result.get('language', 'N/A')
            persona = result.get('persona', 'N/A')
            execution_time = result.get('execution_time', 0.0)
            details = result.get('details', {})
            
            success_msg = f"✅ 提示词生成成功！\n"
            success_msg += f"📊 检测领域: {domain}\n"
            success_msg += f"🌐 检测语言: {language}\n"
            success_msg += f"⏱️ 执行时间: {execution_time:.2f} 秒\n"
            success_msg += f"📄 处理文档: {details.get('document_count', 0)} 个"
            
            return {
                "success": True, 
                "msg": success_msg,
                "data": {
                    "domain": domain,
                    "language": language, 
                    "persona": persona,
                    "execution_time": execution_time,
                    "details": details
                }
            }
        else:
            # 友好错误处理 - API层返回用户友好的错误信息
            error_message = result.get('error_message', '提示词调优过程中发生未知错误，请联系管理员')
            execution_time = result.get('execution_time', 0.0)
            details = result.get('details', {})
            
            logger.error(f"❌ Web API 提示词调优失败: {error_message}")
            
            return {
                "success": False, 
                "msg": f"❌ 提示词调优失败: {error_message}",
                "error_details": {
                    "error_code": details.get('error_type', 'ERR_unknown'),
                    "friendly_message": error_message,
                    "execution_time": execution_time
                }
            }
            
    except Exception as e:
        logger.error(f"❌ Web API 提示词调优异常: {str(e)}")
        return {
            "success": False, 
            "msg": f"❌ 服务器内部错误，请联系管理员，错误代码 ERR_web_api_exception"
        }

# 内部函数：更新项目info.json
def _update_project_info_internal(project_name: str, update_data: dict = None, step: str = None, status: str = None) -> dict:
    """
    内部函数：更新项目info.json
    
    Args:
        project_name: 项目名称
        update_data: 更新的数据
        step: 步骤名称
        status: 步骤状态
        
    Returns:
        更新结果
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    project_root = os.path.join(base_dir, 'project', project_name)
    info_path = os.path.join(project_root, 'info.json')
    
    if not os.path.exists(info_path):
        return {"success": False, "msg": "info.json 不存在"}
    
    try:
        # 加载现有数据
        info_data = ProjectInfoManager.load_info_json(project_root)
        if info_data is None:
            return {"success": False, "msg": "加载info.json失败"}
        
        # 检查是否为新的六步结构，如果不是则自动迁移
        if not ProjectInfoManager.is_new_structure(info_data):
            logger.info(f"检测到旧结构info.json，正在迁移项目: {project_name}")
            info_data = ProjectInfoManager.migrate_old_info_json(info_data, project_name)
            logger.info(f"项目 {project_name} 的info.json已迁移到新结构")
        
        # 如果指定了步骤，使用新的步骤更新方式
        if step and step in ProjectInfoManager.STEPS:
            info_data = ProjectInfoManager.update_step_data(
                info_data, step, status=status, data=update_data
            )
        else:
            # 向后兼容：直接更新整个data对象
            if update_data:
                # 如果是扁平结构的数据，尝试映射到对应的步骤
                if isinstance(update_data, dict):
                    # 检查是否包含基本信息字段
                    basic_info_fields = ['name', 'storageName', 'createTime', 'subject', 'remark', 'target', 'purpose']
                    if any(field in update_data for field in basic_info_fields):
                        basic_info_data = {k: v for k, v in update_data.items() if k in basic_info_fields}
                        if basic_info_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "basicInfo", data=basic_info_data
                            )
                    
                    # 检查是否包含项目配置字段
                    framework_fields = ['projectRoot', 'inputDir', 'envPath', 'settingsPath']
                    if any(field in update_data for field in framework_fields):
                        framework_data = {k: v for k, v in update_data.items() if k in framework_fields}
                        if framework_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "framework", data=framework_data
                            )
                    
                    # 检查是否包含上传数据字段
                    upload_fields = ['inputFiles', 'uploadTime', 'fileCount', 'fileSizeTotal']
                    if any(field in update_data for field in upload_fields):
                        upload_data = {k: v for k, v in update_data.items() if k in upload_fields}
                        if upload_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "dataUpload", data=upload_data
                            )
                    
                    # 检查是否包含脚本生成字段
                    prompt_fields = ['lastPromptParams', 'promptOutputDir', 'promptTuneStatus', 'promptOverwrite']
                    if any(field in update_data for field in prompt_fields):
                        prompt_data = {k: v for k, v in update_data.items() if k in prompt_fields}
                        if prompt_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "prompt", data=prompt_data
                            )
                    
                    # 检查是否包含数据分析字段
                    analysis_fields = ['analysisStatus', 'analysisTime', 'resultPath', 'log', 'metrics']
                    if any(field in update_data for field in analysis_fields):
                        analysis_data = {k: v for k, v in update_data.items() if k in analysis_fields}
                        if analysis_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "analysis", data=analysis_data
                            )
                    
                    # 检查是否包含分析结果字段
                    result_fields = ['reportList', 'entityList', 'graphPath', 'graphmlPath']
                    if any(field in update_data for field in result_fields):
                        result_data = {k: v for k, v in update_data.items() if k in result_fields}
                        if result_data:
                            info_data = ProjectInfoManager.update_step_data(
                                info_data, "result", data=result_data
                            )
        
        # 保存更新后的数据
        success = ProjectInfoManager.save_info_json(project_root, info_data)
        if not success:
            return {"success": False, "msg": "保存info.json失败"}
        
        # 同步分析状态到数据库
        try:
            db = SessionLocal()
            try:
                hash_id = hashlib.sha256(project_name.encode('utf-8')).hexdigest()
                project = db.query(Project).filter(Project.id == hash_id).first()
                if project:
                    current_status = ProjectInfoManager.get_current_analysis_status(info_data)
                    project.analysis_status = current_status
                    db.commit()
            finally:
                db.close()
        except Exception as e:
            # 记录错误但不影响主要功能
            logger.error(f"同步分析状态到数据库失败: {e}")
        
        return {"success": True}
    except Exception as e:
        return {"success": False, "msg": str(e)}

# 新增：读取 info.json
@app.get('/api/projects/info')
def get_project_info(projectName: str = Query(...)):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    info_path = os.path.join(base_dir, 'project', projectName, 'info.json')
    if not os.path.exists(info_path):
        return {"success": False, "msg": "info.json 不存在"}
    try:
        with open(info_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 检查是否为新的六步结构，如果不是则自动迁移
        if not ProjectInfoManager.is_new_structure(data):
            logger.info(f"检测到旧结构info.json，正在迁移项目: {projectName}")
            data = ProjectInfoManager.migrate_old_info_json(data, projectName)
            # 保存迁移后的新结构
            ProjectInfoManager.save_info_json(os.path.join(base_dir, 'project', projectName), data)
            logger.info(f"项目 {projectName} 的info.json已迁移到新结构")
        
        return {"success": True, "data": data}
    except Exception as e:
        return {"success": False, "msg": str(e)}

# 新增：更新 info.json
@app.post('/api/projects/info')
def update_project_info(data: dict = Body(...)):
    projectName = data.get('projectName')
    update_data = data.get('data')
    step = data.get('step')  # 新增：支持按步骤更新
    status = data.get('status')
    
    return _update_project_info_internal(projectName, update_data, step, status)

@app.post('/api/projects/overwrite-prompts')
def overwrite_prompts(data: dict = Body(...)):
    storage_name = data.get('storageName')
    output_dir = data.get('outputDir')
    if not storage_name or not output_dir:
        return {"success": False, "msg": "参数缺失"}
    
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_root = os.path.join(base_dir, 'project', storage_name)
        abs_output_dir = output_dir if os.path.isabs(output_dir) else os.path.join(base_dir, output_dir)
        prompts_dir = os.path.join(project_root, 'prompts')
        os.makedirs(prompts_dir, exist_ok=True)
        
        # 只复制文件（不递归子目录）
        copied_files = []
        for fname in os.listdir(abs_output_dir):
            src = os.path.join(abs_output_dir, fname)
            dst = os.path.join(prompts_dir, fname)
            if os.path.isfile(src):
                copy2(src, dst)
                copied_files.append(fname)
        
        # 使用内部函数更新info.json的prompt步骤
        prompt_update_data = {
            "promptOverwrite": True,
            "reviewFiles": copied_files  # 记录复制的文件列表
        }
        
        update_result = _update_project_info_internal(
            storage_name, 
            update_data=prompt_update_data, 
            step="prompt"
        )
        
        if not update_result["success"]:
            return update_result
        
        return {"success": True, "msg": f"成功复制 {len(copied_files)} 个文件到prompts目录"}
        
    except Exception as e:
        return {"success": False, "msg": str(e)}

# 日志中间件，记录每个接口的请求参数和响应内容
@app.middleware("http")
async def log_requests(request: Request, call_next):
    try:
        body = await request.body()
        logger.info(f"Request: {request.method} {request.url} | Query: {dict(request.query_params)} | Body: {body.decode('utf-8')}")
    except Exception as e:
        logger.info(f"Request: {request.method} {request.url} | Query: {dict(request.query_params)} | Body: <unreadable>")

    response = await call_next(request)

    # 记录响应内容（只记录JSON响应，避免二进制等大文件）
    if isinstance(response, JSONResponse):
        logger.info(f"Response: {request.method} {request.url} | Status: {response.status_code} | Body: {response.body.decode('utf-8')}")
    else:
        logger.info(f"Response: {request.method} {request.url} | Status: {response.status_code} | Non-JSON response")

    return response

def format_progress_message(message, progress=None):
    """
    格式化进度消息，将原始JSON数据转换为用户友好的显示格式.
    
    Args:
        message: 可能是字符串或字典格式的消息
        progress: 进度百分比
        
    Returns:
        str: 格式化后的用户友好消息
    """
    import json
    
    # 如果message是字符串，尝试解析为JSON
    if isinstance(message, str):
        try:
            # 尝试解析JSON
            data = json.loads(message.replace("'", '"'))
        except (json.JSONDecodeError, ValueError):
            # 不是JSON格式，直接返回原消息
            return message
    elif isinstance(message, dict):
        data = message
    else:
        return str(message)
    
    # 解析字典数据
    step = data.get('step', '未知步骤')
    status = data.get('status', 'unknown')
    msg = data.get('message', '')
    request_id = data.get('request_id', '')
    duration = data.get('duration')
    
    # 根据状态选择图标
    status_icons = {
        'starting': '🚀',
        'in_progress': '⚙️',
        'completed': '✅',
        'failed': '❌',
        'warning': '⚠️'
    }
    
    icon = status_icons.get(status, '📝')
    
    # 格式化显示
    if status == 'starting':
        return f"{icon} {step}..."
    elif status == 'completed':
        if duration is not None:
            duration_ms = duration * 1000
            if duration_ms < 1:
                time_str = f"{duration_ms:.2f}ms"
            elif duration_ms < 1000:
                time_str = f"{duration_ms:.0f}ms"
            else:
                time_str = f"{duration:.2f}s"
            return f"{icon} {step} (耗时: {time_str})"
        else:
            return f"{icon} {step}"
    else:
        # 其他状态
        return f"{icon} {step}: {msg}" if msg else f"{icon} {step}"


def create_progress_bar(progress: float, length: int = 30) -> str:
    """
    创建ASCII进度条.
    
    Args:
        progress: 进度值 (0.0 - 1.0)
        length: 进度条长度
        
    Returns:
        str: ASCII进度条字符串
    """
    if progress is None:
        return ""
    
    # 确保进度值在有效范围内
    progress = max(0.0, min(1.0, progress))
    
    # 计算已完成的字符数
    filled_length = int(length * progress)
    
    # 构建进度条
    bar = '█' * filled_length + '░' * (length - filled_length)
    
    return f"[{bar}]"


@app.get('/api/projects/analyze/status')
async def analyze_status(projectName: str):
    """
    检查分析任务的状态
    """
    try:
        # 检查后台任务状态
        background_tasks_file = 'data/background_tasks.json'
        if os.path.exists(background_tasks_file):
            with open(background_tasks_file, 'r', encoding='utf-8') as f:
                tasks = json.load(f)
            
            # 查找当前项目的任务
            for task_id, task_info in tasks.items():
                if (task_info.get('project_name') == projectName and 
                    task_info.get('operation') == 'analyze'):
                    return {
                        'status': task_info.get('status', 'unknown'),
                        'task_id': task_id,
                        'start_time': task_info.get('start_time'),
                        'progress': task_info.get('progress', 0)
                    }
        
        # 如果没有找到任务，返回未知状态
        return {
            'status': 'not_found',
            'message': 'No active analysis task found for this project'
        }
        
    except Exception as e:
        logger.error(f"检查分析状态失败: {e}")
        return {
            'status': 'error',
            'message': f'Failed to check analysis status: {str(e)}'
        }

@app.get('/api/projects/analyze/stream')
async def analyze_stream(projectName: str, force_rebuild: bool = False, task_id: str = None):
    """
    使用优化后的API模块进行流式数据分析.
    
    新版本使用统一的核心管理器架构，提供更好的进度追踪、错误处理和日志管理。
    替代了原来的CLI subprocess调用方式，提供更可靠的Web API体验。
    """
    import os
    import asyncio
    from pathlib import Path
    
    # 计算项目根目录
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    project_root = os.path.join(base_dir, 'project', projectName)
    
    # 验证项目目录
    if not os.path.exists(project_root):
        def error_gen():
            yield f"data: ❌ 错误: 项目目录不存在 - {project_root}\n\n"
        return StreamingResponse(error_gen(), media_type='text/event-stream')

    async def event_generator():
        """异步事件生成器，提供实时进度更新"""
        # 确保task_id在函数开头就被初始化
        nonlocal task_id
        if task_id is None:
            task_id = f"task_{projectName}_{int(asyncio.get_event_loop().time() * 1000)}"
            
        # 获取项目根目录路径
        current_project_root = project_root
            
        try:
            # 导入新的核心API模块
            from azathoth.api.index import build_index_with_core
            
            yield f"data: 🚀 启动数据分析任务...\n\n"
            yield f"data: 📁 项目根目录: {project_root}\n\n"
            yield f"data: ⚙️  使用优化后的核心管理器架构\n\n"
            
            # 注册任务到持久化存储，保存原始参数
            original_params = {
                "method": "standard",
                "is_update_run": False,  # 标准分析模式，不是增量更新
                "memory_profile": False,
                "cache": not force_rebuild,  # 强制重建时禁用缓存
                "dry_run": False,
                "skip_validation": False,
                "force_rebuild": force_rebuild  # 保存强制重建标志
            }
            
            task_data = {
                'id': task_id,
                'status': 'running',
                'progress': 0,
                'start_time': datetime.now().isoformat(),
                'last_update': datetime.now().isoformat(),
                'project_name': projectName,
                'original_params': original_params  # 保存原始参数
            }
            task_storage.set_task(projectName, task_data)
            yield f"data: 🆔 任务ID: {task_id}\n\n"
            
            # 创建一个队列来处理实时进度更新
            import queue
            import threading
            progress_queue = queue.Queue()
            
            # 创建专门的进度日志文件
            progress_log_path = os.path.join(project_root, 'logs', 'azathoth-progress.log')
            os.makedirs(os.path.dirname(progress_log_path), exist_ok=True)
            
            def progress_callback(message: str, progress: float = None):
                """进度回调函数，将进度信息放入队列并写入专门的进度日志"""
                # 解析消息，如果是字典格式则美化显示
                formatted_message = format_progress_message(message, progress)
                
                # 写入专门的进度日志文件（不影响主业务日志）
                try:
                    import datetime
                    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]
                    with open(progress_log_path, 'a', encoding='utf-8') as f:
                        if progress is not None:
                            f.write(f"{timestamp} PROGRESS [{progress:.1%}] {formatted_message}\n")
                        else:
                            f.write(f"{timestamp} PROGRESS {formatted_message}\n")
                except Exception as e:
                    # 忽略进度日志写入错误，不影响主流程
                    pass
                
                # progress_callback 的消息不应该发送到前端实时日志
                # 前端实时日志应该显示真实的 index.log 文件内容
                pass
                
                # 如果有具体进度值，额外发送进度更新消息
                if progress is not None:
                    progress_queue.put({
                        'type': 'progress_update',
                        'progress': progress,
                        'timestamp': asyncio.get_event_loop().time()
                    })
            
            # 调用新的核心API
            yield f"data: 🔧 开始构建索引...\n\n"
            
            # 在线程中执行索引构建，以便可以异步获取进度
            result_container = {}
            exception_container = {}
            
            def run_build_index():
                """在线程中运行索引构建"""
                try:
                    import asyncio
                    # 在新的事件循环中运行
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        # 根据force_rebuild参数决定是否清理输出和禁用缓存
                        if force_rebuild:
                            # 强制重建：清理输出目录、缓存目录并禁用缓存
                            import shutil
                            
                            # 清理输出目录
                            output_dir = os.path.join(project_root, 'output')
                            if os.path.exists(output_dir):
                                shutil.rmtree(output_dir)
                                progress_callback("🗑️ 已清理输出目录")
                            
                            # 清理缓存目录
                            cache_dir = os.path.join(project_root, 'cache')
                            if os.path.exists(cache_dir):
                                shutil.rmtree(cache_dir)
                                progress_callback("🗑️ 已清理缓存目录")
                            
                            # 清理旧的日志文件（可选）
                            logs_dir = os.path.join(project_root, 'logs')
                            if os.path.exists(logs_dir):
                                for log_file in os.listdir(logs_dir):
                                    if log_file.startswith('azathoth-index') and log_file.endswith('.log'):
                                        log_path = os.path.join(logs_dir, log_file)
                                        try:
                                            os.remove(log_path)
                                        except:
                                            pass  # 忽略删除失败
                                progress_callback("🗑️ 已清理历史日志")
                            
                            progress_callback("🚀 强制重建模式：已清理所有缓存，开始全新分析")
                        
                        result = loop.run_until_complete(build_index_with_core(
                            root=project_root,
                            method="standard",
                            is_update_run=False,
                            memory_profile=False,
                            cache=not force_rebuild,  # 强制重建时禁用缓存
                            dry_run=False,
                            skip_validation=False,
                            progress_callback=progress_callback
                        ))
                        result_container['result'] = result
                    finally:
                        loop.close()
                except Exception as e:
                    # 增强异常信息记录
                    import traceback
                    error_details = {
                        'error_type': type(e).__name__,
                        'error_message': str(e),
                        'traceback': traceback.format_exc()
                    }
                    exception_container['error'] = e
                    exception_container['error_details'] = error_details
                    
                    # 通过进度队列发送错误信息
                    progress_callback(f"❌ 处理异常: {str(e)}")
                    
                    # 更新后台任务状态
                    try:
                        task_data = task_storage.get_task(projectName)
                        if task_data:
                            task_data['status'] = 'failed'
                            task_data['error'] = str(e)
                            task_data['end_time'] = datetime.now().isoformat()
                            task_storage.set_task(projectName, task_data)
                    except Exception as status_error:
                        progress_callback(f"⚠️ 状态更新失败: {str(status_error)}")
                finally:
                    # 标记完成
                    try:
                        progress_queue.put({'finished': True})
                    except Exception as e:
                        # 如果队列也出问题了，记录详细错误信息到控制台
                        print(f"⚠️ 无法向进度队列发送完成信号: {str(e)}")
                        # 直接设置一个标记以确保流程能够结束
                        exception_container['force_finish'] = True
            
            # 启动索引构建线程
            build_thread = threading.Thread(target=run_build_index)
            build_thread.start()
            
            # 实时处理进度更新和日志文件读取
            heartbeat_count = 0
            max_heartbeat_interval = 60  # 每60次超时才发送一次心跳 (30秒间隔)
            
            # 记录分析开始时间，用于过滤历史日志
            analysis_start_time = time.time()
            
            # 日志文件路径
            log_file_paths = [
                os.path.join(current_project_root, "logs", "azathoth-index.log")
            #    os.path.join(current_project_root, "logs", "indexing-engine.log"),
            #    os.path.join(current_project_root, "output", "indexing-engine.log")
            ]
            
            # 找到存在的日志文件并确定读取起始位置
            active_log_file = None
            log_position = 0
            
            def find_session_start_position(log_file_path):
                """根据业务日志系统启动标识找到日志文件的合适起始位置"""
                try:
                    with open(log_file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    
                    # 从后往前查找最新的业务流程日志系统启动标识
                    target_position = 0
                    latest_start_line = -1
                    for i in range(len(lines) - 1, -1, -1):
                        line = lines[i].strip()
                        
                        # 查找业务流程日志系统启动标识
                        if "==========业务流程日志系统已启动==========" in line:
                            # 找到最新的启动标识
                            if latest_start_line == -1:
                                latest_start_line = i
                                logger.info(f"找到最新的业务日志系统启动标识，在第 {i+1} 行")
                    
                    # 如果找到了启动标识，从该位置开始读取
                    if latest_start_line != -1:
                        target_position = sum(len(line.encode('utf-8')) for line in lines[:latest_start_line])
                        logger.info(f"从第 {latest_start_line+1} 行开始读取日志")
                    else:
                        # 如果没有找到启动标识，从文件末尾开始读取（最近的内容）
                        target_position = sum(len(line.encode('utf-8')) for line in lines)
                        logger.info("未找到业务日志系统启动标识，从文件末尾开始读取")
                    
                    return target_position
                    
                except Exception as e:
                    logger.warning(f"查找日志启动标识失败: {e}")
                    return 0  # 出错时回退到从头读取
            
            def get_log_start_position(log_file_path):
                """获取日志文件的起始读取位置，支持会话时间过滤"""
                if not os.path.exists(log_file_path):
                    return 0
                
                try:
                    file_size = os.path.getsize(log_file_path)
                    
                    # 对于index.log，查找业务日志系统启动标识来确定起始位置
                    if 'azathoth-index.log' in log_file_path:
                        return find_session_start_position(log_file_path)
                    
                    # 如果文件很大，从文件末尾开始读取（但不超过最后1000行）
                    if file_size > 1024 * 1024:  # 大于1MB
                        # 计算最后1000行的位置
                        with open(log_file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            if len(lines) > 1000:
                                # 从倒数第1000行开始读取
                                start_line = len(lines) - 1000
                                position = sum(len(line.encode('utf-8')) for line in lines[:start_line])
                                return position
                            else:
                                # 文件行数不多，从头开始读取
                                return 0
                    
                    # 文件较小，尝试根据时间戳找到本次分析的起始位置
                    with open(log_file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        
                    # 从后往前查找，找到最近5分钟内的日志作为起始点
                    current_time = time.time()
                    for i in range(len(lines) - 1, -1, -1):
                        line = lines[i].strip()
                        if not line:
                            continue
                            
                        # 尝试解析时间戳（格式：2024-01-01 12:30:45,123）
                        try:
                            # 提取时间戳部分
                            if ',' in line and len(line) > 23:
                                timestamp_str = line[:23]  # 提取前23个字符作为时间戳
                                log_time = time.mktime(time.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S"))
                                
                                # 如果日志时间在最近5分钟内，从这里开始读取
                                if current_time - log_time < 300:  # 5分钟 = 300秒
                                    # 计算这行的文件位置
                                    position = sum(len(line.encode('utf-8')) + 1 for line in lines[:i])
                                    return position
                        except:
                            continue
                    
                    # 如果没有找到合适的时间戳，从文件开头开始（为了显示更多内容）
                    return 0
                    
                except Exception:
                    # 出错时从文件开头开始
                    return 0
            
            # 选择活跃的日志文件并设置起始位置
            for log_path in log_file_paths:
                if os.path.exists(log_path):
                    active_log_file = log_path
                    log_position = get_log_start_position(log_path)
                    
                    # 添加调试信息
                    file_size = os.path.getsize(log_path)
                    yield f"data: 📋 开始监控日志文件: {os.path.basename(log_path)} (大小: {file_size/1024:.1f}KB)\n\n"
                    yield f"data: 🔍 日志读取起始位置: {log_position} 字节\n\n"
                    
                    # 读取并显示前几行日志作为预览
                    try:
                        with open(log_path, 'r', encoding='utf-8') as f:
                            f.seek(log_position)
                            preview_lines = f.readlines()[:5]  # 读取前5行
                            if preview_lines:
                                yield f"data: 📖 日志预览:\n\n"
                                for line in preview_lines:
                                    if line.strip():
                                        yield f"data: {line.rstrip()}\n\n"
                    except Exception as e:
                        yield f"data: ⚠️ 日志预览读取失败: {str(e)}\n\n"
                    
                    break
            
            if not active_log_file:
                yield f"data: ⚠️ 未找到活跃的日志文件，将监控新创建的日志\n\n"
            
            last_log_check = time.time()
            
            # 添加超时计数器和线程状态检查
            no_progress_count = 0
            max_no_progress_cycles = 180  # 60秒无进度则检查线程状态
            
            while True:
                try:
                    # 非阻塞获取进度更新
                    msg_info = progress_queue.get(timeout=0.5)
                    
                    if msg_info.get('finished'):
                        break
                    
                    # 重置无进度计数器
                    no_progress_count = 0
                    
                    # 检查消息类型
                    msg_type = msg_info.get('type', 'message')
                    
                    if msg_type == 'progress_update':
                        # 专门的进度更新消息
                        progress = msg_info.get('progress')
                        if progress is not None:
                            # 发送进度更新（前端会特殊处理这种格式）
                            yield f"data: PROGRESS_UPDATE:{progress:.4f}\n\n"
                            
                            # 同步更新后台任务进度
                            task_data = task_storage.get_task(projectName)
                            if task_data:
                                task_data['progress'] = int(progress * 100)
                                task_data['last_update'] = datetime.now().isoformat()
                                task_storage.set_task(projectName, task_data)
                    else:
                        # 普通日志消息
                        message = msg_info.get('message', '')
                        progress = msg_info.get('progress')
                        
                        # 重置心跳计数器
                        heartbeat_count = 0
                        
                        # 输出格式化后的消息（不显示进度条）
                        yield f"data: {message}\n\n"
                        
                except queue.Empty:
                    # 增加无进度计数器
                    no_progress_count += 1
                    
                    # 检查是否有强制完成标记
                    if exception_container.get('force_finish'):
                        yield f"data: ⚠️ 检测到强制完成标记，正在结束流程...\n\n"
                        break
                    
                    # 检查线程是否还活着，如果线程死了但没有异常，强制结束
                    if no_progress_count >= max_no_progress_cycles:
                        if not build_thread.is_alive():
                            yield f"data: ⚠️ 检测到后台线程异常终止，正在强制结束流程...\n\n"
                            
                            # 更新任务状态为失败
                            task_data = task_storage.get_task(projectName)
                            if task_data:
                                task_data['status'] = 'failed'
                                task_data['error'] = '后台处理线程异常终止'
                                task_data['end_time'] = datetime.now().isoformat()
                                task_storage.set_task(projectName, task_data)
                                yield f"data: 📋 后台任务状态已更新为异常失败\n\n"
                            break
                        else:
                            # 线程还活着但长时间无响应，发送提醒并重置计数
                            yield f"data: ⏳ 后台处理可能遇到阻塞，继续等待中...\n\n"
                            no_progress_count = 0
                    
                    # 检查日志文件是否有新内容
                    current_time = time.time()
                    if current_time - last_log_check >= 0.5:  # 每0.5秒检查一次日志
                        last_log_check = current_time
                        
                        # 重新检查日志文件是否存在
                        if not active_log_file or not os.path.exists(active_log_file):
                            for log_path in log_file_paths:
                                if os.path.exists(log_path):
                                    if log_path != active_log_file:
                                        # 新的日志文件，从头开始读取
                                        active_log_file = log_path
                                        log_position = 0
                                        yield f"data: 📋 发现新日志文件: {os.path.basename(log_path)}\n\n"
                                    break
                        
                        # 读取新的日志内容
                        if active_log_file and os.path.exists(active_log_file):
                            try:
                                with open(active_log_file, 'r', encoding='utf-8') as f:
                                    f.seek(log_position)
                                    new_lines = f.readlines()
                                    log_position = f.tell()
                                    
                                    # 发送新的日志行（原始内容，不添加前缀）
                                    for line in new_lines:
                                        if line.strip():  # 只发送非空行
                                            yield f"data: {line.rstrip()}\n\n"
                            except Exception as e:
                                # 日志读取错误处理 - 区分不同类型的异常
                                error_msg = str(e)
                                if "No such file" in error_msg or "FileNotFoundError" in error_msg:
                                    # 文件不存在，继续等待
                                    yield f"data: ⚠️ 日志文件暂时不可用，继续等待...\n\n"
                                elif "Permission denied" in error_msg:
                                    # 权限问题，可能文件被锁定
                                    yield f"data: ⚠️ 日志文件访问受限，尝试重新连接...\n\n"
                                    time.sleep(1)  # 等待1秒后重试
                                else:
                                    # 其他未知错误，记录但不中断流程
                                    yield f"data: ⚠️ 日志读取异常: {error_msg}\n\n"
                                
                                # 重要：跳过当前循环，避免实时日志停止更新
                                continue
                    
                    # 心跳检测和状态同步 - 修复：只在任务真正运行时发送心跳
                    heartbeat_count += 1
                    if heartbeat_count >= max_heartbeat_interval:
                        # 检查任务实际状态，而不仅仅是线程状态
                        task_data = task_storage.get_task(projectName)
                        task_status = task_data.get('status', 'unknown') if task_data else 'unknown'
                        
                        current_time = datetime.now().strftime("%H:%M:%S")
                        
                        # 只有在任务状态为运行中且线程存活时才发送心跳
                        if task_status == 'running' and build_thread.is_alive():
                            yield f"data: ⏱️ [{current_time}] 后台任务正在处理中，请稍候...\n\n"
                            # 更新最后活跃时间
                            task_data['last_update'] = datetime.now().isoformat()
                            task_storage.set_task(projectName, task_data)
                        elif task_status in ['completed', 'failed']:
                            # 任务已完成或失败，不再发送心跳
                            pass
                        elif not build_thread.is_alive():
                            yield f"data: ⚠️ [{current_time}] 检测到处理线程异常，正在诊断...\n\n"
                        
                        heartbeat_count = 0
                    continue
            
            # 等待线程完成
            build_thread.join()
            
            # 处理结果或异常 - 增强异常检查
            if 'error' in exception_container:
                error = exception_container['error']
                error_details = exception_container.get('error_details', {})
                
                yield f"data: ❌ 处理过程中发生异常: {str(error)}\n\n"
                
                # 显示详细错误信息
                if error_details:
                    yield f"data: 🔍 错误类型: {error_details.get('error_type', '未知')}\n\n"
                    yield f"data: 📝 错误详情: {error_details.get('error_message', str(error))}\n\n"
                    
                    # 显示关键的堆栈信息（简化版）
                    traceback_lines = error_details.get('traceback', '').split('\n')
                    for line in traceback_lines[-5:]:  # 只显示最后5行
                        if line.strip():
                            yield f"data: 🔍 {line.strip()}\n\n"
                
                # 确保任务状态已更新
                task_data = task_storage.get_task(projectName)
                if task_data:
                    task_data['status'] = 'failed'
                    task_data['error'] = str(error)
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(projectName, task_data)
                    yield f"data: 📋 后台任务状态已更新为异常失败\n\n"
                
                return  # 异常情况下直接返回，不再继续处理
                
            result = result_container.get('result', {})
            
            # 检查结果
            if result.get('success', False):
                # 等待最后的日志内容被读取完毕
                await asyncio.sleep(1.0)
                
                # 再次读取可能的剩余日志内容
                if active_log_file and os.path.exists(active_log_file):
                    try:
                        with open(active_log_file, 'r', encoding='utf-8') as f:
                            f.seek(log_position)
                            final_lines = f.readlines()
                            
                            # 发送剩余的日志行
                            for line in final_lines:
                                if line.strip():
                                    yield f"data: {line.rstrip()}\n\n"
                    except Exception as e:
                        # 记录但不中断流程，添加详细日志
                        yield f"data: ⚠️ 读取最终日志内容时出现异常: {str(e)}\n\n"
                
                # 📊 处理统计功能已暂时关闭 - 可在需要时重新启用
                # yield f"data: 📊 处理统计:\n\n"
                # 
                # # 显示结果统计信息
                # # 从 result.details 中提取统计信息
                # details = result.get('details', {})
                # 
                # # 显示核心统计信息
                # workflow_count = details.get('workflow_count', 0)
                # has_errors = details.get('has_errors', False)
                # project_path = details.get('project_path', '')
                # method = details.get('method', '')
                # 
                # if workflow_count > 0:
                #     yield f"data:    - 处理的工作流数量: {workflow_count}\n\n"
                # if method:
                #     yield f"data:    - 索引构建方法: {method}\n\n"
                # if project_path:
                #     yield f"data:    - 项目路径: {project_path}\n\n"
                # yield f"data:    - 是否有错误: {'是' if has_errors else '否'}\n\n"
                # 
                # # 显示执行时间
                # execution_time = result.get('execution_time', 0)
                # if execution_time > 0:
                #     if execution_time >= 60:
                #         minutes = int(execution_time // 60)
                #         seconds = execution_time % 60
                #         yield f"data:    - 总执行时间: {minutes}分{seconds:.1f}秒\n\n"
                #     else:
                #         yield f"data:    - 总执行时间: {execution_time:.2f}秒\n\n"
                # 
                # # 显示输出文件信息
                # outputs = details.get('outputs', [])
                # if outputs:
                #     yield f"data: 📂 生成的输出文件:\n\n"
                #     for i, output in enumerate(outputs):
                #         if isinstance(output, dict):
                #             # 尝试多种可能的字段名
                #             output_name = (
                #                 output.get('name') or 
                #                 output.get('workflow') or 
                #                 output.get('workflow_name') or 
                #                 f"工作流 {i+1}"
                #             )
                #             output_path = (
                #                 output.get('output_path') or 
                #                 output.get('path') or 
                #                 output.get('output_dir') or
                #                 ''
                #             )
                #             if output_path:
                #                 yield f"data:    - {output_name}: {output_path}\n\n"
                #             else:
                #                 # 如果没有路径信息，至少显示工作流名称
                #                 yield f"data:    - {output_name}: 已完成\n\n"
                #         else:
                #             yield f"data:    - 工作流 {i+1}: {str(output)}\n\n"
                # 
                # # 显示输出目录信息
                # project_path = details.get('project_path', '')
                # if project_path:
                #     output_dir = os.path.join(project_path, 'output')
                #     if os.path.exists(output_dir):
                #         yield f"data: 📁 输出目录: {output_dir}\n\n"
                #         
                #         # 列出输出目录中的关键文件
                #         try:
                #             key_files = [
                #                 'documents.parquet',
                #                 'text_units.parquet', 
                #                 'entities.parquet',
                #                 'relationships.parquet',
                #                 'communities.parquet',
                #                 'community_reports.parquet'
                #             ]
                #             
                #             existing_files = []
                #             for file_name in key_files:
                #                 file_path = os.path.join(output_dir, file_name)
                #                 if os.path.exists(file_path):
                #                     file_size = os.path.getsize(file_path)
                #                     size_mb = file_size / (1024 * 1024)
                #                     existing_files.append(f"{file_name} ({size_mb:.1f}MB)")
                #             
                #             if existing_files:
                #                 yield f"data: 📄 关键数据文件:\n\n"
                #                 for file_info in existing_files:
                #                     yield f"data:    - {file_info}\n\n"
                #         except Exception:
                #             # 忽略文件检查错误，不影响主要功能
                #             pass
                # 
                # # 显示配置信息
                # config_info = details.get('config', {})
                # if config_info:
                #     yield f"data: ⚙️ 构建配置:\n\n"
                #     for key, value in config_info.items():
                #         if key == 'method':
                #             yield f"data:    - 构建方法: {value}\n\n"
                #         elif key == 'cache':
                #             yield f"data:    - 缓存启用: {'是' if value else '否'}\n\n"
                #         elif key == 'dry_run':
                #             yield f"data:    - 干运行模式: {'是' if value else '否'}\n\n"
                
                yield f"data: 🎉 数据分析完成，所有文件已生成\n\n"
                
                # 🔧 修复：更新后台任务状态为完成
                task_data = task_storage.get_task(projectName)
                if task_data:
                    task_data['status'] = 'completed'
                    task_data['progress'] = 100
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(projectName, task_data)
                
                # 同步更新数据库状态
                if task_id:
                    try:
                        from background_scheduler import get_scheduler
                        scheduler = get_scheduler()
                        scheduler.task_scheduler.update_task_status(
                            task_id, 'completed', progress=100, 
                            result=f"Stream analysis completed at {datetime.now().isoformat()}"
                        )
                        yield f"data: 📋 任务状态已同步更新为完成\n\n"
                    except Exception as e:
                        yield f"data: ⚠️ 数据库状态更新失败，但任务已完成: {e}\n\n"
                else:
                    yield f"data: 📋 文件状态已更新为完成\n\n"
                
            else:
                # 处理失败情况
                error_msg = result.get('error', '未知错误')
                yield f"data: ❌ 索引构建失败: {error_msg}\n\n"
                
                # 显示错误详情
                error_details = result.get('error_details', {})
                if error_details:
                    yield f"data: 📋 错误详情:\n\n"
                    for key, value in error_details.items():
                        yield f"data:    - {key}: {value}\n\n"
                
                # 🔧 修复：更新后台任务状态为失败
                task_data = task_storage.get_task(projectName)
                if task_data:
                    task_data['status'] = 'failed'
                    task_data['error'] = error_msg
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(projectName, task_data)
                
                # 同步更新数据库状态
                if task_id:
                    try:
                        from background_scheduler import get_scheduler
                        scheduler = get_scheduler()
                        scheduler.task_scheduler.update_task_status(
                            task_id, 'failed', 
                            error_message=error_msg
                        )
                        yield f"data: 📋 任务状态已同步更新为失败\n\n"
                    except Exception as e:
                        yield f"data: ⚠️ 数据库状态更新失败: {e}\n\n"
                else:
                    yield f"data: 📋 文件状态已更新为失败\n\n"
                        
                        
        except Exception as e:
            # 全局异常处理 - 确保任何未捕获的异常都能正确处理
            error_msg = str(e)
            yield f"data: ❌ 分析过程中发生未预期错误: {error_msg}\n\n"
            
            import traceback
            tb_lines = traceback.format_exc().split('\n')
            
            # 只显示关键的错误信息，避免过多技术细节
            yield f"data: 🔍 错误类型: {type(e).__name__}\n\n"
            
            # 显示最后几行堆栈信息
            for line in tb_lines[-3:]:
                if line.strip() and not line.strip().startswith('File "<'):
                    yield f"data: 🔍 {line.strip()}\n\n"
            
            # 强制更新后台任务状态 - 多重保障
            try:
                task_data = task_storage.get_task(projectName)
                if task_data:
                    task_data['status'] = 'failed'
                    task_data['error'] = f"全局异常: {error_msg}"
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(projectName, task_data)
                    
                    # 同步更新数据库状态
                    if task_id:
                        try:
                            from background_scheduler import get_scheduler
                            scheduler = get_scheduler()
                            scheduler.task_scheduler.update_task_status(
                                task_id, 'failed', 
                                error_message=f"Global exception: {error_msg}"
                            )
                            yield f"data: 📋 任务状态已同步更新为失败\n\n"
                        except Exception as update_error:
                            yield f"data: ⚠️ 数据库状态更新失败: {update_error}\n\n"
                    else:
                        yield f"data: 📋 文件状态已强制更新为失败\n\n"
                else:
                    # 如果任务数据不存在，创建一个失败记录
                    failed_task = {
                        'project_name': projectName,
                        'status': 'failed',
                        'error': f"全局异常: {error_msg}",
                        'start_time': datetime.now().isoformat(),
                        'end_time': datetime.now().isoformat(),
                        'progress': 0
                    }
                    task_storage.set_task(projectName, failed_task)
                    yield f"data: 📋 已创建失败任务记录\n\n"
            except Exception as status_error:
                yield f"data: ⚠️ 状态更新也失败了: {str(status_error)}\n\n"
                
            # 确保流程能够正常结束
            yield f"data: 🔚 错误处理完成，流程已终止\n\n"

    return StreamingResponse(event_generator(), media_type='text/event-stream')


# 后台任务存储
from datetime import datetime
import json
import os
from pathlib import Path

# 任务存储文件路径
TASKS_FILE = Path(__file__).parent / 'data' / 'background_tasks.json'
TASKS_FILE.parent.mkdir(exist_ok=True)

class TaskStorage:
    """后台任务持久化存储类"""
    
    def __init__(self):
        self.tasks = self._load_tasks()
    
    def _load_tasks(self) -> dict:
        """从文件加载任务数据"""
        try:
            if TASKS_FILE.exists():
                with open(TASKS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"加载任务文件失败: {e}")
        return {}
    
    def _save_tasks(self):
        """保存任务数据到文件"""
        try:
            with open(TASKS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.tasks, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存任务文件失败: {e}")
    
    def get_task(self, project_name: str) -> dict:
        """获取任务"""
        return self.tasks.get(project_name)
    
    def set_task(self, project_name: str, task_data: dict):
        """设置任务"""
        self.tasks[project_name] = task_data
        self._save_tasks()
    
    def delete_task(self, project_name: str):
        """删除任务"""
        if project_name in self.tasks:
            del self.tasks[project_name]
            self._save_tasks()
    
    def update_progress(self, project_name: str, progress: int):
        """更新任务进度 - 与顶部进度条逻辑完全一致"""
        if project_name in self.tasks:
            logger.info(f"[{project_name}] 进度更新: {progress}%")
            self.tasks[project_name]['progress'] = progress
            self.tasks[project_name]['last_update'] = datetime.now().isoformat()
            self._save_tasks()

# 全局任务存储实例
task_storage = TaskStorage()

# 正在运行的任务进程存储 (内存)
running_processes = {}

import asyncio
import threading

class TaskManager:
    """任务管理器，负责任务的执行和恢复"""
    
    def __init__(self):
        self.running_tasks = {}
    
    async def check_task_progress(self, project_name: str) -> dict:
        """检查任务的实际进度 - 从正在运行的任务获取真实进度"""
        try:
            # 首先检查是否有正在运行的任务
            current_task = task_storage.get_task(project_name)
            if current_task:
                status = current_task.get('status', 'unknown')
                progress = current_task.get('progress', 0)
                
                if status == 'running':
                    logger.info(f"[{project_name}] 任务正在运行，当前进度: {progress}%")
                    return {"status": "running", "progress": progress, "resume_needed": False}
                elif status == 'completed':
                    logger.info(f"[{project_name}] 任务已完成")
                    return {"status": "completed", "progress": 100, "resume_needed": False}
                elif status == 'failed':
                    logger.info(f"[{project_name}] 任务失败")
                    return {"status": "failed", "progress": progress, "resume_needed": False}
            
            # 如果没有正在运行的任务，检查是否有历史输出文件
            project_root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'project', project_name)
            output_dir = os.path.join(project_root, 'output')
            
            if os.path.exists(output_dir) and os.listdir(output_dir):
                logger.info(f"[{project_name}] 发现历史输出文件，任务可能已完成")
                return {"status": "completed", "progress": 100, "resume_needed": False}
            
            logger.info(f"[{project_name}] 未发现运行中的任务或历史文件，从0%开始")
            return {"status": "not_started", "progress": 0, "resume_needed": False}
                
        except Exception as e:
            logger.error(f"检查任务进度失败: {e}")
            return {"status": "unknown", "progress": 0, "resume_needed": False}
    
    async def start_analysis_task(self, project_name: str, task_id: str, force_rebuild: bool = False, original_params: dict = None):
        """启动分析任务"""
        try:
            # 导入分析功能
            from azathoth.api.index import build_index_with_core
            import os
            
            # 计算项目路径
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            project_root = os.path.join(base_dir, 'project', project_name)
            
            if not os.path.exists(project_root):
                raise Exception(f"项目目录不存在: {project_root}")
            
            # 获取原始任务参数（保持一致性）
            if original_params is None:
                original_params = {
                    "method": "standard",
                    "is_update_run": False,  # 默认为标准分析
                    "memory_profile": False,
                    "cache": not force_rebuild,  # 根据force_rebuild决定缓存
                    "dry_run": False,
                    "skip_validation": False,
                    "force_rebuild": force_rebuild
                }
            
            # 更新任务状态为运行中 - 始终从0开始
            # 不再基于文件残留计算初始进度，避免错误的50%显示
            task_storage.update_progress(project_name, 0)
            logger.info(f"[{project_name}] 任务从0%开始")
            
            # 创建专门的进度日志文件
            progress_log_path = os.path.join(project_root, 'logs', 'azathoth-progress.log')
            os.makedirs(os.path.dirname(progress_log_path), exist_ok=True)
            
            def progress_callback(message: str, progress: float = None):
                """进度回调，更新任务进度但不污染主业务日志"""
                try:
                    if progress is not None:
                        task_storage.update_progress(project_name, int(progress * 100))
                    
                    # 写入专门的进度日志文件（不影响主业务日志）
                    try:
                        import datetime
                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]
                        with open(progress_log_path, 'a', encoding='utf-8') as f:
                            if progress is not None:
                                f.write(f"{timestamp} BACKGROUND_PROGRESS [{progress:.1%}] {message}\n")
                            else:
                                f.write(f"{timestamp} BACKGROUND_PROGRESS {message}\n")
                    except Exception:
                        pass  # 忽略进度日志写入错误
                        
                except Exception as e:
                    logger.error(f"进度更新失败: {e}")
            
            # 强制重建时清理输出
            if force_rebuild:
                import shutil
                
                # 清理输出目录
                output_dir = os.path.join(project_root, 'output')
                if os.path.exists(output_dir):
                    shutil.rmtree(output_dir)
                    logger.info(f"[{project_name}] 已清理输出目录")
                
                # 清理缓存目录
                cache_dir = os.path.join(project_root, 'cache')
                if os.path.exists(cache_dir):
                    shutil.rmtree(cache_dir)
                    logger.info(f"[{project_name}] 已清理缓存目录")
                
                logger.info(f"[{project_name}] 强制重建模式：已清理所有缓存，重新开始分析")
            
            # 执行分析 - 保持原始参数设置
            # 检查原始参数中是否有force_rebuild标志
            original_force_rebuild = original_params.get("force_rebuild", False)
            effective_force_rebuild = force_rebuild or original_force_rebuild
            
            result = await build_index_with_core(
                root=project_root,
                method=original_params["method"],
                is_update_run=original_params["is_update_run"],  # 保持原始设置
                memory_profile=original_params["memory_profile"],
                cache=original_params["cache"] and not effective_force_rebuild,  # 强制重建时禁用缓存
                dry_run=original_params["dry_run"],
                skip_validation=original_params["skip_validation"],
                progress_callback=progress_callback
            )
            
            # 任务完成，更新状态
            if result.get('success', False):
                # 更新文件存储
                task_data = task_storage.get_task(project_name)
                if task_data:
                    task_data['status'] = 'completed'
                    task_data['progress'] = 100
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(project_name, task_data)
                
                # 同步更新数据库状态
                from background_scheduler import get_scheduler
                scheduler = get_scheduler()
                scheduler.task_scheduler.update_task_status(
                    task_id, 'completed', progress=100, 
                    result=f"Analysis completed successfully at {datetime.now().isoformat()}"
                )
                
                logger.info(f"[{project_name}] 任务完成")
            else:
                # 任务失败
                error_msg = result.get('error', '未知错误')
                
                # 更新文件存储
                task_data = task_storage.get_task(project_name)
                if task_data:
                    task_data['status'] = 'failed'
                    task_data['error'] = error_msg
                    task_data['end_time'] = datetime.now().isoformat()
                    task_storage.set_task(project_name, task_data)
                
                # 同步更新数据库状态
                from background_scheduler import get_scheduler
                scheduler = get_scheduler()
                scheduler.task_scheduler.update_task_status(
                    task_id, 'failed', 
                    error_message=error_msg
                )
                
                logger.error(f"[{project_name}] 任务失败: {error_msg}")
                
        except Exception as e:
            # 任务异常
            error_msg = str(e)
            
            # 更新文件存储
            task_data = task_storage.get_task(project_name)
            if task_data:
                task_data['status'] = 'failed'
                task_data['error'] = error_msg
                task_data['end_time'] = datetime.now().isoformat()
                task_storage.set_task(project_name, task_data)
            
            # 同步更新数据库状态
            try:
                from background_scheduler import get_scheduler
                scheduler = get_scheduler()
                scheduler.task_scheduler.update_task_status(
                    task_id, 'failed', 
                    error_message=f"Task exception: {error_msg}"
                )
            except Exception as update_error:
                logger.error(f"[{project_name}] 更新数据库状态失败: {update_error}")
            
            logger.error(f"[{project_name}] 任务异常: {e}")
        finally:
            # 清理运行中的任务记录
            if project_name in self.running_tasks:
                del self.running_tasks[project_name]
    
    # 已移除：后台任务启动方法
    # 现在所有任务都通过流式API在前台执行
    
    def is_task_running(self, project_name: str) -> bool:
        """检查任务是否正在运行"""
        return project_name in self.running_tasks
    
    async def recover_unfinished_tasks(self):
        """恢复系统重启后中断的任务"""
        logger.info("🔄 检查并恢复中断的任务...")
        
        # 检查数据库中的运行中任务
        db = SessionLocal()
        try:
            from models import AnalysisTask
            running_tasks = db.query(AnalysisTask).filter(
                AnalysisTask.status == 'running'
            ).all()
            
            if not running_tasks:
                logger.info("✅ 没有发现中断的任务")
                return
            
            logger.info(f"🔍 发现 {len(running_tasks)} 个中断的任务，尝试恢复...")
            
            for task in running_tasks:
                project_name = task.project_name
                task_id = task.id
                
                try:
                    logger.info(f"🔄 尝试恢复任务: {project_name} (ID: {task_id})")
                    
                    # 检查项目目录是否存在
                    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                    project_root = os.path.join(base_dir, 'project', project_name)
                    
                    if not os.path.exists(project_root):
                        logger.warning(f"❌ 项目目录不存在，标记任务为失败: {project_name}")
                        self._mark_task_failed(task, "项目目录不存在")
                        continue
                    
                    # 重新启动任务（使用后台调度器）
                    from background_scheduler import get_scheduler
                    scheduler = get_scheduler()
                    
                    # 将任务重新加入队列执行
                    logger.info(f"🚀 重新启动任务: {project_name}")
                    asyncio.create_task(scheduler._execute_analysis_task(task_id))
                    
                    logger.info(f"✅ 任务已重新加入执行队列: {project_name}")
                    
                except Exception as e:
                    logger.error(f"❌ 任务恢复失败 {project_name}: {e}")
                    self._mark_task_failed(task, f"恢复失败: {str(e)}")
            
            logger.info("✅ 任务恢复检查完成")
            
        except Exception as e:
            logger.error(f"任务恢复过程出错: {e}")
        finally:
            db.close()
    
    def _mark_task_failed(self, task, error_message):
        """将任务标记为失败"""
        db = SessionLocal()
        try:
            task.status = 'failed'
            task.error_message = error_message
            task.completed_at = datetime.utcnow()
            db.commit()
            
            # 同步更新task_storage
            task_storage.delete_task(task.project_name)
            
            logger.info(f"❌ 任务已标记为失败: {task.project_name}")
        except Exception as e:
            logger.error(f"标记任务失败时出错: {e}")
            db.rollback()
        finally:
            db.close()
    
    # 已移除：_async_recover_task 方法
    # 不再需要异步恢复后台任务

# 全局任务管理器
task_manager = TaskManager()

# 任务恢复逻辑已集成到下方的主启动事件中

# 已移除：转入后台运行的逻辑
# 现在任务直接在前台流式执行，无需后台转换


@app.get('/api/projects/check-progress')
async def check_project_progress(projectName: str):
    """
    检查项目的分析进度.
    
    注意：已禁用基于文件残留的智能恢复功能，始终返回0进度。
    这避免了因历史文件导致的错误进度显示问题。
    """
    progress_info = await task_manager.check_task_progress(projectName)
    return JSONResponse(content={
        "success": True,
        "project": projectName,
        "progress_info": progress_info
    })

@app.get('/api/projects/background-task-status')
async def get_background_task_status(projectName: str):
    """
    获取项目的后台任务状态.
    
    用于页面重新加载时检查是否有正在运行的后台任务。
    只有状态为'running'的任务才被认为是活跃的后台任务。
    """
    task = task_storage.get_task(projectName)
    
    if task:
        task_status = task.get('status', 'unknown')
        
        # 只有running状态的任务才被认为是活跃的后台任务
        if task_status == 'running':
            return JSONResponse(content={
                "success": True,
                "task": task,
                "is_running": True
            })
        else:
            # 任务已完成、失败或其他状态
            return JSONResponse(content={
                "success": False,
                "message": f"任务已{task_status}",
                "task": task,
                "is_running": False
            })
    else:
        return JSONResponse(content={
            "success": False,
            "message": "没有后台任务记录",
            "is_running": False
        })


@app.delete('/api/projects/background-task')
async def clear_background_task(projectName: str):
    """
    清理项目的后台任务记录.
    
    用于清理已完成、失败或取消的任务记录。
    只能清理非running状态的任务。
    """
    task = task_storage.get_task(projectName)
    
    if not task:
        return JSONResponse(content={
            "success": False,
            "message": "没有找到任务记录"
        })
    
    task_status = task.get('status', 'unknown')
    
    # 不允许清理正在运行的任务
    if task_status == 'running':
        return JSONResponse(content={
            "success": False,
            "message": "无法清理正在运行的任务"
        })
    
    # 清理任务记录
    task_storage.delete_task(projectName)
    
    return JSONResponse(content={
        "success": True,
        "message": f"已清理{task_status}状态的任务记录"
    })


@app.get('/api/projects/background-task-stream')
async def background_task_stream(taskId: str):
    """
    重新连接到后台任务的流式输出.
    
    当用户重新打开页面时，可以通过此接口重新连接到正在运行的后台任务。
    """
    # 根据taskId查找对应的项目
    project_name = None
    for pname, task_data in task_storage.tasks.items():
        if task_data.get('id') == taskId:
            project_name = pname
            break
    
    if not project_name:
        async def error_gen():
            yield f"data: ❌ 找不到任务ID: {taskId}\n\n"
        return StreamingResponse(error_gen(), media_type='text/event-stream')
    
    async def event_generator():
        yield f"data: 🔄 重新连接到后台任务: {taskId}\n\n"
        yield f"data: ☁️ 任务正在后台持续运行中...\n\n"
        
        # 实时监控任务状态
        last_progress = -1
        
        while True:
            try:
                await asyncio.sleep(1)  # 每秒检查一次
                
                # 获取最新任务状态
                current_task = task_storage.get_task(project_name)
                if not current_task:
                    yield f"data: ❌ 任务已丢失\n\n"
                    break
                
                current_progress = current_task.get('progress', 0)
                status = current_task.get('status', 'unknown')
                
                # 进度更新时发送消息
                if current_progress != last_progress:
                    yield f"data: 📊 后台任务进度: {current_progress}%\n\n"
                    # 发送专门的进度更新消息
                    yield f"data: PROGRESS_UPDATE:{current_progress / 100:.4f}\n\n"
                    last_progress = current_progress
                
                # 检查任务状态
                if status == 'completed':
                    yield f"data: ✅ 后台任务完成!\n\n"
                    break
                elif status == 'failed':
                    error_msg = current_task.get('error', '未知错误')
                    yield f"data: ❌ 后台任务失败: {error_msg}\n\n"
                    break
                elif status != 'running':
                    yield f"data: ⚠️ 任务状态异常: {status}\n\n"
                    break
                
                # 检查任务是否真的在运行
                if not task_manager.is_task_running(project_name):
                    yield f"data: ⚠️ 任务进程已停止，尝试重启...\n\n"
                    # 尝试恢复任务
                    task_manager.start_task_in_background(project_name, taskId, False)
                    yield f"data: 🚀 已重新启动任务\n\n"
            
            except Exception as e:
                # 处理后台监控过程中的任何异常
                yield f"data: ⚠️ 后台监控异常: {str(e)}\n\n"
                # 继续监控，不中断流程
                continue
    
    return StreamingResponse(event_generator(), media_type='text/event-stream')

@app.get('/api/projects/graph-graph-json')
def get_graph_json(projectName: str):
    import json
    import os
    import math
    
    def clean_value(value):
        """清理值，确保JSON兼容"""
        # 处理NaN和无穷大
        if isinstance(value, float):
            if math.isnan(value) or math.isinf(value):
                return None
        # 处理字符串
        if isinstance(value, str):
            return value
        # 处理基本数据类型
        if isinstance(value, (int, bool)) or value is None:
            return value
        # 处理列表和字典（递归清理）
        if isinstance(value, list):
            return [clean_value(item) for item in value]
        if isinstance(value, dict):
            return {k: clean_value(v) for k, v in value.items()}
        # 其他类型转为字符串
        return str(value)
    
    def clean_data_dict(data_dict):
        """清理数据字典"""
        cleaned = {}
        for key, value in data_dict.items():
            cleaned_value = clean_value(value)
            if cleaned_value is not None:  # 跳过None值
                cleaned[key] = cleaned_value
        return cleaned
    
    # 修正为项目根目录
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
    json_path = os.path.join(base_dir, 'project', projectName, 'output', 'graph_graph.json')
    if not os.path.exists(json_path):
        return JSONResponse(content={"success": False, "msg": f"文件不存在: {json_path}"}, status_code=404)
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return JSONResponse(content={"success": False, "msg": f"JSON解析错误: {str(e)}"}, status_code=400)
    
    # 兼容无 group 字段的数据结构
    nodes = []
    edges = []
    elements = data.get('elements', [])
    
    for ele in elements:
        d = ele.get('data', {})
        # 清理数据
        cleaned_data = clean_data_dict(d)
        
        if 'source' in cleaned_data and 'target' in cleaned_data:
            # edge
            edge = cleaned_data
            edge['source'] = str(edge.get('source'))
            edge['target'] = str(edge.get('target'))
            edge['id'] = str(edge.get('id', f"{edge.get('source')}-{edge.get('target')}"))
            edges.append(edge)
        else:
            # node
            node = cleaned_data
            node['id'] = str(node.get('id'))
            # 确保节点有类型信息
            if 'type' not in node or not node['type']:
                node['type'] = '未知类型'
            nodes.append(node)
    
    return JSONResponse(content={"nodes": nodes, "edges": edges}, media_type='application/json')

@app.get('/api/projects/all')
def get_all_projects():
    db = SessionLocal()
    try:
        projects = db.query(Project).order_by(Project.create_time.desc()).all()
        data = []
        for p in projects:
            data.append({
                'name': p.name,
                'storageName': p.storage_name,
                'createTime': p.create_time,
                'subject': p.subject,
                'remark': p.remark,
                'target': p.target,
                'purpose': p.purpose,
                'analysisStatus': p.analysis_status or 'pending'  # 添加分析状态字段
            })
        return {"success": True, "data": data}
    except Exception as e:
        return {"success": False, "msg": str(e)}
    finally:
        db.close()

@app.get('/api/projects/running')
def get_running_projects():
    """
    获取当前正在运行的项目列表.
    
    从数据库的AnalysisTask表中获取所有正在执行的分析任务信息，
    包括项目名称、进度、状态等。用于主控页面实时显示运行状态。
    """
    db = SessionLocal()
    try:
        running_projects = []
        
        # 从数据库中获取所有运行中的任务
        running_tasks = db.query(AnalysisTask).filter(
            AnalysisTask.status == 'running'
        ).all()
        
        for task in running_tasks:
            # 获取项目的基本信息
            try:
                project = db.query(Project).filter(
                    Project.storage_name == task.project_name
                ).first()
                project_display_name = project.name if project else task.project_name
            except Exception:
                project_display_name = task.project_name
            
            running_projects.append({
                'storageName': task.project_name,
                'name': project_display_name,
                'progress': task.progress,
                'analysisStatus': 'running',
                'startTime': task.started_at.isoformat() if task.started_at else None,
                'lastUpdate': task.updated_at.isoformat() if task.updated_at else None,
                'taskId': task.id,
                'createdAt': task.created_at.isoformat() if task.created_at else None
            })
        
        return {
            "success": True, 
            "data": running_projects,
            "count": len(running_projects)
        }
        
    except Exception as e:
        logger.error(f"获取运行中项目列表失败: {e}")
        return {
            "success": False, 
            "msg": f"Failed to get running projects: {str(e)}",
            "data": [],
            "count": 0
        }
    finally:
        db.close()

@app.post('/api/system/recover-tasks')
async def recover_interrupted_tasks():
    """
    手动触发任务恢复检查.
    
    检查数据库中状态为'running'但实际已中断的任务，
    尝试重新启动或标记为失败。用于修复系统重启后的状态不一致问题。
    """
    try:
        logger.info("🔄 手动触发任务恢复检查...")
        await task_manager.recover_unfinished_tasks()
        
        return {
            "success": True,
            "message": "任务恢复检查已完成，请查看日志了解详细结果"
        }
        
    except Exception as e:
        logger.error(f"手动任务恢复失败: {e}")
        return {
            "success": False,
            "message": f"任务恢复失败: {str(e)}"
        }

@app.get('/api/projects/download-graphml')
def download_graphml(projectName: str = Query(...)):
    import os
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    graphml_path = os.path.join(base_dir, 'project', projectName, 'output', 'graph.graphml')
    if not os.path.exists(graphml_path):
        return JSONResponse(content={"success": False, "msg": "graph.graphml文件不存在"}, status_code=404)
    return FileResponse(graphml_path, filename=f"{projectName}_graph.graphml")

@app.get('/api/projects/static/{filename}')
def get_project_output_file(filename: str, projectName: str = Query(...)):
    """
    获取项目输出目录中的文件（如图片等静态资源）。
    """
    import os
    import mimetypes
    from fastapi.responses import FileResponse
    
    # 构建文件路径
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    file_path = os.path.join(base_dir, 'project', projectName, 'output', filename)
    
    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"文件不存在: {filename}")
    
    # 检查文件是否在允许的输出目录中（安全检查）
    output_dir = os.path.join(base_dir, 'project', projectName, 'output')
    if not os.path.commonpath([file_path, output_dir]) == output_dir:
        raise HTTPException(status_code=403, detail="访问被拒绝")
    
    # 根据文件扩展名设置合适的媒体类型
    media_type, _ = mimetypes.guess_type(file_path)
    if media_type is None:
        media_type = 'application/octet-stream'
    
    return FileResponse(
        file_path, 
        media_type=media_type,
        filename=filename,
        headers={
            "Cache-Control": "public, max-age=3600"  # 图片可以缓存1小时
        }
    )

@app.get('/api/projects/analysis-report')
def get_analysis_report(projectName: str = Query(...)):
    """
    获取全局分析报告HTML文件。
    
    返回项目的analysis_report.html文件，该文件由分析报告工作流模块生成，
    包含详细的统计分析、数据质量评估、可视化图表和性能分析等内容。
    """
    import os
    import logging
    
    # 获取logger实例
    logger = logging.getLogger(__name__)
    
    logger.info(f"=== 开始获取分析报告 ===")
    logger.info(f"项目名称: {projectName}")
    
    # 构建文件路径
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    report_path = os.path.join(base_dir, 'project', projectName, 'output', 'analysis_report.html')
    
    logger.info(f"基础目录: {base_dir}")
    logger.info(f"项目目录: {os.path.join(base_dir, 'project', projectName)}")
    logger.info(f"报告文件路径: {report_path}")
    
    # 检查项目目录是否存在
    project_dir = os.path.join(base_dir, 'project', projectName)
    if not os.path.exists(project_dir):
        logger.error(f"项目目录不存在: {project_dir}")
        return HTMLResponse(
            content=f"<h1>错误</h1><p>项目目录不存在: {projectName}</p>",
            status_code=404
        )
    
    # 检查output目录是否存在
    output_dir = os.path.join(project_dir, 'output')
    if not os.path.exists(output_dir):
        logger.error(f"输出目录不存在: {output_dir}")
        return HTMLResponse(
            content=f"<h1>错误</h1><p>项目输出目录不存在，请先运行分析流程</p>",
            status_code=404
        )
    
    # 列出output目录中的文件
    try:
        output_files = os.listdir(output_dir)
        logger.info(f"输出目录文件列表: {output_files}")
    except Exception as e:
        logger.warning(f"无法列出输出目录文件: {e}")
        output_files = []
    
    # 检查HTML报告文件
    if not os.path.exists(report_path):
        logger.error(f"HTML报告文件不存在: {report_path}")
        
        # 检查是否有其他相关文件
        json_report_path = os.path.join(output_dir, 'analysis_report.json')
        if os.path.exists(json_report_path):
            json_size = os.path.getsize(json_report_path)
            logger.info(f"发现JSON报告文件: {json_report_path}, 大小: {json_size} 字节")
        else:
            logger.warning("未发现JSON报告文件")
        
        # 返回一个友好的提示页面
        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>分析报告 - {projectName}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; text-align: center; color: #666; }}
        .container {{ max-width: 600px; margin: 0 auto; }}
        .icon {{ font-size: 64px; margin-bottom: 20px; }}
        h1 {{ color: #333; margin-bottom: 16px; }}
        p {{ margin: 16px 0; line-height: 1.6; }}
        .note {{ background: #f8f9fa; border: 1px solid #e9ecef; border-radius: 8px; padding: 20px; margin-top: 30px; text-align: left; }}
        .note h3 {{ color: #495057; margin-top: 0; }}
        .note ul {{ margin: 10px 0; padding-left: 20px; }}
        .note li {{ margin: 8px 0; }}
        .debug-info {{ background: #e9ecef; border: 1px solid #dee2e6; border-radius: 4px; padding: 12px; margin-top: 20px; font-family: monospace; font-size: 12px; text-align: left; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">📊</div>
        <h1>分析报告尚未生成</h1>
        <p>项目 <strong>{projectName}</strong> 的全局分析报告文件不存在。</p>
        <p>这可能是因为：</p>
        <div class="note">
            <h3>💡 如何生成分析报告？</h3>
            <ul>
                <li>确保项目已完成索引分析流程</li>
                <li>检查是否使用了最新版本的分析引擎</li>
                <li>重新运行项目分析，新版本会自动生成全局报告</li>
                <li>如果问题持续存在，请联系系统管理员</li>
            </ul>
        </div>
        <div class="debug-info">
            <strong>调试信息:</strong><br>
            项目目录: {project_dir}<br>
            输出目录: {output_dir}<br>
            报告路径: {report_path}<br>
            输出文件: {', '.join(output_files) if output_files else '无'}
        </div>
    </div>
</body>
</html>
        """
        
        return HTMLResponse(content=html_content, status_code=404)
    
    # 检查文件权限和状态
    try:
        file_size = os.path.getsize(report_path)
        logger.info(f"HTML报告文件存在，大小: {file_size} 字节")
        
        # 检查文件是否可读
        if not os.access(report_path, os.R_OK):
            logger.error(f"HTML报告文件无读取权限: {report_path}")
            return HTMLResponse(
                content=f"<h1>权限错误</h1><p>无法读取报告文件，请检查文件权限</p>",
                status_code=403
            )
        
        # 尝试读取文件头部验证内容
        try:
            with open(report_path, 'r', encoding='utf-8') as f:
                first_line = f.readline().strip()
                if first_line.startswith("<!DOCTYPE html>"):
                    logger.info("HTML文件内容验证通过，DOCTYPE正确")
                else:
                    logger.warning(f"HTML文件内容验证异常，首行: {first_line}")
        except Exception as e:
            logger.warning(f"HTML文件内容验证失败: {e}")
        
        # 检查文件修改时间
        import time
        mtime = os.path.getmtime(report_path)
        mtime_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(mtime))
        logger.info(f"HTML报告文件最后修改时间: {mtime_str}")
        
    except Exception as e:
        logger.error(f"检查HTML报告文件状态失败: {e}")
        return HTMLResponse(
            content=f"<h1>文件错误</h1><p>无法访问报告文件: {str(e)}</p>",
            status_code=500
        )
    
    logger.info(f"=== 分析报告获取成功 ===")
    logger.info(f"文件路径: {report_path}")
    logger.info(f"文件大小: {file_size} 字节")
    
    # 读取HTML文件内容
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        logger.info(f"HTML内容读取成功，长度: {len(html_content)} 字符")
    except Exception as e:
        logger.error(f"读取HTML文件内容失败: {e}")
        return HTMLResponse(
            content=f"<h1>读取错误</h1><p>无法读取报告文件内容: {str(e)}</p>",
            status_code=500
        )
    
    # 添加缓存控制头，确保报告总是最新的
    from datetime import datetime
    current_time = datetime.now().isoformat()
    
    # 在HTML头部添加缓存控制meta标签
    cache_control_meta = f'''
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="Pragma" content="no-cache">
    <meta http-equiv="Expires" content="0">
    <meta name="generated_at" content="{current_time}">
    <meta name="cache_timestamp" content="{current_time}">
    '''
    
    # 在</head>标签前插入缓存控制meta标签
    if '</head>' in html_content:
        html_content = html_content.replace('</head>', f'{cache_control_meta}</head>')
        logger.info("已添加缓存控制meta标签")
    else:
        logger.warning("HTML内容中未找到</head>标签，无法添加缓存控制")
    
    # 返回HTML内容，添加缓存控制头
    from fastapi.responses import Response
    return Response(
        content=html_content,
        media_type="text/html",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
            "Last-Modified": time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.localtime(mtime)),
            "ETag": f'"{mtime}_{file_size}"'
        }
    )

@app.post('/api/projects/generate-analysis-report')
async def generate_analysis_report(request: Request):
    """
    重新生成分析报告API。
    
    该端点用于独立触发分析报告生成，不需要重新运行完整的index流程。
    适用于报告页面的刷新功能。
    """
    import os
    import logging
    import json
    import asyncio
    
    # 获取logger实例
    logger = logging.getLogger(__name__)
    
    try:
        # 解析请求体
        body = await request.json()
        project_name = body.get('projectName')
        
        if not project_name:
            return JSONResponse(
                status_code=400,
                content={"success": False, "error": "项目名称不能为空"}
            )
        
        logger.info(f"=== 开始重新生成分析报告 ===")
        logger.info(f"项目名称: {project_name}")
        
        # 构建项目路径
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_dir = os.path.join(base_dir, 'project', project_name)
        
        # 检查项目目录是否存在
        if not os.path.exists(project_dir):
            logger.error(f"项目目录不存在: {project_dir}")
            return JSONResponse(
                status_code=404,
                content={"success": False, "error": f"项目 '{project_name}' 不存在"}
            )
        
        # 检查输出目录
        output_dir = os.path.join(project_dir, 'output')
        if not os.path.exists(output_dir):
            logger.error(f"项目输出目录不存在: {output_dir}")
            return JSONResponse(
                status_code=404,
                content={"success": False, "error": "项目输出目录不存在，请先运行分析流程"}
            )
        
        # 导入报告生成模块
        try:
            from azathoth.index.workflows.generate_analysis_report import run_workflow
            from azathoth.config.models.graph_rag_config import GraphRagConfig
            from azathoth.config.load_config import load_config
            from azathoth.index.run.utils import create_callback_chain
            
            logger.info("成功导入报告生成模块")
        except ImportError as e:
            logger.error(f"导入报告生成模块失败: {e}")
            return JSONResponse(
                status_code=500,
                content={"success": False, "error": f"模块导入失败: {str(e)}"}
            )
        
        try:
            # 加载项目配置
            from pathlib import Path
            
            project_path = Path(project_dir)
            config_path = project_path / 'settings.yaml'
            
            if config_path.exists():
                config = load_config(project_path, config_path)
            else:
                # 如果没有配置文件，使用默认配置
                from azathoth.config import create_azathoth_config
                config = create_azathoth_config(root_dir=str(project_path))
            
            logger.info("成功加载项目配置")
            
            # 创建运行上下文
            from azathoth.index.run.utils import create_run_context
            from azathoth.utils.api import create_storage_from_config, create_cache_from_config
            
            # 使用配置创建存储和缓存
            storage = create_storage_from_config(config.output)
            cache = create_cache_from_config(config.cache, str(project_path))
            
            # 创建上下文
            context = create_run_context(
                storage=storage,
                cache=cache
            )
            
            logger.info("开始执行报告生成...")
            
            # 执行报告生成（基于已有数据，不重新运行index流程）
            result = await run_workflow(config, context)
            
            if result and hasattr(result, 'result') and result.result:
                logger.info("分析报告生成成功")
                return JSONResponse(
                    status_code=200,
                    content={
                        "success": True, 
                        "message": "分析报告生成成功",
                        "reportPath": f"/api/projects/analysis-report?projectName={project_name}"
                    }
                )
            else:
                logger.warning("报告生成完成但可能存在问题")
                return JSONResponse(
                    status_code=200,
                    content={
                        "success": True, 
                        "message": "报告生成完成",
                        "warning": "可能存在部分问题，请检查日志"
                    }
                )
                
        except Exception as e:
            logger.error(f"报告生成过程中发生错误: {e}")
            return JSONResponse(
                status_code=500,
                content={"success": False, "error": f"报告生成失败: {str(e)}"}
            )
            
    except json.JSONDecodeError:
        return JSONResponse(
            status_code=400,
            content={"success": False, "error": "请求体格式错误"}
        )
    except Exception as e:
        logger.error(f"处理请求时发生未知错误: {e}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": f"服务器内部错误: {str(e)}"}
        )

@app.post('/api/projects/query')
async def project_query(request: Request):
    """
    智能查询API - 使用核心管理器架构执行查询。
    
    支持global、local、basic、drift四种查询方法。
    使用统一的BusinessLogger和错误处理机制。
    """
    data = await request.json()
    project_name = data.get('projectName')
    mode = data.get('mode', 'global')
    query_text = data.get('query', '')
    community_level = data.get('community_level', 2)
    response_type = data.get('response_type', 'Multiple Paragraphs')
    
    if not project_name or not query_text:
        return {"success": False, "msg": "参数缺失"}
    
    import os
    from pathlib import Path
    
    # 获取项目路径
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    project_root = os.path.join(base_dir, 'project', project_name)
    
    # 验证项目路径
    if not os.path.exists(project_root):
        return {"success": False, "msg": f"项目不存在: {project_name}"}
    
    try:
        # 使用新的核心管理器架构
        from azathoth.core.project import QueryManager, SearchConfig
        
        # 获取streaming参数，但在传统API中强制设为False
        # 如果用户想要流式响应，应该使用 /api/projects/query/stream 端点
        streaming = False  # 传统API不支持流式响应
        
        # 创建搜索配置
        config = SearchConfig(
            root=project_root,
            query=query_text,
            method=mode,
            community_level=community_level,
            response_type=response_type,
            streaming=streaming
        )
        
        # 执行查询
        manager = QueryManager()
        result = await manager.execute(config)
        
        if result.success:
            # 处理流式响应：如果是AsyncGenerator，需要转换为字符串
            response_content = result.response
            if hasattr(result.response, '__aiter__'):
                # 这是一个AsyncGenerator，需要收集所有内容
                collected_content = []
                async for chunk in result.response:
                    collected_content.append(str(chunk))
                response_content = ''.join(collected_content)
            
            return {
                "success": True, 
                "answer": response_content,
                "execution_time": f"{result.execution_time:.2f}秒",
                "request_id": result.request_id,
                "method": mode
            }
        else:
            return {
                "success": False, 
                "msg": result.error_message,
                "request_id": result.request_id,
                "details": result.details
            }
            
    except ImportError as e:
        # 核心管理器不可用时的降级处理
        logger.warning(f"核心管理器不可用，使用CLI降级: {e}")
        
        import subprocess
        method = 'global' if mode == 'global' else 'local'
        cmd = [
            'azathoth', 'query',
            '--root', project_root,
            '--method', method,
            '--query', query_text
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=project_root)
            if result.returncode == 0:
                # 过滤掉日志行和敏感关键词行
                lines = result.stdout.strip().splitlines()
                answer_lines = [
                    line for line in lines
                    if not line.strip().startswith(('INFO:', 'WARNING:', 'DEBUG:', 'ERROR:'))
                    and 'default_vector_store' not in line
                    and '"type": "lancedb"' not in line
                    and '"db_uri"' not in line
                    and '"container_name"' not in line
                    and '"overwrite"' not in line
                ]
                answer = '\n'.join(answer_lines).strip()
                return {"success": True, "answer": answer, "method": "CLI降级"}
            else:
                return {"success": False, "msg": result.stderr.strip() or 'CLI查询失败'}
        except Exception as e:
            return {"success": False, "msg": f"CLI查询异常: {str(e)}"}
            
    except Exception as e:
        return {"success": False, "msg": f"查询异常: {str(e)}"}

@app.post('/api/projects/query/stream')
async def project_query_stream(request: Request):
    """
    流式智能查询API - 使用核心管理器架构执行流式查询。
    
    支持global、local、basic、drift四种查询方法的流式响应。
    使用统一的BusinessLogger和错误处理机制。
    """
    data = await request.json()
    project_name = data.get('projectName')
    mode = data.get('mode', 'global')
    query_text = data.get('query', '')
    community_level = data.get('community_level', 2)
    response_type = data.get('response_type', 'Multiple Paragraphs')
    
    if not project_name or not query_text:
        def error_stream():
            yield f"data: 错误: 参数缺失\n\n"
        return StreamingResponse(error_stream(), media_type='text/event-stream')
    
    import os
    from pathlib import Path
    
    # 获取项目路径
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    project_root = os.path.join(base_dir, 'project', project_name)
    
    # 验证项目路径
    if not os.path.exists(project_root):
        def error_stream():
            yield f"data: 错误: 项目不存在: {project_name}\n\n"
        return StreamingResponse(error_stream(), media_type='text/event-stream')
    
    async def stream_generator():
        """流式查询生成器"""
        try:
            # 使用新的核心管理器架构
            from azathoth.core.project import QueryManager, SearchConfig
            
            yield f"data: 🚀 开始流式查询...\n\n"
            yield f"data: 📁 项目: {project_name}\n\n"
            yield f"data: 🔍 查询: {query_text}\n\n"
            yield f"data: ⚙️ 方法: {mode}\n\n"
            
            # 创建进度回调函数
            def progress_callback(progress_info: dict):
                try:
                    message = progress_info.get("message", "")
                    step = progress_info.get("step", "")
                    status = progress_info.get("status", "")
                    
                    # 发送进度更新
                    if message:
                        return f"data: {message}\n\n"
                    elif step and status:
                        return f"data: {status}: {step}\n\n"
                except Exception as e:
                    return f"data: 进度更新失败: {str(e)}\n\n"
                return ""
            
            # 创建搜索配置（启用流式模式）
            config = SearchConfig(
                root=project_root,
                query=query_text,
                method=mode,
                community_level=community_level,
                response_type=response_type,
                streaming=True,  # 启用流式模式
                progress_callback=lambda info: None  # 进度通过AsyncGenerator处理
            )
            
            yield f"data: ✅ 配置完成，启用流式模式\n\n"
            
            # 执行查询
            manager = QueryManager()
            result = await manager.execute(config)
            
            if result.success:
                # 检查响应是否为AsyncGenerator（流式响应）
                if hasattr(result.response, '__aiter__'):
                    yield f"data: 📊 开始接收流式响应...\n\n"
                    async for chunk in result.response:
                        yield f"data: {chunk}\n\n"
                    yield f"data: ✅ 流式查询完成\n\n"
                else:
                    # 非流式响应，直接输出
                    yield f"data: 📄 查询结果:\n\n"
                    yield f"data: {result.response}\n\n"
                    
                yield f"data: 🎉 查询完成 (耗时: {result.execution_time:.2f}秒)\n\n"
                yield f"data: [DONE]\n\n"
            else:
                yield f"data: ❌ 查询失败: {result.error_message}\n\n"
                yield f"data: [ERROR]\n\n"
                
        except Exception as e:
            yield f"data: ❌ 流式查询异常: {str(e)}\n\n"
            yield f"data: [ERROR]\n\n"
    
    return StreamingResponse(stream_generator(), media_type='text/event-stream', 
                           headers={"Cache-Control": "no-cache", "Connection": "keep-alive"})

@app.post("/api/neo4j/import")
async def trigger_neo4j_import(background_tasks: BackgroundTasks):
    background_tasks.add_task(import_all_to_neo4j)
    return {"success": True, "msg": "Neo4j导入任务已启动"}

@app.get('/api/projects/community-reports')
def get_community_reports(projectName: str = Query(...)):
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        report_path = os.path.join(base_dir, 'project', projectName, 'output', 'community_reports.parquet')
        if not os.path.exists(report_path):
            return {"success": False, "msg": f"文件不存在: {report_path}"}
        df = pd.read_parquet(report_path)
        # 只取level为0的数据（如有level字段）
        if 'level' in df.columns:
            df = df[df['level'] == 0]
        reports = []
        for _, row in df.iterrows():
            findings = []
            try:
                findings_raw = row.get('findings', [])
                if isinstance(findings_raw, str):
                    findings_raw = findings_raw.strip()
                    if findings_raw:
                        findings_data = json.loads(findings_raw)
                    else:
                        findings_data = []
                else:
                    findings_data = findings_raw
                if isinstance(findings_data, list):
                    findings = [{"summary": f.get('summary', str(f))} for f in findings_data]
            except Exception:
                findings = []
            rank = row.get('rank', '')
            if pd.isna(rank):
                rank = ''
            reports.append({
                "id": row.get('id', row.get('community', '')),
                "human_readable_id": row.get('human_readable_id', ''),
                "title": row.get('title', ''),
                "summary": row.get('summary', ''),
                "rating": rank,
                "rank": rank,  # 同时保留 rank 字段供列表使用
                "findings": findings,
                "rating_explanation": row.get('rating_explanation', ''),
                "full_content": row.get('full_content', '')
            })
        return {"success": True, "data": reports}
    except Exception as e:
        return {"success": False, "msg": str(e)}

@app.get('/api/projects/community-report-children-tree')
def get_community_report_children_tree(projectName: str = Query(...), id: str = Query(...)):
    import json
    import logging

    import pandas as pd
    # 为此函数创建独立的logger，避免影响全局日志
    func_logger = logging.getLogger("community_report_children_tree")
    func_logger.setLevel(logging.INFO)
    func_logger.propagate = False  # 不向上级传播
    logger = func_logger
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    report_path = os.path.join(base_dir, 'project', projectName, 'output', 'community_reports.parquet')
    logger.info(f"[入口] projectName={projectName}, id={id}, report_path={report_path}")
    if not os.path.exists(report_path):
        logger.error(f"[文件不存在] {report_path}")
        return {"success": False, "msg": f"文件不存在: {report_path}"}
    df = pd.read_parquet(report_path)
    logger.info(f"[parquet加载] 行数: {len(df)}")
    df = df.copy()
    df['human_readable_id'] = df['human_readable_id'].astype(str)
    df = df.set_index('human_readable_id')

    def parse_children(children):
        logger.info(f"[parse_children] 原始: {children} ({type(children)})")
        # None 或 NaN
        if children is None:
            logger.info(f"[parse_children] None 直接返回[]")
            return []
        if isinstance(children, float) and pd.isna(children):
            logger.info(f"[parse_children] NaN 直接返回[]")
            return []
        # numpy array 或 pandas Series
        if isinstance(children, (np.ndarray, pd.Series)):
            if len(children) == 0:
                logger.info(f"[parse_children] 空array/Series 返回[]")
                return []
            logger.info(f"[parse_children] array/Series转list: {list(children)}")
            return list(children)
        # list
        if isinstance(children, list):
            if len(children) == 0:
                logger.info(f"[parse_children] 空list 返回[]")
                return []
            logger.info(f"[parse_children] list: {children}")
            return children
        # 字符串
        if isinstance(children, str):
            s = children.strip()
            if not s or s == '[]':
                logger.info(f"[parse_children] 空字符串或'[]' 返回[]")
                return []
            try:
                arr = json.loads(s)
                if isinstance(arr, list):
                    logger.info(f"[parse_children] json.loads后list: {arr}")
                    return arr
                if isinstance(arr, str):
                    logger.info(f"[parse_children] json.loads后str: {[arr]}")
                    return [arr]
            except Exception as e:
                logger.info(f"[parse_children] json.loads失败, split逗号: {e}")
                return [c.strip() for c in s.split(',') if c.strip()]
        logger.info(f"[parse_children] 其他情况 返回[]")
        return []

    def build_tree(node_id):
        logger.info(f"[build_tree] 递归 node_id={node_id}")
        if node_id not in df.index:
            logger.warning(f"[build_tree] node_id={node_id} 不在df.index")
            return None
        row = df.loc[node_id]
        children_ids = parse_children(row.get('children', []))
        logger.info(f"[build_tree] node_id={node_id}, children_ids={children_ids}")
        children_tree = []
        for cid in children_ids:
            child_tree = build_tree(str(cid))
            if child_tree:
                children_tree.append(child_tree)
        logger.info(f"[build_tree] node_id={node_id}, children_tree数量={len(children_tree)}")
        return {
            "id": node_id,
            "title": row.get('title', ''),
            "childrenTree": children_tree
        }

    tree = []
    root = build_tree(str(id))
    if root:
        tree.append(root)
    logger.info(f"[返回] 最终tree长度: {len(tree)}")
    return {"success": True, "data": tree}

@app.get('/api/projects/community-report-detail')
def get_community_report_detail(projectName: str = Query(...), human_readable_id: str = Query(...)):
    import json
    import os

    import pandas as pd
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    report_path = os.path.join(base_dir, 'project', projectName, 'output', 'community_reports.parquet')
    if not os.path.exists(report_path):
        return {"success": False, "msg": f"文件不存在: {report_path}"}
    df = pd.read_parquet(report_path)
    df['human_readable_id'] = df['human_readable_id'].astype(str)
    row = df[df['human_readable_id'] == str(human_readable_id)]
    if row.empty:
        return {"success": False, "msg": f"未找到对应报告: {human_readable_id}"}
    row = row.iloc[0]
    findings = []
    try:
        findings_raw = row.get('findings', [])
        if isinstance(findings_raw, str):
            findings_raw = findings_raw.strip()
            if findings_raw:
                findings_data = json.loads(findings_raw)
            else:
                findings_data = []
        else:
            findings_data = findings_raw
        if isinstance(findings_data, list):
            findings = [{"summary": f.get('summary', str(f))} for f in findings_data]
    except Exception:
        findings = []
    rank = row.get('rank', '')
    if pd.isna(rank):
        rank = ''
    detail = {
        "id": row.get('id', row.get('community', '')),
        "human_readable_id": row.get('human_readable_id', ''),
        "title": row.get('title', ''),
        "summary": row.get('summary', ''),
        "rating": rank,
        "rank": rank,  # 同时保留 rank 字段供列表使用
        "findings": findings,
        "rating_explanation": row.get('rating_explanation', ''),
        "full_content": row.get('full_content', '')
    }
    return {"success": True, "data": detail}

@app.get('/api/projects/entity-reports')
def get_entity_reports(projectName: str = Query(...), page: int = Query(1), pageSize: int = Query(24)):
    import os

    import pandas as pd
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    entity_path = os.path.join(base_dir, 'project', projectName, 'output', 'entities.parquet')
    if not os.path.exists(entity_path):
        return {"success": False, "msg": f"文件不存在: {entity_path}"}
    df = pd.read_parquet(entity_path)
    df['human_readable_id'] = df['human_readable_id'].astype(str)
    # 按degree倒序排列
    if 'degree' in df.columns:
        df = df.sort_values(by='degree', ascending=False)
    total = len(df)
    
    # 支持获取所有数据：当pageSize为-1或大于总数时，返回所有数据
    if pageSize == -1 or pageSize >= total:
        df_page = df
    else:
        start = (page - 1) * pageSize
        end = start + pageSize
        df_page = df.iloc[start:end]
    
    entities = []
    for _, row in df_page.iterrows():
        entities.append({
            "id": row.get('id', ''),
            "human_readable_id": row.get('human_readable_id', ''),
            "title": row.get('title', ''),
            "type": row.get('type', ''),
            "description": row.get('description', '')
        })
    return {"success": True, "data": entities, "total": total}

@app.get('/api/projects/entity-relationships')
def get_entity_relationships(projectName: str = Query(...), title: str = Query(...)):
    import os

    import pandas as pd
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    rel_path = os.path.join(base_dir, 'project', projectName, 'output', 'relationships.parquet')
    if not os.path.exists(rel_path):
        return {"success": False, "msg": f"文件不存在: {rel_path}"}
    df = pd.read_parquet(rel_path)
    # 只保留source=title的行
    df = df[df['source'] == title]
    # 只返回指定字段
    result = df[['human_readable_id', 'source', 'target', 'description', 'weight', 'combined_degree']].to_dict(orient='records')
    return {"success": True, "data": result}

@app.get('/api/projects/community-reports-tree')
def get_community_reports_tree(projectName: str = Query(...)):
    import json

    import numpy as np
    import pandas as pd
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    report_path = os.path.join(base_dir, 'project', projectName, 'output', 'community_reports.parquet')
    if not os.path.exists(report_path):
        return {"success": False, "msg": f"文件不存在: {report_path}"}
    df = pd.read_parquet(report_path)
    df['human_readable_id'] = df['human_readable_id'].astype(int)
    nodes = {}
    for _, row in df.iterrows():
        node = row.to_dict()
        node['children'] = []
        nodes[row['human_readable_id']] = node
    for _, row in df.iterrows():
        parent = row['parent']
        if parent in nodes and parent != row['human_readable_id']:
            nodes[parent]['children'].append(nodes[row['human_readable_id']])
    roots = [node for node in nodes.values() if node['parent'] not in nodes or node['parent'] == -1 or node['parent'] == node['human_readable_id']]
    return {"success": True, "data": roots}

@app.get('/api/projects/reports-by-ids')
def get_reports_by_ids(projectName: str = Query(...), ids: str = Query(...)):
    """根据报告ID列表获取报告详细信息"""
    try:
        import pandas as pd
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        reports_path = os.path.join(base_dir, 'project', projectName, 'output', 'community_reports.parquet')
        
        if not os.path.exists(reports_path):
            return {"success": False, "msg": f"报告文件不存在: {reports_path}"}
        
        # 解析ID列表
        id_list = [id.strip() for id in ids.split(',') if id.strip()]
        if not id_list:
            return {"success": False, "msg": "未提供有效的报告ID"}
        
        df = pd.read_parquet(reports_path)
        
        # 转换human_readable_id为字符串进行比较
        df['human_readable_id'] = df['human_readable_id'].astype(str)
        
        # 筛选指定ID的报告
        filtered_df = df[df['human_readable_id'].isin(id_list)]
        
        reports = []
        for _, row in filtered_df.iterrows():
            # 处理findings字段
            findings = []
            try:
                findings_raw = row.get('findings', [])
                if isinstance(findings_raw, str):
                    findings_raw = findings_raw.strip()
                    if findings_raw:
                        findings_data = json.loads(findings_raw)
                    else:
                        findings_data = []
                else:
                    findings_data = findings_raw
                if isinstance(findings_data, list):
                    findings = [{"summary": f.get('summary', str(f))} for f in findings_data]
            except Exception:
                findings = []
                
            rank = row.get('rank', '')
            if pd.isna(rank):
                rank = ''
                
            reports.append({
                "id": str(row.get('human_readable_id', '')),
                "title": row.get('title', ''),
                "summary": row.get('summary', ''),
                "rating": rank,
                "findings": findings,
                "rating_explanation": row.get('rating_explanation', ''),
                "full_content": row.get('full_content', ''),
                "level": row.get('level', 0)
            })
        
        return {"success": True, "data": reports}
        
    except Exception as e:
        return {"success": False, "msg": f"获取报告信息失败: {str(e)}"}

@app.get('/api/projects/entities-by-ids')
def get_entities_by_ids(projectName: str = Query(...), ids: str = Query(...)):
    """根据实体ID列表获取实体详细信息"""
    try:
        import pandas as pd
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        entity_path = os.path.join(base_dir, 'project', projectName, 'output', 'entities.parquet')
        
        if not os.path.exists(entity_path):
            return {"success": False, "msg": f"实体文件不存在: {entity_path}"}
        
        # 解析ID列表
        id_list = [id.strip() for id in ids.split(',') if id.strip()]
        if not id_list:
            return {"success": False, "msg": "未提供有效的实体ID"}
        
        df = pd.read_parquet(entity_path)
        
        # 转换human_readable_id为字符串进行比较
        df['human_readable_id'] = df['human_readable_id'].astype(str)
        
        # 筛选指定ID的实体
        filtered_df = df[df['human_readable_id'].isin(id_list)]
        
        entities = []
        for _, row in filtered_df.iterrows():
            entities.append({
                "id": str(row.get('human_readable_id', '')),
                "title": row.get('title', ''),
                "type": row.get('type', ''),
                "description": row.get('description', ''),
                "degree": row.get('degree', 0)
            })
        
        return {"success": True, "data": entities}
        
    except Exception as e:
        return {"success": False, "msg": f"获取实体信息失败: {str(e)}"}

@app.get('/api/projects/relationships-by-ids')
def get_relationships_by_ids(projectName: str = Query(...), ids: str = Query(...)):
    """根据关系ID列表获取关系详细信息"""
    try:
        import pandas as pd
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        relationships_path = os.path.join(base_dir, 'project', projectName, 'output', 'relationships.parquet')
        
        if not os.path.exists(relationships_path):
            return {"success": False, "msg": f"关系文件不存在: {relationships_path}"}
        
        # 解析ID列表
        id_list = [id.strip() for id in ids.split(',') if id.strip()]
        if not id_list:
            return {"success": False, "msg": "未提供有效的关系ID"}
        
        df = pd.read_parquet(relationships_path)
        
        # 转换human_readable_id为字符串进行比较
        df['human_readable_id'] = df['human_readable_id'].astype(str)
        
        # 筛选指定ID的关系
        filtered_df = df[df['human_readable_id'].isin(id_list)]
        
        relationships = []
        for _, row in filtered_df.iterrows():
            relationships.append({
                "id": str(row.get('human_readable_id', '')),
                "source": row.get('source', ''),
                "target": row.get('target', ''),
                "description": row.get('description', ''),
                "weight": row.get('weight', 0),
                "degree": row.get('degree', 0)
            })
        
        return {"success": True, "data": relationships}
        
    except Exception as e:
        return {"success": False, "msg": f"获取关系信息失败: {str(e)}"}

@app.get('/api/projects/entity-merge-info')
def get_entity_merge_info(projectName: str = Query(...), entityTitle: str = Query(...)):
    """获取实体合并信息"""
    try:
        import json
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        output_dir = os.path.join(base_dir, 'project', projectName, 'output')
        
        # 查找实体去重输出目录
        dedup_output_dir = os.path.join(output_dir, 'entity_deduplication_output')
        if not os.path.exists(dedup_output_dir):
            return {"success": True, "data": None, "msg": "该项目未进行实体去重"}
        
        # 读取替换映射文件
        replacement_mapping_path = os.path.join(dedup_output_dir, 'replacement_mapping.json')
        merge_rules_path = os.path.join(dedup_output_dir, 'merge_rules.json')
        llm_results_path = os.path.join(dedup_output_dir, 'llm_disambiguation_results.json')
        
        merge_info = {
            "is_merged": False,
            "merge_type": None,  # "primary" 表示主实体, "merged" 表示被合并实体
            "primary_entity": None,
            "merged_entities": [],
            "merge_reason": None,
            "confidence": None,
            "entity_type": None
        }
        
        # 检查替换映射
        if os.path.exists(replacement_mapping_path):
            with open(replacement_mapping_path, 'r', encoding='utf-8') as f:
                replacement_mapping = json.load(f)
            
            # 检查当前实体是否被合并到其他实体
            if entityTitle in replacement_mapping:
                merge_info["is_merged"] = True
                merge_info["merge_type"] = "merged"
                merge_info["primary_entity"] = replacement_mapping[entityTitle]
                
                # 从合并规则中获取详细信息
                if os.path.exists(merge_rules_path):
                    with open(merge_rules_path, 'r', encoding='utf-8') as f:
                        merge_rules = json.load(f)
                    
                    for rule in merge_rules:
                        if rule["primary_entity"] == merge_info["primary_entity"]:
                            merge_info["merged_entities"] = rule["merged_entities"]
                            merge_info["entity_type"] = rule["entity_type"]
                            break
            
            # 检查当前实体是否是主实体（合并了其他实体）
            primary_entities = set(replacement_mapping.values())
            if entityTitle in primary_entities:
                merge_info["is_merged"] = True
                merge_info["merge_type"] = "primary"
                merge_info["primary_entity"] = entityTitle
                
                # 找到被合并的实体
                merged_entities = [k for k, v in replacement_mapping.items() if v == entityTitle]
                merge_info["merged_entities"] = merged_entities
                
                # 从合并规则中获取详细信息
                if os.path.exists(merge_rules_path):
                    with open(merge_rules_path, 'r', encoding='utf-8') as f:
                        merge_rules = json.load(f)
                    
                    for rule in merge_rules:
                        if rule["primary_entity"] == entityTitle:
                            merge_info["entity_type"] = rule["entity_type"]
                            break
        
        # 从LLM判断结果中获取合并理由和置信度
        if merge_info["is_merged"] and os.path.exists(llm_results_path):
            with open(llm_results_path, 'r', encoding='utf-8') as f:
                llm_results = json.load(f)
            
            # 查找相关的合并决策 - 支持新格式，汇总所有合并原因
            if "merge_decisions" in llm_results:
                merge_reasons = []
                confidences = []
                
                for decision in llm_results["merge_decisions"]:
                    entity1 = decision.get("entity1", "")
                    entity2 = decision.get("entity2", "")
                    
                    # 检查是否涉及当前实体
                    if (entity1 == entityTitle or entity2 == entityTitle or 
                        entity1 in merge_info.get("merged_entities", []) or
                        entity2 in merge_info.get("merged_entities", [])):
                        
                        # 构建合并原因描述
                        reason_text = f"• {entity1} ↔ {entity2}: {decision.get('reason', '')}"
                        merge_reasons.append(reason_text)
                        confidences.append(decision.get("confidence", ""))
                        
                        if not merge_info["entity_type"]:
                            merge_info["entity_type"] = decision.get("entity_type", "")
                
                # 汇总合并原因
                if merge_reasons:
                    merge_info["merge_reason"] = "\n".join(merge_reasons)
                    # 计算平均置信度
                    confidence_map = {"高": 3, "中": 2, "低": 1}
                    valid_confidences = [c for c in confidences if c in confidence_map]
                    if valid_confidences:
                        avg_confidence_score = sum(confidence_map[c] for c in valid_confidences) / len(valid_confidences)
                        if avg_confidence_score >= 2.5:
                            merge_info["confidence"] = "高"
                        elif avg_confidence_score >= 1.5:
                            merge_info["confidence"] = "中"
                        else:
                            merge_info["confidence"] = "低"
                    else:
                        merge_info["confidence"] = confidences[0] if confidences else "中"
            
            # 如果新格式没有找到，尝试从旧格式的merge_pairs中获取基本信息
            elif "merge_pairs" in llm_results and not merge_info.get("merge_reason"):
                # 为旧格式提供默认的合并理由
                if merge_info["merge_type"] == "primary":
                    merge_info["merge_reason"] = f"该实体是主实体，合并了 {len(merge_info['merged_entities'])} 个相关实体"
                elif merge_info["merge_type"] == "merged":
                    merge_info["merge_reason"] = f"该实体已被合并到主实体 '{merge_info['primary_entity']}'"
                merge_info["confidence"] = "由系统算法判断"
        
        return {"success": True, "data": merge_info}
        
    except Exception as e:
        return {"success": False, "msg": f"获取实体合并信息失败: {str(e)}"}

# 系统配置相关API
@app.get("/api/system/user", response_model=UserResponse)
async def get_current_user_info(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """获取当前用户信息"""
    payload = verify_token(token)
    username = payload.get("sub")
    
    user = UserService.get_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return UserResponse(
        id=user.id,
        username=user.username,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at
    )

@app.put("/api/system/user")
async def update_user_info(
    user_update: UserUpdate,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """更新用户信息"""
    payload = verify_token(token)
    username = payload.get("sub")
    
    user = UserService.get_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新用户名
    if user_update.username and user_update.username != user.username:
        if not UserService.update_username(db, user.id, user_update.username):
            raise HTTPException(status_code=400, detail="用户名更新失败，可能已被使用")
    
    # 更新密码
    if user_update.current_password and user_update.new_password:
        if not UserService.update_user_password(db, user.id, user_update.current_password, user_update.new_password):
            raise HTTPException(status_code=400, detail="密码更新失败，当前密码不正确")
    
    return {"success": True, "msg": "用户信息更新成功"}

@app.get("/api/system/config")
async def get_system_config(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """获取系统配置"""
    verify_token(token)  # 验证token
    
    configs = SystemConfigService.get_all_configs(db)
    return {
        "success": True,
        "data": [
            SystemConfigResponse(
                id=config.id,
                config_key=config.config_key,
                config_value=config.config_value,
                config_description=config.config_description,
                created_at=config.created_at,
                updated_at=config.updated_at
            )
            for config in configs
        ]
    }

@app.put("/api/system/config")
async def update_system_config(
    config_update: SystemConfigUpdate,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """更新系统配置"""
    verify_token(token)  # 验证token
    
    success = SystemConfigService.batch_update_configs(db, config_update.configs)
    if not success:
        raise HTTPException(status_code=400, detail="系统配置更新失败")
    
    return {"success": True, "msg": "系统配置更新成功"}


# ========== 任务调度相关API ==========

@app.post("/api/tasks/submit")
async def submit_analysis_task_endpoint(
    request: TaskSubmissionRequest,
    token: str = Depends(oauth2_scheme)
):
    """提交分析任务."""
    payload = verify_token(token)
    username = payload.get("sub")
    
    # 设置创建者
    request.created_by = username
    
    logger.info("User %s submitting analysis task for project: %s", username, request.project_name)
    
    response = submit_task_api(request)
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.get("/api/tasks/{task_id}")
async def get_task_status_endpoint(
    task_id: str,
    token: str = Depends(oauth2_scheme)
):
    """获取任务状态."""
    verify_token(token)
    
    response = get_task_status_api(task_id)
    
    if not response.success:
        if "not found" in response.message.lower():
            raise HTTPException(status_code=404, detail=response.message)
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.get("/api/tasks")
async def get_all_tasks_endpoint(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    token: str = Depends(oauth2_scheme)
):
    """获取所有任务列表."""
    verify_token(token)
    
    response = get_all_tasks_api(limit=limit, offset=offset)
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.get("/api/projects/{project_name}/tasks")
async def get_project_tasks_endpoint(
    project_name: str,
    token: str = Depends(oauth2_scheme)
):
    """获取指定项目的任务列表."""
    verify_token(token)
    
    response = get_project_tasks_api(project_name)
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.delete("/api/tasks/{task_id}")
async def cancel_task_endpoint(
    task_id: str,
    token: str = Depends(oauth2_scheme)
):
    """取消任务."""
    payload = verify_token(token)
    username = payload.get("sub")
    
    logger.info("User %s cancelling task: %s", username, task_id)
    
    response = cancel_task_api(task_id)
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.get("/api/scheduler/status")
async def get_scheduler_status_endpoint(
    token: str = Depends(oauth2_scheme)
):
    """获取调度器状态."""
    verify_token(token)
    
    response = get_scheduler_status_api()
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()


@app.post("/api/tasks/cleanup")
async def cleanup_old_tasks_endpoint(
    days: int = Query(default=30, ge=1, le=365),
    token: str = Depends(oauth2_scheme)
):
    """清理旧任务."""
    payload = verify_token(token)
    username = payload.get("sub")
    
    logger.info("User %s cleaning up tasks older than %d days", username, days)
    
    response = cleanup_old_tasks_api(days=days)
    
    if not response.success:
        raise HTTPException(status_code=400, detail=response.error or response.message)
    
    return response.dict()

Base.metadata.create_all(bind=engine)

# 执行数据库迁移
try:
    # 优先使用SQLAlchemy方式创建表
    create_tables_from_models()
    logger.info("数据库表创建完成")
except Exception as e:
    logger.error(f"数据库表创建失败: {e}")
    # 不影响应用启动

# 执行系统配置迁移
try:
    from system_config_migration import run_migration
    run_migration()
    logger.info("系统配置迁移完成")
except Exception as e:
    logger.error(f"系统配置迁移失败: {e}")
    # 不影响应用启动


# ========== 应用生命周期事件 ==========

@app.on_event("startup")
async def startup_event():
    """应用启动事件."""
    logger.info("应用启动中...")
    
    try:
        # 启动后台任务调度器
        await start_background_scheduler()
        logger.info("后台任务调度器启动成功")
    except Exception as e:
        logger.error("后台任务调度器启动失败: %s", str(e))
        # 不阻止应用启动
    
    try:
        # 恢复系统重启后中断的任务
        await task_manager.recover_unfinished_tasks()
        logger.info("任务恢复检查完成")
    except Exception as e:
        logger.error("任务恢复失败: %s", str(e))
        # 不阻止应用启动
    
    logger.info("应用启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件."""
    logger.info("应用关闭中...")
    
    try:
        # 停止后台任务调度器
        await stop_background_scheduler()
        logger.info("后台任务调度器停止成功")
    except Exception as e:
        logger.error("后台任务调度器停止失败: %s", str(e))
    
    logger.info("应用关闭完成")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 