# GraphMind

GraphMind 是一套基于大语言模型的知识图谱分析系统。它将文档处理、提示词调优、实体关系抽取、社区分析、图谱可视化和检索问答串联在一个 Web 工作台中。

| 目录 | 用途 |
| --- | --- |
| [azathoth/](azathoth/) | 文档索引、模型调用、实体消歧、社区发现和检索 |
| [graph/](graph/) | 知识图谱与社区树生成、布局和渲染 |
| [web/backend/](web/backend/) | FastAPI、项目管理、任务调度和 SQLite 存储 |
| [web/frontend/](web/frontend/) | React 工作台 |
| [docker/](docker/) | 容器构建与本地编排 |

## 本地运行

准备 Docker 和 Docker Compose。复制环境变量模板，并在本地生成一个 JWT 签名密钥。

```sh
cp -n .env.example .env
openssl rand -hex 32
```

将生成的值填入本地 `.env` 的 `GRAPHMIND_JWT_SECRET`。按实际使用的模型提供商配置至少一个模型凭据，再在工作台的系统设置中选择合适的对话和向量模型。Neo4j 导入需要单独配置连接参数。

```sh
docker compose --env-file .env -f docker/local-prod/docker-compose.yml up --build -d
```

打开 [GraphMind 工作台](http://localhost:7070)，首次进入时创建本地账户。[后端健康检查](http://localhost:7070/api/health) 可用于确认服务启动。SQLite 数据、上传文件和日志由运行时在本地生成。

## 开发

后端使用 Python 3.10–3.12 和 Poetry 1.7.1。前端按容器配置使用 Node.js 18。启动后端前将本地 `.env` 里的变量导入 Shell。

```sh
poetry install --only main,document --no-root
set -a
. ./.env
set +a
PYTHONPATH=.:web/backend poetry run uvicorn web.backend.main:app --host 127.0.0.1 --port 8000
```

另开一个终端，安装前端依赖并启动工作台。开发服务器将 `/api/` 请求交给本机后端。

```sh
cd web/frontend
npm ci
npm start
```

## 源码来源

本仓库基于本地恢复的 GraphMind 源码整理，首次提交从当前快照开始。源码保留原有版权声明。模型凭据和 JWT 签名密钥由运行环境提供，实际配置与业务数据仅保存在部署环境中。
