import { apiClient } from './client';
import {
  User, Profile, Device, GlucoseReading, GlucoseCurrent,
  ForecastResponse, Alert, Insight, Meal, Activity, Note,
  CoachMessage, EducationArticle, UserSettings, DashboardData, TodayStats,
  UnifiedPredictionResponse, PdfImportPreview
} from '../types';

export const authApi = {
  login: (credentials: { email: string; password: string }) =>
    apiClient.post<{ access_token: string; refresh_token: string; user: any }>('/api/auth/login', credentials),
  register: (data: { email: string; password: string; full_name?: string; diabetes_type?: string }) =>
    apiClient.post<{ access_token: string; refresh_token: string; user: any }>('/api/auth/register', data),
  getMe: () => apiClient.get<User>('/api/auth/me'),
  logout: () => apiClient.post<{ message: string }>('/api/auth/logout'),
};

export const dashboardApi = {
  getDashboard: () => apiClient.get<DashboardData>('/api/dashboard'),
};

export const glucoseApi = {
  getCurrent: () => apiClient.get<GlucoseCurrent>('/api/glucose/current'),
  getHistory: (hours = 24) => apiClient.get<GlucoseReading[]>(`/api/glucose/history?hours=${hours}`),
  getHistoryByRange: (range: 'today' | '7d' | '30d' | 'all') =>
    apiClient.get<GlucoseReading[]>(`/api/glucose/history?range=${range}`),
  addReading: (reading: {
    value: number;
    unit?: string;
    trend?: string;
    timestamp?: string;
    source?: string;
    notes?: string;
    context?: string;
    allow_duplicate?: boolean;
  }) => apiClient.post<GlucoseReading>('/api/glucose/readings', reading),
  bulkAddReadings: (
    readings: Array<{
      value: number;
      unit?: string;
      timestamp?: string;
      source?: string;
      notes?: string;
      context?: string;
      allow_duplicate?: boolean;
    }>
  ) => apiClient.post<GlucoseReading[]>('/api/glucose/readings/bulk', { readings }),
  updateReading: (
    id: number,
    data: { value?: number; timestamp?: string; notes?: string; context?: string }
  ) => apiClient.patch<GlucoseReading>(`/api/glucose/readings/${id}`, data),
  deleteReading: (id: number) => apiClient.del<void>(`/api/glucose/readings/${id}`),
  importPdf: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return apiClient.postForm<PdfImportPreview>('/api/glucose/import-pdf', fd);
  },
  getStats: (hours = 24) => apiClient.get<TodayStats>(`/api/glucose/stats?hours=${hours}`),
};

export const forecastApi = {
  getForecast: (minutes = 60) => apiClient.get<ForecastResponse>(`/api/forecast?minutes=${minutes}`),
  postForecast: (horizon_minutes = 60) => apiClient.post<ForecastResponse>('/api/forecast', { horizon_minutes }),
};

export const predictionApi = {
  getPredictions: (minutes = 60) =>
    apiClient.get<UnifiedPredictionResponse>(`/api/predictions?minutes=${minutes}`),
  postPredictions: (payload: { horizon_minutes: number; history?: number[]; duration_hours?: number }) =>
    apiClient.post<UnifiedPredictionResponse>('/api/predictions', payload),
  getAvailability: () => apiClient.get<any>('/api/predictions/availability'),
  getHistory: (limit = 20) => apiClient.get<any[]>(`/api/predictions/history?limit=${limit}`),
};

export const alertsApi = {
  getAlerts: (type?: string) => apiClient.get<Alert[]>(`/api/alerts${type && type !== 'all' ? `?type=${type}` : ''}`),
  getUnread: () => apiClient.get<Alert[]>('/api/alerts/unread'),
  markAsRead: (id: number) => apiClient.patch<Alert>(`/api/alerts/${id}/read`, {}),
  evaluate: () => apiClient.post<Alert[]>('/api/alerts/evaluate'),
};

export const insightsApi = {
  getInsights: (category?: string) =>
    apiClient.get<Insight[]>(`/api/insights${category && category !== 'all' ? `?category=${category}` : ''}`),
};

export const logsApi = {
  getMeals: () => apiClient.get<Meal[]>('/api/logs/meals'),
  createMeal: (meal: { name: string; portion?: string; carbohydrates?: number; calories?: number; notes?: string }) =>
    apiClient.post<Meal>('/api/logs/meals', meal),
  getActivities: () => apiClient.get<Activity[]>('/api/logs/activities'),
  createActivity: (act: { type: string; duration_minutes: number; intensity?: string; calories_burned?: number }) =>
    apiClient.post<Activity>('/api/logs/activities', act),
  getNotes: () => apiClient.get<Note[]>('/api/logs/notes'),
  createNote: (note: { content: string; tags?: string }) =>
    apiClient.post<Note>('/api/logs/notes', note),
};

export const devicesApi = {
  getDevices: () => apiClient.get<Device[]>('/api/devices'),
  connect: (data: { provider: string; device_name?: string }) =>
    apiClient.post<Device>('/api/devices/connect', data),
  disconnect: (deviceId: number) =>
    apiClient.post<Device>(`/api/devices/disconnect/${deviceId}`),
};

export const coachApi = {
  sendMessage: (message: string) =>
    apiClient.post<{ message: string; suggestions: string[]; disclaimer: string }>('/api/coach/message', { message }),
  getHistory: () => apiClient.get<CoachMessage[]>('/api/coach/history'),
};

export const educationApi = {
  getArticles: (category?: string) =>
    apiClient.get<EducationArticle[]>(`/api/education${category && category !== 'all' ? `?category=${category}` : ''}`),
  getArticleById: (id: number) => apiClient.get<EducationArticle>(`/api/education/${id}`),
};

export const userApi = {
  getProfile: () => apiClient.get<Profile>('/api/users/me'),
  updateProfile: (profile: Partial<Profile>) => apiClient.patch<Profile>('/api/users/me', profile),
  getDiabetesType: () =>
    apiClient.get<{ diabetes_type: 'type_1' | 'type_2' | 'other' | 'unknown' }>('/api/users/me/diabetes-type'),
  updateDiabetesType: (diabetes_type: 'type_1' | 'type_2' | 'other' | 'unknown') =>
    apiClient.put<{ diabetes_type: 'type_1' | 'type_2' | 'other' | 'unknown' }>('/api/users/me/diabetes-type', {
      diabetes_type,
    }),
};

export const settingsApi = {
  getSettings: () => apiClient.get<UserSettings>('/api/settings'),
  updateSettings: (settings: Partial<UserSettings>) => apiClient.patch<UserSettings>('/api/settings', settings),
};
