import axios from 'axios';
import toast from 'react-hot-toast';
import { useAuthStore } from '../store';

const API_BASE_URL = '/api/v1';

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
        // Await so the IndexedDB draft wipe finishes before the page navigates away
        await useAuthStore.getState().logout();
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

// Users API
export const usersAPI = {
  getUsers: (params) => apiClient.get('/users', { params }),
  updateRole: (userId, role) => apiClient.patch(`/users/${userId}/role`, { role }),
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
};

// Ontology API
export const ontologyAPI = {
  loadOntology: (data, config) => apiClient.post('/ontology/load', data, {
    ...config,
    headers: { ...config?.headers, 'Content-Type': undefined },
  }),
  getStatus: () => apiClient.get('/ontology/status'),
  getPcaClasses: () => apiClient.get('/ontology/pca-rdl/classes'),
  getAllQualities: () => apiClient.get('/ontology/pca-rdl/all-qualities'),
  getAllActivities: () => apiClient.get('/ontology/pca-rdl/all-activities'),
  getNamedGraphs: () => apiClient.get('/ontology/named-graphs'),
  getCustomStatus: (namedGraph, repository) =>
    apiClient.get('/ontology/custom-status', { params: { named_graph: namedGraph, ...(repository && { repository }) } }),
  generateOntology: (data) => apiClient.post('/ontology/generate', data),
  downloadOntologyFile: (fileId) => apiClient.get(`/ontology/download/${fileId}`, { responseType: 'blob' }),
  getMappedClasses: () => apiClient.get('/ontology/mapped-classes'),
  getMappedClassesWithLabels: () => apiClient.get('/ontology/mapped-classes-with-labels'),
  getClassMappings: (classUri) => apiClient.get('/ontology/class-mappings', { params: { class_uri: classUri } }),
  listFiles: (skip, limit) => apiClient.get('/ontology/files', { params: { skip, limit } }),
};

// Validation API
export const validationAPI = {
  validateInline: (versionId, rows) => apiClient.post(`/validation/${versionId}/validate-inline`, rows),
  validateAll: (data) => apiClient.post('/validation/validate', data),
};

// Comparison API
export const comparisonAPI = {
  // items: [{ company_id, document_id, version_id, class_uri }] — the exact
  // document-version/class selections currently on screen, so the CSV
  // matches exactly that data.
  exportComparison: (items) =>
    apiClient.post('/comparison/export', { items: items || [] }, { responseType: 'blob' }),
  getMyClasses: () => apiClient.get('/comparison/my-classes'),
  getClassVersions: (classUri, companyId) =>
    apiClient.get('/comparison/class-versions', { params: { class_uri: classUri, company_id: companyId } }),
  getVersionClassData: (versionId, classUri) =>
    apiClient.get('/comparison/version-class-data', { params: { version_id: versionId, class_uri: classUri } }),
};

// Audit Logs API
export const auditAPI = {
  getLogs: (params) => apiClient.get('/audit', { params }),
  getActions: () => apiClient.get('/audit/actions'),
  getTypes: () => apiClient.get('/audit/types'),
  getUsers: () => apiClient.get('/audit/users'),
};

export default apiClient;
