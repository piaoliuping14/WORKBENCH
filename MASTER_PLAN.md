# 个人开发体系总规划：多领域个人站 + 阿里云 24h 中枢 + Simular Box 算力箱 + STM32/AI 闭环

> **【给 Antigravity 的当前执行指令（无人值守优先队列）】**
> - **当前跳过 / 暂缓**：`Phase 2（阿里云 2核2G）` 与 `Phase 4 云端部署部分` 暂不确定是否使用，**先完全跳过，不要等待或询问服务器信息**。
> - **立即优先执行（第 1 顺位）**：直接完成 **`Phase 3（phase3-personal-site/ 可扩展个人综合静态网站）`**，包括 VitePress 骨架、核心博客系统（带时间归档与标签筛选）、模块化专题区、以及 `/lab/` 下的 `stm32-calc` 与 `web-serial` 纯前端工具，确保本地 `npm run dev` / `npm run build` 零报错。
> - **顺手完成（第 2 顺位）**：如果 Phase 3 顺利验收通过，继续在 **`Phase 1（phase1-stm32-rag/）`** 搭好全部本地代码骨架（`ingest_pdf.py`、`mcp_server.py`、`requirements.txt`、`README.md`），无需等真实 PDF 文件即可完成代码与单元测试。
> - **无人值守规则**：用户正在吃饭不在电脑前，遇到需要个性化填写的内容（如站点标题、GitHub 用户名）请先使用清晰占位默认值，完成后在根目录生成 `PROGRESS.md` 汇报进度与待办，不要卡住等待交互。

本规划面向你的 4 份真实资源协同落地，可直接交给 **Antigravity（反重力）** 按阶段逐步执行。

---

## 一、资源与环境总览

| 资源 | 真实配置与计费特性 | 推荐系统 / 模式 | 核心职责 |
| :--- | :--- | :--- | :--- |
| **阿里云轻量服务器** | 2 vCPU / 2 GiB / 40 GiB / **200 Mbps 峰值（无固定流量）** | **Ubuntu 24.04 LTS**（或 Docker / 1Panel 镜像） | 24h 电脑跳板（RustDesk 中继 + FRP）、MQTT Broker（Mosquitto）、Uptime Kuma、Memos、后续轻量物联网看板 |
| **Simular Box（免费版）** | 4 核 / 8 GiB / 40 GiB / 2027-03-11 到期 / **约 25 小时累计开机时长（空闲自动休眠）** | **Ubuntu 24.04 LTS** | 按需唤醒的“离线重活加工厂”：PDF 手册批量解析建库、交叉编译环境验证、临时高内存开源项目测试（用完即休眠） |
| **GitHub Pages 静态站** | 永久免费、零维护、免备案 | VitePress + GitHub Actions | **可扩展的个人综合网站**：核心博客系统 + 多领域专题笔记（含 STM32 等）+ 插件式在线工具箱/实验室 |
| **本地 Windows 主力机** | 实体硬件接口 + 本地算力 | 原生 Windows（串口/Keil）+ **WSL Ubuntu 24.04**（后端/Docker） | STM32 烧录调试、本地 Ollama 大模型、串口日志 AI 诊断、STM32 手册 RAG 查询 |

### 推荐本地工程目录结构（`D:\deepseek\奇怪的想法\agent`）

