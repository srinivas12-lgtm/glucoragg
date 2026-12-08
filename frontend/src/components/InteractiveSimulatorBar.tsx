import React, { useState } from 'react';
import { Sparkles, Utensils, Footprints, Moon, RefreshCw, Zap, Check } from 'lucide-react';
import { useGluco } from '../store/GlucoContext';

export const InteractiveSimulatorBar: React.FC = () => {
  const { currentGlucose, simulateNewReading } = useGluco();
  const [activeAction, setActiveAction] = useState<string | null>(null);

  const simulateEvent = (name: string, delta: number) => {
    setActiveAction(name);
    const target = Math.max(55, Math.min(260, currentGlucose + delta));
    simulateNewReading(target);
    setTimeout(() => {
      setActiveAction(null);
    }, 2000);
  };

  const simulationEvents = [
    { id: 'meal', label: '+45g Carbs', icon: Utensils, delta: 35, color: 'bg-gluco-pink text-white' },
    { id: 'walk', label: '20m Walk', icon: Footprints, delta: -22, color: 'bg-gluco-lime text-gluco-black' },
    { id: 'sleep', label: 'Sleep Calm', icon: Moon, delta: -10, color: 'bg-gluco-blue-soft text-gluco-black' },
    { id: 'spike', label: 'High Spike', icon: Zap, delta: 50, color: 'bg-gluco-yellow text-gluco-black' },
  ];

  return (
    <div className="bg-white rounded-2xl p-3 border-2 border-gluco-black shadow-brutal-sm mb-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-gluco-lime border border-gluco-black flex items-center justify-center font-bold">
            <Sparkles className="w-4 h-4 text-gluco-black" />
          </div>
          <div>
            <span className="font-display font-black text-xs uppercase tracking-wider text-gluco-black block">
              Metabolic Event Simulator
            </span>
            <span className="text-[11px] font-medium text-gluco-black/60 hidden sm:inline">
              Simulate actions to see instant predictive curve adjustments
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-1.5 flex-wrap">
          {simulationEvents.map((ev) => {
            const Icon = ev.icon;
            const isTriggered = activeAction === ev.id;

            return (
              <button
                key={ev.id}
                onClick={() => simulateEvent(ev.id, ev.delta)}
                className={`px-3 py-1.5 rounded-xl border-2 border-gluco-black text-xs font-display font-bold uppercase tracking-wider transition-all flex items-center gap-1.5 shadow-brutal-sm hover:translate-x-0.5 hover:translate-y-0.5 hover:shadow-none ${
                  isTriggered ? 'bg-gluco-black text-white' : ev.color
                }`}
              >
                {isTriggered ? <Check className="w-3.5 h-3.5 text-gluco-lime stroke-[3]" /> : <Icon className="w-3.5 h-3.5" />}
                <span>{ev.label}</span>
              </button>
            );
          })}

          <button
            onClick={() => simulateNewReading(128)}
            className="p-1.5 rounded-xl border-2 border-gluco-black bg-zinc-100 hover:bg-zinc-200 text-gluco-black transition-colors"
            title="Reset to 128 mg/dL"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
