import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import {
  Upload,
  Play,
  RotateCcw,
  TrendingUp,
  AlertTriangle,
  Clock,
  Trash2,
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
  ReferenceArea,
} from 'recharts';
import { API_BASE_URL } from '../api/client';
import { glucoseApi, predictionApi } from '../api/services';
import { useGluco } from '../store/GlucoContext';
import {
  UnifiedPredictionResponse,
  UnifiedPredictionPoint,
} from '../types';

const DISCLAIMER_TEXT =
  'These predictions are experimental estimates for educational purposes. They are not medical advice and must not be used to make insulin, medication, or treatment decisions.';

type DurationHours = 1 | 2;

const validateSlotValue = (raw: string): { valid: boolean; num: number | null; error: string | null } => {
  const trimmed = raw.trim();
  if (!trimmed) {
    return { valid: false, num: null, error: null };
  }
  const num = Number(trimmed);
  if (!Number.isFinite(num)) {
    return { valid: false, num: null, error: 'Invalid number' };
  }
  if (num <= 0) {
    return { valid: false, num: null, error: 'Must be > 0' };
  }
  if (num < 20 || num > 600) {
    return { valid: false, num: null, error: 'Must be 20–600 mg/dL' };
  }
  return { valid: true, num, error: null };
};

const formatLocalDateTime = (iso: string) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

