# 后端架构文档

## 1. 项目概览
本项目是基于 **Flask** 框架构建的 RESTful API 后端服务，为考试系统提供数据支持和业务逻辑处理。项目采用模块化设计，集成了 JWT 认证、ORM 数据库操作、自动化迁移等功能。

## 2. 技术栈
| 技术 | 说明 | 版本 |
| --- | --- | --- |
| **Flask** | Web 框架 | Latest |
| **Flask-SQLAlchemy** | ORM 框架 (基于 SQLAlchemy) | - |
| **Flask-JWT-Extended** | JWT 认证扩展 | - |
| **Flask-Migrate** | 数据库迁移工具 (基于 Alembic) | - |
| **PyYAML** | 配置文件解析 | - |
| **SQLite/MySQL** | 数据库支持 | - |

## 3. 目录结构说明
```text
backend/
├── app/                # 应用核心代码
│   ├── api/            # API 路由定义 (Blueprints)
│   │   ├── common.py   # 通用接口 (如文件上传-已移除)
│   │   ├── ...         # 其他业务接口
│   ├── models/         # 数据库模型 (ORM)
│   ├── services/       # 业务逻辑层 (可选)
│   ├── utils/          # 工具函数
│   ├── __init__.py     # 应用工厂函数 (create_app)
│   └── extensions.py   # 扩展初始化 (db, jwt, migrate)
├── configs/            # 配置文件目录
│   ├── dev.yaml        # 本地开发配置
│   └── prod.yaml       # 生产环境配置
├── migrations/         # 数据库迁移脚本
├── config.py           # 配置加载逻辑 (读取 YAML)
├── manage.py           # 应用入口脚本
├── Dockerfile          # Docker 构建文件
├── requirements.txt    # Python 依赖列表
└── ARCHITECTURE.md     # 架构文档 (本文档)
```

## 4. 核心模块详解

### 4.1 应用工厂 (Application Factory)
- **入口**: `app/__init__.py` 定义了 `create_app` 函数。
- **功能**: 初始化 Flask 实例，加载配置，注册扩展 (Database, JWT, Migrate)，注册蓝图 (Blueprints)。

### 4.2 配置管理 (Configuration)
- **机制**: 采用 YAML 文件管理配置 (`configs/dev.yaml`, `configs/prod.yaml`)。
- **加载**: `config.py` 负责读取 YAML 文件，并将其转换为 Flask 配置对象。优先加载 `/app/config.yaml` (Docker 环境)，其次加载本地 `dev.yaml`。

### 4.3 数据库与模型 (Database & Models)
- **ORM**: 使用 SQLAlchemy 进行数据库操作。
- **模型**: 定义在 `app/models` 目录下，每个类对应数据库中的一张表 (如 `User`, `Exam`, `Question`)。
- **迁移**: 使用 `flask db` 命令 (Flask-Migrate) 管理数据库结构的变更。

### 4.4 接口与路由 (API & Routes)
- **蓝图**: 使用 Flask Blueprint 组织路由，每个业务模块一个蓝图。
- **认证**: 大部分接口使用 `@jwt_required()` 装饰器保护，确保只有登录用户访问。
- **响应**: 统一返回 JSON 格式数据。

## 5. 部署与运行

### 5.1 本地运行
```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据库
flask db upgrade

# 启动服务
python manage.py runserver
```

### 5.2 Docker 部署
```bash
# 构建镜像
docker build -t flask-backend .

# 运行容器 (挂载配置文件)
docker run -d -p 5000:5000 --name backend flask-backend
```

## 6. 关键业务流程
- **登录**: 用户提交账号密码 -> 后端验证 -> 生成 JWT Token -> 返回 Token。
- **请求**: 前端携带 Token 访问 API -> 后端解码 Token 验证身份 -> 处理业务 -> 返回数据。
