import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Utensils, Moon, BarChart2, Zap, ArrowRight, ArrowUpRight } from 'lucide-react';
import { insightsApi } from '../api/services';
import { Insight } from '../types';

export const InsightsPage: React.FC = () => {
  const navigate = useNavigate();
  const [activeCategory, setActiveCategory] = useState<string>('Patterns');
  const [insights, setInsights] = useState<Insight[]>([]);

  useEffect(() => {
    insightsApi
      .getInsights(activeCategory)
      .then((res) => setInsights(res))
      .catch(() => {
        setInsights([]);
      });
  }, [activeCategory]);

  const getIcon = (title: string) => {
    if (title.toLowerCase().includes('meal')) return Utensils;
    if (title.toLowerCase().includes('sleep')) return Moon;
    if (title.toLowerCase().includes('carb')) return BarChart2;
    return Zap;
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
            INSIGHTS
          </h1>
          <p className="text-sm font-medium text-gluco-black/75 mt-1">
            Discover what impacts your glucose.
          </p>
        </div>

        <div className="w-10 h-10 rounded-full bg-gluco-black text-white flex items-center justify-center shrink-0">
          <ArrowUpRight className="w-5 h-5 stroke-[2.5]" />
        </div>
      </div>

      {/* Segmented Tabs: Trends | Patterns | Lifestyle */}
      <div className="grid grid-cols-3 bg-[#FAF8F2] p-1 rounded-2xl border-2 border-gluco-black w-full sm:max-w-md">
        {['Trends', 'Patterns', 'Lifestyle'].map((cat) => (
          <button
            key={cat}
            onClick={() => setActiveCategory(cat)}
            className={`py-2 px-3 rounded-xl text-xs sm:text-sm font-bold transition-colors ${
              activeCategory === cat
                ? 'bg-gluco-black text-white'
                : 'text-gluco-black hover:bg-black/5'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Insight Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
        {insights.map((item, idx) => {
          const Icon = getIcon(item.title);
          return (
            <div
              key={item.id || idx}
              className="bg-[#FAF8F2] rounded-2xl p-4 border-2 border-gluco-black flex items-center gap-4 hover:bg-white transition-colors"
            >
              <div className="w-12 h-12 rounded-xl bg-white border-2 border-gluco-black flex items-center justify-center text-gluco-black shrink-0">
                <Icon className="w-6 h-6 stroke-[2]" />
              </div>
              <div className="flex-1 min-w-0">
                <h3 className="font-body font-bold text-base text-gluco-black leading-snug">
                  {item.title}
                </h3>
                <p className="text-xs font-medium text-gluco-black/70 mt-0.5">
                  {item.description}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Neon Lime CTA Banner */}
      <div className="bg-gluco-lime rounded-3xl p-6 sm:p-8 border-2 border-gluco-black flex items-end justify-between gap-4">
        <h2 className="text-3xl sm:text-5xl font-display tracking-tight text-gluco-black leading-[0.95] uppercase">
          KNOW YOUR<br />
          PATTERNS.<br />
          DO BETTER.
        </h2>

        <button
          onClick={() => navigate('/forecast')}
          className="w-12 h-12 rounded-full bg-gluco-black text-white flex items-center justify-center hover:scale-105 transition-transform shrink-0"
          title="View 60-minute Forecast"
        >
          <ArrowRight className="w-5 h-5 stroke-[2.8]" />
        </button>
      </div>
    </div>
  );
};
