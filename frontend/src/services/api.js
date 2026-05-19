import axios from 'axios';

const DEFAULT_API_URL = 'http://localhost:8000/api';
export const API_URL = (import.meta.env.VITE_API_URL || DEFAULT_API_URL).replace(/\/+$/, '');
export const APP_ORIGIN = API_URL.replace(/\/api\/?$/, '');

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

function getErrorMessage(error, fallback) {
  return error.response?.data?.error || error.response?.data?.detail || error.message || fallback;
}

export function buildAbsoluteUrl(pathOrUrl) {
  if (!pathOrUrl) return null;
  if (/^https?:\/\//i.test(pathOrUrl)) return pathOrUrl;
  return `${APP_ORIGIN}${pathOrUrl}`.replace(/([^:]\/)\/+/, '$1');
}

export const uploadDocument = async (file, title) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('title', title);

  try {
    const response = await api.post('/documents/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  } catch (error) {
    throw new Error(getErrorMessage(error, 'Failed to upload document'));
  }
};

export const analyzeDocument = async (documentId) => {
  try {
    const response = await api.post(`/documents/${documentId}/analyze/`);
    if (!response.data?.fee_perspective_analysis) {
      throw new Error('Invalid analysis data received from server');
    }
    return response.data;
  } catch (error) {
    throw new Error(getErrorMessage(error, 'Failed to analyze document'));
  }
};

export const getDocuments = async () => {
  try {
    const response = await api.get('/documents/');
    return response.data.results || response.data || [];
  } catch (error) {
    if (error.response?.status === 404) return [];
    throw new Error(getErrorMessage(error, 'Failed to load documents'));
  }
};

export const getAnalysis = async (analysisId) => {
  try {
    const response = await api.get(`/analyses/${analysisId}/`);
    return response.data;
  } catch (error) {
    throw new Error(getErrorMessage(error, 'Failed to load analysis'));
  }
};

export const sendChatMessage = async (documentId, message) => {
  try {
    const response = await api.post(`/documents/${documentId}/chat/`, { message });
    if (!response.data?.conversation) {
      throw new Error('Invalid chat response from server');
    }
    return response.data;
  } catch (error) {
    throw new Error(getErrorMessage(error, 'Failed to send message'));
  }
};

export const getDocumentConversations = async (documentId) => {
  try {
    const response = await api.get(`/documents/${documentId}/conversations/`);
    return response.data;
  } catch (error) {
    throw new Error(getErrorMessage(error, 'Failed to load conversations'));
  }
};

export default api;
