# 小记录

一个简洁高效的个人数据记录工具，支持多端同步、自动保存和数据冲突检测。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![Flask](https://img.shields.io/badge/flask-2.0+-red.svg)

## ✨ 功能特性

### 📊 数据记录
- **表格视图**：PC 端显示完整月视图，一目了然
- **卡片视图**：移动端优化，每天独立卡片
- **自动保存**：输入后 1 秒自动保存，无需手动操作
- **手动保存**：右上角保存按钮，一键保存所有数据

### 📱 响应式设计
- **PC 端**：完整表格布局，支持横向滚动
- **移动端**：卡片式布局，聚焦当天数据
- **自适应**：自动检测设备类型，切换最佳视图

### 🔐 安全认证
- **用户白名单**：仅允许授权用户访问
- **密码加密**：SHA-256 哈希存储
- **记住登录**：本地加密存储，自动登录
- **修改密码**：在线修改，即时生效

### 🔄 数据同步
- **版本控制**：乐观锁机制，防止数据冲突
- **多端同步**：手机/电脑同时编辑不丢失
- **冲突检测**：实时检测并提示数据冲突
- **页面激活刷新**：切换标签自动同步最新数据

### 🐳 Docker 部署
- **一键启动**：docker-compose up -d
- **数据持久化**：数据存储在容器外
- **环境隔离**：完整的依赖封装

## 🚀 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone <your-repo-url>
cd weight_tracker

# 2. 配置环境变量
cp .env.docker .env
# 编辑 .env 文件，设置 ALLOWED_USERS

# 3. 启动服务
docker-compose up -d

# 4. 访问应用
# http://localhost:5003
```

### 方式二：本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
export ALLOWED_USERS="admin,user1,test"

# 3. 启动服务
python app.py

# 4. 访问应用
# http://localhost:5003
```

## 📁 项目结构

```
weight_tracker/
├── app.py                 # Flask 主程序
├── templates/
│   ├── index.html        # 主页面
│   └── login.html        # 登录页面
├── data/                  # 数据目录（自动创建）
│   ├── weight_tracker.db # SQLite 数据库
│   └── .secret_key       # Flask 会话密钥
├── .env                   # 环境变量配置
├── .env.docker           # 环境变量示例
├── docker-compose.yml    # Docker Compose 配置
├── Dockerfile            # Docker 镜像构建
├── requirements.txt      # Python 依赖
└── README.md             # 项目文档
```

## ⚙️ 配置说明

### 环境变量（.env）

```bash
# 允许访问的用户列表（逗号分隔，无空格）
ALLOWED_USERS="admin,user1,test"

# 服务端口（默认 5003）
PORT=5003

# Flask 密钥（可选，留空则自动生成）
FLASK_SECRET_KEY="your-secret-key"
```

### 用户管理

**首次登录**：输入用户名和密码 → 自动创建账户，密码即为初始密码

**再次登录**：验证用户名（需在白名单中）和密码

**修改密码**：登录后点击顶部"修改密码"按钮

## 🔧 常用命令

### Docker 相关

```bash
# 查看运行状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 重启服务
docker-compose restart

# 停止服务
docker-compose down

# 重新构建
docker-compose build --no-cache

# 进入容器
docker-compose exec weight-tracker bash

# 备份数据库
docker-compose cp weight-tracker:/app/data/weight_tracker.db ./backup.db
```

### 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py

# 指定端口
export PORT=8080 && python app.py
```

## 🛡️ 安全建议

### 生产环境部署

1. **修改默认密钥**：设置 `FLASK_SECRET_KEY` 环境变量
2. **启用 HTTPS**：使用 Nginx 反向代理 + SSL 证书
3. **限制用户**：在 `.env` 中设置 `ALLOWED_USERS`
4. **定期备份**：备份 `data/` 目录

### Nginx 配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5003;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

## 📝 使用说明

### 记录饮食

1. 在对应日期的"早上"、"午饭前"、"晚上"列输入内容
2. 支持多行输入，自动换行
3. 输入后 1 秒自动保存

### 记录体重

1. 在"体重"列的三个输入框分别输入早、中、晚体重
2. 支持小数，单位 kg
3. 自动保存，版本号递增

### 查看历史

1. 使用顶部月份选择器切换年月
2. 移动端可点击"全部"、"有记录"、"今天"筛选
3. 当天日期高亮显示（浅蓝色背景）

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

感谢所有使用者和贡献者！

---

**开发时间**: 2026  
**最后更新**: 2026-03-19
