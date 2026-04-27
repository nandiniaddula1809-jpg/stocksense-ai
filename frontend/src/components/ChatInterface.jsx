import React, { useState, useEffect, useRef } from 'react';
import { Send, User, Bot, Sparkles, Loader2 } from 'lucide-react';
import { chatService } from '../services/api';
import ReactMarkdown from 'react-markdown';

const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef(null);

  const predefinedPrompts = [
    "Show me Apple stock history",
    "What is Nifty 50?",
    "Explain candlestick patterns",
    "What happened in the 2008 crash?"
  ];

  useEffect(() => {
    chatService.getHistory().then(res => {
      const history = res.data.flatMap(item => [
        { role: 'user', content: item.query },
        { role: 'assistant', content: item.response }
      ]);
      setMessages(history);
    }).catch(console.error);
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (e) => {
    const query = typeof e === 'string' ? e : input;
    if (!query.trim()) return;

    const userMsg = { role: 'user', content: query };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      const res = await chatService.sendMessage(query);
      setMessages(prev => [...prev, { role: 'assistant', content: res.data.response }]);
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', content: "Sorry, I encountered an error. Please try again." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full max-w-4xl mx-auto w-full">
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center space-y-6">
            <div className="w-16 h-16 bg-blue-600/20 rounded-full flex items-center justify-center animate-pulse">
              <Sparkles className="text-blue-500" size={32} />
            </div>
            <div className="max-w-md">
              <h2 className="text-2xl font-bold mb-2 font-outfit">How can I help you today?</h2>
              <p className="text-gray-400">Ask about stock prices, market trends, or financial concepts.</p>
            </div>
            <div className="grid grid-cols-2 gap-3 w-full max-w-xl">
              {predefinedPrompts.map(prompt => (
                <button
                  key={prompt}
                  onClick={() => handleSend(prompt)}
                  className="p-3 text-left border border-gray-800 rounded-xl hover:bg-gray-900/50 hover:border-gray-700 transition-all text-sm group"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : ''}`}>
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0 mt-1">
                <Bot size={16} className="text-white" />
              </div>
            )}
            <div className={`max-w-[80%] p-4 rounded-2xl ${
              msg.role === 'user' 
                ? 'bg-blue-600 text-white rounded-tr-none' 
                : 'bg-gray-900 border border-gray-800 rounded-tl-none'
            }`}>
              <div className="prose prose-invert prose-sm max-w-none">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center flex-shrink-0 mt-1">
                <User size={16} className="text-white" />
              </div>
            )}
          </div>
        ))}
        {isLoading && (
          <div className="flex gap-4">
            <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center animate-pulse">
              <Bot size={16} className="text-white" />
            </div>
            <div className="bg-gray-900 border border-gray-800 p-4 rounded-2xl rounded-tl-none flex items-center gap-2">
              <Loader2 className="animate-spin text-blue-500" size={16} />
              <span className="text-sm text-gray-400">Thinking...</span>
            </div>
          </div>
        )}
        <div ref={scrollRef} />
      </div>

      <div className="p-6 pt-0">
        <form 
          onSubmit={(e) => { e.preventDefault(); handleSend(); }}
          className="relative"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
            placeholder="Search stock info, explain concepts, etc..."
            className="w-full bg-gray-900/50 border border-gray-800 rounded-2xl px-6 py-4 pr-16 focus:outline-none focus:ring-2 focus:ring-blue-600/50 focus:border-blue-500 transition-all placeholder:text-gray-600"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center text-white hover:bg-blue-700 disabled:opacity-50 disabled:bg-gray-800 transition-all"
          >
            <Send size={18} />
          </button>
        </form>
        <p className="text-center text-[10px] text-gray-500 mt-3 uppercase tracking-widest font-semibold">
          AI-generated responses. Not financial advice.
        </p>
      </div>
    </div>
  );
};

export default ChatInterface;
