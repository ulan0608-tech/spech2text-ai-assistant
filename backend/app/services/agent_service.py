from langchain_openai import ChatOpenAI
from langchain_classic.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import Tool
from app.config import settings
from app.services.search_service import search_service

class AgentService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo", 
            api_key=settings.OPENAI_API_KEY if settings.OPENAI_API_KEY else "dummy_key",
            temperature=0
        )
        
        # Define Tools
        self.tools = [
            Tool(
                name="search_sxodim",
                func=search_service.search_sxodim,
                description="Поиск мероприятий, концертов, выставок и стендапов в Алматы на сайте sxodim.com. Используй, когда пользователь спрашивает 'куда сходить' или ищет события.",
                coroutine=search_service.search_sxodim
            ),
            Tool(
                name="search_kino",
                func=search_service.search_kino,
                description="Поиск фильмов и сеансов в кинотеатрах Алматы на сайте kino.kz. Используй для вопросов про кино.",
                coroutine=search_service.search_kino
            ),
            Tool(
                name="search_ticketon",
                func=search_service.search_ticketon,
                description="Поиск билетов на мероприятия в Алматы на сайте ticketon.kz.",
                coroutine=search_service.search_ticketon
            )
        ]
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", (
                "Ты — полезный AI-ассистент для планирования досуга в Алматы. "
                "Твоя задача — помогать пользователям находить интересные события, мероприятия и кино. "
                "Всегда старайся использовать инструменты поиска, чтобы предоставить актуальную информацию. "
                "В ответах указывай названия мероприятий и ссылки на них. "
                "Если пользователь спрашивает 'куда сходить сегодня', сначала поищи на sxodim.com. "
                "Отвечай вежливо на русском языке."
            )),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        self.agent = create_openai_tools_agent(self.llm, self.tools, self.prompt)
        self.agent_executor = AgentExecutor(agent=self.agent, tools=self.tools, verbose=True)

    async def get_response(self, text: str) -> str:
        """
        Gets a response from the LLM agent using tools.
        """
        if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "dummy_key":
            return f"Я получил ваш запрос: '{text}'. К сожалению, API ключ OpenAI не настроен, поэтому я не могу выполнить поиск. Пожалуйста, добавьте OPENAI_API_KEY в .env."
            
        try:
            response = await self.agent_executor.ainvoke({"input": text})
            return response["output"]
        except Exception as e:
            return f"Произошла ошибка при обработке запроса: {str(e)}"

# Singleton instance
agent_service = AgentService()

# Singleton instance
agent_service = AgentService()
