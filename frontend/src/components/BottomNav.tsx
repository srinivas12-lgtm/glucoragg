import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Home, TrendingUp, ClipboardList, BarChart2, User } from 'lucide-react';

interface BottomNavProps {
  fixed?: boolean;
}

export const BottomNav: React.FC<BottomNavProps> = ({ fixed = false }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const tabs = [
    { id: 'home', label: 'Home', path: '/dashboard', icon: Home },
    { id: 'forecast', label: 'Forecast', path: '/forecast', icon: TrendingUp },
    { id: 'log', label: 'Log', path: '/log', icon: ClipboardList },
    { id: 'insights', label: 'Insights', path: '/insights', icon: BarChart2 },
    { id: 'me', label: 'Me', path: '/settings', icon: User },
  ];

  return (
    <nav
      aria-label="Mobile navigation"
      className={`${
        fixed ? 'fixed bottom-0 left-0 right-0 z-40 md:hidden' : 'w-full z-40'
      } bg-[#121316] border-t-2 border-gluco-black px-2 py-2 flex items-center justify-around select-none`}
    >
      {tabs.map((tab) => {
        const isActive = location.pathname.startsWith(tab.path);
        const Icon = tab.icon;

        return (
          <button
            key={tab.id}
            onClick={() => navigate(tab.path)}
            className={`flex flex-col items-center justify-center min-w-[58px] px-3 py-1.5 rounded-2xl transition-all duration-150 ${
              isActive
                ? 'bg-gluco-lime text-gluco-black'
                : 'text-zinc-400 hover:text-white'
            }`}
          >
            <Icon className={`w-5 h-5 ${isActive ? 'stroke-[2.5]' : 'stroke-[1.9]'}`} />
            <span
              className={`text-[10px] font-body tracking-tight mt-0.5 leading-none ${
                isActive ? 'font-extrabold' : 'font-medium'
              }`}
            >
              {tab.label}
            </span>
          </button>
        );
      })}
    </nav>
  );
};
