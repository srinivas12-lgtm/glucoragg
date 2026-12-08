export type GlucoseUnit = 'mg/dL' | 'mmol/L';

export type GlucoseTrend = 'rising_fast' | 'rising' | 'stable' | 'falling' | 'falling_fast';

export type GlucoseStatus = 'in_range' | 'high' | 'low';

export interface User {
  id: number;
  email: string;
  full_name?: string;
  name?: string;
}

export interface Profile {
  id: number;
  user_id: number;
  name: string;
  age: number;
  weight: number;
  height: number;
  diabetes_type: string;
  timezone: string;
  bio: string;
  avatar_type: string;
}

export interface Device {
  id: number;
  provider: string;
  device_name: string;
  serial_number?: string;
  is_connected: boolean;
  battery_level: number;
  last_sync_at?: string;
}

export type GlucoseContextTag = 'fasting' | 'before_meal' | 'after_meal' | 'bedtime' | 'other';

export interface GlucoseReading {
  id: number;
  value: number; // in mg/dL
  unit: string;
  timestamp: string;
  trend: GlucoseTrend;
  status: GlucoseStatus;
  source: string;
  notes?: string | null;
  context?: GlucoseContextTag | string | null;
}

export interface PdfExtractedReading {
  value: number;
  unit: string;
  source_unit?: string;
  timestamp: string;
  context?: string | null;
  notes?: string | null;
  is_unusual?: boolean;
  is_duplicate?: boolean;
  selected?: boolean;
  raw_line?: string;
}

export interface PdfImportPreview {
  status: 'preview' | 'empty' | 'unreadable' | 'error';
  message: string;
  readings: PdfExtractedReading[];
  ocr_used: boolean;
}

export interface GlucoseCurrent {
  value: number;
  unit: string;
  trend: GlucoseTrend;
  timestamp: string;
  status: GlucoseStatus;
  delta_last_reading: number;
  device_connected: boolean;
  last_reading_minutes_ago: number;
}

export interface PredictionPoint {
  minutes: number;
  value: number;
  lower: number;
  upper: number;
}

export interface ForecastResponse {
  current: number;
  unit: string;
  horizon: number;
  model_type: string;
  confidence_level: number;
  summary: string;
  predictions: PredictionPoint[];
}

export interface Alert {
  id: number;
  type: 'predicted_high' | 'predicted_low' | 'high' | 'low' | 'back_in_range';
  title: string;
  message: string;
  value?: number;
  predicted_value?: number;
  horizon_minutes?: number;
  is_read: boolean;
  timestamp: string;
}

export interface Insight {
  id: number;
  title: string;
  description: string;
  category: 'meal' | 'activity' | 'sleep' | 'daily' | 'trend';
  severity: 'info' | 'warning' | 'success';
  delta_value?: number;
  timestamp: string;
}

export interface Meal {
  id: number;
  name: string;
  portion: string;
  carbohydrates: number;
  calories: number;
  timestamp: string;
  photo_url?: string;
  notes?: string;
}

export interface Activity {
  id: number;
  type: string;
  duration_minutes: number;
  intensity: 'low' | 'medium' | 'high';
  timestamp: string;
  calories_burned: number;
}

export interface Note {
  id: number;
  content: string;
  timestamp: string;
  tags: string;
}

export interface CoachMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  suggestions: string[];
  timestamp: string;
}

export interface EducationArticle {
  id: number;
  title: string;
  slug: string;
  summary: string;
  content?: string;
  category: 'Basics' | 'Nutrition' | 'Lifestyle';
  read_time_minutes: number;
  image_badge: string;
  is_featured: boolean;
}

export interface UserSettings {
  unit: GlucoseUnit;
  forecast_horizon: number;
  target_low: number;
  target_high: number;
  high_alert_threshold: number;
  low_alert_threshold: number;
  sound_and_haptics: boolean;
  theme: 'light' | 'dark' | 'colorful';
  language: string;
}

export interface TodayStats {
  average: number;
  in_range_percentage: number;
  high_percentage: number;
  low_percentage: number;
  readings_count: number;
  min_value: number;
  max_value: number;
  estimated_a1c: number;
}

export interface UnifiedPredictionPoint {
  minutes: number;
  timestamp?: string;
  value: number;
  lower?: number;
  upper?: number;
}

export interface ModelPredictionBranch {
  status: 'available' | 'unavailable';
  reason?: string | null;
  predictions: UnifiedPredictionPoint[];
}

export interface UnifiedPredictionResponse {
  diabetes_type: 'type_1' | 'type_2' | 'other' | 'unknown';
  prediction_status: 'available' | 'partial' | 'unavailable' | 'no_model_assigned';
  unit: string;
  current_glucose?: number | null;
  trend: string;
  models: Record<string, ModelPredictionBranch>;
  ensemble: {
    status: string;
    reason?: string | null;
    predictions: UnifiedPredictionPoint[];
  };
  generated_at: string;
  prediction_horizon_minutes: number;
  disclaimer: string;
  data_validation: Record<string, any>;
}

export interface DashboardData {
  current_glucose: number;
  unit: string;
  trend: GlucoseTrend;
  status: GlucoseStatus;
  last_reading_time: string;
  cgm_status: string;
  character_state: string;
  character_message: string;
  forecast_summary: {
    summary: string;
    horizon: number;
    model_type: string;
  };
  predicted_points: PredictionPoint[];
  today_stats: TodayStats;
  recent_alerts: Alert[];
  recent_insights: Insight[];
  recent_meals: Meal[];
}
