# Docker 部署指南

## 📦 快速开始

### 1. 准备工作

确保已安装 Docker 和 Docker Compose：

```bash
# 检查 Docker
docker --version

# 检查 Docker Compose
docker-compose --version
```

### 2. 配置环境变量

复制配置文件并修改：

```bash
cp .env.docker .env
```

编辑 `.env` 文件，设置允许访问的用户：

```bash
ALLOWED_USERS=admin,yourname,user3
PORT=5003
```

### 3. 启动服务

**方式一：使用 docker-compose（推荐）**

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

**方式二：使用 docker 命令**

```bash
# 构建镜像
docker build -t weight-tracker .

# 创建数据目录
mkdir -p ./data

# 启动容器
docker run -d \
  --name weight-tracker \
  --restart unless-stopped \
  -p 5003:5003 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/.env:/app/.env:ro \
  -e ALLOWED_USERS="admin,user1,test" \
  weight-tracker
```

### 4. 访问应用

打开浏览器访问：http://localhost:5003

首次登录输入用户名和密码（如：admin / 任意密码）

## 📁 数据持久化

所有数据存储在 `./data` 目录：

```
weight_tracker/
└── data/
    ├── weight_tracker.db    # SQLite 数据库
    └── .secret_key          # Flask 会话密钥
```

即使删除容器，数据也不会丢失。

## 🔧 常用命令

```bash
# 查看运行状态
docker-compose ps

# 查看实时日志
docker-compose logs -f

# 重启服务
docker-compose restart

# 停止并删除容器（保留数据）
docker-compose down

# 停止并删除容器和数据
docker-compose down -v

# 重新构建镜像
docker-compose build --no-cache

# 进入容器
docker-compose exec weight-tracker bash

# 备份数据库
docker-compose exec weight-tracker cp /app/data/weight_tracker.db /tmp/backup.db
docker-compose cp weight-tracker:/tmp/backup.db ./backup_$(date +%Y%m%d).db
```

## 🔐 生产环境部署

### 修改默认端口

在 `.env` 文件中修改：

```bash
PORT=8080
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5003;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 使用 HTTPS

```bash
# 使用 Let's Encrypt
sudo certbot --nginx -d your-domain.com
```

### 环境变量安全

生产环境不要将 `.env` 文件提交到版本控制系统！

## 🐛 故障排查

### 容器无法启动

```bash
# 查看详细日志
docker-compose logs

# 检查端口占用
lsof -i :5003
```

### 数据丢失

确保 `./data` 目录正确挂载：

```bash
docker-compose exec weight-tracker ls -la /app/data/
```

### 权限问题

```bash
# 修复数据目录权限
sudo chown -R 1000:1000 ./data
```

## 📊 监控

### 查看容器资源使用

```bash
docker stats weight-tracker
```

### 数据库备份脚本

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR
docker-compose exec -T weight-tracker cp /app/data/weight_tracker.db /tmp/db.db
docker-compose cp weight-tracker:/tmp/db.db $BACKUP_DIR/weight_tracker_$DATE.db

# 保留最近 7 天的备份
find $BACKUP_DIR -name "*.db" -mtime +7 -delete

echo "Backup completed: $BACKUP_DIR/weight_tracker_$DATE.db"
```

## 🔄 更新升级

```bash
# 拉取最新代码
git pull

# 重新构建并重启
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```
