# MultiAgent - 多智能体对话系统

基于 LangGraph 构建的多智能体对话系统，支持旅游路线规划、笑话生成、对联创作等多种功能。

## 项目结构

```
MultiAgent/
├── Director.py      # 多智能体调度器（核心文件）
├── Server.py        # 测试脚本
├── .venv/           # Python虚拟环境
└── README.md        # 项目说明文档
```

## 功能特性

- **智能任务分配**：Supervisor 节点根据用户问题自动分类并分配给相应的 Agent
- **旅游路线规划**：调用高德地图 MCP 服务进行旅游路线规划
- **笑话生成**：根据用户需求生成有趣的笑话
- **对联创作**：根据上联或下联完善对联
- **流式输出**：支持实时流式响应

## 技术栈

- **LangGraph**：多智能体工作流框架
- **LangChain**：LLM 应用开发框架
- **ChatOpenAI**：OpenAI API 客户端（配置为本地 LM Studio）
- **MultiServerMCPClient**：MCP（Model Context Protocol）客户端

## 安装依赖

```bash
# 确保已激活虚拟环境
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# 安装依赖包
pip install langgraph langchain langchain-openai langchain-mcp-adapters
```

## 配置说明

### LLM 配置

默认使用本地 LM Studio 服务：
- 地址：`http://localhost:1234/v1`
- API Key：`lm-studio`（任意字符串）

### 高德地图 MCP 配置

旅游规划功能需要配置高德地图 MCP：
- URL：`https://dashscope.aliyuncs.com/api/v1/mcps/amap-maps/mcp`
- Authorization：Bearer Token（需自行申请）

## 使用方法

### 运行测试

```bash
# 方法一：运行 Director.py（异步流式输出）
python Director.py

# 方法二：运行 Server.py（同步调用）
python Server.py
```

### 自定义调用

```python
from Director import graph
import uuid

config = {
    "configurable": {
        "thread_id": uuid.uuid4()
    }
}

# 旅游规划
result = graph.invoke(
    {"messages": ["帮我规划一条从北京到上海的旅游路线"]},
    config,
    stream_mode="values"
)
print(result["messages"][-1].content)

# 笑话生成
result = graph.invoke(
    {"messages": ["请给我讲一个程序员的笑话"]},
    config,
    stream_mode="values"
)
print(result["messages"][-1].content)

# 对联创作
result = graph.invoke(
    {"messages": ["给我对对联，我出上联：春风得意马蹄疾"]},
    config,
    stream_mode="values"
)
print(result["messages"][-1].content)
```

## 智能体节点说明

| 节点名称 | 功能描述 |
|---------|---------|
| `supervisor_node` | 任务调度中心，负责问题分类和路由 |
| `travel_node` | 旅游规划 Agent，调用高德地图服务 |
| `joke_node` | 笑话生成 Agent |
| `couplet_node` | 对联创作 Agent |
| `other_node` | 其他问题处理 Agent |

## 工作流程

1. 用户输入问题
2. `supervisor_node` 对问题进行分类
3. 根据分类结果路由到相应的 Agent 节点
4. Agent 处理任务并返回结果
5. `supervisor_node` 汇总结果并结束对话

## 注意事项

1. 使用前请确保 LM Studio 服务已启动并运行在 `http://localhost:1234`
2. 旅游规划功能需要有效的高德地图 API Token
3. 建议使用 Python 3.10+ 版本

## License

MIT License