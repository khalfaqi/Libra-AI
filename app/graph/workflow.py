from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.base import BaseCheckpointSaver
from app.models.state import BookState
from typing import Optional

# Import nodes
from app.nodes.input_node import input_node
from app.nodes.recommendation_node import recommendation_node
from app.nodes.specific_node import specific_node
from app.nodes.routing_node import router_node
from app.nodes.fusion_node import fusion_node
from app.nodes.general_node import general_node
from langgraph.checkpoint.memory import InMemorySaver
import app.utils.logging as logging


logger = logging.get_logger(__name__)


def build_graph():
    def route_decision(state: BookState) -> str:
        return state.next_step or "general_node" 

    graph = StateGraph(BookState)

    # add nodes
    graph.add_node("input_node", input_node)
    graph.add_node("fusion_node", fusion_node)
    graph.add_node("router_node", router_node)
    graph.add_node("general_node", general_node)
    graph.add_node("specific_node", specific_node)
    graph.add_node("recommendation_node", recommendation_node)

    # add edges
    graph.add_edge(START, "input_node")
    graph.add_edge("input_node", "fusion_node")
    graph.add_edge("fusion_node", "router_node")

    graph.add_conditional_edges(
        "router_node",
        route_decision,
        {
            "general_node": "general_node",
            "specific_node": "specific_node",
            "recommendation_node": "recommendation_node",
        }
    )

    graph.add_edge("general_node", END)
    graph.add_edge("specific_node", END)
    graph.add_edge("recommendation_node", END)

    memory = InMemorySaver()
    return graph.compile(checkpointer=memory)
