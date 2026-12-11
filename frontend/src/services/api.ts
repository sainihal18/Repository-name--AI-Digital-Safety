import axios from 'axios';
import type {
  AgentChatResponse,
  AnalysisReport,
  CopilotResponse,
  HealthResponse,
  ScanInvestigationResponse,
} from '../types';

function getSessionToken(): string {
  try {
    let token = localStorage.getItem('trustra_session_token');
    if (!token) {
      token = `sess_${Math.random().toString(36).slice(2)}${Date.now().toString(36)}`;
      localStorage.setItem('trustra_session_token', token);
    }
    return token;
  } catch {
    return 'public_demo';
  }
}

const BASE_HOST = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
const API_BASE = BASE_HOST ? `${BASE_HOST}/api/v1` : '/api/v1';
const ROOT_URL = BASE_HOST;

const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
    'X-Session-Token': getSessionToken(),
  },
  timeout: 90000,
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error.config as any;
    const isTransient =
      error.code === 'ECONNABORTED' ||
      (!error.response && error.message !== 'canceled' && error.name !== 'CanceledError');
    if (isTransient && config && !config._retried) {
      config._retried = true;
      await new Promise((r) => setTimeout(r, 2000));
      return apiClient.request(config);
    }
    const rawMsg =
      error.response?.data?.detail || error.response?.data?.error || error.message || 'Network error';
    const message =
      error.code === 'ECONNABORTED' || String(rawMsg).toLowerCase().includes('timeout')
        ? 'Backend server is taking longer to wake up. Please retry in a few seconds.'
        : rawMsg;
    console.error('[API Error]', message);
    return Promise.reject(new Error(message));
  }
);

export const api = {
  health: async (): Promise<HealthResponse> => {
    const res = await axios.get(`${ROOT_URL}/health`, { timeout: 15000 });
    return res.data;
  },

  analyzeSmsInitial: async (message: string, sender?: string) => {
    const res = await apiClient.post('/analyze/sms', { message, sender });
    return res.data;
  },

  analyzeSmsContext: async (req: any): Promise<AnalysisReport> => {
    const res = await apiClient.post<AnalysisReport>('/analyze/sms/context', req);
    return res.data;
  },

  analyzeSms: async (message: string, sender?: string): Promise<AnalysisReport> => {
    const res = await apiClient.post<AnalysisReport>('/analyze/sms', { message, sender });
    return res.data;
  },

  analyzeUrl: async (url: string): Promise<AnalysisReport> => {
    const res = await apiClient.post<AnalysisReport>('/analyze/url', { url });
    return res.data;
  },

  analyzeImage: async (file: File): Promise<AnalysisReport> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiClient.post<AnalysisReport>('/analyze/image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },

  getSystemStats: async () => {
    const res = await apiClient.get('/statistics');
    return res.data;
  },

  getModelInfo: async () => {
    const res = await apiClient.get('/model-info');
    return res.data;
  },

  getThreatIntelStatus: async () => {
    const res = await apiClient.get('/threat-intelligence/status');
    return res.data;
  },

  getHistory: async (): Promise<AnalysisReport[]> => {
    const res = await apiClient.get<AnalysisReport[]>('/analysis');
    return res.data;
  },

  getAnalysis: async (analysisId: string): Promise<AnalysisReport> => {
    const res = await apiClient.get<AnalysisReport>(`/analysis/${analysisId}`);
    return res.data;
  },

  submitFeedback: async (data: { analysis_id: string; label: string; comment?: string }) => {
    const res = await apiClient.post('/feedback', data);
    return res.data;
  },

  analyzePassword: async (password: string) => {
    const res = await apiClient.post('/analyze/password', { password });
    return res.data;
  },

  scanPorts: async (target: string = '127.0.0.1', ports?: number[]) => {
    const body: any = { target };
    if (ports) body.ports = ports;
    const res = await apiClient.post('/scan/ports', body);
    return res.data;
  },

  vaultStore: async (data: { ciphertext: string; iv: string; salt: string; label: string }) => {
    const res = await apiClient.post('/vault/store', data);
    return res.data;
  },

  vaultRetrieve: async (id: string) => {
    const res = await apiClient.get(`/vault/retrieve/${id}`);
    return res.data;
  },

  vaultList: async () => {
    const res = await apiClient.get('/vault/list');
    return res.data;
  },

  vaultDelete: async (id: string) => {
    const res = await apiClient.delete(`/vault/${id}`);
    return res.data;
  },

  analyzeEmail: async (raw_email: string) => {
    const res = await apiClient.post('/analyze/email', { raw_email });
    return res.data;
  },

  analyzeQR: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiClient.post('/analyze/qr', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  analyzeQrPayload: async (payload: string): Promise<AnalysisReport> => {
    const res = await apiClient.post<AnalysisReport>('/analyze/qr-payload', { payload });
    return res.data;
  },

  monitorDarkWeb: async (email: string) => {
    const res = await apiClient.post('/monitor/darkweb', { email });
    return res.data;
  },

  copilotChat: async (
    message: string,
    history: Array<{ role: string; content: string }>,
    context?: string
  ): Promise<CopilotResponse> => {
    const res = await apiClient.post<CopilotResponse>('/copilot/chat', { message, history, context });
    return res.data;
  },

  // ── TRUSTRA AI Scan-Isolated Multi-Agent Copilots ──

  createSmsScan: async (message: string, sender?: string): Promise<ScanInvestigationResponse> => {
    const res = await apiClient.post<ScanInvestigationResponse>('/scans/sms', { message, sender });
    return res.data;
  },

  createUrlScan: async (url: string): Promise<ScanInvestigationResponse> => {
    const res = await apiClient.post<ScanInvestigationResponse>('/scans/url', { url });
    return res.data;
  },

  createScreenshotScan: async (
    file?: File | null,
    ocrText?: string,
    ocrConfidence?: number
  ): Promise<ScanInvestigationResponse> => {
    const formData = new FormData();
    if (file) formData.append('file', file);
    if (ocrText) formData.append('ocr_text', ocrText);
    if (ocrConfidence !== undefined) formData.append('ocr_confidence', String(ocrConfidence));
    const res = await apiClient.post<ScanInvestigationResponse>('/scans/screenshot', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  submitScanAnswers: async (
    scanId: string,
    answers: Record<string, string>
  ): Promise<ScanInvestigationResponse> => {
    const res = await apiClient.post<ScanInvestigationResponse>(`/scans/${scanId}/agent/answer`, {
      answers,
    });
    return res.data;
  },

  scanAgentChat: async (
    scanId: string,
    message: string,
    signal?: AbortSignal
  ): Promise<AgentChatResponse> => {
    const res = await apiClient.post<AgentChatResponse>(
      `/scans/${scanId}/agent/chat`,
      { message },
      { signal }
    );
    return res.data;
  },

  getScanAgentHistory: async (scanId: string) => {
    const res = await apiClient.get(`/scans/${scanId}/agent/history`);
    return res.data;
  },

  resetScanAgentHistory: async (scanId: string) => {
    const res = await apiClient.post(`/scans/${scanId}/agent/reset`);
    return res.data;
  },
};
