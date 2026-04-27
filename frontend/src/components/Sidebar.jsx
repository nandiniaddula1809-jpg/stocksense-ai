import React, { useState, useEffect } from 'react';
import { TrendingUp, LayoutDashboard, MessageSquare, Star, Settings, LogOut, ChevronRight } from 'lucide-react';
import { stockService } from '../services/api';

const Sidebar = ({ activeTab, setActiveTab, onLogout }) => {
  const [trending, setTrending] = useState([]);

  useEffect(() => {
    stockService.getTrending().then(res => setTrending(res.data)).catch(() => {});
  }, []);

  const menuItems = [
    { id: 'dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { id: 'chat', icon: MessageSquare, label: 'AI Assistant' },
    { id: 'watchlist', icon: Star, label: 'Watchlist' },
  ];

  return (
    <div className="w-80 h-full flex flex-col border-r border-gray-800 bg-gray-950 p-6">
      <div className="flex items-center gap-3 mb-10">
        <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center">
          <TrendingUp className="text-white" size={24} />
        </div>
        <h1 className="text-2xl font-bold tracking-tight">StockSense<span className="text-blue-500">AI</span></h1>
      </div>

      <nav className="flex-1 space-y-2">
        {menuItems.map((item) => (
          <button
            key={item.id}
            onClick={() => setActiveTab(item.id)}
            className={`w-full flex items-center justify-between p-3 rounded-xl transition-all ${
              activeTab === item.id 
                ? 'bg-blue-600/10 text-blue-500 border border-blue-500/20' 
                : 'text-gray-400 hover:bg-gray-900 hover:text-white'
            }`}
          >
            <div className="flex items-center gap-3">
              <item.icon size={20} />
              <span className="font-medium">{item.label}</span>
            </div>
            {activeTab === item.id && <div className="w-1.5 h-1.5 bg-blue-500 rounded-full" />}
          </button>
        ))}
      </nav>

      <div className="mt-8">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-4 px-2">Trending Stocks</h3>
        <div className="space-y-3">
          {trending.map((stock) => (
            <div key={stock.symbol} className="flex items-center justify-between p-2 rounded-lg hover:bg-gray-900/50 transition-all group">
              <div>
                <p className="text-sm font-semibold">{stock.symbol}</p>
                <p className="text-xs text-gray-500">{stock.name}</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-medium">${stock.price?.toFixed(2)}</p>
                <p className={`text-xs ${stock.change_percent >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                  {stock.change_percent >= 0 ? '+' : ''}{stock.change_percent?.toFixed(2)}%
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-auto pt-6 border-t border-gray-800">
        <button 
          onClick={onLogout}
          className="w-full flex items-center gap-3 p-3 rounded-xl text-gray-400 hover:bg-red-500/10 hover:text-red-500 transition-all"
        >
          <LogOut size={20} />
          <span className="font-medium">Sign Out</span>
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
