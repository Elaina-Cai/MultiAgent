from operator import add
from typing import TypedDict, Annotated

import asyncio
from langchain.agents import create_agent
from langchain_core.messages import AnyMessage, HumanMessage, AIMessage, system
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.constants import START, END
from langgraph.graph import StateGraph
# MultiServerMCPClient 需要从 langchain_mcp_adapters.client 包导入
# 需要先安装: pip install langchain-mcp-adapters
from langchain_mcp_adapters.client import MultiServerMCPClient

nodes = ["supervisor", "travel", "joke", "couplet", "other"]

llm = ChatOpenAI(
    base_url="http://localhost:1234/v1",  # lm-studio 默认端口
    api_key="lm-studio",  # 任意字符串即可
    temperature=0.7
)

"""
作用：
    定义状态
    状态中包含消息列表
    消息列表中包含所有消息
    消息列表中包含所有消息的类型
"""
class State(TypedDict):
    messages: Annotated[list[AnyMessage],add]
    type: str

def supervisor_node(state: State):
    print(">>> supervisor_node")
    writer = get_stream_writer()
    writer({"node":">>> supervisor_node"})
    #根据用户的问题对问题进行分类，分类结果保存到type字段
    prompt = """你是一个专业的客服助手，负责对用户的问题进行分类，并将任务分给其他Agent执行。
                  如果用户的问题是和旅游路线规划相关的，那就返回 travel 。
                  如果用户的问题是希望讲一个笑话，那就返回 joke 。
                  如果用户的问题是希望对一个对联，那就返回 couplet 。
                  如果是其他的问题，返回 other。
                  除了这几个选项外，不要返回任何其他的内容。
                 """

    prompts = [
        {"role":"system", "content": prompt},
        {"role":"user", "content": state["messages"][0]}
    ]
    #如果已经有type属性了，表示问题已经交由其他节点处理完成了，就可以直接返回
    if "type" in state:
        writer({"supervisor": f"已获得{state['type']} 智能体处理结果"})
        return {"type": END}
    else:
        response = llm.invoke(prompts)
        typeRes = response.content.strip()  # 清理多余的空格和换行
        writer({"supervisor": f"问题分类结果：{typeRes}"})
        if typeRes in nodes:
            return {"messages": state["messages"], "type": typeRes}
        else:
            raise ValueError("type is not in (travel, joke, couplet, other)")


async def travel_node(state: State):
    print(">>> travel_node")
    writer = get_stream_writer()
    writer({"node": ">>> travel_node"})

    system_prompt = "你是一个专业的旅游规划助手，根据用户的问题，规划一个旅游路线规划。请用中文回答"
    prompts = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": state["messages"][0]}
    ]

    # 高德地图的MCP客户端配置
    client = MultiServerMCPClient(
        {
            "amap-amap-sse": {
                "url": "https://dashscope.aliyuncs.com/api/v1/mcps/amap-maps/mcp",
                "transport": "streamable_http",
                "headers": {
                    "Authorization": "Bearer Your API Key" #使用时请将Your API Key替换为实际的API密钥
                }
            }
        }
    )

    # 使用异步方式获取工具
    tools = await client.get_tools()

    # 创建异步agent并调用ainvoke方法
    agent = create_agent(model=llm, tools=tools)
    response = await agent.ainvoke({"messages": prompts})

    writer({"travel": response['messages'][-1].content})
    return {"messages": [AIMessage(content=response['messages'][-1].content)], "type": "travel"}

def joke_node(state: State):
    print(">>> joke_node")
    writer = get_stream_writer()
    writer({"node":">>> joke_node"})

    system_prompt = "你是一个笑话大师，根据用户的问题，写一个不超过100个字的笑话。"
    prompts = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": state["messages"][0]}
    ]
    response = llm.invoke(prompts)
    return {"messages": [AIMessage(content = response.content)], "type": "joke"}

def couplet_node(state: State):
    print(">>> couplet_node")
    writer = get_stream_writer()
    writer({"node":">>> couplet_node"})
    #这里先不用RAG和接入向量数据库，直接返回一个对联
    system_prompt = "你是一个专业的对联大师，根据用户的上联或下联，完善对联。"
    prompts = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": state["messages"][0]}
    ]
    response = llm.invoke(prompts)
    return {"messages": [AIMessage(content = response.content)], "type": "couplet"}

def other_node(state: State):
    print(">>> other_node")
    writer = get_stream_writer()
    writer({"node":">>> other_node"})
    return {"messages": [AIMessage(content="我暂时无法回答这个问题")], "type":"other"}

#条件路由函数
def routing_func(state:State):
    if state["type"] == "travel":
        return "travel_node"
    elif state["type"] == "joke":
        return "joke_node"
    elif state["type"] == "couplet":
        return "couplet_node"
    elif state["type"] == END:
        return END
    else:
        return "other_node"


#构建图
builder = StateGraph(State)

#添加节点
builder.add_node("supervisor_node", supervisor_node)
builder.add_node("travel_node", travel_node)
builder.add_node("joke_node", joke_node)
builder.add_node("couplet_node", couplet_node)
builder.add_node("other_node", other_node)

#添加边
builder.add_edge(START, "supervisor_node")

builder.add_conditional_edges("supervisor_node", routing_func,["travel_node","joke_node","couplet_node","other_node",END])

builder.add_edge("travel_node", "supervisor_node")
builder.add_edge("joke_node", "supervisor_node")
builder.add_edge("couplet_node", "supervisor_node")
builder.add_edge("other_node", "supervisor_node")

#构建graph
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer = checkpointer)

#测试代码
async def main():
    config = {
        "configurable": {
            "thread_id": 1
        }
    }
    async for chunk in graph.astream({"messages":["给我对对联，我出上联：金榜题名时"]}
                  ,config
                  ,stream_mode="updates"):
        print(chunk)

if __name__ == "__main__":
    asyncio.run(main())