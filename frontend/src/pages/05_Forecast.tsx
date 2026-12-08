import React, { useState, useEffect } from 'react';
import { ArrowUpRight } from 'lucide-react';
import { useGluco } from '../store/GlucoContext';
import { forecastApi, predictionApi } from '../api/services';
import { ForecastResponse, UnifiedPredictionResponse } from '../types';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceArea,
  ReferenceLine,
} from 'recharts';

export const ForecastPage: React.FC = () => {
  const { currentGlucose, formatGlucose, formatUnitLabel } = useGluco();
  const [rangeMode, setRangeMode] = useState<'30' | '60' | 'custom'>('60');
  const [horizon, setHorizon] = useState<number>(60);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [unifiedPred, setUnifiedPred] = useState<UnifiedPredictionResponse | null>(null);

  const highThreshold = 180;
  const lowThreshold = 70;

  useEffect(() => {
    predictionApi
      .getPredictions(horizon)
      .then((res) => setUnifiedPred(res))
      .catch(() => {});

    forecastApi
      .getForecast(horizon)
      .then((res) => setForecast(res))
      .catch(() => {
        setForecast(null);
      });
  }, [horizon, currentGlucose]);

  const activeModelBranch =
    unifiedPred?.models?.tft?.status === 'available'
      ? unifiedPred.models.tft
      : unifiedPred?.models?.lstm?.status === 'available'
      ? unifiedPred.models.lstm
      : unifiedPred?.models?.type2_tft?.status === 'available'
      ? unifiedPred.models.type2_tft
      : unifiedPred?.models?.type2_lstm?.status === 'available'
      ? unifiedPred.models.type2_lstm
      : unifiedPred?.models?.type2_baseline?.status === 'available'
      ? unifiedPred.models.type2_baseline
      : null;

  const allPredictions =
    activeModelBranch && activeModelBranch.predictions.length > 0
      ? activeModelBranch.predictions.map((p) => ({
          minutes: p.minutes,
          value: p.value,
          lower: p.lower ?? p.value - 10,
          upper: p.upper ?? p.value + 10,
        }))
      : forecast?.predictions || [];

  // Filter displayed predictions based on horizon
  const visiblePredictions = allPredictions.filter((p) => p.minutes <= horizon);
  const displayCards = visiblePredictions.length >= 3
    ? [visiblePredictions[0], visiblePredictions[1], visiblePredictions[visiblePredictions.length - 1]]
    : visiblePredictions;

  const chartSeries =
    currentGlucose > 0 || visiblePredictions.length > 0
      ? [
          ...(currentGlucose > 0
            ? [{ minutes: 'Now', value: currentGlucose, lower: currentGlucose, upper: currentGlucose }]
            : []),
          ...visiblePredictions.map((p) => ({
            minutes: `+${p.minutes}`,
            value: p.value,
            lower: p.lower,
            upper: p.upper,
          })),
        ]
      : [];

  const handleRangeSelect = (mode: '30' | '60' | 'custom') => {
    setRangeMode(mode);
    if (mode === '30') setHorizon(30);
    if (mode === '60') setHorizon(60);
    if (mode === 'custom') setHorizon(90);
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
            FORECAST
          </h1>
          <p className="text-sm font-medium text-gluco-black/75 mt-1">
            See where your glucose is headed.
          </p>
        </div>

        <div className="w-10 h-10 rounded-full bg-gluco-black text-white flex items-center justify-center shrink-0">
          <ArrowUpRight className="w-5 h-5 stroke-[2.5]" />
        </div>
      </div>

      {/* Segmented Range Selector: 30 min | 60 min | Custom */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="grid grid-cols-3 bg-[#FAF8F2] p-1 rounded-2xl border-2 border-gluco-black w-full sm:max-w-md">
          {[
            { id: '30' as const, label: '30 min' },
            { id: '60' as const, label: '60 min' },
            { id: 'custom' as const, label: 'Custom' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => handleRangeSelect(tab.id)}
              className={`py-2 px-3 rounded-xl text-xs sm:text-sm font-bold transition-colors ${
                rangeMode === tab.id
                  ? 'bg-gluco-black text-white'
                  : 'text-gluco-black hover:bg-black/5'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {rangeMode === 'custom' && (
          <div className="flex items-center gap-1.5">
            {[45, 90, 120].map((m) => (
              <button
                key={m}
                onClick={() => setHorizon(m)}
                className={`px-3 py-1.5 rounded-xl border-2 border-gluco-black text-xs font-bold ${
                  horizon === m ? 'bg-gluco-lime text-gluco-black' : 'bg-white text-gluco-black'
                }`}
              >
                {m}m
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Multi-Zone Forecast Chart Card */}
      <div className="bg-[#FAF8F2] rounded-3xl p-4 sm:p-6 border-2 border-gluco-black relative">
        {/* Zone Badges */}
        <div className="flex items-center justify-end gap-2 mb-2">
          <span className="px-2 py-0.5 rounded-md bg-gluco-pink border border-gluco-black text-[10px] font-extrabold uppercase text-gluco-black">
            High &gt;{highThreshold}
          </span>
          <span className="px-2 py-0.5 rounded-md bg-gluco-lime border border-gluco-black text-[10px] font-extrabold uppercase text-gluco-black">
            Target {lowThreshold}–{highThreshold}
          </span>
          <span className="px-2 py-0.5 rounded-md bg-gluco-blue-soft border border-gluco-black text-[10px] font-extrabold uppercase text-gluco-black">
            Low &lt;{lowThreshold}
          </span>
        </div>

        <div className="h-64 sm:h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartSeries} margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
              <ReferenceArea y1={highThreshold} y2={300} fill="#FF6B8B" fillOpacity={0.26} />
              <ReferenceArea y1={lowThreshold} y2={highThreshold} fill="#C8F828" fillOpacity={0.22} />
              <ReferenceArea y1={40} y2={lowThreshold} fill="#A6C8FF" fillOpacity={0.38} />

              <ReferenceLine y={highThreshold} stroke="#0F0F11" strokeDasharray="3 3" strokeOpacity={0.35} />
              <ReferenceLine y={lowThreshold} stroke="#0F0F11" strokeDasharray="3 3" strokeOpacity={0.35} />

              <XAxis
                dataKey="minutes"
                axisLine={{ stroke: '#0F0F11', strokeWidth: 2 }}
                tickLine={false}
                tick={{ fontSize: 12, fontWeight: 700, fill: '#0F0F11' }}
              />
              <YAxis
                domain={[40, 300]}
                ticks={[70, 180, 300]}
                tickFormatter={(v) => formatGlucose(Number(v))}
                axisLine={{ stroke: '#0F0F11', strokeWidth: 2 }}
                tickLine={false}
                tick={{ fontSize: 11, fontWeight: 700, fill: '#0F0F11' }}
              />
              <Tooltip
                formatter={(val: any, name: any) => [
                  `${formatGlucose(Number(val))} ${formatUnitLabel()}`,
                  name === 'upper' ? 'Upper (q90)' : name === 'lower' ? 'Lower (q10)' : 'Predicted',
                ]}
                contentStyle={{ backgroundColor: '#FAF8F2', borderRadius: 12, border: '2px solid #0F0F11', fontWeight: 700 }}
              />

              <Line type="monotone" dataKey="upper" stroke="#2B59FF" strokeDasharray="3 3" dot={false} strokeWidth={1.2} />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#0F0F11"
                strokeWidth={3}
                dot={{ r: 5, fill: '#2B59FF', stroke: '#0F0F11', strokeWidth: 2 }}
                activeDot={{ r: 7, fill: '#C8F828', stroke: '#0F0F11', strokeWidth: 2 }}
              />
              <Line type="monotone" dataKey="lower" stroke="#2B59FF" strokeDasharray="3 3" dot={false} strokeWidth={1.2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Predicted Values + Summary Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
        <div className="lg:col-span-7 space-y-2.5">
          <span className="text-xs font-extrabold tracking-wider uppercase text-gluco-black block">
            PREDICTED VALUES
          </span>

          <div className={`grid ${displayCards.length === 2 ? 'grid-cols-2' : 'grid-cols-3'} gap-3`}>
            {displayCards.map((pt) => (
              <div
                key={pt.minutes}
                className="bg-[#FAF8F2] rounded-2xl p-4 border-2 border-gluco-black text-center flex flex-col justify-center"
              >
                <div className="text-3xl sm:text-4xl font-display text-gluco-black leading-none">
                  {formatGlucose(pt.value)}
                </div>
                <div className="text-xs font-bold text-gluco-black/70 mt-1">
                  +{pt.minutes} min
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Summary Callout Card */}
        <div className="lg:col-span-5 flex flex-col justify-end">
          <div className="bg-gluco-blue-soft/65 rounded-2xl p-4 sm:p-5 border-2 border-gluco-black flex items-center gap-3.5 h-full">
            <div className="w-10 h-10 rounded-xl bg-white border-2 border-gluco-black flex items-center justify-center shrink-0">
              <ArrowUpRight className="w-5 h-5 stroke-[2.5] text-gluco-blue" />
            </div>
            <p className="text-xs sm:text-sm font-semibold text-gluco-black leading-snug">
              {forecast?.summary || 'Glucose is expected to rise gradually, but remain within the target range.'}
            </p>
          </div>

          {unifiedPred && (
            <div className="mt-3 bg-[#FAF8F2] rounded-2xl p-3.5 border-2 border-gluco-black space-y-1.5">
              <div className="flex items-center justify-between text-[11px] font-extrabold uppercase">
                <span>Model Routing ({unifiedPred.diabetes_type.replace('_', ' ')})</span>
                <span className="px-2 py-0.5 rounded bg-white border border-gluco-black">
                  {unifiedPred.prediction_status}
                </span>
              </div>
              {Object.entries(unifiedPred.models).map(([name, branch]) => (
                <div key={name} className="text-[11px] font-medium text-gluco-black/75">
                  <span className="font-bold uppercase">{name}:</span> {branch.status}
                  {branch.reason ? ` — ${branch.reason}` : ''}
                </div>
              ))}
              <p className="text-[10px] font-medium text-gluco-black/60 pt-1 border-t border-gluco-black/10">
                {unifiedPred.disclaimer}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
