# Flask-Exampy 在线考试系统

这是一个基于 Flask (后端) 和 RuoYi-Vue (前端) 构建的在线考试系统。

## 功能特性

- **前后端分离**:
  - 后端: Flask, SQLAlchemy, Redis, JWT
  - 前端: Vue.js, Element UI (基于 RuoYi-Vue)
- **权限管理**:
  - 邮箱/验证码登录
  - 管理员/学生角色 (管理员: `renaiteam@163.com`)
  - 注册审核机制 (管理员邮件通知)
- **考试管理**:
  - 创建/编辑/删除考试
  - 题库管理 (选择题, 填空题, 简答题, 编程题)
  - 考试发布
  - 成绩统计 (分数分布, 及格率等)
- **在线考试**:
  - 学生考试界面
  - 自动交卷
- **阅卷系统**:
  - 客观题自动阅卷
  - 主观题/编程题人工阅卷
  - 成绩反馈与评语
- **部署运维**:
  - 支持 Docker
  - Makefile 一键管理 (构建、推送、本地启动)
  - 支持阿里云 ACR 镜像推送

## 目录结构

```
flask-exampy/
├── backend/            # Flask 后端项目
│   ├── app/            # 应用代码
│   ├── data/           # 数据库文件
|   |-- confgis/        # 配置文件 
│   ├── Dockerfile      # 后端构建文件
│   ├── manage.py       # 管理脚本
│   └── requirements.txt
├── web/                # Vue 前端项目
│   ├── src/            # 源代码
│   ├── email_templates/# 邮件模板
│   ├── Dockerfile      # 前端构建文件
│   └── nginx.conf      # Nginx 配置
├── Makefile            # 自动化命令脚本
└── README.md           # 说明文档
```

## 快速开始 (本地开发)

### 环境要求

- Python 3.12+
- Node.js 22+
- Redis (本地运行，端口：63790)
- Make 打包，推送

### 后端启动

1. 进入后端目录:
   ```bash
   cd backend
   ```
2. 安装依赖:

版本不允许变动，否则可能影响系统。

```bash
pip install -r requirements.txt
```

3. 确保 Redis 已启动 (localhost:63790)。
4. 运行服务:
   ```bash
   flask run --debug
   ```

### 前端启动

1. 进入前端目录:
   ```bash
   cd web
   ```
2. 安装依赖:
   ```bash
   npm install
   ```
3. 启动开发服务器:
   ```bash
   npm run dev
   ```

## 服务器部署流程（生产环境）

本项目的部署流程为：**本地构建并推送镜像 -> 服务器拉取并启动**。

### 第一步：本地构建与推送 (Makefile)

使用 `Makefile` 将镜像推送到阿里云仓库。

1. **登录阿里云**:

   ```bash
   make login
   ```

2. **一键构建并推送**:

   ```bash
   make push
   ```

   _此命令会依次执行：构建本地镜像 -> 打上版本标签 -> 推送到阿里云。_
   _注意：每次发布前，请在 Makefile 中修改 **VERSION** 变量。_

   **_注意：每次推送之前必须修改 Makefile 里面的 VERSION 版本号，每次推送版本号+1 即可，比如目前 v1.0.1,那么之后推送时，必须为 v1.0.2_**

   _如果你对系统重构或者增加庞大的功能，可以更新为 v2.0.1 否则版本就应该一直为 v1.0.x_

### 第二步：服务器启动

这是因为，你只是推送了镜像，又因为我们没有部署 k8s 等容器化平台，所以需要手动启动容器。

**1. 登录服务器**

确保服务器已安装 Docker，且 Redis 服务已启动，这里你不用管 redis 了，这是因为我们的社团官网已经启动了 redis 容器，所以直接使用即可。

**2. 启动后端容器**

> 注意这里的镜像版本号，必须每次启动的时候，要看清修改，在启动容器。

```bash
docker run -d \
  --name flask-exampy-backend \
  --restart=always \
  -p 5000:5000 \
  -v flask-data:/app/data \
  -v /etc/localtime:/etc/localtime:ro \
  xxxx/flask-exampy-backend:v1.0.0
```

**3. 启动前端容器（监听 5002 端口，通过 nginx 反向代理到域名为 exam.renaiteam.com 的地址）**

```bash
docker run -d \
  --name flask-exampy-frontend \
  --restart=always \
  -p 5002:5002 \
  -v /etc/localtime:/etc/localtime:ro \
  --link flask-exampy-backend:backend \
  xxxx/flask-exampy-frontend:v1.0.0
```

### 版本更新流程

当您需要发布新功能或修复 Bug 时，请按照以下步骤操作：

1. **修改版本号 (本地开发机)**
   打开 `Makefile` 文件，修改 `VERSION` 变量：

   ```makefile
   VERSION = v1.0.0  # 修改为您想要的新版本号
   ```

2. **推送新镜像 (本地开发机)**

   ```bash
   make push
   ```

   _等待构建和推送完成。_

3. **更新服务 (服务器)**

在服务器上执行以下命令停止旧容器并启动新版本 (请替换 `v1.0.4` 为实际版本号)：

3.1.清除旧容器

```bash
docker stop flask-exampy-backend flask-exampy-frontend
docker rm flask-exampy-backend flask-exampy-frontend
```

3.4.项目日志查看

- 查看日志: `docker logs -f flask-exampy-backend`
- 停止服务: `docker stop flask-exampy-backend flask-exampy-frontend`

> 执笔写于 2025/12/17 19:46 上海