export const GlucoseMonitorPage: React.FC = () => {
  const { refreshDashboard } = useGluco();
  // Duration selection: 1 Hour (12 slots) or 2 Hours (24 slots)
  const [durationHours, setDurationHours] = useState<DurationHours>(1);
  const totalSlots = durationHours === 1 ? 12 : 24;
  const minRequired = durationHours === 1 ? 4 : 8;

  // Dynamic input array of strings, always length = totalSlots (oldest -> Current)
  const [slotValues, setSlotValues] = useState<string[]>(() => Array(12).fill(''));

  // File upload state (CSV / PDF)
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  // 60-minute prediction + sequential 2s animation state
  const [predicting, setPredicting] = useState(false);
  const [predictionError, setPredictionError] = useState<string | null>(null);
  const [predictionResult, setPredictionResult] = useState<UnifiedPredictionResponse | null>(null);
  const [visibleForecastCount, setVisibleForecastCount] = useState<number>(0);
  const [reducedMotion, setReducedMotion] = useState<boolean>(false);
  const animTimersRef = useRef<number[]>([]);

  const clearAnimTimers = useCallback(() => {
    animTimersRef.current.forEach((id) => window.clearTimeout(id));
    animTimersRef.current = [];
  }, []);

  useEffect(() => {
    return () => clearAnimTimers();
  }, [clearAnimTimers]);

  // Switch between 1 Hour (12) and 2 Hours (24), preserving tail values aligned to Current
  const handleDurationChange = (nextHours: DurationHours) => {
    if (nextHours === durationHours) return;
    const nextLen = nextHours === 1 ? 12 : 24;
    setSlotValues((prev) => {
      if (nextLen > prev.length) {
        return [...Array(nextLen - prev.length).fill(''), ...prev];
      }
      return prev.slice(prev.length - nextLen);
    });
    setDurationHours(nextHours);
    setPredictionResult(null);
    setPredictionError(null);
    clearAnimTimers();
    setVisibleForecastCount(0);
  };

  // Build slot metadata (Reading 01..N, relative timestamp -55 min..Current or -115 min..Current)
  const slots = useMemo(() => {
    return slotValues.map((raw, idx) => {
      const offsetMins = -(totalSlots - 1 - idx) * 5;
      const isCurrent = idx === totalSlots - 1;
      const timeLabel = isCurrent ? 'Current' : `${offsetMins} min`;
      const axisLabel = isCurrent ? 'Now' : `${offsetMins}m`;
      const validation = validateSlotValue(raw);
      return {
        index: idx,
        readingNumber: String(idx + 1).padStart(2, '0'),
        offsetMins,
        timeLabel,
        axisLabel,
        isCurrent,
        raw,
        ...validation,
      };
    });
  }, [slotValues, totalSlots]);

  const completedCount = slots.filter((s) => s.valid).length;
  const invalidSlots = slots.filter((s) => s.error !== null);
  const isSequenceReady =
    completedCount >= minRequired && completedCount <= totalSlots && invalidSlots.length === 0;

  // Live Glucose Input Graph data (never plots empty slots, never interpolates missing values)
  const liveGraphData = useMemo(() => {
    return slots.map((s) => ({
      axisLabel: s.axisLabel,
      timeLabel: s.timeLabel,
      readingLabel: `Reading ${s.readingNumber}`,
      glucose: s.valid ? s.num : null,
      isUnusual: s.valid && s.num !== null && (s.num < 70 || s.num > 180),
    }));
  }, [slots]);

  const handleSlotChange = (idx: number, val: string) => {
    setSlotValues((prev) => prev.map((item, i) => (i === idx ? val : item)));
  };

  const handleClearAll = () => {
    setSlotValues(Array(totalSlots).fill(''));
    setUploadStatus(null);
    setUploadError(null);
    setPredictionResult(null);
    setPredictionError(null);
    clearAnimTimers();
    setVisibleForecastCount(0);
  };

  // Map timestamped or sequential uploaded readings onto the 5-minute slots without fabricating missing slots
  const populateFromParsedReadings = (items: Array<{ timestamp?: string; value: number }>) => {
    if (items.length === 0) {
      setUploadError('No valid glucose readings found in the uploaded file.');
      return;
    }

    const validItems = items.filter(
      (it) => Number.isFinite(it.value) && it.value >= 20 && it.value <= 600
    );
    if (validItems.length === 0) {
      setUploadError('Uploaded readings fell outside the valid 20–600 mg/dL range.');
      return;
    }

    // If timestamps exist on all items, map relative to the latest timestamp in 5-min buckets
    const hasTimestamps = validItems.every((it) => it.timestamp && !Number.isNaN(new Date(it.timestamp).getTime()));
    const nextSlots = Array(totalSlots).fill('');
    let mappedCount = 0;

    if (hasTimestamps) {
      const sorted = [...validItems].sort(
        (a, b) => new Date(a.timestamp!).getTime() - new Date(b.timestamp!).getTime()
      );
      const latestMs = new Date(sorted[sorted.length - 1].timestamp!).getTime();

      for (const item of sorted) {
        const diffMins = Math.round((new Date(item.timestamp!).getTime() - latestMs) / 60000);
        const bucketIdx = totalSlots - 1 + Math.round(diffMins / 5);
        if (bucketIdx >= 0 && bucketIdx < totalSlots) {
          nextSlots[bucketIdx] = String(item.value);
        }
      }
      mappedCount = nextSlots.filter((v) => v !== '').length;
    } else {
      // Sequential values aligned to the most recent readings
      const tail = validItems.slice(-totalSlots);
      const startIdx = totalSlots - tail.length;
      tail.forEach((it, i) => {
        nextSlots[startIdx + i] = String(it.value);
      });
      mappedCount = tail.length;
    }

    setSlotValues(nextSlots);
    setUploadStatus(`Populated ${mappedCount} of ${totalSlots} 5-minute slots from uploaded file.`);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadError(null);
    setUploadStatus(null);
    setIsUploading(true);

    try {
      const lowerName = file.name.toLowerCase();
      if (lowerName.endsWith('.csv')) {
        const text = await file.text();
        const lines = text
          .split(/\r?\n/)
          .map((l) => l.trim())
          .filter(Boolean);
        const parsed: Array<{ timestamp?: string; value: number }> = [];

        for (const line of lines) {
          const parts = line.split(',').map((p) => p.trim());
          if (parts.length === 1) {
            const num = Number(parts[0]);
            if (Number.isFinite(num) && num > 0) {
              parsed.push({ value: num });
            }
          } else {
            // Find numeric glucose column & optional timestamp column
            let foundVal: number | null = null;
            let foundTs: string | undefined;
            for (const part of parts) {
              const num = Number(part);
              if (Number.isFinite(num) && num >= 20 && num <= 600 && foundVal === null) {
                foundVal = num;
              } else if (!Number.isNaN(new Date(part).getTime())) {
                foundTs = new Date(part).toISOString();
              }
            }
            if (foundVal !== null) {
              parsed.push({ timestamp: foundTs, value: foundVal });
            }
          }
        }
        populateFromParsedReadings(parsed);
      } else if (lowerName.endsWith('.pdf')) {
        const res = await glucoseApi.importPdf(file);
        if (res.status === 'preview' && res.readings.length > 0) {
          populateFromParsedReadings(
            res.readings.map((r) => ({ timestamp: r.timestamp, value: r.value }))
          );
        } else {
          setUploadError(res.message || 'Could not extract readings from PDF.');
        }
      } else {
        setUploadError('Unsupported file type. Please upload a .csv or .pdf file.');
      }
    } catch (err: any) {
      setUploadError(err?.message || 'Failed to parse uploaded file.');
    } finally {
      setIsUploading(false);
      e.target.value = '';
    }
  };

  const startSequentialAnimation = useCallback(
    (totalPoints: number, immediate: boolean) => {
      clearAnimTimers();
      if (totalPoints <= 0) {
        setVisibleForecastCount(0);
        return;
      }
      if (immediate) {
        setVisibleForecastCount(totalPoints);
        return;
      }
      setVisibleForecastCount(1);
      for (let step = 2; step <= totalPoints; step++) {
        const timerId = window.setTimeout(() => {
          setVisibleForecastCount(step);
        }, (step - 1) * 2000);
        animTimersRef.current.push(timerId);
      }
    },
    [clearAnimTimers]
  );

  const getActiveForecastInfo = (res: UnifiedPredictionResponse | null) => {
    if (!res) return null;
    for (const [modelKey, branch] of Object.entries(res.models || {})) {
      if (branch.status === 'available' && branch.predictions.length > 0) {
        return { modelKey, branch };
      }
    }
    return null;
  };

  const handlePredict = async () => {
    if (!isSequenceReady) return;
    const validSlots = slots.filter((s) => s.valid && s.num !== null);
    const history = validSlots.map((s) => s.num!);
    setPredicting(true);
    setPredictionError(null);
    clearAnimTimers();
    setVisibleForecastCount(0);

    try {
      const nowMs = Date.now();
      await glucoseApi.bulkAddReadings(
        validSlots.map((s) => ({
          value: s.num!,
          unit: 'mg/dL',
          timestamp: new Date(nowMs - s.offsetMins * 60000).toISOString(),
          source: 'manual',
          allow_duplicate: true,
        }))
      );

      const res = await predictionApi.postPredictions({
        horizon_minutes: durationHours === 2 ? 120 : 60,
        history,
        duration_hours: durationHours,
      });
      setPredictionResult(res);
      await refreshDashboard();
      const active = getActiveForecastInfo(res);
      if (active) {
        startSequentialAnimation(active.branch.predictions.length, reducedMotion);
      }
    } catch (err: any) {
      const msg = err?.message || 'Failed to generate prediction.';
      if (msg.toLowerCase().includes('failed to fetch') || msg.toLowerCase().includes('networkerror')) {
        setPredictionError(
          `Failed to fetch from backend API (${API_BASE_URL}). Ensure the backend server is running and VITE_API_URL is configured.`
        );
      } else {
        setPredictionError(msg);
      }
    } finally {
      setPredicting(false);
    }
  };

  const activeForecast = getActiveForecastInfo(predictionResult);
  const forecastPoints: UnifiedPredictionPoint[] = activeForecast?.branch.predictions || [];
  const visibleForecastPoints = forecastPoints.slice(0, visibleForecastCount);

  const combinedChartData = [
    ...slots.map((s) => ({
      label: s.axisLabel,
      historical: s.valid ? s.num : null,
      forecast: s.isCurrent && s.valid ? s.num : null,
    })),
    ...visibleForecastPoints.map((pt) => ({
      label: `+${pt.minutes}m`,
      historical: null,
      forecast: pt.value,
    })),
  ];

  const renderLiveDot = (props: any) => {
    const { cx, cy, payload } = props;
    if (cx == null || cy == null || payload.glucose == null) return null;
    return (
      <circle
        key={`dot-${payload.axisLabel}`}
        cx={cx}
        cy={cy}
        r={payload.isUnusual ? 5.5 : 4}
        fill={payload.isUnusual ? '#FF6B8B' : '#2B59FF'}
        stroke="#0F0F11"
        strokeWidth={1.8}
      />
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
            GLUCOSE MONITOR
          </h1>
          <p className="text-sm font-medium text-gluco-black/75 mt-1">
            Dynamic historical CGM sequence input (5-minute intervals) with automatic live graphing and 60-minute forecasting.
          </p>
        </div>

        <button
          type="button"
          disabled={!isSequenceReady || predicting}
          onClick={handlePredict}
          className={`px-5 py-3 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider flex items-center justify-center gap-2 transition-colors self-start sm:self-auto ${
            isSequenceReady && !predicting
              ? 'bg-gluco-lime text-gluco-black hover:bg-gluco-lime-light'
              : 'bg-gluco-gray text-gluco-black/45 cursor-not-allowed'
          }`}
        >
          <TrendingUp className="w-5 h-5 stroke-[2.5]" />
          <span>{predicting ? 'Predicting...' : 'Predict Next 60 Minutes'}</span>
        </button>
      </div>

      {/* SECTION 1 & 2: Historical Glucose Readings + Live Glucose Input Graph */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* Historical Glucose Readings */}
        <div className="xl:col-span-7 bg-[#FAF8F2] rounded-3xl p-5 sm:p-6 border-2 border-gluco-black space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl uppercase text-gluco-black">
                Historical Glucose Readings
              </h2>
              <p className="text-xs font-medium text-gluco-black/65">
                5-minute intervals ending at Current ({durationHours === 1 ? '60' : '120'} minutes total).
              </p>
            </div>

            {/* Duration Selector */}
            <div className="grid grid-cols-2 bg-white p-1 rounded-2xl border-2 border-gluco-black w-full sm:w-56">
              {([1, 2] as const).map((hrs) => (
                <button
                  key={hrs}
                  type="button"
                  onClick={() => handleDurationChange(hrs)}
                  className={`py-1.5 px-3 rounded-xl text-xs font-bold transition-colors ${
                    durationHours === hrs ? 'bg-gluco-black text-white' : 'text-gluco-black hover:bg-black/5'
                  }`}
                >
                  {hrs} {hrs === 1 ? 'Hour' : 'Hours'}
                </button>
              ))}
            </div>
          </div>

          {/* Completion Counter & CSV/PDF Upload Bar */}
          <div className="flex flex-wrap items-center justify-between gap-2 bg-white rounded-2xl p-3 border-2 border-gluco-black">
            <div className="flex items-center gap-2">
              <span
                className={`px-3 py-1 rounded-xl border border-gluco-black text-xs font-extrabold ${
                  isSequenceReady ? 'bg-gluco-lime text-gluco-black' : 'bg-gluco-yellow text-gluco-black'
                }`}
              >
                {completedCount}/{totalSlots} readings entered (min {minRequired})
              </span>
              {invalidSlots.length > 0 && (
                <span className="text-xs font-bold text-gluco-pink">
                  {invalidSlots.length} invalid
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <label className="px-3 py-1.5 bg-gluco-blue text-white rounded-xl border-2 border-gluco-black text-xs font-bold cursor-pointer flex items-center gap-1.5 hover:opacity-95">
                <Upload className="w-3.5 h-3.5" />
                <span>{isUploading ? 'Parsing...' : 'Upload CSV / PDF'}</span>
                <input
                  type="file"
                  accept=".csv,.pdf,text/csv,application/pdf"
                  onChange={handleFileUpload}
                  className="hidden"
                />
              </label>

              <button
                type="button"
                onClick={handleClearAll}
                className="p-1.5 bg-white hover:bg-gluco-pink-light rounded-xl border-2 border-gluco-black text-gluco-black"
                title="Clear all inputs"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>

          {uploadError && (
            <div className="p-3 rounded-xl bg-gluco-pink-light border-2 border-gluco-black text-xs font-bold text-gluco-black">
              {uploadError}
            </div>
          )}

          {uploadStatus && (
            <div className="p-3 rounded-xl bg-gluco-lime border-2 border-gluco-black text-xs font-bold text-gluco-black">
              {uploadStatus}
            </div>
          )}

          {/* Dynamic 12 or 24 Compact Reading Rows */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-h-[430px] overflow-y-auto pr-1">
            {slots.map((slot) => (
              <div
                key={slot.readingNumber}
                className={`rounded-2xl px-3 py-2 border-2 border-gluco-black flex items-center justify-between gap-2 ${
                  slot.isCurrent ? 'bg-gluco-lime/40' : 'bg-white'
                }`}
              >
                <div className="min-w-0">
                  <div className="text-xs font-extrabold text-gluco-black">
                    Reading {slot.readingNumber}
                  </div>
                  <div
                    className={`text-[11px] font-bold ${
                      slot.isCurrent ? 'text-gluco-blue uppercase' : 'text-gluco-black/60'
                    }`}
                  >
                    {slot.timeLabel}
                  </div>
                </div>

                <div className="flex flex-col items-end">
                  <div className="flex items-center gap-1">
                    <input
                      type="number"
                      step="0.1"
                      min="20"
                      max="600"
                      value={slot.raw}
                      onChange={(e) => handleSlotChange(slot.index, e.target.value)}
                      placeholder="mg/dL"
                      aria-label={`Reading ${slot.readingNumber} (${slot.timeLabel})`}
                      className={`w-24 px-2.5 py-1.5 rounded-xl border-2 text-xs font-bold text-right focus:outline-none ${
                        slot.error
                          ? 'border-gluco-pink bg-gluco-pink-light'
                          : 'border-gluco-black bg-[#FAF8F2]'
                      }`}
                    />
                    <span className="text-[10px] font-bold text-gluco-black/60">mg/dL</span>
                  </div>
                  {slot.error && (
                    <span className="text-[10px] font-bold text-gluco-pink mt-0.5">{slot.error}</span>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Validation Summary */}
          {!isSequenceReady && (
            <div className="p-3 rounded-2xl bg-gluco-yellow border-2 border-gluco-black text-xs font-bold text-gluco-black flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                {invalidSlots.length > 0 ? (
                  <span>Fix invalid readings before predicting (must be 20–600 mg/dL, non-zero).</span>
                ) : (
                  <span>
                    Enter at least {minRequired} readings for {durationHours} {durationHours === 1 ? 'hour' : 'hours'} ({minRequired - completedCount} more needed).
                  </span>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Live Glucose Input Graph */}
        <div className="xl:col-span-5 bg-[#FAF8F2] rounded-3xl p-5 sm:p-6 border-2 border-gluco-black space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-2xl uppercase text-gluco-black">
                Live Glucose Input Graph
              </h2>
              <p className="text-xs font-medium text-gluco-black/65">
                Updates automatically as you type. Empty fields are omitted.
              </p>
            </div>
            <span className="px-2.5 py-0.5 bg-white border border-gluco-black rounded-lg text-[11px] font-bold">
              mg/dL
            </span>
          </div>

          {completedCount === 0 ? (
            <div className="h-72 bg-white rounded-2xl border-2 border-gluco-black flex flex-col items-center justify-center text-center p-6">
              <p className="font-display text-xl uppercase text-gluco-black">Awaiting Readings</p>
              <p className="text-xs font-medium text-gluco-black/65 mt-1">
                Start typing values in the {totalSlots} slots or upload a CSV/PDF to plot your live curve.
              </p>
            </div>
          ) : (
            <div className="h-72 w-full bg-white rounded-2xl border-2 border-gluco-black p-3">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={liveGraphData} margin={{ top: 10, right: 14, left: -16, bottom: 0 }}>
                  <ReferenceArea y1={70} y2={180} fill="#C8F828" fillOpacity={0.18} />
                  <ReferenceLine y={180} stroke="#FF6B8B" strokeDasharray="3 3" />
                  <ReferenceLine y={70} stroke="#2B59FF" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="axisLabel"
                    axisLine={{ stroke: '#0F0F11', strokeWidth: 1.5 }}
                    tickLine={false}
                    tick={{ fontSize: 10, fontWeight: 700, fill: '#0F0F11' }}
                  />
                  <YAxis
                    domain={[40, 320]}
                    axisLine={{ stroke: '#0F0F11', strokeWidth: 1.5 }}
                    tickLine={false}
                    tick={{ fontSize: 11, fontWeight: 700, fill: '#0F0F11' }}
                  />
                  <Tooltip
                    formatter={(val: any) => [`${val} mg/dL`, 'Entered Glucose']}
                    labelFormatter={(_, items) => {
                      const p = items?.[0]?.payload;
                      return p ? `${p.readingLabel} (${p.timeLabel})` : '';
                    }}
                    contentStyle={{
                      backgroundColor: '#FAF8F2',
                      borderRadius: 12,
                      border: '2px solid #0F0F11',
                      fontWeight: 700,
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="glucose"
                    stroke="#0F0F11"
                    strokeWidth={2.5}
                    dot={renderLiveDot}
                    connectNulls={true}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          <button
            type="button"
            disabled={!isSequenceReady || predicting}
            onClick={handlePredict}
            className={`w-full py-3 rounded-2xl border-2 border-gluco-black font-display text-lg uppercase tracking-wider flex items-center justify-center gap-2 transition-colors ${
              isSequenceReady && !predicting
                ? 'bg-gluco-black text-white hover:bg-zinc-800'
                : 'bg-gluco-gray text-gluco-black/45 cursor-not-allowed'
            }`}
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{predicting ? 'Running Forecast...' : `Predict Next 60 Minutes (${completedCount}/${totalSlots})`}</span>
          </button>
        </div>
      </div>

      {/* SECTION 3: 60-Minute Prediction Output & 2s Sequential Graph */}
      {(predictionResult || predictionError) && (
        <div className="bg-[#FAF8F2] rounded-3xl p-5 sm:p-6 border-2 border-gluco-black space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl uppercase text-gluco-black">
                60-Minute Prediction Output
              </h2>
              <p className="text-xs font-medium text-gluco-black/65">
                Sequential 2-second forecast reveal based on your validated diabetes-type routing.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <label className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white rounded-xl border-2 border-gluco-black text-xs font-bold cursor-pointer">
                <input
                  type="checkbox"
                  checked={reducedMotion}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    setReducedMotion(checked);
                    if (checked && forecastPoints.length > 0) {
                      clearAnimTimers();
                      setVisibleForecastCount(forecastPoints.length);
                    }
                  }}
                  className="accent-gluco-black"
                />
                <span>Show All Immediately</span>
              </label>

              {forecastPoints.length > 0 && (
                <button
                  type="button"
                  onClick={() => startSequentialAnimation(forecastPoints.length, false)}
                  className="px-3 py-1.5 bg-white hover:bg-gluco-lime rounded-xl border-2 border-gluco-black text-xs font-bold flex items-center gap-1.5"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>Replay Forecast Animation</span>
                </button>
              )}
            </div>
          </div>

          {predictionError && (
            <div className="p-3 rounded-xl bg-gluco-pink-light border-2 border-gluco-black text-xs font-bold text-gluco-black">
              {predictionError}
            </div>
          )}

          {predictionResult && (
            <>
              <div className="bg-white rounded-2xl p-4 border-2 border-gluco-black flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="space-y-1">
                  <div className="font-extrabold uppercase">
                    Diabetes Type: {predictionResult.diabetes_type.replace('_', ' ')} • Status:{' '}
                    <span className="text-gluco-blue">{predictionResult.prediction_status}</span>
                  </div>
                  <div className="text-gluco-black/70 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5" />
                    <span>Generated: {formatLocalDateTime(predictionResult.generated_at)}</span>
                    <span>• Horizon: {predictionResult.prediction_horizon_minutes} min</span>
                    {activeForecast && <span>• Model: {activeForecast.modelKey}</span>}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  {Object.entries(predictionResult.models || {}).map(([name, branch]) => (
                    <span
                      key={name}
                      className={`px-2.5 py-1 rounded-lg border border-gluco-black font-bold uppercase text-[10px] ${
                        branch.status === 'available' ? 'bg-gluco-lime' : 'bg-gluco-gray'
                      }`}
                      title={branch.reason || ''}
                    >
                      {name}: {branch.status}
                    </span>
                  ))}
                </div>
              </div>

              {!activeForecast && (
                <div className="p-4 rounded-2xl bg-gluco-yellow border-2 border-gluco-black text-xs font-bold text-gluco-black space-y-1">
                  <p>Prediction unavailable for the current sequence / diabetes-type model:</p>
                  {predictionResult.ensemble?.reason && <p>• {predictionResult.ensemble.reason}</p>}
                  {Object.entries(predictionResult.models || {}).map(
                    ([name, branch]) =>
                      branch.reason && (
                        <p key={name}>
                          • {name.toUpperCase()}: {branch.reason}
                        </p>
                      )
                  )}
                </div>
              )}

              {forecastPoints.length > 0 && (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {forecastPoints.map((pt) => (
                      <div
                        key={pt.minutes}
                        className="bg-white rounded-2xl p-4 border-2 border-gluco-black text-center"
                      >
                        <div className="text-[11px] font-extrabold uppercase text-gluco-black/65">
                          {pt.minutes}-minute predicted glucose
                        </div>
                        <div className="text-3xl font-display text-gluco-black mt-1">
                          {pt.value} <span className="text-sm font-body font-bold">mg/dL</span>
                        </div>
                        {pt.lower != null && pt.upper != null && (
                          <div className="text-[11px] font-semibold text-gluco-black/60 mt-1">
                            Range: {pt.lower}–{pt.upper}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="bg-white rounded-2xl border-2 border-gluco-black p-4 space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold">
                      <span>
                        Showing {visibleForecastPoints.length} of {forecastPoints.length} forecast points
                      </span>
                      <span className="text-gluco-blue">
                        Solid: Entered History • Dashed: 60m Forecast
                      </span>
                    </div>

                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={combinedChartData} margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
                          <ReferenceArea y1={70} y2={180} fill="#C8F828" fillOpacity={0.15} />
                          <ReferenceLine x="Now" stroke="#0F0F11" strokeDasharray="4 4" label="Now" />
                          <XAxis
                            dataKey="label"
                            axisLine={{ stroke: '#0F0F11', strokeWidth: 1.5 }}
                            tickLine={false}
                            tick={{ fontSize: 10, fontWeight: 700, fill: '#0F0F11' }}
                          />
                          <YAxis
                            domain={[40, 320]}
                            axisLine={{ stroke: '#0F0F11', strokeWidth: 1.5 }}
                            tickLine={false}
                            tick={{ fontSize: 11, fontWeight: 700, fill: '#0F0F11' }}
                          />
                          <Tooltip
                            formatter={(val: any, name: any) => [
                              `${val} mg/dL`,
                              name === 'forecast' ? 'Predicted Glucose' : 'Historical Glucose',
                            ]}
                            contentStyle={{
                              backgroundColor: '#FAF8F2',
                              borderRadius: 12,
                              border: '2px solid #0F0F11',
                              fontWeight: 700,
                            }}
                          />
                          <Line
                            type="monotone"
                            dataKey="historical"
                            stroke="#0F0F11"
                            strokeWidth={2.5}
                            dot={{ r: 3.5, fill: '#0F0F11' }}
                            connectNulls={true}
                            isAnimationActive={false}
                          />
                          <Line
                            type="monotone"
                            dataKey="forecast"
                            stroke="#2B59FF"
                            strokeWidth={3}
                            strokeDasharray="6 4"
                            dot={{ r: 6, fill: '#C8F828', stroke: '#0F0F11', strokeWidth: 2 }}
                            connectNulls={true}
                            isAnimationActive={false}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </>
              )}

              <div className="p-3.5 rounded-2xl bg-gluco-blue-soft/60 border-2 border-gluco-black text-xs font-semibold text-gluco-black">
                {DISCLAIMER_TEXT}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
