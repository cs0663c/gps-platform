# GPS 定位追踪平台

[![Build and Push Multi-Arch Docker Images](https://github.com/cs0663c/gps-platform/actions/workflows/docker-build.yml/badge.svg)](https://github.com/cs0663c/gps-platform/actions/workflows/docker-build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Docker Pulls](https://img.shields.io/badge/arch-amd64%20%7C%20arm64-blue)](https://github.com/cs0663c/gps-platform/pkgs/container/gps-backend)

开源的多租户 GPS 定位追踪管理平台，支持 JT/T 808 (银尔达 M100GP 兼容)、MQTT 等协议设备接入。支持 x86 和 ARM64 架构部署。

## 特性

- **多租户架构**: 超级管理员与普通用户数据完全隔离
- **协议兼容**: JT/T 808 (银尔达 M100GP)、MQTT、自定义 TCP 协议，插件式扩展
- **实时监控**: WebSocket 实时推送，Leaflet 地图 + 高德/OSM 自由切换
- **轨迹回放**: 历史轨迹查询、倍速播放、进度条拖拽、车辆动画
- **多架构**: Docker 镜像支持 `linux/amd64` 和 `linux/arm64`
- **原始报文**: JSONB 存储原始 hex 数据，便于调试新设备

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.11 + FastAPI + SQLAlchemy (async) |
| 数据库 | PostgreSQL 15 + PostGIS 3.3 |
| 缓存 | Redis 7 |
| 前端 | Vue 3 + TypeScript + Vite + Element Plus |
| 地图 | Leaflet (高德 / OSM 可切换) |
| 通信 | TCP Server + MQTT Client + WebSocket |
| 容器 | Docker + Buildx (amd64 / arm64) |

## 快速开始

### 方式一：Docker Compose 本地构建

```bash
git clone https://github.com/cs0663c/gps-platform.git
cd gps-platform
docker compose up -d
```

访问 http://localhost  
默认管理员: `admin` / `admin123`  
API 文档: http://localhost:8000/docs

### 方式二：使用预构建镜像

```bash
git clone https://github.com/cs0663c/gps-platform.git
cd gps-platform
export GHCR_USERNAME=cs0663c
docker compose -f docker-compose.prod.yml up -d
```

### 方式三：手动启动开发环境

```bash
# 启动基础设施
docker compose up -d db redis

# 后端
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev
```

## 项目结构

```
gps-platform/
├── .github/workflows/         # GitHub Actions CI/CD
│   └── docker-build.yml       # 多架构 Docker 构建
├── backend/                   # Python FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 应用入口
│   │   ├── core/              # 配置、安全、依赖注入
│   │   ├── models/            # SQLAlchemy 模型 (PostGIS)
│   │   ├── schemas/           # Pydantic 数据校验
│   │   ├── api/v1/            # REST API 路由
│   │   ├── api/ws.py          # WebSocket 实时推送
│   │   ├── services/          # 业务逻辑层
│   │   ├── protocols/         # 协议解析引擎 (插件模式)
│   │   │   ├── jt808/         # JT/T 808 解析器
│   │   │   └── mqtt_parser.py # MQTT 解析器
│   │   ├── servers/           # TCP/MQTT 服务器
│   │   └── utils/             # 工具函数
│   ├── alembic/               # 数据库迁移
│   └── Dockerfile
├── frontend/                  # Vue 3 前端
│   ├── src/
│   │   ├── views/             # 页面组件
│   │   │   ├── MonitorView.vue         # 实时监控地图
│   │   │   ├── TrackPlaybackView.vue   # 历史轨迹回放
│   │   │   ├── DeviceListView.vue      # 设备管理
│   │   │   └── admin/                  # 管理页面
│   │   ├── composables/       # 组合式函数
│   │   ├── stores/            # Pinia 状态管理
│   │   └── api/               # API 请求层
│   ├── nginx.conf             # Nginx 反向代理配置
│   └── Dockerfile             # 多阶段构建
├── docker/                    # 数据库初始化脚本
├── docker-compose.yml         # 本地开发编排
├── docker-compose.prod.yml    # 生产部署 (ghcr.io 镜像)
├── Makefile
└── README.md
```

## API 接口

### 认证
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/auth/login` | 登录获取 JWT |
| GET | `/api/v1/auth/me` | 当前用户信息 |
| POST | `/api/v1/auth/logout` | 登出 |

### 设备管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/devices` | 设备列表（分页、搜索、状态筛选） |
| POST | `/api/v1/devices` | 添加设备 |
| PUT | `/api/v1/devices/{id}` | 编辑设备 |
| DELETE | `/api/v1/devices/{id}` | 删除设备 |
| GET | `/api/v1/devices/{imei}/status` | 实时状态（Redis缓存） |

### 用户管理 (管理员)
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/admin/users` | 用户列表 |
| POST | `/api/v1/admin/users` | 创建用户 |
| PUT | `/api/v1/admin/users/{id}` | 编辑用户 |
| DELETE | `/api/v1/admin/users/{id}` | 删除用户 |

### 轨迹查询
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/tracks?device_id=&start_time=&end_time=` | 历史轨迹（PostGIS） |

### WebSocket
| 路径 | 说明 |
|------|------|
| `ws://host/ws/realtime?token=JWT_TOKEN` | 实时位置 + 报警推送 |

## 支持的协议

### JT/T 808 (银尔达 M100GP 兼容)

已实现消息类型:
- `0x0002` - 心跳
- `0x0100` - 终端注册
- `0x0102` - 终端鉴权
- `0x0200` - 位置信息上报（核心）
- `0x0001` / `0x8001` - 通用应答

所有原始报文十六进制存储在 `raw_data` JSONB 字段，便于调试和调整解析规则。

### 扩展协议

实现 `BaseProtocolParser` 接口并在 `ProtocolRegistry` 注册即可:

```python
class MyParser(BaseProtocolParser):
    protocol_type = "MyProtocol"

    async def parse(self, raw_data: bytes, imei: str = None):
        ...

    async def build_response(self, result: ParsedLocation):
        ...

protocol_registry.register(MyParser())
```

## 多架构 Docker 镜像

每次推送代码到 `master`/`main` 分支，GitHub Actions 自动构建并推送 `linux/amd64` 和 `linux/arm64` 镜像到 GitHub Container Registry (ghcr.io)。

### 查看镜像

```
ghcr.io/cs0663c/gps-backend:latest
ghcr.io/cs0663c/gps-frontend:latest
```

### 在 ARM64 设备部署 (树莓派、AWS Graviton 等)

```bash
export GHCR_USERNAME=cs0663c
docker compose -f docker-compose.prod.yml up -d
```

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `postgresql+asyncpg://gps:gps123@db:5432/gps_platform` | 数据库连接 |
| `REDIS_URL` | `redis://redis:6379/0` | Redis 连接 |
| `JWT_SECRET_KEY` | `change-me-in-production` | JWT 密钥 |
| `JWT_EXPIRE_MINUTES` | `1440` | Token 过期时间 (分钟) |
| `TCP_SERVER_PORT` | `8800` | 设备 TCP 端口 |
| `ADMIN_USERNAME` | `admin` | 初始管理员 |
| `ADMIN_PASSWORD` | `admin123` | 初始密码 |

完整配置见 `backend/app/core/config.py`。

## License

MIT License - 详见 [LICENSE](LICENSE) 文件