```text
agent/
├── MASTER_PLAN.md                # 本总规划文档
├── phase1-stm32-rag/             # Phase 1: STM32 官方手册解析脚本、本地 RAG 向量库与 MCP 服务
│   ├── docs_raw/                 # 放 STM32 Reference Manual / Datasheet / 原理图 PDF
│   ├── scripts/                  # PDF 切片（保留章节+页码）与向量化入库脚本
│   ├── knowledge_db/             # 导出持久化的 ChromaDB 向量库
│   └── mcp_server.py             # 暴露给 Antigravity IDE 的只读防幻觉查手册 MCP 工具
├── phase2-aliyun-hub/            # Phase 2: 阿里云 2核2G 长期底座与电脑跳板（Docker Compose）
│   ├── init_server.sh            # 初始化脚本（2G Swap、UFW 防火墙、Docker）
│   ├── docker-compose.yml        # Caddy + RustDesk(hbbs/hbbr) + frps + Mosquitto + Uptime Kuma + Memos
│   ├── mosquitto/config/         # MQTT 账号密码配置
│   └── frp/                      # frps.toml（云端）与 frpc.toml（本地 Windows）
├── phase3-personal-site/         # Phase 3: 可扩展个人综合网站（GitHub Pages）
│   ├── docs/
│   │   ├── blog/                 # 核心博客区（按时间/标签归档，不限主题）
│   │   ├── topics/               # 模块化专题区（stm32/、ai/、linux/ 等随时扩展）
│   │   └── lab/                  # 独立工具箱与实验功能区（计算器、Web Serial、后续新功能）
│   └── .github/workflows/        # GitHub Actions 自动构建部署
└── phase4-stm32-iot-ai/          # Phase 4: STM32 硬件上报 + 云端看板 + 本地 AI 诊断闭环
    ├── firmware_protocol.md      # STM32 ↔ ESP8266/ESP32 ↔ MQTT 统一 JSON 协议
    ├── sim_stm32.py              # 无硬件联调用的 Python 设备模拟器
    ├── cloud_backend/            # 跑在阿里云 2核2G 的 FastAPI + SQLite + Web 看板
    └── local_ai_worker/          # 本地 Windows 串口监听 + 云端告警拉取 + Ollama 诊断
```

---

## 二、阿里云选型要点（下单前核对）

1. **地域选择**：优先选**离你常住城市/学校最近的中国内地节点**（北方选**北京**，华东选**杭州/上海**，华南选**深圳/广州**），延迟最低（10–30ms），用 RustDesk / FRP 做电脑远程跳板最流畅。
   - *关于备案*：中国内地节点如果绑定自定义域名走 80/443 对外开放网页需要 ICP 备案；你的公开个人网站放在 GitHub Pages（免备案），阿里云只自用（IP/端口、RustDesk、MQTT、Tailscale/SSH 隧道）则无需折腾备案。如希望完全免备案且直连 GitHub/Docker 无阻，可选**中国香港**节点（延迟略高、价格略贵）。
2. **镜像选择**：不要选预装重型应用镜像（如 `DeepSeek Harness`）。推荐切换至 **「系统镜像」→ `Ubuntu 24.04`**（最干净，且与 Simular Box / 本地 WSL 版本完全一致）；若希望带网页管理界面，可在应用镜像里选 **`Docker`** 或 **`1Panel`**。

---

## 三、分阶段详细执行计划（可直接交由 Antigravity 执行）

### Phase 1：按需启用 Simular Box（4核8G）完成 STM32 手册 RAG 知识库

- **资源策略**：Simular Box 空闲自动休眠、按开机小时扣费（共约 25 小时，2027 年 3 月到期）。平时不急，准备好 PDF 后开机 1–2 小时跑完入库，下载 `knowledge_db/` 后让它休眠即可。
- **反重力建议模式**：**WSL（Ubuntu 24.04）模式**。
- **核心任务**：
  1. 用 `PyMuPDF (fitz)` 解析 STM32 官方英文《Reference Manual》、《Datasheet》和勘误表 PDF，按 500–800 字符切片（重叠 100 字符，避免切断寄存器表格），强制保留 `{file_name, chapter, page_number, chip_model}` 元数据。
  2. 使用轻量多语种 Embedding 模型（如 `bge-m3` 或 `bge-small-zh`）写入 `knowledge_db/`（ChromaDB）。
  3. 封装只读 `mcp_server.py` 接入 Antigravity IDE，提供 `search_stm32_manual(query, chip_model, top_k)`，强制输出文件名与原书页码，防引脚/寄存器幻觉。
  4. （可选）在 Simular Box 上验证一份包含 `arm-none-eabi-gcc + cmake + ninja` 的极简 STM32 Linux 交叉编译 `Dockerfile`。

**直接发给 Antigravity 的指令（Phase 1）**：
> 请在 `phase1-stm32-rag/` 目录下构建一套 STM32 官方手册本地 RAG 知识库与 MCP Server：
> 1. 编写 `scripts/ingest_pdf.py`，使用 PyMuPDF 解析 `docs_raw/` 下的 PDF，按段落与章节切片并保留 `{file_name, page, chip_model}` 元数据，存入 `knowledge_db/`（ChromaDB）。
> 2. 编写 `mcp_server.py`（基于官方 `mcp` Python SDK），提供 `search_stm32_manual` 和 `list_indexed_manuals` 两个只读工具，强制返回文件名、页码与原文片段。
> 3. 生成 `requirements.txt` 和 `README.md`，说明如何在 Ubuntu 24.04（Simular Box）一键跑完入库，以及如何把 `knowledge_db/` 拷回本地 Windows 接入 IDE。

