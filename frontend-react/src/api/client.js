import axios from 'axios';
import toast from 'react-hot-toast';
import { useAuthStore } from '../store';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().accessToken;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const isAuthRequest = originalRequest?.url?.includes('/auth/login')
      || originalRequest?.url?.includes('/auth/signup')
      || originalRequest?.url?.includes('/auth/refresh');

    if (error.response?.status === 401 && !originalRequest._retry && !isAuthRequest) {
      originalRequest._retry = true;

      try {
        const refreshToken = sessionStorage.getItem('refresh_token');
        if (!refreshToken) throw new Error('No refresh token');

        const response = await axios.post(`${API_BASE_URL}/auth/refresh`, { current_token: refreshToken });
        const { access_token, refresh_token: new_refresh_token } = response.data;
        
        sessionStorage.setItem('refresh_token', new_refresh_token);
        useAuthStore.getState().setAccessToken(access_token);

        apiClient.defaults.headers.Authorization = `Bearer ${access_token}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        useAuthStore.getState().logout();
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    if (error.response?.status === 429) {
      toast.error('Rate limit exceeded. Please wait a moment and try again.');
    }

    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (email, password) => apiClient.post('/auth/login', { email, password }),
  signup: (email, password, fullName, companyId) =>
    apiClient.post('/auth/signup', { email, password, full_name: fullName, company_id: companyId }),
  refresh: (refreshToken) => apiClient.post('/auth/refresh', { current_token: refreshToken }),
  logout: () => apiClient.post('/auth/logout'),
  getMe: () => apiClient.get('/auth/me'),
  getCompaniesPublic: () => apiClient.get('/auth/companies'),
};

// Companies API
export const companiesAPI = {
  getCompanies: () => apiClient.get('/companies'),
  getCompany: (id) => apiClient.get(`/companies/${id}`),
  createCompany: (data) => apiClient.post('/companies', data),
  updateCompany: (id, data) => apiClient.put(`/companies/${id}`, data),
  deleteCompany: (id) => apiClient.delete(`/companies/${id}`),
};

// Documents API
export const documentsAPI = {
  getDocuments: (page = 0, limit = 20, status, search, fromDate, toDate, companyId) => {
    const params = { skip: page * limit, limit };
    if (status) params.status = status;
    if (search) params.q = search;
    if (fromDate) params.from_date = fromDate;
    if (toDate) params.to_date = toDate;
    if (companyId) params.company_id = companyId;
    return apiClient.get('/documents', { params });
  },
  getArchived: () => apiClient.get('/documents', { params: { status: 'archived' } }),
  getDocument: (id) => apiClient.get(`/documents/${id}`),
  createDocument: (data) => apiClient.post('/documents', data),
  deleteDocument: (id) => apiClient.delete(`/documents/${id}`),
  exportDocument: (docId, versionId = null) => {
    const params = {};
    if (versionId) params.version_id = versionId;
    return apiClient.get(`/documents/${docId}/export`, { params });
  },
};

// Document Versions API
export const versionsAPI = {
  getVersions: (docId) => apiClient.get(`/documents/${docId}/versions`),
  getVersion: (docId, verId) => apiClient.get(`/documents/${docId}/versions/${verId}`),
  getLatestVersion: (docId) => apiClient.get(`/documents/${docId}/versions/latest`),
  saveVersion: (docId, data) => apiClient.put(`/documents/${docId}/versions`, data),
  createVersion: (docId, data) => apiClient.post(`/documents/${docId}/versions`, data),
  getResponseJson: (docId, verId) => apiClient.get(`/documents/${docId}/versions/${verId}/response`),
  exportVersion: (docId, verId) => apiClient.get(`/documents/${docId}/versions/${verId}/export`, { responseType: 'blob' }),
};

// Document Sections API
export const sectionsAPI = {
  getSections: (docId) => apiClient.get(`/documents/${docId}/sections`),
  createSection: (docId, data) => apiClient.post(`/documents/${docId}/sections`, data),
  updateSection: (docId, secId, data) => apiClient.put(`/documents/${docId}/sections/${secId}`, data),
  deleteSection: (docId, secId) => apiClient.delete(`/documents/${docId}/sections/${secId}`),
  reorderSections: (docId, data) => apiClient.patch(`/documents/${docId}/sections/reorder`, data),
};

// Ontology API
export const ontologyAPI = {
  loadOntology: (data, config) => apiClient.post('/ontology/load', data, {
    ...config,
    headers: { ...config?.headers, 'Content-Type': undefined },
  }),
  getStatus: () => apiClient.get('/ontology/status'),
  getPcaClasses: () => apiClient.get('/ontology/pca-rdl/classes'),
  getPcaQualities: (classUri) => apiClient.get('/ontology/pca-rdl/qualities', { params: { pca_class_uri: classUri } }),
  getPcaActivities: (classUri) => apiClient.get('/ontology/pca-rdl/activities', { params: { pca_class_uri: classUri } }),
  getAllQualities: () => apiClient.get('/ontology/pca-rdl/all-qualities'),
  getAllActivities: () => apiClient.get('/ontology/pca-rdl/all-activities'),
  getNamedGraphs: () => apiClient.get('/ontology/named-graphs'),
  getCustomStatus: (namedGraph, repository) =>
    apiClient.get('/ontology/custom-status', { params: { named_graph: namedGraph, ...(repository && { repository }) } }),
  verifyUris: (uris) => apiClient.post('/ontology/verify-uris', uris),
  generateOntology: (data) => apiClient.post('/ontology/generate', data),
  downloadOntologyFile: (fileId) => apiClient.get(`/ontology/download/${fileId}`, { responseType: 'blob' }),
  getMappedClasses: () => apiClient.get('/ontology/mapped-classes'),
  getMappedClassesWithLabels: () => apiClient.get('/ontology/mapped-classes-with-labels'),
  getClassMappings: (classUri) => apiClient.get('/ontology/class-mappings', { params: { class_uri: classUri } }),
  listFiles: (skip, limit) => apiClient.get('/ontology/files', { params: { skip, limit } }),
  getPcaRdlVersion: () => apiClient.get('/ontology/pca-rdl/version'),
};

// Mappings API
export const mappingsAPI = {
  getMappings: (docId) => apiClient.get(`/documents/${docId}/mappings`),
  saveMappings: (docId, data) => apiClient.put(`/documents/${docId}/mappings`, data),
  addCustomRow: (docId, data) => apiClient.post(`/documents/${docId}/mappings/custom`, data),
  removeCustomRow: (docId, mapId) => apiClient.delete(`/documents/${docId}/mappings/custom/${mapId}`),
};

// Validation API
export const validationAPI = {
  validateInline: (data) => apiClient.post('/validation/inline', data),
  validateOwl: (data) => apiClient.post('/validation/owl', data),
  validateShacl: (data) => apiClient.post('/validation/shacl', data),
  verifyUris: (data) => apiClient.post('/validation/uri-verify', data),
  checkIdoConsistency: (data) => apiClient.post('/validation/ido-consistency', data),
  validateAll: (data) => apiClient.post('/validation/validate', data),
  autoCorrect: (data) => apiClient.post('/validation/auto-correct', data),
  getCorrections: (docId) => apiClient.get(`/validation/corrections/${docId}`),
};

// Comparison API
export const comparisonAPI = {
  getComparison: (companyIds, mappingType = 'quality') => {
    const params = new URLSearchParams();
    (companyIds || []).forEach((id) => params.append('company_ids', id));
    params.set('mapping_type', mappingType);
    return apiClient.get(`/comparison/?${params.toString()}`);
  },
  exportComparison: (companyIds) => {
    const params = new URLSearchParams();
    (companyIds || []).forEach((id) => params.append('company_ids', id));
    return apiClient.get(`/comparison/export?${params.toString()}`, { responseType: 'blob' });
  },
  getMyClasses: () => apiClient.get('/comparison/my-classes'),
  getClassVersions: (classUri, companyId) =>
    apiClient.get('/comparison/class-versions', { params: { class_uri: classUri, company_id: companyId } }),
  getVersionClassData: (versionId, classUri) =>
    apiClient.get('/comparison/version-class-data', { params: { version_id: versionId, class_uri: classUri } }),
};

// Review Queue API
export const reviewQueueAPI = {
  getQueue: (docId) => apiClient.get(`/documents/${docId}/review-queue`),
  submitDecision: (docId, reviewId, data) => apiClient.put(`/documents/${docId}/review-queue/${reviewId}`, data),
};

// Audit Logs API
export const auditAPI = {
  getLogs: (params) => apiClient.get('/audit', { params }),
  getActions: () => apiClient.get('/audit/actions'),
  getTypes: () => apiClient.get('/audit/types'),
  getUsers: () => apiClient.get('/audit/users'),
};

export default apiClient;
