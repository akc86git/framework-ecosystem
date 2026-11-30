API = 'https://api.github.com/repos/'
REPOS = ['langchain-ai/langgraph','crewAIInc/crewAI','microsoft/autogen',
         'ag2ai/ag2','ollama/ollama','modelcontextprotocol/servers',
         'langfuse/langfuse','qdrant/qdrant','openai/openai-agents-python'
        ]

RETRYABLE_STATUSES = {403, 429, 500, 502, 503, 504}