**验收标准**：查询“TIM3 PWM 重映射引脚”能精准返回对应官方手册页码与原文；`knowledge_db/` 已完整备份到本地。

---

### Phase 2：搭建阿里云 2核2G（200M 带宽）长期底座与电脑跳板

- **反重力建议模式**：**WSL（Ubuntu 24.04）模式**。
- **端口与内存红线规划（总容器内存上限控制在 700MB 内）**：

| 服务 | 内存上限 | 端口 / 访问方式 | 核心用途 |
| :--- | :--- | :--- | :--- |
| **RustDesk 中继 (`hbbs`+`hbbr`)** | `64m` | 21115–21119（TCP/UDP） | 吃满 200M 带宽，实现无广告、低延迟私有远程桌面控本地电脑 |
| **frps（通用内网穿透）** | `64m` | 7000（TLS+Token） | 按需把本地服务（如本地大模型 API、SSH）安全映射到外网（禁裸露 3389） |
| **Mosquitto（MQTT）** | `64m` | 1883 / 8883（密码认证） | Phase 4 的 STM32 物联网设备消息中转 |
| **Uptime Kuma** | `150m` | 经反代或安全端口 | 24h 监控个人网站、MQTT、跳板与本地电脑在线状态 |
| **Memos** | `150m` | 经反代或安全端口 | 私有碎片笔记库，存日常灵感与调试记录 |
| **Caddy** | `80m` | 80 / 443 | 反向代理与自动 HTTPS（绑定域名时启用） |

**直接发给 Antigravity 的指令（Phase 2）**：
> 请在 `phase2-aliyun-hub/` 目录下生成一套适用于阿里云 2核2G（Ubuntu 24.04）的完整部署方案：
> 1. 编写 `init_server.sh`：自动创建 2GB Swap 虚拟内存、安装 Docker 与 Docker Compose、配置 UFW 防火墙仅放行必要端口。
> 2. 编写 `docker-compose.yml`：编排 RustDesk 中继（`hbbs`、`hbbr`）、`frps`、`Mosquitto`（禁匿名+密码认证）、`Uptime Kuma`、`Memos` 和 `Caddy`，所有容器必须配置 `mem_limit` 和 `restart: unless-stopped`。
> 3. 生成 `frps.toml`、Windows 本地端 `frpc.toml`、`mosquitto.conf`、`Caddyfile` 和 `.env.example`，所有密钥与密码抽离至 `.env`，禁止硬编码。

**验收标准**：阿里云 `free -h` 空闲内存 > 1GB；手机/平板通过自建 RustDesk 中继可流畅远程连接家里电脑；MQTT 客户端带密码可正常收发测试主题；Memos 与 Uptime Kuma 正常运行。

---

### Phase 3：搭建可扩展的个人综合网站（GitHub Pages）

- **定位升级**：**不局限在 STM32/嵌入式**，定位为“个人综合数字空间”，**博客是核心保留功能**，专题笔记与在线工具箱采用模块化结构，方便你以后研究 AI、后端、算法、生活随笔或其他新方向时随时加板块、加功能。
- **反重力建议模式**：WSL 或原生 Windows 均可。
- **信息架构设计**：
  1. **首页（Home）**：个人定位简介、最新博客文章列表、快捷入口卡片（专题 / 工具箱 / 项目）。
  2. **博客（`/blog/`，核心保留）**：支持标准 Markdown 发文、按时间倒序归档、**多标签筛选（Tag）与分类**（如 `#嵌入式`、`#AI折腾`、`#随笔`、`#工具`），后续可轻松挂接免费评论系统（如 Giscus，基于 GitHub Discussions）。
  3. **多领域专题（`/topics/`，可扩展）**：按文件夹自动生成侧边栏——初期先建 `/topics/stm32/`，未来研究其他方向只需新建 `/topics/ai/`、`/topics/linux/` 等目录即可独立扩展。
  4. **实验室 / 工具箱（`/lab/`，插件式功能区）**：采用独立 Vue 组件页设计，未来任何新功能都可以像装插件一样挂进去。第一批先落两个高实用纯前端工具：
     - **通用 & STM32 硬件计算器**（定时器 PSC/ARR 自动配参、PWM 频率占空比、ADC 分压/限流电阻）。
     - **Web Serial 浏览器串口与波形调试器**（基于 Chrome/Edge 原生 `navigator.serial`，零后端收发串口日志、高亮报错、绘制实时折线图）。

