import { useEffect, useState } from 'react';
import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import { authAPI } from '../api/client';
import { idbStorage } from './idbStorage';

// Scopes the IndexedDB draft to the current user (sessionStorage's 'user' entry is
// authoritative and synchronous, so this can run at module load before restoreAuth()
// has finished) so a shared machine never shows one user's in-progress draft to another.
const getDraftStorageKey = () => {
  try {
    const raw = sessionStorage.getItem('user');
    const user = raw ? JSON.parse(raw) : null;
    return user?.user_id ? `document-draft::${user.user_id}` : 'document-draft::anonymous';
  } catch {
    return 'document-draft::anonymous';
  }
};

// Points the document draft at the (now-known) current user's IndexedDB key and
// loads it. Fire-and-forget — components gate on useDocumentStore.persist.hasHydrated()
// rather than blocking auth flows on an IndexedDB read.
const retargetDocumentDraft = () => {
  useDocumentStore.persist.setOptions({ name: getDraftStorageKey() });
  useDocumentStore.persist.rehydrate().catch((err) => {
    console.error('Failed to rehydrate document draft', err);
  });
};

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

  const layerKeys = ['completeness', 'iri_syntax', 'term_existence', 'applicability'];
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
  isSystemAdmin: false, // admin AND belongs to the "System" company — required for User Management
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
        isSystemAdmin: user?.role === 'admin' && user?.company_name === 'System',
        isLoading: false,
      });

      retargetDocumentDraft();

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
    // Wipe the draft from IndexedDB while persist.name still points at this user's
    // key, then retarget to anonymous so nothing of theirs lingers in memory.
    useDocumentStore.persist.clearStorage();
    useDocumentStore.getState().clearDraft();
    sessionStorage.removeItem('refresh_token');
    sessionStorage.removeItem('user'); // clear before retargeting so the key resolves to anonymous
    retargetDocumentDraft();

    set({ user: null, accessToken: null, isAuthenticated: false, isAdmin: false, isSystemAdmin: false });
  },

  restoreAuth: async () => {
    const refreshToken = sessionStorage.getItem('refresh_token');
    const userStr = sessionStorage.getItem('user');

    if (refreshToken && userStr) {
      try {
        const user = JSON.parse(userStr);
        // Optimistically mark as authenticated while we get a fresh token
        set({
          user,
          isAuthenticated: true,
          isAdmin: user?.role === 'admin',
          isSystemAdmin: user?.role === 'admin' && user?.company_name === 'System',
        });
        retargetDocumentDraft();

        const response = await authAPI.refresh(refreshToken);
        const { access_token, refresh_token: newRefreshToken } = response.data;
        sessionStorage.setItem('refresh_token', newRefreshToken);
        set({ accessToken: access_token, isRestoring: false });
        return;
      } catch {
        sessionStorage.removeItem('refresh_token');
        sessionStorage.removeItem('user');
        set({ user: null, accessToken: null, isAuthenticated: false, isAdmin: false, isSystemAdmin: false, isRestoring: false });
        // Refresh token was invalid — stop showing this user's draft, but leave it
        // in IndexedDB in case they log back in (unlike logout(), this isn't intentional).
        useDocumentStore.getState().clearDraft();
        retargetDocumentDraft();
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
      isSystemAdmin: user?.role === 'admin' && user?.company_name === 'System',
      isLoading: false,
      error: null,
    });
    retargetDocumentDraft();
  },
}));

export const useDocumentStore = create(persist((set, get) => ({
  sections: [],
  validationResults: null,
  documentId: null,
  lastKnownVersion: null,
  // True while browsing a read-only historical version — sections may temporarily
  // hold that snapshot's data instead of the live draft, so writes must be skipped
  // (see draftStorage below) or a page reload would resume the historical view
  // as if it were the user's in-progress edits.
  viewingHistorical: false,
  setViewingHistorical: (viewingHistorical) => set({ viewingHistorical }),

  setSections: (sections) => set({ sections }),
  addSection: (section) => set((state) => ({ sections: [...state.sections, section] })),
  updateSection: (id, updates) => set((state) => ({
    sections: state.sections.map(s => s.id === id ? { ...s, ...updates } : s),
  })),
  removeSection: (id) => set((state) => ({
    sections: state.sections.filter(s => s.id !== id),
  })),

  // Stamps the store as belonging to a specific document/version — used both for a
  // fresh backend load and to confirm a resumed draft matches the open document.
  openDocument: (documentId, sections, version) => set({
    documentId,
    sections,
    validationResults: null,
    lastKnownVersion: version ?? null,
  }),

  // Called after a successful save — the in-memory sections are already what was
  // just persisted server-side, so only the version marker needs to advance.
  setSavedVersion: (version) => set({ lastKnownVersion: version ?? null }),

  clearDraft: () => set({
    documentId: null,
    sections: [],
    validationResults: null,
    lastKnownVersion: null,
  }),

  applyValidationResults: (results) => set((state) => {
    const sectionCounts = deriveSectionCountsFromValidation(results, state.sections);

    // Build per-row status map from all violation layers
    const rowStatusMap = {}; // { [sectionId]: { [rowId]: 'error' | 'warning' } }
    const allViolations = [
      ...(results?.completeness?.violations || []),
      ...(results?.iri_syntax?.violations || []),
      ...(results?.term_existence?.violations || []),
      ...(results?.applicability?.violations || []),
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
    };
  }),
}), {
  name: getDraftStorageKey(),
  storage: createJSONStorage(() => ({
    ...idbStorage,
    // createJSONStorage already JSON.stringify'd the value by the time setItem sees
    // it, so `value` here is a STRING, not the {state, version} object — parse it
    // back out. partialize (below) smuggles `viewingHistorical` through inside that
    // string so this can see it — strip it back out before it ever reaches disk, and
    // skip the write entirely while it's true, so a historical-version snapshot never
    // overwrites the real draft and never gets stuck persisted as a `true` flag that
    // would silently wedge all future writes after a reload.
    setItem: (name, value) => {
      const parsed = JSON.parse(value);
      const { viewingHistorical, ...persistableState } = parsed?.state || {};
      if (viewingHistorical) return Promise.resolve();
      return idbStorage.setItem(name, JSON.stringify({ ...parsed, state: persistableState }));
    },
  })),
  version: 1,
  partialize: (state) => ({
    sections: state.sections,
    validationResults: state.validationResults,
    documentId: state.documentId,
    lastKnownVersion: state.lastKnownVersion,
    viewingHistorical: state.viewingHistorical,
  }),
}));

// IndexedDB reads are async, so useDocumentStore starts empty and fills in shortly
// after module load. Components that render document sections should wait on this
// before trusting an empty `sections` array to mean "no draft" rather than "not loaded yet".
export const useDocumentDraftHydrated = () => {
  const [hydrated, setHydrated] = useState(() => useDocumentStore.persist.hasHydrated());
  useEffect(() => {
    setHydrated(useDocumentStore.persist.hasHydrated());
    return useDocumentStore.persist.onFinishHydration(() => setHydrated(true));
  }, []);
  return hydrated;
};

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
}));
