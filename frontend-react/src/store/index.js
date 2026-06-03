import { create } from 'zustand';
import { authAPI } from '../api/client';

const deriveSectionCountsFromValidation = (validationResults, sections = []) => {
  if (!validationResults) return {};

  const sectionCounts = {};
  const addCount = (sectionId, severity) => {
    if (!sectionId) return;
    if (!sectionCounts[sectionId]) {
      sectionCounts[sectionId] = { errorCount: 0, warningCount: 0 };
    }
    if (severity === 'warning') {
      sectionCounts[sectionId].warningCount += 1;
    } else {
      sectionCounts[sectionId].errorCount += 1;
    }
  };

  const normalizeViolation = (violation) => {
    if (!violation) return null;
    return {
      sectionId: violation.section_id || violation.sectionId || violation.section || violation.section_key || violation.sectionKey,
      severity: violation.severity || violation.severity_level || violation.level || violation.status || 'error',
    };
  };

  const processViolations = (violations) => {
    if (!Array.isArray(violations)) return;
    violations.forEach((violation) => {
      const normalized = normalizeViolation(violation);
      if (normalized) {
        addCount(normalized.sectionId, normalized.severity === 'warning' ? 'warning' : 'error');
      }
    });
  };

  if (Array.isArray(validationResults.sections)) {
    validationResults.sections.forEach((section) => {
      const sectionId = section.section_id || section.id || section.sectionId;
      if (!sectionId) return;
      sectionCounts[sectionId] = {
        errorCount: section.errorCount ?? section.errors ?? 0,
        warningCount: section.warningCount ?? section.warnings ?? 0,
      };
    });
    if (Object.keys(sectionCounts).length) {
      return sectionCounts;
    }
  }

  const layerKeys = ['owl', 'shacl', 'uri', 'idoConsistency', 'ido_consistency', 'ido', 'validation'];
  layerKeys.forEach((key) => {
    const layer = validationResults[key];
    if (!layer) return;
    if (Array.isArray(layer.violations)) {
      processViolations(layer.violations);
    } else if (Array.isArray(layer.errors)) {
      processViolations(layer.errors);
    }
  });

  if (Array.isArray(validationResults.violations)) {
    processViolations(validationResults.violations);
  }

  sections.forEach((section) => {
    const sectionId = section.id;
    if (!sectionCounts[sectionId]) {
      sectionCounts[sectionId] = { errorCount: 0, warningCount: 0 };
    }
  });

  return sectionCounts;
};

export const useAuthStore = create((set, get) => ({
  user: null,
  accessToken: null, // kept in memory, not sessionStorage
  isAuthenticated: false,
  isAdmin: false,
  isRestoring: true, // true until restoreAuth() finishes on first render
  isLoading: false,
  error: null,

  login: async (email, password) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authAPI.login(email, password);
      const { access_token, refresh_token, user } = response.data;
      
      // Store in sessionStorage to balance security and UX
      sessionStorage.setItem('refresh_token', refresh_token);
      sessionStorage.setItem('user', JSON.stringify(user));

      set({
        user,
        accessToken: access_token,
        isAuthenticated: true,
        isAdmin: user?.role === 'admin',
        isLoading: false,
      });

      return true;
    } catch (error) {
      const status = error?.response?.status;
      set({
        error: status === 429
          ? 'Too many login attempts. Please wait a moment and try again.'
          : error.response?.data?.detail || 'Login failed',
        isLoading: false,
      });
      return false;
    }
  },

  logout: async () => {
    try {
      await authAPI.logout();
    } catch (e) {
      console.error('Logout API failed', e);
    }
    sessionStorage.removeItem('refresh_token');
    sessionStorage.removeItem('user');
    set({ user: null, accessToken: null, isAuthenticated: false, isAdmin: false });
  },

  restoreAuth: async () => {
    const refreshToken = sessionStorage.getItem('refresh_token');
    const userStr = sessionStorage.getItem('user');

    if (refreshToken && userStr) {
      try {
        const user = JSON.parse(userStr);
        // Optimistically mark as authenticated while we get a fresh token
        set({ user, isAuthenticated: true, isAdmin: user?.role === 'admin' });

        const response = await authAPI.refresh(refreshToken);
        const { access_token, refresh_token: newRefreshToken } = response.data;
        sessionStorage.setItem('refresh_token', newRefreshToken);
        set({ accessToken: access_token, isRestoring: false });
        return;
      } catch {
        sessionStorage.removeItem('refresh_token');
        sessionStorage.removeItem('user');
        set({ user: null, accessToken: null, isAuthenticated: false, isAdmin: false, isRestoring: false });
        return;
      }
    }
    set({ isRestoring: false });
  },
  
  setAccessToken: (token) => set({ accessToken: token, isAuthenticated: !!token }),

  // Used by signup to hydrate state directly after registration
  setSession: (accessToken, refreshToken, user) => {
    sessionStorage.setItem('refresh_token', refreshToken);
    sessionStorage.setItem('user', JSON.stringify(user));
    set({
      user,
      accessToken,
      isAuthenticated: true,
      isAdmin: user?.role === 'admin',
      isLoading: false,
      error: null,
    });
  },
}));

