# 🚀 快速开始指南

## 📋 前置要求

- **Python**: 3.8+
- **PostgreSQL**: 12+ with PostGIS extension
- **MinIO**: Latest (用于栅格数据存储)
- **操作系统**: Windows/Linux/macOS

## ⚡ 5分钟快速启动

### 1. 克隆项目
```bash
git clone <repository-url>
cd oge-data-import
```

### 2. 安装依赖
```bash
# 一键安装所有依赖（推荐）
pip install -r desktop_app/requirements_desktop.txt
```

### 3. 配置数据库
```bash
# 编辑矢量数据配置
vim vector2db/config/config.json
```

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "oge",
    "username": "oge",
    "password": "your_password"
  }
}
```

### 4. 启动MinIO（栅格数据需要）
```bash
docker run -p 9000:9000 -p 9001:9001 \
  minio/minio server /data --console-address ":9001"
```

### 5. 启动桌面应用
```bash
cd desktop_app
python app_complete.py
```

## 🖥️ 桌面应用使用

### 主界面说明
- **左侧**: 数据类型选择（矢量/栅格）
- **右侧**: 数据导入配置和进度监控
- **底部**: 实时日志显示

### 矢量数据导入步骤
1. 选择"矢量数据"
2. 选择一级目录
3. 选择文件（支持多种格式）
4. 勾选要导入的图层
5. 设置产品名称
6. 点击"开始导入"

### 栅格数据导入步骤
1. 选择"栅格数据"
2. 选择产品类型
3. 选择数据目录
4. 点击"开始导入"

## 📋 命令行使用

### 矢量数据导入
```bash
cd vector2db
python import_cli.py "Data/example.shp" \
  --owner admin \
  --layer-products "example:测试产品" \
  --create-product
```

### 栅格数据导入
```bash
cd raster2db
python raster2oge.py oge_config.json
```

## 🐳 Docker使用

### 矢量数据处理
```bash
# 构建镜像
docker build -t oge-vector-import .

# 运行容器
docker run -it --rm oge-vector-import
```

### 栅格数据处理
```bash
cd raster2db
docker build -t oge-raster-import .
docker run -it --rm oge-raster-import
```

## 🔧 常见问题

### Q: 启动时提示模块导入错误
**A**: 确保已安装所有依赖
```bash
pip install -r desktop_app/requirements_desktop.txt
```

### Q: 数据库连接失败
**A**: 检查配置文件路径和数据库参数
```bash
vim vector2db/config/config.json
```

### Q: 栅格数据导入失败
**A**: 确保MinIO服务已启动
```bash
docker ps | grep minio
```

### Q: 桌面应用无法启动
**A**: 尝试调试模式
```bash
cd desktop_app
python run_debug.py
```

## 📚 下一步

- 📖 阅读 [完整使用指南](docs/USAGE.md)
- 🏗️ 了解 [系统架构](docs/ARCHITECTURE.md)
- 🗄️ 查看 [数据库设计](docs/DATABASE.md)
- 🔧 学习 [开发指南](docs/DEVELOPER.md)

## 🆘 获取帮助

- 🐛 问题反馈: [Issues](../../issues)
- 💬 讨论区: [Discussions](../../discussions)
- 📖 文档: [docs/](docs/)
- 📧 邮箱: [your-email@example.com]

---

**🎯 目标**: 5分钟内启动系统，开始数据导入！
