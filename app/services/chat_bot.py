import json
from groq import Groq
from openai import OpenAI
from app.config import settings
from app.services.stock_data import StockService

class ChatBotService:
    def __init__(self):
        self.client = None
        if settings.GROQ_API_KEY:
            self.client = Groq(api_key=settings.GROQ_API_KEY)
            self.model = settings.DEFAULT_MODEL
        elif settings.OPENAI_API_KEY:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = "gpt-4o"
        
    def get_chat_response(self, query: str, history: list = []):
        if not self.client:
            return f"**Demo Mode (No API Key)**: You asked \"{query}\". To get real AI responses, please add `GROQ_API_KEY` to your `.env` file. In the meantime, I can tell you that the stock market is a fascinating place where companies raise capital by selling shares!"

        messages = [
            {"role": "system", "content": """You are StockSense AI, a professional stock market assistant. 
            You provide accurate information about stock prices, company fundamentals, market trends, and educational content.
            Always include a disclaimer that you are not a financial advisor.
            When users ask for stock data, you have access to a tool to get real-time info.
            Provide structured and easy-to-read responses. Use markdown."""},
        ]
        
        # Add history
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
            
        # Add current query
        messages.append({"role": "user", "content": query})

        # Define tools for the LLM
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_stock_info",
                    "description": "Get current price and company info for a stock symbol",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "symbol": {"type": "string", "description": "The stock ticker symbol (e.g., AAPL)"}
                        },
                        "required": ["symbol"]
                    }
                }
            }
        ]

        try:
            # Use Groq or OpenAI API
            if isinstance(self.client, Groq):
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )
            else:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )

            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls

            if tool_calls:
                messages.append(response_message)
                for tool_call in tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    if function_name == "get_stock_info":
                        function_response = StockService.get_stock_info(function_args.get("symbol"))
                        
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": json.dumps(function_response),
                        })
                
                # Second response after tool call
                if isinstance(self.client, Groq):
                    second_response = self.client.chat.completions.create(
                        model=self.model,
                        messages=messages
                    )
                else:
                    second_response = self.client.chat.completions.create(
                        model=self.model,
                        messages=messages
                    )
                return second_response.choices[0].message.content
            
            return response_message.content

        except Exception as e:
            return f"Error interacting with AI: {str(e)}"

chatbot_service = ChatBotService()
