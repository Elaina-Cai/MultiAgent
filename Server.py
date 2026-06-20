import uuid

from Director import graph

config = {
        "configurable": {
            "thread_id": uuid.uuid4()
        }
    }
query = "请给我讲一个笑话"
res = graph.invoke({"messages":["今天天气怎么样"]}
                       , config
                       , stream_mode="values")
print(res["messages"][-1].content)
