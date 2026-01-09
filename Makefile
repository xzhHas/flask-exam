# 阿里云镜像仓库配置
# 仓库地址
REGISTRY = xx
# 命名空间
NAMESPACE = renaiacr
# 版本号
VERSION = v1.0.0

# 镜像名称
BACKEND_IMAGE = flask-exampy-backend
FRONTEND_IMAGE = flask-exampy-frontend

.PHONY: help login build tag push run-backend-dev run-frontend-dev

help:
	@echo "使用说明:"
	@echo "make login            - 登录阿里云镜像仓库"
	@echo "make build            - 构建 Docker 镜像 (后端和前端)"
	@echo "make push             - 一键构建、打标签并推送镜像到阿里云"
	@echo "make run-backend-dev  - 本地启动后端 (开发模式)"
	@echo "make run-frontend-dev - 本地启动前端 (开发模式)"

# 登录阿里云
login:
	@test -n "$(ALIYUN_PASSWORD)" || (echo "❌ ALIYUN_PASSWORD 未设置" && exit 1)
	@echo "$(ALIYUN_PASSWORD)" | docker login \
		--username=$(ALIYUN_USERNAME) \
		--password-stdin \
		$(REGISTRY)

# 构建镜像
build:
	@echo "1. 正在构建后端镜像..."
	docker build -t $(BACKEND_IMAGE) ./backend
	@echo "2. 正在构建前端镜像..."
	docker build -t $(FRONTEND_IMAGE) ./web

# 一键构建并推送
push: build
	@echo "3. 正在给镜像打标签..."
	docker tag $(BACKEND_IMAGE) $(REGISTRY)/$(NAMESPACE)/$(BACKEND_IMAGE):$(VERSION)
	docker tag $(FRONTEND_IMAGE) $(REGISTRY)/$(NAMESPACE)/$(FRONTEND_IMAGE):$(VERSION)
	@echo "4. 正在推送镜像到阿里云..."
	docker push $(REGISTRY)/$(NAMESPACE)/$(BACKEND_IMAGE):$(VERSION)
	docker push $(REGISTRY)/$(NAMESPACE)/$(FRONTEND_IMAGE):$(VERSION)
	@echo "推送完成！"


# 本地开发启动命令 (需要手动在两个终端运行)
run-backend-dev:
	cd backend && flask run --debug

run-frontend-dev:
	cd web && npm run dev
