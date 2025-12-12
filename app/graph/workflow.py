from langgraph.graph import StateGraph, END
from app.models.state import BookState
from app.nodes.ocr_nodes import ocr_node
from app.nodes.correction_node import correction_node
from app.nodes.search_node import search_node
from app.nodes.chat_node import chat_node
from app.nodes.ask_direct_node import ask_direct_node

def build_graph():
    workflow = StateGraph(BookState)

    workflow.add_node("ocr", ocr_node)
    workflow.add_node("correct", correction_node)
    workflow.add_node("search", search_node)
    workflow.add_node("chat", chat_node)
    workflow.add_node("ask_directly", ask_direct_node)

    def choose_entry(state: BookState):
        if state.question:  # Asumsikan Anda ingin mengecek apakah ada pertanyaan
            return "ask_directly"
        elif state.image_path:  # Asumsikan Anda ingin mengecek apakah ada gambar
            return "ocr"
        else:
            raise ValueError("No valid input")

    workflow.set_conditional_entry_point(
        choose_entry,
        {
            "ocr": "ocr",
            "ask_directly": "ask_directly",
        }
    )

    workflow.add_edge("ocr", "correct") # if uplaod book cover
    workflow.add_edge("correct", "search")
    workflow.add_edge("ask_directly", "search") # if ask directly
    workflow.add_edge("search", "chat")
    workflow.add_edge("chat", END)

    return workflow.compile()