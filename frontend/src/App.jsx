import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import StockChart from './components/StockChart';
import { stockService, authService } from './services/api';
import { Search, TrendingUp, DollarSign, Activity, PieChart, Info, LogIn, UserPlus, Loader2 } from 'lucide-react';

const App = () => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isAuthenticated, setIsAuthenticated] = useState(true);
  const [searchSymbol, setSearchSymbol] = useState('');
  const [stockInfo, setStockInfo] = useState(null);
  const [historyData, setHistoryData] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [authMode, setAuthMode] = useState('login'); // 'login' or 'signup'
  const [authForm, setAuthForm] = useState({ email: '', password: '', fullName: '' });

  // Auth Handling
  const handleAuth = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    try {
      if (authMode === 'login') {
        const res = await authService.login(authForm);
        localStorage.setItem('token', res.data.access_token);
      } else {
        await authService.signup({
          email: authForm.email,
          password: authForm.password,
          full_name: authForm.fullName
        });
        const res = await authService.login(authForm);
        localStorage.setItem('token', res.data.access_token);
      }
      setIsAuthenticated(true);
    } catch (err) {
      alert(err.response?.data?.detail || "Authentication failed");
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setIsAuthenticated(false);
  };

  // Dashboard Searching
  const handleSearch = async (e) => {
    e?.preventDefault();
    if (!searchSymbol) return;
    setIsLoading(true);
    try {
      const [infoRes, histRes] = await Promise.all([
        stockService.getInfo(searchSymbol),
        stockService.getHistory(searchSymbol)
      ]);
      setStockInfo(infoRes.data);
      setHistoryData(histRes.data.data);
    } catch (err) {
      alert("Stock not found");
    } finally {
      setIsLoading(false);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center p-4">
        <div className="glass-panel p-8 w-full max-w-md">
          <div className="flex flex-col items-center mb-8">
            <div className="w-14 h-14 bg-blue-600 rounded-2xl flex items-center justify-center mb-4">
              <TrendingUp className="text-white" size={32} />
            </div>
            <h1 className="text-3xl font-bold font-outfit">StockSense AI</h1>
            <p className="text-gray-400 mt-2">Your data-driven financial assistant</p>
          </div>

          <form onSubmit={handleAuth} className="space-y-4">
            {authMode === 'signup' && (
              <div>
                <label className="text-sm text-gray-400 mb-1 block px-1">Full Name</label>
                <input
                  required
                  type="text"
                  placeholder="John Doe"
                  className="input-field w-full"
                  value={authForm.fullName}
                  onChange={e => setAuthForm({...authForm, fullName: e.target.value})}
                />
              </div>
            )}
            <div>
              <label className="text-sm text-gray-400 mb-1 block px-1">Email Address</label>
              <input
                required
                type="email"
                placeholder="you@example.com"
                className="input-field w-full"
                value={authForm.email}
                onChange={e => setAuthForm({...authForm, email: e.target.value})}
              />
            </div>
            <div>
              <label className="text-sm text-gray-400 mb-1 block px-1">Password</label>
              <input
                required
                type="password"
                placeholder="••••••••"
                className="input-field w-full"
                value={authForm.password}
                onChange={e => setAuthForm({...authForm, password: e.target.value})}
              />
            </div>
            <button disabled={isLoading} className="btn-primary w-full py-3 mt-4 text-lg font-semibold">
              {isLoading ? <Loader2 className="animate-spin" /> : (authMode === 'login' ? 'Sign In' : 'Create Account')}
            </button>
          </form>

          <div className="mt-6 text-center">
            <button 
              onClick={() => setAuthMode(authMode === 'login' ? 'signup' : 'login')}
              className="text-blue-500 hover:underline text-sm"
            >
              {authMode === 'login' ? "Don't have an account? Sign up" : "Already have an account? Sign in"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} onLogout={handleLogout} />
      
      <main className="flex-1 flex flex-col h-full overflow-hidden">
        {/* Header */}
        <header className="h-20 border-b border-gray-800 flex items-center justify-between px-8 bg-gray-950/50 backdrop-blur-sm z-10">
          <h2 className="text-xl font-semibold capitalize font-outfit">{activeTab}</h2>
          
          <div className="relative w-96">
            <form onSubmit={handleSearch}>
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
              <input
                placeholder="Search stocks (e.g. TSLA, RELIANCE.NS)"
                className="w-full bg-gray-900 border border-gray-800 rounded-xl py-2.5 pl-10 pr-4 focus:ring-2 focus:ring-blue-600 focus:outline-none transition-all"
                value={searchSymbol}
                onChange={e => setSearchSymbol(e.target.value)}
              />
            </form>
          </div>
          
          <div className="flex items-center gap-4">
             <div className="w-10 h-10 rounded-full border border-gray-800 flex items-center justify-center bg-gray-900 overflow-hidden">
                <div className="w-full h-full bg-gradient-to-br from-blue-500 to-purple-600" />
             </div>
          </div>
        </header>

        {/* Content Area */}
        <div className="flex-1 overflow-y-auto bg-gray-950/30">
          {activeTab === 'dashboard' && (
            <div className="p-8 max-w-7xl mx-auto space-y-8">
              {stockInfo ? (
                <>
                  {/* Stock Header Stats */}
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                    <div className="glass-panel p-6">
                      <div className="flex items-center justify-between mb-2 text-gray-500">
                        <span className="text-xs font-semibold uppercase tracking-wider">Price</span>
                        <DollarSign size={16} />
                      </div>
                      <h3 className="text-3xl font-bold">${stockInfo.current_price?.toFixed(2)}</h3>
                      <div className={`text-sm mt-2 font-medium flex items-center gap-1 ${stockInfo.pe_ratio > 0 ? 'text-green-500' : 'text-red-500'}`}>
                        {stockInfo.currency}
                      </div>
                    </div>
                    <div className="glass-panel p-6">
                      <div className="flex items-center justify-between mb-2 text-gray-500">
                        <span className="text-xs font-semibold uppercase tracking-wider">Market Cap</span>
                        <Activity size={16} />
                      </div>
                      <h3 className="text-2xl font-bold">{(stockInfo.market_cap / 1e9).toFixed(2)}B</h3>
                    </div>
                    <div className="glass-panel p-6">
                      <div className="flex items-center justify-between mb-2 text-gray-500">
                        <span className="text-xs font-semibold uppercase tracking-wider">P/E Ratio</span>
                        <PieChart size={16} />
                      </div>
                      <h3 className="text-2xl font-bold">{stockInfo.pe_ratio?.toFixed(2) || 'N/A'}</h3>
                    </div>
                    <div className="glass-panel p-6">
                      <div className="flex items-center justify-between mb-2 text-gray-500">
                        <span className="text-xs font-semibold uppercase tracking-wider">EPS</span>
                        <TrendingUp size={16} />
                      </div>
                      <h3 className="text-2xl font-bold">{stockInfo.eps?.toFixed(2) || 'N/A'}</h3>
                    </div>
                  </div>

                  {/* Chart Area */}
                  <div className="glass-panel p-6 h-[450px]">
                    <div className="flex items-center justify-between mb-6">
                      <h4 className="text-lg font-semibold flex items-center gap-2">
                         {stockInfo.name} Chart
                         <span className="text-xs font-normal text-gray-500 bg-gray-800 px-2 py-0.5 rounded uppercase">{stockInfo.symbol}</span>
                      </h4>
                      <div className="flex gap-2">
                        {['1mo', '3mo', '1y', '5y'].map(p => (
                          <button key={p} className="text-xs font-medium px-3 py-1.5 rounded-lg bg-gray-800 hover:bg-gray-700 transition-all uppercase">{p}</button>
                        ))}
                      </div>
                    </div>
                    <div className="h-[350px]">
                      <StockChart data={historyData} symbol={stockInfo.symbol} />
                    </div>
                  </div>

                  {/* Company Info */}
                  <div className="glass-panel p-8">
                     <h4 className="text-lg font-semibold mb-4 flex items-center gap-2">
                        <Info size={18} className="text-blue-500" />
                        About Company
                     </h4>
                     <p className="text-gray-400 leading-relaxed text-sm">
                        {stockInfo.summary}
                     </p>
                  </div>
                </>
              ) : (
                <div className="h-[60vh] flex flex-col items-center justify-center text-center">
                   <div className="w-20 h-20 bg-gray-900 rounded-3xl flex items-center justify-center mb-6 border border-gray-800">
                      <TrendingUp className="text-gray-700" size={40} />
                   </div>
                   <h2 className="text-2xl font-bold font-outfit">Welcome to StockSense</h2>
                   <p className="text-gray-400 mt-2 max-w-sm">Search for a stock symbol above to see detailed technical analysis and historical data.</p>
                </div>
              )}
            </div>
          )}

          {activeTab === 'chat' && (
            <div className="h-full">
              <ChatInterface />
            </div>
          )}

          {activeTab === 'watchlist' && (
            <div className="p-8 text-center mt-20">
              <Star size={48} className="mx-auto text-gray-800 mb-4" />
              <h2 className="text-xl font-bold">Watchlist Coming Soon</h2>
              <p className="text-gray-500">Track your favorite stocks in one place.</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default App;
