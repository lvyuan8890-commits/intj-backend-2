FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装（利用 Docker 缓存）
# 使用精简版依赖，减小镜像体积
COPY requirements_cloud.txt .
RUN pip install --no-cache-dir -r requirements_cloud.txt

# 复制应用代码
COPY . .

# 暴露端口（改为 8080 避免特权端口问题）
EXPOSE 8080

# 启动命令（生产环境不使用 --reload）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
