# 使用官方Python 3.9镜像作为基础镜像
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 配置apt镜像源（使用国内源）
RUN echo "deb https://mirrors.aliyun.com/debian/ bookworm main contrib non-free" > /etc/apt/sources.list \
    && echo "deb https://mirrors.aliyun.com/debian/ bookworm-updates main contrib non-free" >> /etc/apt/sources.list \
    && echo "deb https://mirrors.aliyun.com/debian/ bookworm-backports main contrib non-free" >> /etc/apt/sources.list \
    && echo "deb https://mirrors.aliyun.com/debian-security bookworm-security main contrib non-free" >> /etc/apt/sources.list

# 配置pip镜像源
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    && pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libgeos-dev \
    libproj-dev \
    proj-data \
    proj-bin \
    libgdal-dev \
    gdal-bin \
    libspatialindex-dev \
    git \
    curl \
    wget \
    unzip \
    netcat-traditional \
    && rm -rf /var/lib/apt/lists/*

# 复制requirements文件
COPY requirements.txt .
COPY vector2db/requirements.txt ./vector2db/

# 安装Python依赖 - 使用预编译的wheel包
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# 先安装基础包
RUN pip install --no-cache-dir numpy pandas

# 安装地理空间库 - 使用预编译版本
RUN pip install --no-cache-dir \
    fiona \
    shapely \
    pyproj \
    geopandas \
    psycopg2-binary \
    sqlalchemy \
    chardet

# 安装其他依赖
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r vector2db/requirements.txt

# 复制项目代码（只复制vector2db模块和必要的根目录文件）
COPY vector2db/ ./vector2db/
COPY requirements.txt ./
COPY README.md ./
COPY config.json ./

# 创建数据目录
RUN mkdir -p /app/data /app/logs /app/temp

# 设置环境变量
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV APP_ENV=production
ENV LOG_LEVEL=INFO

# 暴露端口（如果需要）
EXPOSE 8000

# 设置默认命令 - 保持容器运行
CMD ["tail", "-f", "/dev/null"] 