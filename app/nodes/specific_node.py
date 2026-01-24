from app.models.state import BookState
from app.services.vector_service import get_vector_service
from app.services.llm_service import get_llm_service
from app.utils.logging import get_logger
from langchain_core.messages import AIMessage
from collections import defaultdict
from langchain_core.prompts import ChatPromptTemplate

logger = get_logger(__name__)

async def specific_node(state: BookState) -> dict:

    llm = get_llm_service().llm
    messages = state.messages[-1].content

    if len(state.messages) > 1:
        rephrase_prompt = ChatPromptTemplate.from_messages([
                    ("system", """Given the chat history, rewrite the last question into a standalone book LOCATION query Return ONLY the query."""),
                    ("placeholder", "{chat_history}"),
                    ("human", "{question}")
                ])

        reformulator = rephrase_prompt | llm
        response_q = await reformulator.ainvoke({
            "chat_history": state.messages[:-1], 
            "question": messages
        })
        search_query = response_q.content
    else:
        search_query = messages

    docs = await get_vector_service().search_books_keyword(search_query)
    
    if not docs:
        msg = "Sorry, I couldn't find that specific book in our database."
        return {"messages": [AIMessage(content=msg)], "answer": msg}

    raw = docs[0].metadata or {}
    book = defaultdict(lambda: "Unknown", raw)
    
    specific_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a friendly library assistant.

        Rules:
        - Answer in a short and natural sentence.
        - Use ONLY the location information provided.
        - Do NOT add extra details.
        - Do NOT mention metadata or explanations.

        Guidelines:
        - If the user asks about location, answer with where the book is.
        - If the user asks whether the book is available, answer "Yes, the book is available" and include the location.
        - Keep the answer to one sentence.

        Location:
        {location}
        """
            ),
            ("human", "{original_input}")
        ])

    chain = specific_prompt | llm
    response = await chain.ainvoke({
        "title": book["title"], "author": book["author"], "isbn": book["isbn"],
        "format": book["format"], "stars": book["book_depository_stars"],
        "location": book["location"], "category": book["category"],
        "original_input": messages 
    })

    return {"messages": [response], "answer": response.content}