export const useDocumentStore = create((set, get) => ({
  document: null,
  currentVersion: null,
  versions: [],
  sections: [],
  mappings: [],
  validationResults: null,
  isDirty: false,
  lastAutoSave: null,
  autoSaveIntervalId: null,

  setDocumentData: (doc, currentVersion, versions) => set({ document: doc, currentVersion, versions, isDirty: false }),
  setSections: (sections) => set({ sections, isDirty: true }),
  addSection: (section) => set((state) => ({ sections: [...state.sections, section], isDirty: true })),
  updateSection: (id, updates) => set((state) => ({
    sections: state.sections.map(s => s.id === id ? { ...s, ...updates } : s),
    isDirty: true
  })),
  removeSection: (id) => set((state) => ({
    sections: state.sections.filter(s => s.id !== id),
    isDirty: true
  })),
  
  setMappings: (mappings) => set({ mappings, isDirty: true }),
  updateMapping: (id, updates) => set((state) => ({
    mappings: state.mappings.map(m => m.id === id ? { ...m, ...updates } : m),
    isDirty: true
  })),

  setValidationResults: (results) => set({ validationResults: results }),
  applyValidationResults: (results) => set((state) => {
    const sectionCounts = deriveSectionCountsFromValidation(results, state.sections);

    // Build per-row status map from all violation layers
    const rowStatusMap = {}; // { [sectionId]: { [rowId]: 'error' | 'warning' } }
    const allViolations = [
      ...(results?.owl?.violations || []),
      ...(results?.shacl?.violations || []),
      ...(results?.uri?.violations || []),
    ];
    allViolations.forEach((v) => {
      const sid = v.section_id;
      const rid = v.row_id;
      if (!sid || !rid) return;
      if (!rowStatusMap[sid]) rowStatusMap[sid] = {};
      const current = rowStatusMap[sid][rid];
      // error takes precedence over warning
      if (!current || (current === 'warning' && v.severity !== 'warning')) {
        rowStatusMap[sid][rid] = v.severity === 'warning' ? 'warning' : 'error';
      }
    });

    const applyRowStatus = (rows, sectionId) =>
      (rows || []).map((row) => {
        const violationStatus = rowStatusMap[sectionId]?.[row.id];
        const hasInternalData = !!(row.internalName || row.internalUri);
        return {
          ...row,
          status: violationStatus || (hasInternalData ? 'valid' : row.status),
        };
      });

    return {
      sections: state.sections.map((section) => ({
        ...section,
        errorCount: sectionCounts[section.id]?.errorCount ?? section.errorCount ?? 0,
        warningCount: sectionCounts[section.id]?.warningCount ?? section.warningCount ?? 0,
        qualities: applyRowStatus(section.qualities, section.id),
        activities: applyRowStatus(section.activities, section.id),
      })),
      validationResults: results,
      isDirty: true,
    };
  }),

  startAutoSave: (docId) => {
    const currentInterval = get().autoSaveIntervalId;
    if (currentInterval) clearInterval(currentInterval);
    
    const id = setInterval(() => {
      const state = get();
      if (state.isDirty) {
        localStorage.setItem(`autosave_${docId}`, JSON.stringify({
          sections: state.sections,
          mappings: state.mappings,
          timestamp: new Date().toISOString()
        }));
        set({ lastAutoSave: new Date().toISOString(), isDirty: false });
      }
    }, 60000);
    set({ autoSaveIntervalId: id });
  },

  stopAutoSave: () => {
    const id = get().autoSaveIntervalId;
    if (id) clearInterval(id);
    set({ autoSaveIntervalId: null });
  },
  
  clearAutoSave: (docId) => {
    localStorage.removeItem(`autosave_${docId}`);
    set({ isDirty: false });
  }
}));

export const useOntologyCache = create((set, get) => ({
  cache: new Map(),
  
  getOrFetch: async (key, fetcher) => {
    const { cache } = get();
    if (cache.has(key)) {
      return cache.get(key);
    }
    try {
      const data = await fetcher();
      const newCache = new Map(cache);
      newCache.set(key, data);
      set({ cache: newCache });
      return data;
    } catch (e) {
      console.error(`Failed to fetch ${key}`, e);
      throw e;
    }
  },
  
  clearCache: () => set({ cache: new Map() })
}));

export const useAdminStore = create((set) => ({
  ontologyStatus: null,
  auditLogs: [],
  companies: [],
  setOntologyStatus: (status) => set({ ontologyStatus: status }),
  setAuditLogs: (logs) => set({ auditLogs: logs }),
  setCompanies: (companies) => set({ companies }),
}));
