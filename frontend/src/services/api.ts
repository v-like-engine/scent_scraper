/**
 * API service for communicating with the backend
 */
import axios, { AxiosInstance } from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Types
export interface Fragrance {
  id: number;
  name: string;
  brand: string;
  year?: number;
  perfumer?: string;
  gender?: 'male' | 'female' | 'unisex';
  longevity?: number;
  sillage?: number;
  rating?: number;
  votes: number;
  url: string;
  image_url?: string;
  description?: string;
  main_accords: MainAccord[];
  created_at: string;
  updated_at: string;
}

export interface FragranceDetail extends Fragrance {
  notes: NotePyramid;
}

export interface MainAccord {
  name: string;
  intensity: number;
}

export interface NotePyramid {
  top: string[];
  heart: string[];
  base: string[];
}

export interface FragranceWithSimilarity {
  fragrance: Fragrance;
  similarity: number;
}

export interface SearchResponse {
  results: Fragrance[];
  total: number;
  query: string;
}

export interface RecommendationResponse {
  recommendations: FragranceWithSimilarity[];
  total: number;
}

export interface PyramidInput {
  top_notes: string[];
  heart_notes: string[];
  base_notes: string[];
}

export interface UserPreference {
  id: number;
  fragrance_id: number;
  rating: number;
  session_id: string;
  timestamp: string;
}

// API functions

/**
 * Search fragrances by query
 */
export const searchFragrances = async (
  query: string,
  limit: number = 20
): Promise<SearchResponse> => {
  const response = await api.get('/api/search/fragrances', {
    params: { q: query, limit },
  });
  return response.data;
};

/**
 * Get autocomplete suggestions
 */
export const getAutocomplete = async (
  query: string,
  limit: number = 10
): Promise<string[]> => {
  const response = await api.get('/api/search/autocomplete', {
    params: { q: query, limit },
  });
  return response.data;
};

/**
 * Get fragrance details by ID
 */
export const getFragranceById = async (id: number): Promise<FragranceDetail> => {
  const response = await api.get(`/api/fragrances/${id}`);
  return response.data;
};

/**
 * Get similar fragrances
 */
export const getSimilarFragrances = async (
  fragranceId: number,
  limit: number = 10,
  minSimilarity: number = 0.0
): Promise<RecommendationResponse> => {
  const response = await api.get(`/api/recommend/similar/${fragranceId}`, {
    params: { limit, min_similarity: minSimilarity },
  });
  return response.data;
};

/**
 * Recommend by custom pyramid
 */
export const recommendByPyramid = async (
  pyramid: PyramidInput,
  limit: number = 10,
  minSimilarity: number = 0.0
): Promise<RecommendationResponse> => {
  const response = await api.post('/api/recommend/by-pyramid', pyramid, {
    params: { limit, min_similarity: minSimilarity },
  });
  return response.data;
};

/**
 * Recommend by user preferences
 */
export const recommendByPreferences = async (
  likedIds: number[],
  dislikedIds: number[] = [],
  limit: number = 10,
  minSimilarity: number = 0.0
): Promise<RecommendationResponse> => {
  const response = await api.post('/api/recommend/by-preferences', {
    liked_fragrance_ids: likedIds,
    disliked_fragrance_ids: dislikedIds,
    limit,
    min_similarity: minSimilarity,
  });
  return response.data;
};

/**
 * Add user preference
 */
export const addPreference = async (
  fragranceId: number,
  rating: number,
  sessionId: string
): Promise<UserPreference> => {
  const response = await api.post('/api/fragrances/preferences', {
    fragrance_id: fragranceId,
    rating,
    session_id: sessionId,
  });
  return response.data;
};

/**
 * Get user preferences
 */
export const getUserPreferences = async (
  sessionId: string,
  minRating?: number
): Promise<UserPreference[]> => {
  const response = await api.get(`/api/fragrances/preferences/${sessionId}`, {
    params: minRating ? { min_rating: minRating } : {},
  });
  return response.data;
};

/**
 * Scrape and add fragrance
 */
export const scrapeFragrance = async (url: string): Promise<{ success: boolean; fragrance?: Fragrance; message: string }> => {
  const response = await api.post('/api/fragrances/scrape', { url });
  return response.data;
};

/**
 * Get database statistics
 */
export const getDatabaseStats = async (): Promise<any> => {
  const response = await api.get('/api/fragrances/stats/database');
  return response.data;
};

/**
 * Health check
 */
export const healthCheck = async (): Promise<any> => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
