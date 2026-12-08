import React, { useState, useEffect } from 'react';
import { Bell, ArrowUpRight, ArrowDownLeft, ArrowDown, ArrowRight, Check, AlertCircle } from 'lucide-react';
import { alertsApi } from '../api/services';
import { Alert } from '../types';

export const AlertsPage: React.FC = () => {
  const [filter, setFilter] = useState<'all' | 'high' | 'low'>('all');
  const [alerts, setAlerts] = useState<Alert[]>([]);

  useEffect(() => {
    alertsApi
      .getAlerts(filter)
      .then((res) => setAlerts(res))
      .catch(() => {
        setAlerts([]);
      });
  }, [filter]);

  const markRead = async (id: number) => {
    try {
      await alertsApi.markAsRead(id);
    } catch (e) {
      // offline fallback
    }
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, is_read: true } : a)));
  };

  const triggerEvaluateAlerts = async () => {
    try {
      const updated = await alertsApi.evaluate();
      setAlerts(
        filter === 'all'
          ? updated
          : updated.filter((a) => (filter === 'high' ? a.type.includes('high') : a.type.includes('low')))
      );
    } catch {
      // keep existing alerts if backend unavailable
    }
  };

  const getCardStyle = (type: string) => {
    switch (type) {
      case 'predicted_high':
      case 'high':
        return { bg: 'bg-gluco-pink', icon: ArrowUpRight };
      case 'back_in_range':
        return { bg: 'bg-gluco-lime', icon: ArrowDownLeft };
      case 'low':
      case 'predicted_low':
      default:
        return { bg: 'bg-gluco-blue-soft', icon: ArrowDown };
    }
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
          ALERTS
        </h1>

        <div className="flex items-center gap-2.5">
          <button
            onClick={triggerEvaluateAlerts}
            className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 bg-gluco-yellow rounded-xl border-2 border-gluco-black font-bold text-xs uppercase hover:opacity-90"
          >
            <AlertCircle className="w-4 h-4" />
            <span>Check Readings</span>
          </button>
          <div className="w-10 h-10 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center">
            <Bell className="w-5 h-5 text-gluco-black stroke-[2.2]" />
          </div>
        </div>
      </div>

      {/* Segmented Filter Tabs: All | High | Low */}
      <div className="grid grid-cols-3 bg-[#FAF8F2] p-1 rounded-2xl border-2 border-gluco-black w-full sm:max-w-md">
        {(['all', 'high', 'low'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setFilter(tab)}
            className={`py-2 px-3 rounded-xl text-xs sm:text-sm font-bold transition-colors ${
              filter === tab ? 'bg-gluco-black text-white' : 'text-gluco-black hover:bg-black/5'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Alert Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {alerts.length === 0 ? (
          <div className="col-span-full bg-[#FAF8F2] rounded-3xl p-8 border-2 border-gluco-black text-center text-sm font-semibold text-gluco-black/70">
            No {filter === 'all' ? '' : `${filter} `}alerts at the moment.
          </div>
        ) : (
          alerts.map((al, idx) => {
          const style = getCardStyle(al.type);
          const Icon = style.icon;

          return (
            <div
              key={al.id || idx}
              className={`${style.bg} rounded-3xl p-5 border-2 border-gluco-black flex flex-col justify-between text-gluco-black`}
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-9 h-9 rounded-full bg-gluco-black text-white flex items-center justify-center shrink-0">
                    <Icon className="w-5 h-5 stroke-[2.5]" />
                  </div>
                  {!al.is_read && (
                    <span className="px-2 py-0.5 bg-gluco-black text-white rounded-md text-[10px] font-extrabold uppercase">
                      New
                    </span>
                  )}
                </div>

                <div>
                  <h3 className="font-body font-extrabold text-lg leading-tight">
                    {al.title}
                  </h3>
                  <p className="text-xs sm:text-sm font-medium text-gluco-black/85 mt-1 leading-snug">
                    {al.message}
                  </p>
                </div>
              </div>

              <div className="flex items-center justify-between mt-5 pt-2">
                <span className="text-xs font-semibold text-gluco-black/75">
                  {typeof al.timestamp === 'string' && al.timestamp.includes('T')
                    ? new Date(al.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                    : al.timestamp}
                </span>

                <button
                  onClick={() => markRead(al.id)}
                  className="w-8 h-8 rounded-full bg-white/70 hover:bg-white border-2 border-gluco-black flex items-center justify-center transition-colors"
                  title={al.is_read ? 'Acknowledged' : 'Acknowledge alert'}
                >
                  {al.is_read ? (
                    <Check className="w-4 h-4 stroke-[2.8]" />
                  ) : (
                    <ArrowRight className="w-4 h-4 stroke-[2.5]" />
                  )}
                </button>
              </div>
            </div>
          );
          })
        )}
      </div>
    </div>
  );
};
