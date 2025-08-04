# 会议分析API

基于FastAPI的OpenAPI 3.0.0标准会议分析服务，使用标签分类系统和LLM支持（Gemini 2.5 Pro / GPT-4o）分析会议要约和录音转写内容。

## 功能特性

- **OpenAPI 3.0.0 标准**：完全兼容的REST API
- **多LLM支持**：支持Google Gemini和OpenAI GPT-4
- **标签分类系统**：全面的会议分析标签体系
- **文件抽象设计**：便于与外部文件API集成
- **异步处理**：采用async/await实现最佳性能

## 安装配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制示例环境文件并添加您的API密钥：

```bash
cp .env.example .env
```

编辑`.env`文件，添加至少一个LLM API密钥：
- `GEMINI_API_KEY`：您的Google Gemini API密钥
- `OPENAI_API_KEY`：您的OpenAI API密钥

可选配置：
- `DEFAULT_LLM_PROVIDER`：默认LLM提供商（gemini 或 openai）
- `GEMINI_MODEL`：Gemini模型选择（如：gemini-2.0-flash-exp、gemini-2.0-pro-exp）
- `OPENAI_MODEL`：OpenAI模型选择（如：gpt-4o、gpt-4o-mini、gpt-4-turbo）

### 3. 准备测试文件

将测试文件放置在`temp`目录中：
- 会议要约文本文件
- 录音转写文本文件

### 4. 运行应用

```bash
python main.py
```

API将在`http://localhost:8000`上可用

## API端点

### OpenAPI文档
- 交互式文档：`http://localhost:8000/docs`
- OpenAPI规范：`http://localhost:8000/openapi.json`

### 主要端点

#### POST /analyze
直接上传文件进行分析。

```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "agenda_file=@agenda.txt" \
  -F "recording_file=@recording.txt"
```

#### POST /analyze_from_temp
从temp目录分析会议文件（用于测试）。

```bash
curl -X POST "http://localhost:8000/analyze_from_temp" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "agenda_filename": "agenda.txt",
    "recording_filename": "recording.txt"
  }'
```

## 响应格式

API返回匹配的标签类别数组：

```json
[
  {
    "title": "プロセス別タグ（会議内容の流れに対応）",
    "content": "#NET作成\n NET作成プロセスにおいて、設計数量の確認を重点的に実施。具体的には...\n#設計数量確認\n 設計数量について、図面と積算の相違点を確認。特に杭工事において...",
    "tagList": "NET作成,設計数量確認"
  },
  {
    "title": "工種・費目別タグ（対象となる内容に応じて）",
    "content": "#盛土工事\n 盛土工事の施工条件について、現場状況を考慮した数量調整を検討...",
    "tagList": "盛土工事"
  }
]
```

## 标签类别

系统使用6个主要标签类别：

1. **プロセス別タグ** - 流程相关标签
2. **工種・費目別タグ** - 工种和费用标签
3. **ナレッジ性・戦略性の高いタグ** - 知识和战略标签
4. **資料・データ連携用タグ** - 文档和数据集成标签
5. **人物・部門・役割タグ** - 人员、部门和角色标签
6. **活用目的・展望タグ** - 使用目的和展望标签

## 项目结构

```
.
├── main.py                 # FastAPI应用入口
├── app/
│   ├── models.py          # Pydantic数据模型
│   ├── tags.py            # 标签定义
│   ├── config.py          # 配置管理
│   └── services/
│       ├── file_service.py     # 文件处理与抽象
│       ├── llm_service.py      # LLM集成
│       └── analysis_service.py # 会议分析逻辑
├── temp/                  # 临时文件目录
├── requirements.txt       # Python依赖
├── .env.example          # 环境变量示例
└── README.md             # 本文件
```

## 未来增强计划

- 外部API集成用于文件检索（替代本地temp目录）
- 支持更多LLM提供商
- 批量处理功能
- WebSocket支持实时分析
- 结果缓存和持久化

## 日志记录

API在各个阶段都有详细的日志记录，便于调试和监控：

### 日志文件位置
- 常规日志：`logs/meeting_analysis_YYYYMMDD.log`（每天一个新文件）
- 错误日志：`logs/errors_YYYYMMDD.log`（每天一个新文件）

### 日志格式
```
2025-08-04 10:30:15 - meeting_analysis - INFO     - [main.py:45] - analyze_meeting() - 开始处理文件上传分析请求 | request_id=req_1234567890
```

### 日志管理

清理旧日志文件：

```bash
# 列出所有日志文件
python clean_old_logs.py list

# 预览将要删除的日志（超过30天）
python clean_old_logs.py clean

# 实际删除超过30天的日志
python clean_old_logs.py clean --execute

# 保留最近7天的日志
python clean_old_logs.py clean --days 7 --execute
```

### 查看日志

使用提供的日志查看工具：

```bash
# 查看完整日志
python view_logs.py view

# 查看最后50行
python view_logs.py tail

# 查看最后100行
python view_logs.py tail -n 100

# 实时跟踪日志
python view_logs.py follow

# 只查看错误
python view_logs.py errors

# 分析日志统计
python view_logs.py analyze

# 过滤特定级别
python view_logs.py view --level ERROR

# 过滤特定模块
python view_logs.py view --module llm_service
```

### 日志级别
- **INFO**: 一般操作信息
- **WARNING**: 警告信息
- **ERROR**: 错误信息
- **DEBUG**: 调试信息

### 日志内容
- HTTP请求/响应
- 文件读取操作
- LLM调用详情
- 分析过程跟踪
- 性能指标（处理时间）

## 许可证

本项目为专有软件。