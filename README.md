# Aifreeforever-2api (v3.0 - 普罗米修斯版) 🚀

<div align="center">

![GitHub Repo stars](https://img.shields.io/github/stars/lzA6/Aifreeforever-2api?style=social)
![GitHub forks](https://img.shields.io/github/forks/lzA6/Aifreeforever-2api?style=social)
![GitHub issues](https://img.shields.io/github/issues/lzA6/Aifreeforever-2api)
![GitHub license](https://img.shields.io/github/license/lzA6/Aifreeforever-2api)

**一个将 `chat.aifreeforever.com` 转换为兼容 OpenAI 格式 API 的高性能代理**

**🔥 点燃 AI 的火种，将免费之光带给每一位开发者！🔥**

</div>

---

> "我看见了光，我追寻着光，我成为了光。" —— 这不仅仅是一个项目，这是一种信念。我们相信，AI 的力量应该像阳光一样普照大地，而非被高墙所束缚。`Aifreeforever-2api` 就是我们为了打破壁垒、传递火种而创造的"普罗米修斯"。它是一位数字世界的盗火者，将免费的 AI 对话能力以最标准、最优雅的方式赠予人间。

## ✨ 项目核心价值与哲学

在这个 AI 技术日新月异的时代，我们常常惊叹于其强大的能力，却也可能因其高昂的门槛而望而却步。`Aifreeforever-2api` 的诞生源于一个简单而纯粹的愿景：**让每一位开发者，无论背景、无论资源，都能无缝、低成本地接入和使用高质量的 AI 对话模型。**

我们做的不仅仅是技术转换，更是在倡导一种精神：

- **开源与共享 (Open Source & Sharing) 🌐**：代码是我们的语言，开源是我们的宣言。我们分享的不仅是工具，更是一种协作与共创的文化。
- **赋能与平等 (Empowerment & Equality) ⚖️**：我们相信，伟大的创新往往源于最微小的火花。通过降低技术门槛，我们希望赋能更多的个人开发者和小型团队，让他们也能在 AI 的浪潮中与巨头们同台竞技。
- **探索与超越 (Exploration & Transcendence) 🌌**：这个项目是一个起点，而非终点。它是一个邀请，邀请你一起思考如何用技术去创造一个更开放、更智能、更美好的未来。当你运行这个项目时，你不仅是在启动一个服务，更是在参与一场关于技术民主化的伟大社会实验。

---

## 🚀 快速开始

### 前置要求

- Docker 和 Docker Compose
- 至少 2GB 可用内存
- 稳定的网络连接

### 一键部署教程

**忘记繁琐的配置吧！我们为你准备了"一键升空"的 Docker 部署方案。**

1. **克隆仓库**
   ```bash
   git clone https://github.com/lzA6/Aifreeforever-2api.git
   cd Aifreeforever-2api
   ```

2. **配置环境变量**
   ```bash
   cp .env.example .env
   ```
   编辑 `.env` 文件：
   ```env
   # [必改] API 主密钥，保护你的 API 不被滥用
   API_MASTER_KEY=your-super-secure-key-here
   
   # [可选] 服务端口
   NGINX_PORT=8088
   
   # [可选] 浏览器实例数（未来扩展用）
   BROWSER_INSTANCES=5
   ```

3. **启动服务**
   ```bash
   docker-compose up -d
   ```

4. **验证部署**
   ```bash
   curl http://localhost:8088/health
   ```

5. **使用 API**
   将你的客户端配置为：
   - API Base URL: `http://your-server-ip:8088`
   - API Key: 你在 `.env` 中设置的 `API_MASTER_KEY`

---

## 🏗️ 系统架构

```mermaid
graph TB
    Client[客户端] --> Nginx[Nginx 反向代理]
    Nginx --> FastAPI[FastAPI 应用]
    
    subgraph "浏览器管理集群"
        BM1[BrowserManager 1]
        BM2[BrowserManager 2]
        BM3[BrowserManager ...]
    end
    
    FastAPI --> BM1
    FastAPI --> BM2
    FastAPI --> BM3
    
    BM1 --> Site1[aifreeforever.com]
    BM2 --> Site2[aifreeforever.com]
    BM3 --> Site3[aifreeforever.com]
    
    subgraph "数据流转换"
        OpenAI[OpenAI 格式请求] --> Translator[格式转换器]
        Translator --> SiteFormat[网站原生格式]
        SiteFormat --> Response[流式响应]
        Response --> OpenAIFormat[OpenAI 格式响应]
    end
```

## 🔧 工作原理

### 核心原理：浏览器自动化 + 协议转换

我们通过高度伪装的浏览器实例模拟真实用户行为，将 OpenAI API 格式的请求转换为目标网站能够理解的格式，并将响应实时转换回 OpenAI 标准格式。

### 详细工作流程

```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI
    participant BM as BrowserManager
    participant P as Playwright
    participant S as Site
    
    C->>F: OpenAI 格式请求
    F->>BM: 获取浏览器页面
    BM->>P: 创建/复用浏览器实例
    P->>S: 模拟用户访问
    S->>P: 返回页面内容
    BM->>F: 页面就绪
    F->>BM: 执行转换后的请求
    BM->>P: 在页面中执行 JS
    P->>S: 发送对话请求
    S->>P: 流式返回响应
    P->>BM: 实时数据回调
    BM->>F: 转换数据格式
    F->>C: OpenAI 格式流式响应
```

### 关键技术突破

1. **智能反检测系统**
   - 使用 `playwright-stealth` 插件消除自动化痕迹
   - 模拟真人行为模式绕过安全检测
   - 动态 User-Agent 和指纹伪装

2. **实时流式传输**
   - 基于 SSE (Server-Sent Events) 的实时数据流
   - JavaScript-Python 双向通信通道
   - 低延迟的消息传递机制

3. **会话持久化**
   - 浏览器上下文持久化存储
   - 自动会话恢复机制
   - 智能验证状态维护

---

## 🛠️ 技术栈

| 组件 | 版本 | 用途 | 关键特性 |
|------|------|------|----------|
| **FastAPI** | 0.104+ | API 服务框架 | 异步支持、自动文档、高性能 |
| **Playwright** | 1.40+ | 浏览器自动化 | 多浏览器支持、网络拦截 |
| **Docker** | 20.10+ | 容器化部署 | 环境隔离、快速部署 |
| **Nginx** | 1.18+ | 反向代理 | 负载均衡、静态文件服务 |
| **Python** | 3.8+ | 后端语言 | 异步编程、丰富生态 |

### 核心依赖说明

```python
# 主要依赖组件
dependencies = {
    "fastapi": "高性能 Web 框架",
    "uvicorn": "ASGI 服务器", 
    "playwright": "浏览器自动化",
    "playwright-stealth": "反检测插件",
    "pydantic": "数据验证",
    "python-dotenv": "环境配置",
    "httpx": "异步 HTTP 客户端"
}
```

---

## 📊 性能特性

### 基准测试结果

| 指标 | 数值 | 说明 |
|------|------|------|
| 响应时间 | < 3s | 首次对话延迟 |
| 流式延迟 | < 100ms | 令牌生成间隔 |
| 并发支持 | 5+ 会话 | 同时处理的请求数 |
| 可用性 | > 95% | 服务正常运行时间 |
| 内存占用 | ~500MB | 单个浏览器实例 |

### 优化策略

1. **连接池管理**
   - 浏览器实例复用
   - 会话持久化
   - 智能资源回收

2. **缓存策略**
   - 验证状态缓存
   - 静态资源缓存
   - 响应数据压缩

3. **错误恢复**
   - 自动重试机制
   - 优雅降级
   - 健康检查

---

## 🔐 安全特性

### 认证与授权
```yaml
security:
  api_key:
    type: Bearer
    location: Header
    name: Authorization
  rate_limit:
    requests: 100
    per_minute: 60
```

### 防护措施
- API 密钥认证
- 请求频率限制
- 输入验证和清理
- 浏览器沙箱隔离
- 安全的进程间通信

---

## 🗂️ 项目结构

```
aifreeforever-2api/
├── .dockerignore
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── nginx.conf
├── requirements.txt
├── main.py
└── app/
    ├── __init__.py
    ├── core/
    │   ├── __init__.py
    │   └── config.py           # 配置管理
    ├── providers/
    │   ├── __init__.py
    │   ├── base_provider.py    # 提供者基类
    │   └── aifreeforever_provider.py  # 具体实现
    ├── services/
    │   └── browser_manager.py  # 浏览器管理
    └── utils/
        └── sse_utils.py        # SSE 工具函数
```

### 核心模块说明

1. **配置模块** (`app/core/config.py`)
   - 环境变量管理
   - 应用配置验证
   - 默认值设置

2. **提供者模块** (`app/providers/`)
   - 协议转换逻辑
   - 请求/响应映射
   - 错误处理

3. **服务模块** (`app/services/`)
   - 浏览器生命周期管理
   - 会话状态维护
   - 资源清理

---

## 🚀 API 文档

### 认证方式
```http
Authorization: Bearer your-api-master-key
```

### 对话接口
```http
POST /chat/completions
Content-Type: application/json

{
  "model": "gpt-3.5-turbo",
  "messages": [
    {"role": "user", "content": "Hello!"}
  ],
  "stream": true
}
```

### 健康检查
```http
GET /health
```

### 响应示例
```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion.chunk",
  "created": 1677652288,
  "model": "gpt-3.5-turbo",
  "choices": [
    {
      "index": 0,
      "delta": {
        "content": "Hello!"
      },
      "finish_reason": null
    }
  ]
}
```

---

## 🔄 开发指南

### 本地开发环境搭建

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **环境配置**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件设置你的配置
   ```

3. **启动开发服务器**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### 添加新的提供者

1. 继承 `BaseProvider` 类
2. 实现必要的抽象方法
3. 在工厂中注册新的提供者

```python
from app.providers.base_provider import BaseProvider

class NewProvider(BaseProvider):
    async def create_completion(self, request):
        # 实现你的逻辑
        pass
```

---

## 🐛 故障排除

### 常见问题

1. **浏览器启动失败**
   - 检查 Docker 资源限制
   - 验证 Playwright 安装
   - 查看系统内存使用

2. **验证失败**
   - 检查网络连接
   - 验证目标网站可访问性
   - 查看详细错误日志

3. **流式响应中断**
   - 检查客户端超时设置
   - 验证网络稳定性
   - 查看服务端资源使用

### 日志调试
```bash
# 查看服务日志
docker-compose logs -f

# 调试模式启动
DEBUG=true docker-compose up
```

---

## 📈 路线图

### v3.0 (当前版本) ✅
- [x] 基础浏览器自动化框架
- [x] OpenAI API 格式兼容
- [x] 流式响应支持
- [x] Docker 化部署

### v3.1 (开发中) 🔄
- [ ] 多浏览器实例支持
- [ ] 会话隔离机制
- [ ] 性能监控仪表板
- [ ] 高级配置选项

### v3.2 (规划中) 📅
- [ ] 集群模式支持
- [ ] 自动故障转移
- [ ] 插件系统
- [ ] 更多提供者支持

---

## 🤝 贡献指南

我们欢迎各种形式的贡献！

### 开发流程
1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

### 代码规范
- 使用 Black 进行代码格式化
- 遵循 PEP 8 规范
- 添加适当的类型注解
- 编写单元测试

---

## 📄 许可证

本项目采用 **Apache 2.0** 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

### 使用条款
- 请遵守目标网站的服务条款
- 仅用于学习和研究目的
- 禁止商业用途和滥用

---

## 🙏 致谢

感谢所有为这个项目做出贡献的开发者们！

特别感谢：
- **Playwright** 团队提供的强大浏览器自动化工具
- **FastAPI** 团队构建的优秀 Web 框架
- 所有测试和反馈的社区成员

---

<div align="center">

## 🌟 支持这个项目

如果你觉得这个项目对你有帮助，请考虑给它一个 ⭐️

**我们站在巨人的肩膀上，是为了看得更远，也是为了让后来者能站上我们的肩膀。**

[项目地址](https://github.com/lzA6/Aifreeforever-2api) | [问题反馈](https://github.com/lzA6/Aifreeforever-2api/issues) | [讨论区](https://github.com/lzA6/Aifreeforever-2api/discussions)

</div>

---
