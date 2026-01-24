from app.models.state import BookState
from app.services.vector_service import get_vector_service
from app.services.llm_service import get_llm_service
from langchain_core.prompts import ChatPromptTemplate
from app.utils.logging import get_logger
from langchain_core.messages import AIMessage

logger = get_logger(__name__)

async def recommendation_node(state: BookState) -> dict:
    llm = get_llm_service().llm
    latest_msg = state.messages[-1].content
    search_query = latest_msg   

    # CONTEXTUALIZE
    if len(state.messages) > 1:
        rephrase_prompt = ChatPromptTemplate.from_messages([
            ("system", "Generate a standalone keyword search query for book recommendations based on the chat history. Output ONLY the query keywords."),
            ("placeholder", "{chat_history}"),
            ("human", "{question}"),
        ])
        reformulator = rephrase_prompt | llm
        response_q = await reformulator.ainvoke({
            "chat_history": state.messages[:-1],
            "question": latest_msg
        })
        search_query = response_q.content

    # Vector Search
    docs = await get_vector_service().asimilarity_search(search_query, top_k=5)

    if not docs:
        msg = "Sorry, I couldn't find relevant recommendations."
        return {"messages": [AIMessage(content=msg)], "answer": msg}

    # Format Context (List Comprehension)
    book_context = "\n".join([
        f"- {d.metadata.get('title', 'Unknown')} by {d.metadata.get('author', 'Unknown')} "
        f"(Rating: {d.metadata.get('book_depository_stars', 'N/A')})"
        for d in docs if d.metadata
    ])

    # Generate Recommendations
    final_prompt = ChatPromptTemplate.from_messages([
        ("system", """ You are a helpful book recommendation assistant.

        Rules:
        - Recommend only from the list provided under "Available Books".
        - Do NOT invent or add books that are not in the list.
        - DO NOT recommend books that have already been mentioned or discussed in the conversation.
        - Do NOT repeat the same book the user is currently asking about.
        - Keep recommendations concise: for each book give 1 short sentence (Title — Author — one short reason).
        - Limit to the top 3 recommendations unless fewer are available.
        - Do not include extra commentary, step-by-step, or sources.
        - If the provided list is empty or not relevant, reply: "Sorry, I couldn't find relevant recommendations."
        
        Available Books:
        {context}"""),
        ("human", "Recommend relevant books for: {user_input}")
    ])

    chain = final_prompt | llm
    response = await chain.ainvoke({
        "context": book_context,
        "user_input": latest_msg
    })

    return {"messages": [response], "answer": response.content}
