import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Smile, TrendingUp, AlertTriangle, Lightbulb, ArrowRight, Plus } from 'lucide-react';
import { useGluco } from '../store/GlucoContext';
import { predictionApi } from '../api/services';
import { UnifiedPredictionResponse } from '../types';
import { MarshmallowCharacter } from '../components/Characters/MarshmallowCharacter';
import { InteractiveSimulatorBar } from '../components/InteractiveSimulatorBar';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip } from 'recharts';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { currentGlucose, formatGlucose, formatUnitLabel, trend, status, dashboardData } = useGluco();
  const [unifiedPred, setUnifiedPred] = useState<UnifiedPredictionResponse | null>(null);

  useEffect(() => {
    predictionApi
      .getPredictions(60)
      .then((res) => setUnifiedPred(res))
      .catch(() => {});
  }, [currentGlucose]);

  const activeUnifiedPoints =
    unifiedPred?.models?.tft?.status === 'available' && unifiedPred.models.tft.predictions.length > 0
      ? unifiedPred.models.tft.predictions
      : unifiedPred?.models?.lstm?.status === 'available' && unifiedPred.models.lstm.predictions.length > 0
      ? unifiedPred.models.lstm.predictions
      : unifiedPred?.models?.type2_tft?.status === 'available' &&
        unifiedPred.models.type2_tft.predictions.length > 0
      ? unifiedPred.models.type2_tft.predictions
      : unifiedPred?.models?.type2_lstm?.status === 'available' &&
        unifiedPred.models.type2_lstm.predictions.length > 0
      ? unifiedPred.models.type2_lstm.predictions
      : unifiedPred?.models?.type2_baseline?.status === 'available' &&
        unifiedPred.models.type2_baseline.predictions.length > 0
      ? unifiedPred.models.type2_baseline.predictions
      : null;

  const predictions = activeUnifiedPoints
    ? activeUnifiedPoints.map((p) => ({
        minutes: p.minutes,
        value: p.value,
        lower: p.lower ?? p.value - 10,
        upper: p.upper ?? p.value + 10,
      }))
    : dashboardData?.predicted_points && dashboardData.predicted_points.length > 0
    ? dashboardData.predicted_points
    : [];

  const chartPoints =
    currentGlucose > 0 || predictions.length > 0
      ? [
          ...(currentGlucose > 0 ? [{ label: 'Now', value: currentGlucose }] : []),
          ...predictions.map((p) => ({
            label: `+${p.minutes}`,
            value: p.value,
          })),
        ]
      : [];

  const statusLabel =
    status === 'in_range' ? 'IN RANGE' : status === 'high' ? 'HIGH' : 'LOW';

  const stats = dashboardData?.today_stats;

  return (
    <div className="space-y-4 sm:space-y-5">
      {/* Interactive Metabolic Simulation Bar (compact on desktop, collapsible feel) */}
      <div className="hidden sm:block">
        <InteractiveSimulatorBar />
      </div>

      {/* Top Hero Row: Current Glucose (Lime) + Status & Marshmallow Character */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-4 sm:gap-5 items-stretch">
        {/* CURRENT GLUCOSE Hero Card (Neon Lime) */}
        <div className="md:col-span-6 lg:col-span-5 bg-gluco-lime rounded-3xl p-5 sm:p-6 border-2 border-gluco-black flex flex-col justify-between">
          <div>
            <span className="text-xs font-extrabold tracking-wider uppercase text-gluco-black/85 block">
              CURRENT GLUCOSE
            </span>

            <div className="flex items-baseline gap-2 my-2">
              <span className="text-[72px] sm:text-[84px] font-display tracking-tight text-gluco-black leading-[0.9]">
                {currentGlucose > 0 ? formatGlucose(currentGlucose) : '—'}
              </span>
              <span className="font-body font-extrabold text-xl sm:text-2xl text-gluco-black">
                {formatUnitLabel()}
              </span>
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="inline-flex items-center gap-2 px-3.5 py-1 bg-white rounded-full border-2 border-gluco-black text-xs font-extrabold text-gluco-black">
              <span>{statusLabel}</span>
              <Smile className="w-4 h-4 stroke-[2.5]" />
            </div>

            <div className="w-9 h-9 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center">
              <Smile className="w-5 h-5 text-gluco-black stroke-[2.2]" />
            </div>
          </div>
        </div>

        {/* Character Card: STABLE - Right on track! */}
        <div className="md:col-span-6 lg:col-span-7 bg-[#FAF8F2] rounded-3xl p-5 sm:p-6 border-2 border-gluco-black flex items-center justify-between gap-4">
          <div className="space-y-2 text-left">
            <div className="inline-block px-3 py-0.5 bg-gluco-blue-soft/60 rounded-lg border-2 border-gluco-black text-[11px] font-extrabold uppercase tracking-wider text-gluco-black">
              {trend.toUpperCase()}
            </div>
            <h2 className="text-2xl sm:text-3xl font-body font-extrabold text-gluco-black leading-tight">
              {status === 'in_range' ? 'Right on track! 🔥' : status === 'high' ? 'Trending high ⚡' : 'Watch for low 💧'}
            </h2>
            <p className="hidden sm:block text-xs font-medium text-gluco-black/70 max-w-xs">
              Continuous CGM telemetry is active. Multi-horizon predictions update automatically.
            </p>
          </div>

          <div className="w-28 h-24 sm:w-36 sm:h-28 flex items-center justify-center shrink-0">
            <MarshmallowCharacter className="w-full h-full" state={status === 'in_range' ? 'stable' : 'rising'} />
          </div>
        </div>
      </div>

      {/* Middle Row: NEXT 60 MINUTES Trajectory + 3 Predicted Values + Clinical Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-5">
        <div className="lg:col-span-8 space-y-4">
          {/* Next 60 Minutes Chart Card */}
          <div
            onClick={() => navigate('/forecast')}
            className="bg-[#FAF8F2] rounded-3xl p-5 border-2 border-gluco-black cursor-pointer hover:bg-white transition-colors space-y-2"
          >
            <div className="flex items-center justify-between gap-2">
              <div>
                <span className="text-xs font-extrabold tracking-wider uppercase text-gluco-black block">
                  NEXT 60 MINUTES
                </span>
                {unifiedPred && (
                  <span className="text-[11px] font-semibold text-gluco-black/65">
                    Routing: {unifiedPred.diabetes_type.replace('_', ' ').toUpperCase()} • Status: {unifiedPred.prediction_status.replace('_', ' ')}
                  </span>
                )}
              </div>
              <span className="hidden sm:inline-flex items-center gap-1 px-2.5 py-1 bg-gluco-blue text-white rounded-xl border-2 border-gluco-black text-[11px] font-bold uppercase">
                <span>Full Forecast</span>
                <TrendingUp className="w-3.5 h-3.5" />
              </span>
            </div>

            <div className="h-36 sm:h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartPoints} margin={{ top: 12, right: 16, left: -24, bottom: 0 }}>
                  <XAxis
                    dataKey="label"
                    axisLine={{ stroke: '#0F0F11', strokeWidth: 1.5 }}
                    tickLine={false}
                    tick={{ fontSize: 11, fontWeight: 700, fill: '#0F0F11' }}
                  />
                  <YAxis
                    domain={['dataMin - 12', 'dataMax + 12']}
                    axisLine={false}
                    tickLine={false}
                    tick={{ fontSize: 10, fontWeight: 600, fill: '#6B685E' }}
                  />
                  <Tooltip
                    formatter={(val: any) => [`${formatGlucose(Number(val))} ${formatUnitLabel()}`, 'Predicted']}
                    contentStyle={{ backgroundColor: '#FAF8F2', borderRadius: 12, border: '2px solid #0F0F11', fontWeight: 700 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="value"
                    stroke="#0F0F11"
                    strokeWidth={2.5}
                    strokeDasharray="4 4"
                    dot={{ r: 4.5, fill: '#2B59FF', stroke: '#0F0F11', strokeWidth: 2 }}
                    activeDot={{ r: 6.5, fill: '#C8F828', stroke: '#0F0F11', strokeWidth: 2 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 3 Predicted Value Boxes */}
          <div className="grid grid-cols-3 gap-3">
            {predictions.slice(0, 3).map((pred) => (
              <div
                key={pred.minutes}
                className="bg-[#FAF8F2] rounded-2xl p-3 sm:p-4 border-2 border-gluco-black text-center"
              >
                <div className="text-3xl sm:text-4xl font-display text-gluco-black leading-none">
                  {formatGlucose(pred.value)}
                </div>
                <div className="text-[11px] font-bold text-gluco-black/70 mt-1">
                  +{pred.minutes} min
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 24-Hour Clinical Stats Card (Desktop & Tablet sidebar-right, stacked on mobile) */}
        <div className="lg:col-span-4 bg-[#FAF8F2] rounded-3xl p-5 border-2 border-gluco-black flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between">
            <span className="font-extrabold text-xs uppercase tracking-wider text-gluco-black">
              24-Hour Stats
            </span>
            <span className="text-[11px] font-semibold text-gluco-black/60">
              {stats?.readings_count ?? 0} readings
            </span>
          </div>

          <div className="space-y-2.5">
            <div className="p-3 bg-white rounded-2xl border-2 border-gluco-black flex items-center justify-between">
              <div>
                <div className="text-[10px] font-bold text-gluco-black/60 uppercase">Time In Target</div>
                <div className="text-2xl font-display text-emerald-700 leading-none mt-0.5">
                  {stats?.readings_count ? `${stats.in_range_percentage}%` : '—'}
                </div>
              </div>
              <div className="text-xs font-semibold text-gluco-black/70">
                {formatGlucose(70)}–{formatGlucose(180)}
              </div>
            </div>

            <div className="p-3 bg-white rounded-2xl border-2 border-gluco-black flex items-center justify-between">
              <div>
                <div className="text-[10px] font-bold text-gluco-black/60 uppercase">Estimated A1C</div>
                <div className="text-2xl font-display text-gluco-blue leading-none mt-0.5">
                  {stats?.readings_count ? `${stats.estimated_a1c}%` : '—'}
                </div>
              </div>
              <div className="text-xs font-semibold text-gluco-black/70">eAG</div>
            </div>

            <div className="p-3 bg-white rounded-2xl border-2 border-gluco-black flex items-center justify-between">
              <div>
                <div className="text-[10px] font-bold text-gluco-black/60 uppercase">Mean Glucose</div>
                <div className="text-2xl font-display text-gluco-black leading-none mt-0.5">
                  {stats?.average ? `${formatGlucose(stats.average)} ${formatUnitLabel()}` : '—'}
                </div>
              </div>
              <div className="text-xs font-semibold text-gluco-black/70">Optimal</div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => navigate('/monitor')}
              className="w-full py-2.5 bg-gluco-lime text-gluco-black rounded-2xl border-2 border-gluco-black font-display text-sm uppercase tracking-wider hover:bg-gluco-lime-light transition-colors flex items-center justify-center gap-1.5"
            >
              <Plus className="w-4 h-4 stroke-[2.8]" />
              <span>Manual Monitor</span>
            </button>
            <button
              onClick={() => navigate('/log')}
              className="w-full py-2.5 bg-white text-gluco-black rounded-2xl border-2 border-gluco-black font-display text-sm uppercase tracking-wider hover:bg-zinc-50 transition-colors flex items-center justify-center gap-1.5"
            >
              <Plus className="w-4 h-4 stroke-[2.8]" />
              <span>Log Meal</span>
            </button>
          </div>
        </div>
      </div>

      {/* Bottom Quick Navigation Cards (Desktop/Tablet) */}
      <div className="hidden md:grid grid-cols-2 gap-4">
        <div
          onClick={() => navigate('/alerts')}
          className="bg-gluco-pink rounded-3xl p-5 border-2 border-gluco-black cursor-pointer hover:opacity-95 transition-opacity text-gluco-black flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-extrabold text-[11px] uppercase tracking-wider">LATEST ALERT</span>
              <AlertTriangle className="w-4 h-4" />
            </div>
            <h3 className="font-display text-2xl uppercase leading-tight">
              {dashboardData?.recent_alerts?.[0]?.title || 'No Active Alerts'}
            </h3>
            <p className="text-xs font-semibold mt-1 opacity-90">
              {dashboardData?.recent_alerts?.[0]?.message || 'Add readings in Glucose Monitor to track alerts.'}
            </p>
          </div>
          <div className="flex items-center justify-between mt-4 pt-2 border-t border-gluco-black/20 text-xs font-bold">
            <span>{dashboardData?.recent_alerts?.[0]?.timestamp || 'Up to date'}</span>
            <div className="w-7 h-7 rounded-full bg-white border-2 border-gluco-black flex items-center justify-center">
              <ArrowRight className="w-3.5 h-3.5 stroke-[2.5]" />
            </div>
          </div>
        </div>

        <div
          onClick={() => navigate('/insights')}
          className="bg-[#FAF8F2] rounded-3xl p-5 border-2 border-gluco-black cursor-pointer hover:bg-white transition-colors flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-extrabold text-[11px] uppercase tracking-wider text-gluco-black/60">TOP INSIGHT</span>
              <Lightbulb className="w-4 h-4" />
            </div>
            <h3 className="font-display text-2xl uppercase leading-tight text-gluco-black">
              {dashboardData?.recent_insights?.[0]?.title || 'No Insights Yet'}
            </h3>
            <p className="text-xs font-medium text-gluco-black/70 mt-1">
              {dashboardData?.recent_insights?.[0]?.description || 'Add glucose readings to generate Trends, Patterns, and Lifestyle insights.'}
            </p>
          </div>
          <div className="flex items-center justify-between mt-4 pt-2 border-t border-gluco-black/15 text-xs font-bold text-gluco-black/70">
            <span>{dashboardData?.recent_insights?.length ? `${dashboardData.recent_insights.length} Insights` : 'Waiting for data'}</span>
            <div className="w-7 h-7 rounded-full bg-gluco-lime border-2 border-gluco-black flex items-center justify-center">
              <ArrowRight className="w-3.5 h-3.5 stroke-[2.5]" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