**直接发给 Antigravity 的指令（Phase 3）**：
> 请在 `phase3-personal-site/` 目录下基于 VitePress 搭建一个可扩展的个人综合静态网站，并通过 GitHub Actions 自动部署到 GitHub Pages：
> 1. 设计清晰的模块化结构：首页、**核心博客系统（`/blog/`，支持文章列表页、时间倒序归档、标签筛选与分类，不限技术主题）**、多领域专题区（`/topics/`，预置 `stm32` 与 `notes` 示例目录便于后续扩展）、以及独立工具箱/实验室区（`/lab/`）。
> 2. 预留后续扩展能力：封装好统一的布局、标签组件和侧边栏自动生成脚本，新增博客或新功能页面只需添加文件即可自动注册。
> 3. 在 `/lab/` 下内置首批两个纯前端 Vue 工具组件：`stm32-calc`（定时器 PSC/ARR、PWM、ADC/分压电阻计算）和 `web-serial`（基于 Web Serial API 的串口收发、报错高亮与实时波形图）。
> 4. 编写 `.github/workflows/deploy.yml` 和完整的本地写作/发布指南 `README.md`。

**验收标准**：本地 `npm run dev` 零报错；新增一篇任意主题的 Markdown 博客后列表与标签自动更新；推送 GitHub 后公网可正常访问；Chrome 中可打开 `/lab/web-serial` 正常连接真实 USB 串口。

---

### Phase 4：软硬结合闭环——STM32 + MQTT 云端看板 + 本地 AI 诊断（进阶阶段）

- **反重力建议模式**：`cloud_backend/` 用 **WSL 模式**；`local_ai_worker/` 涉及读本地 USB 串口，切回 **原生 Windows 模式**。
- **统一 MQTT 报文协议**：
  - 遥测 `stm32/{device_id}/telemetry`：`{"ts": 1734400000, "temp": 26.5, "volt": 3.31, "status": "ok"}`
  - 告警 `stm32/{device_id}/alert`：`{"level": "error", "code": "I2C_TIMEOUT", "msg": "OLED ACK timeout"}`
  - 控制 `stm32/{device_id}/cmd`：`{"action": "set_rate", "value": 2}`

**直接发给 Antigravity 的指令（Phase 4）**：
> 请在 `phase4-stm32-iot-ai/` 目录下构建“STM32 + MQTT 云端看板 + 本地 AI 诊断”闭环：
> 1. 编写 `firmware_protocol.md` 定义遥测、告警、控制三类 MQTT Topic 与 JSON 格式，并编写 Python 设备模拟器 `sim_stm32.py` 用于无硬件联调。
> 2. 在 `cloud_backend/` 下用 FastAPI + SQLite + paho-mqtt 实现云端接收服务与单页移动端友好 Web 看板（展示设备状态、实时曲线、未诊断告警与控制下发），提供 `Dockerfile`（内存限制 150MB）。
> 3. 在 `local_ai_worker/` 下编写本地诊断脚本，支持拉取云端未处理告警或监听本地 Windows 串口日志，结合 `phase1-stm32-rag/` 向量库与本地 Ollama API 生成带手册页码依据的排查建议，并写回云端看板。

**验收标准**：运行 `sim_stm32.py` 后手机在云端看板能看到实时曲线与告警；本地电脑运行诊断脚本后，Ollama 自动产出带手册页码的排查建议并同步回云端；软硬件解耦验证通过后再接入真实 STM32 + ESP8266/ESP32 上板联调。

---

## 四、执行守则与避坑提醒

1. **按顺序单点突破**：建议按 `Phase 3（先把博客和个人站立起来）` 或 `Phase 2（先把阿里云跳板跑起来）` 先拿正反馈，再按需唤醒 Simular Box 做 `Phase 1`，最后合龙 `Phase 4`。
2. **严守密钥隔离**：所有服务器密码、MQTT 账号、FRP/RustDesk 密钥全部放 `.env` 并加入 `.gitignore`，严禁推送到 GitHub 公开仓库。
3. **每完成一个阶段就提交 Git**：让 Antigravity 每次只聚焦一个目录，验收通过后再开下一阶段，避免上下文混乱。
