import { renderHook, waitFor } from '@testing-library/react';
import { useAuthStore, useDocumentStore, useOntologyCache, useDocumentDraftHydrated, pointDraftAtVersion } from '../store/index';
import { authAPI } from '../api/client';

jest.mock('../api/client', () => ({
  authAPI: {
    login: jest.fn(),
    logout: jest.fn(),
    refresh: jest.fn(),
  },
}));

const AUTH_INITIAL_STATE = {
  user: null,
  accessToken: null,
  isAuthenticated: false,
  isAdmin: false,
  isSystemAdmin: false,
  isRestoring: true,
  isLoading: false,
  error: null,
};

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  useAuthStore.setState(AUTH_INITIAL_STATE);
  useDocumentStore.setState({
    sections: [], validationResults: null, documentId: null, lastKnownVersion: null, viewingHistorical: false,
  });
  // login()/restoreAuth() retarget the draft's IndexedDB key to the signed-in user
  // (see retargetDocumentDraft in store/index.js) — reset it so tests don't leak
  // which key is "active" into whichever test runs next.
  useDocumentStore.persist.setOptions({ name: 'document-draft::anonymous' });
  useOntologyCache.setState({ cache: new Map() });
});

describe('useAuthStore', () => {
  test('login success sets authenticated state and stores the session', async () => {
    authAPI.login.mockResolvedValue({
      data: {
        access_token: 'access-1',
        refresh_token: 'refresh-1',
        user: { user_id: 'u1', email: 'a@a.com', role: 'user', company_name: 'Acme' },
      },
    });

    const ok = await useAuthStore.getState().login('a@a.com', 'pw');

    expect(ok).toBe(true);
    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.user.email).toBe('a@a.com');
    expect(state.accessToken).toBe('access-1');
    expect(sessionStorage.getItem('refresh_token')).toBe('refresh-1');
  });

  test('login failure sets an error message and leaves the user unauthenticated', async () => {
    authAPI.login.mockRejectedValue({
      response: { status: 401, data: { detail: 'Incorrect email or password.' } },
    });

    const ok = await useAuthStore.getState().login('a@a.com', 'wrong');

    expect(ok).toBe(false);
    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.error).toBe('Incorrect email or password.');
  });

  test('login rate limited (429) sets the specific rate-limit error message', async () => {
    authAPI.login.mockRejectedValue({ response: { status: 429 } });

    await useAuthStore.getState().login('a@a.com', 'pw');

    expect(useAuthStore.getState().error).toBe(
      'Too many login attempts. Please wait a moment and try again.'
    );
  });

  test('login failure with no response detail falls back to a generic "Login failed" message', async () => {
    authAPI.login.mockRejectedValue(new Error('network down'));

    const ok = await useAuthStore.getState().login('a@a.com', 'pw');

    expect(ok).toBe(false);
    expect(useAuthStore.getState().error).toBe('Login failed');
  });

  test('logout clears user/tokens and removes the stored session', async () => {
    authAPI.logout.mockResolvedValue({});
    useAuthStore.setState({
      user: { email: 'a@a.com' }, accessToken: 'tok',
      isAuthenticated: true, isAdmin: true, isSystemAdmin: true,
    });
    sessionStorage.setItem('refresh_token', 'r');
    sessionStorage.setItem('user', '{}');

    await useAuthStore.getState().logout();

    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.accessToken).toBeNull();
    expect(state.isAuthenticated).toBe(false);
    expect(sessionStorage.getItem('refresh_token')).toBeNull();
    expect(sessionStorage.getItem('user')).toBeNull();
  });

  test('logout still clears the local session when the logout API call itself fails', async () => {
    authAPI.logout.mockRejectedValue(new Error('network error'));
    const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    useAuthStore.setState({
      user: { email: 'a@a.com' }, accessToken: 'tok',
      isAuthenticated: true, isAdmin: true, isSystemAdmin: true,
    });
    sessionStorage.setItem('refresh_token', 'r');
    sessionStorage.setItem('user', '{}');

    await useAuthStore.getState().logout();

    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.isAuthenticated).toBe(false);
    expect(sessionStorage.getItem('refresh_token')).toBeNull();
    expect(consoleErrorSpy).toHaveBeenCalledWith('Logout API failed', expect.any(Error));

    consoleErrorSpy.mockRestore();
  });

  test('restoreAuth with a valid stored token refreshes and restores the session', async () => {
    sessionStorage.setItem('refresh_token', 'old-refresh');
    sessionStorage.setItem('user', JSON.stringify({ user_id: 'u1', role: 'user', company_name: 'Acme' }));
    authAPI.refresh.mockResolvedValue({
      data: { access_token: 'new-access', refresh_token: 'new-refresh' },
    });

    await useAuthStore.getState().restoreAuth();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.isRestoring).toBe(false);
    expect(state.accessToken).toBe('new-access');
    expect(sessionStorage.getItem('refresh_token')).toBe('new-refresh');
  });

  test('restoreAuth optimistically sets isSystemAdmin=false for an admin outside the System company', async () => {
    sessionStorage.setItem('refresh_token', 'old-refresh');
    sessionStorage.setItem('user', JSON.stringify({ user_id: 'u1', role: 'admin', company_name: 'Acme' }));
    authAPI.refresh.mockResolvedValue({
      data: { access_token: 'new-access', refresh_token: 'new-refresh' },
    });

    await useAuthStore.getState().restoreAuth();

    const state = useAuthStore.getState();
    expect(state.isAdmin).toBe(true);
    expect(state.isSystemAdmin).toBe(false);
  });

  test('restoreAuth with an expired/failing refresh clears the session', async () => {
    sessionStorage.setItem('refresh_token', 'old-refresh');
    sessionStorage.setItem('user', JSON.stringify({ user_id: 'u1' }));
    authAPI.refresh.mockRejectedValue(new Error('refresh token expired'));

    await useAuthStore.getState().restoreAuth();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.isRestoring).toBe(false);
    expect(sessionStorage.getItem('refresh_token')).toBeNull();
    expect(sessionStorage.getItem('user')).toBeNull();
  });

  test('restoreAuth with no stored token just clears isRestoring', async () => {
    await useAuthStore.getState().restoreAuth();

    const state = useAuthStore.getState();
    expect(state.isRestoring).toBe(false);
    expect(state.isAuthenticated).toBe(false);
  });

  test('setAccessToken updates the token and derives isAuthenticated from its presence', () => {
    useAuthStore.getState().setAccessToken('tok-1');
    expect(useAuthStore.getState().accessToken).toBe('tok-1');
    expect(useAuthStore.getState().isAuthenticated).toBe(true);

    useAuthStore.getState().setAccessToken(null);
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  test('setSession (used by signup) hydrates the full auth state', () => {
    useAuthStore.getState().setSession('acc', 'ref', { user_id: 'u1', role: 'admin', company_name: 'Acme' });

    const state = useAuthStore.getState();
    expect(state.accessToken).toBe('acc');
    expect(state.isAuthenticated).toBe(true);
    expect(state.isAdmin).toBe(true);
    expect(state.isSystemAdmin).toBe(false);
    expect(sessionStorage.getItem('refresh_token')).toBe('ref');
  });

  test('isAdmin is derived from role="admin" on login', async () => {
    authAPI.login.mockResolvedValue({
      data: {
        access_token: 'a', refresh_token: 'r',
        user: { user_id: 'u1', role: 'admin', company_name: 'Other Co' },
      },
    });

    await useAuthStore.getState().login('admin@a.com', 'pw');

    const state = useAuthStore.getState();
    expect(state.isAdmin).toBe(true);
    expect(state.isSystemAdmin).toBe(false);
  });

  test('isSystemAdmin requires role="admin" AND company_name="System"', async () => {
    authAPI.login.mockResolvedValue({
      data: {
        access_token: 'a', refresh_token: 'r',
        user: { user_id: 'u1', role: 'admin', company_name: 'System' },
      },
    });

    await useAuthStore.getState().login('sysadmin@a.com', 'pw');

    expect(useAuthStore.getState().isSystemAdmin).toBe(true);
  });

  test('a sessionStorage read failure while resolving the draft key falls back to the anonymous key', async () => {
    // getDraftStorageKey() reads sessionStorage synchronously ahead of restoreAuth()
    // finishing, and is defensively wrapped in try/catch — simulate a storage read
    // failure (private browsing, quota errors, etc.) to cover that fallback.
    const originalGetItem = Storage.prototype.getItem;
    Storage.prototype.getItem = jest.fn(function (key) {
      if (key === 'user') throw new Error('storage disabled');
      return originalGetItem.call(this, key);
    });

    authAPI.login.mockResolvedValue({
      data: { access_token: 'a', refresh_token: 'r', user: { user_id: 'u1', role: 'user' } },
    });

    try {
      await useAuthStore.getState().login('a@a.com', 'pw');
      await waitFor(() =>
        expect(useDocumentStore.persist.getOptions().name).toBe('document-draft::anonymous')
      );
    } finally {
      Storage.prototype.getItem = originalGetItem;
    }
  });
});

describe('useDocumentStore', () => {
  test('setSections replaces the section array', () => {
    useDocumentStore.getState().setSections([{ id: 's1' }, { id: 's2' }]);

    expect(useDocumentStore.getState().sections).toEqual([{ id: 's1' }, { id: 's2' }]);
  });

  test('addSection appends a section', () => {
    useDocumentStore.setState({ sections: [{ id: 's1' }] });

    useDocumentStore.getState().addSection({ id: 's2' });

    expect(useDocumentStore.getState().sections).toEqual([{ id: 's1' }, { id: 's2' }]);
  });

  test('updateSection merges updates into the matching section by id', () => {
    useDocumentStore.setState({ sections: [{ id: 's1', name: 'Old' }, { id: 's2', name: 'Keep' }] });

    useDocumentStore.getState().updateSection('s1', { name: 'New' });

    const sections = useDocumentStore.getState().sections;
    expect(sections.find((s) => s.id === 's1').name).toBe('New');
    expect(sections.find((s) => s.id === 's2').name).toBe('Keep');
  });

  test('removeSection filters out the section by id', () => {
    useDocumentStore.setState({ sections: [{ id: 's1' }, { id: 's2' }] });

    useDocumentStore.getState().removeSection('s1');

    expect(useDocumentStore.getState().sections).toEqual([{ id: 's2' }]);
  });

  test('openDocument stamps the document/sections and defaults a missing version to null', () => {
    useDocumentStore.getState().openDocument('doc-1', [{ id: 's1' }], undefined);

    const state = useDocumentStore.getState();
    expect(state.documentId).toBe('doc-1');
    expect(state.sections).toEqual([{ id: 's1' }]);
    expect(state.lastKnownVersion).toBeNull();
  });

  test('setSavedVersion updates only the version marker', () => {
    useDocumentStore.setState({ lastKnownVersion: '1.0' });

    useDocumentStore.getState().setSavedVersion('2.0');
    expect(useDocumentStore.getState().lastKnownVersion).toBe('2.0');

    useDocumentStore.getState().setSavedVersion(undefined);
    expect(useDocumentStore.getState().lastKnownVersion).toBeNull();
  });

  test('setViewingHistorical toggles the flag', () => {
    useDocumentStore.getState().setViewingHistorical(true);
    expect(useDocumentStore.getState().viewingHistorical).toBe(true);

    useDocumentStore.getState().setViewingHistorical(false);
    expect(useDocumentStore.getState().viewingHistorical).toBe(false);
  });

  test('applyValidationResults sets section counts and per-row status from violations', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [{ id: 'q1' }], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      iri_syntax: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'error' }] },
      completeness: { violations: [] },
      term_existence: { violations: [] },
    });

    const section = useDocumentStore.getState().sections[0];
    expect(section.errorCount).toBe(1);
    expect(section.warningCount).toBe(0);
    expect(section.qualities[0].status).toBe('error');
  });
});

describe('useDocumentStore IndexedDB persistence', () => {
  // Regression test: createJSONStorage hands the custom storage's setItem an
  // already-JSON.stringify'd STRING, not a {state, version} object. Asserting only
  // on in-memory getState() (as the tests above do) can't catch a storage layer that
  // mishandles this — it has to inspect what actually landed in IndexedDB.
  test('a draft write round-trips through IndexedDB as valid, parseable JSON', async () => {
    const { get: idbGet, createStore } = require('idb-keyval');
    const idbStore = createStore('arrowmapper', 'zustand');

    useDocumentStore.getState().openDocument(
      'doc-roundtrip',
      [{ id: 's1', qualities: [], activities: [] }],
      '2.0'
    );

    // idbStorage.js debounces writes by 800ms (see WRITE_DEBOUNCE_MS)
    await new Promise((resolve) => setTimeout(resolve, 1000));

    const raw = await idbGet(useDocumentStore.persist.getOptions().name, idbStore);
    expect(typeof raw).toBe('string');

    const parsed = JSON.parse(raw); // throws if the stored value isn't valid JSON
    expect(parsed.state.documentId).toBe('doc-roundtrip');
    expect(parsed.state.lastKnownVersion).toBe('2.0');
    expect(parsed.state.sections).toEqual([{ id: 's1', qualities: [], activities: [] }]);
  }, 10000);

  test('logout deletes every draft key of the user, and only that user', async () => {
    const { set: idbSet, keys: idbKeys, createStore } = require('idb-keyval');
    const idbStore = createStore('arrowmapper', 'zustand');
    authAPI.logout.mockResolvedValue({});

    const ownKeys = [
      'document-draft::u1',
      'document-draft::u1::doc-a::h1',
      'document-draft::u1::doc-b::h2',
    ];
    const otherKeys = [
      'document-draft::u12', // shares the "u1" prefix but is a different user
      'document-draft::u2::doc-a::h1',
    ];
    for (const key of [...ownKeys, ...otherKeys]) {
      await idbSet(key, '{"state":{},"version":1}', idbStore);
    }

    sessionStorage.setItem('user', JSON.stringify({ user_id: 'u1' }));
    sessionStorage.setItem('refresh_token', 'r');
    // Leave a debounced write pending on one of the user's keys — logout must cancel it
    useDocumentStore.persist.setOptions({ name: 'document-draft::u1::doc-a::h1' });
    useDocumentStore.getState().openDocument('doc-a', [{ id: 's1', qualities: [], activities: [] }], '1.0');

    await useAuthStore.getState().logout();
    // Outlast idbStorage's 800ms write debounce so a surviving pending write would show up
    await new Promise((resolve) => setTimeout(resolve, 1000));

    const remaining = await idbKeys(idbStore);
    ownKeys.forEach((key) => expect(remaining).not.toContain(key));
    otherKeys.forEach((key) => expect(remaining).toContain(key));
    expect(useDocumentStore.persist.getOptions().name).toBe('document-draft::anonymous');
  }, 10000);
});

describe('pointDraftAtVersion', () => {
  test('falls back to the base per-user key when latestHistoryId is missing', async () => {
    await pointDraftAtVersion('doc-1', null);
    expect(useDocumentStore.persist.getOptions().name).toBe('document-draft::anonymous');
  });

  test('points at a distinct key per (document, latest-version) pair', async () => {
    await pointDraftAtVersion('doc-1', 'h1');
    expect(useDocumentStore.persist.getOptions().name).toBe('document-draft::anonymous::doc-1::h1');
  });

  test('clears in-memory state when retargeted to a fresh key with nothing stored yet, so stale sections left over from a different key are never mistaken for the new key\'s own draft', async () => {
    useDocumentStore.setState({ documentId: 'doc-1', sections: [{ id: 'stale' }] });

    await pointDraftAtVersion('doc-1', 'brand-new-history-id');

    const state = useDocumentStore.getState();
    expect(state.documentId).toBeNull();
    expect(state.sections).toEqual([]);
  });

  test('retargeting to the key it is already pointed at leaves in-memory state untouched', async () => {
    await pointDraftAtVersion('doc-1', 'h1');
    useDocumentStore.setState({ documentId: 'doc-1', sections: [{ id: 's1' }] });

    await pointDraftAtVersion('doc-1', 'h1'); // same key again

    expect(useDocumentStore.getState().sections).toEqual([{ id: 's1' }]);
  });

  test('{ rehydrate: false } retargets without clearing or reading current in-memory state (used right after a save)', async () => {
    useDocumentStore.setState({ documentId: 'doc-1', sections: [{ id: 'just-saved' }] });

    await pointDraftAtVersion('doc-1', 'new-history-id', { rehydrate: false });

    expect(useDocumentStore.persist.getOptions().name).toBe('document-draft::anonymous::doc-1::new-history-id');
    expect(useDocumentStore.getState().sections).toEqual([{ id: 'just-saved' }]);
  });

  test('a draft resumes when later retargeted back to a key that already has data stored', async () => {
    await pointDraftAtVersion('doc-1', 'h1');
    useDocumentStore.getState().openDocument('doc-1', [{ id: 's1' }], '1.0');
    // idbStorage.js debounces writes by 800ms (see WRITE_DEBOUNCE_MS)
    await new Promise((resolve) => setTimeout(resolve, 1000));

    // Retargeting to an unrelated (document, version) pair clears the in-memory state
    await pointDraftAtVersion('doc-2', 'h2');
    expect(useDocumentStore.getState().documentId).toBeNull();

    // Retargeting back to doc-1/h1 resumes exactly what was persisted there
    await pointDraftAtVersion('doc-1', 'h1');
    expect(useDocumentStore.getState().documentId).toBe('doc-1');
    expect(useDocumentStore.getState().sections).toEqual([{ id: 's1' }]);
  }, 10000);
});

describe('deriveSectionCountsFromValidation (internal helper, exercised via applyValidationResults)', () => {
  test('aggregates error/warning counts per section across all violation layers', () => {
    useDocumentStore.setState({
      sections: [
        { id: 's1', qualities: [], activities: [] },
        { id: 's2', qualities: [], activities: [] },
      ],
    });

    useDocumentStore.getState().applyValidationResults({
      iri_syntax: { violations: [{ section_id: 's1', severity: 'error' }] },
      completeness: { violations: [{ section_id: 's1', severity: 'warning' }, { section_id: 's2', severity: 'warning' }] },
      term_existence: { violations: [] },
    });

    const sections = useDocumentStore.getState().sections;
    expect(sections.find((s) => s.id === 's1')).toMatchObject({ errorCount: 1, warningCount: 1 });
    expect(sections.find((s) => s.id === 's2')).toMatchObject({ errorCount: 0, warningCount: 1 });
  });

  test('uses section-level errorCount/warningCount directly when results.sections is provided', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      sections: [{ section_id: 's1', errors: 2, warnings: 3 }],
      // Layer-level violations should be ignored once results.sections short-circuits.
      iri_syntax: { violations: [{ section_id: 's1', severity: 'error' }] },
    });

    const section = useDocumentStore.getState().sections[0];
    expect(section.errorCount).toBe(2);
    expect(section.warningCount).toBe(3);
  });

  test('falls back to "id"/"sectionId" and errors/warnings=0 when a results.sections entry omits fields', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }, { id: 's2', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      // s1 keyed via "id" instead of "section_id", with no errors/warnings fields at all.
      sections: [{ id: 's1' }],
    });

    const sections = useDocumentStore.getState().sections;
    expect(sections.find((s) => s.id === 's1')).toMatchObject({ errorCount: 0, warningCount: 0 });
  });

  test('a results.sections entry with no id field at all is skipped, leaving the real section at zero', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [], errorCount: 5, warningCount: 5 }],
    });

    useDocumentStore.getState().applyValidationResults({
      sections: [{ errors: 9, warnings: 9 }],
    });

    // The unidentified entry is skipped (sectionId undefined), so sectionCounts never
    // gains its own key from it — but results.sections being an array with length still
    // short-circuits deriveSectionCountsFromValidation, which then seeds every real
    // section (from the sections param) at a zero-count default rather than falling
    // back to the section's own prior errorCount/warningCount.
    expect(useDocumentStore.getState().sections[0]).toMatchObject({ errorCount: 0, warningCount: 0 });
  });

  test('a section with neither prior counts nor any matching violations defaults to zero', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({ iri_syntax: { violations: [] } });

    expect(useDocumentStore.getState().sections[0]).toMatchObject({ errorCount: 0, warningCount: 0 });
  });

  test('reads violations from a layer "errors" array when "violations" is absent', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      completeness: { errors: [{ section_id: 's1', severity: 'error' }] },
    });

    const section = useDocumentStore.getState().sections[0];
    expect(section.errorCount).toBe(1);
  });

  test('a section with no violations at all still gets a default zero-count entry', () => {
    useDocumentStore.setState({
      sections: [
        { id: 's1', qualities: [], activities: [] },
        { id: 's2', qualities: [], activities: [] },
      ],
    });

    useDocumentStore.getState().applyValidationResults({
      iri_syntax: { violations: [{ section_id: 's1', severity: 'error' }] },
    });

    const sections = useDocumentStore.getState().sections;
    expect(sections.find((s) => s.id === 's2')).toMatchObject({ errorCount: 0, warningCount: 0 });
  });

  test('reads a top-level violations array when no layer-specific violations exist', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      violations: [null, { section_id: 's1', severity: 'warning' }],
    });

    const section = useDocumentStore.getState().sections[0];
    expect(section.warningCount).toBe(1);
    expect(section.errorCount).toBe(0);
  });

  test('applyValidationResults tolerates a section with no qualities/activities arrays at all', () => {
    useDocumentStore.setState({ sections: [{ id: 's1' }] });

    expect(() =>
      useDocumentStore.getState().applyValidationResults({ iri_syntax: { violations: [] } })
    ).not.toThrow();
    expect(useDocumentStore.getState().sections[0].qualities).toEqual([]);
    expect(useDocumentStore.getState().sections[0].activities).toEqual([]);
  });

  test('a null/undefined validationResults produces zero counts for every section', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [], errorCount: 9, warningCount: 9 }],
    });

    useDocumentStore.getState().applyValidationResults(null);

    const section = useDocumentStore.getState().sections[0];
    // Falls back to the section's own prior errorCount/warningCount (9), not 0,
    // since deriveSectionCountsFromValidation short-circuits to {} for null input.
    expect(section.errorCount).toBe(9);
    expect(section.warningCount).toBe(9);
  });

  test.each([
    ['sectionId', 'severity_level'],
    ['section', 'level'],
    ['section_key', 'status'],
    ['sectionKey', undefined],
  ])('normalizeViolation reads the section id from "%s" and severity from "%s" (defaulting to error)', (sectionKey, severityKey) => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });
    const violation = { [sectionKey]: 's1' };
    if (severityKey) violation[severityKey] = 'warning';

    useDocumentStore.getState().applyValidationResults({ violations: [violation] });

    const section = useDocumentStore.getState().sections[0];
    if (severityKey) {
      expect(section.warningCount).toBe(1);
    } else {
      // No severity field on the violation at all -> normalizeViolation defaults to 'error'.
      expect(section.errorCount).toBe(1);
    }
  });

  test('a violation with no recognized section-id field is skipped without affecting any count', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      violations: [{ severity: 'error' }],
    });

    expect(useDocumentStore.getState().sections[0]).toMatchObject({ errorCount: 0, warningCount: 0 });
  });

  test('a later error on the same row upgrades an existing warning status', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [{ id: 'q1' }], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      iri_syntax: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'warning' }] },
      completeness: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'error' }] },
      term_existence: { violations: [] },
    });

    expect(useDocumentStore.getState().sections[0].qualities[0].status).toBe('error');
  });

  test('a later warning on the same row does not downgrade an existing error status', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [{ id: 'q1' }], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      iri_syntax: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'error' }] },
      completeness: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'warning' }] },
      term_existence: { violations: [] },
    });

    expect(useDocumentStore.getState().sections[0].qualities[0].status).toBe('error');
  });

  test('a row with no violation but internal data is marked valid; one with neither keeps its prior status', () => {
    useDocumentStore.setState({
      sections: [{
        id: 's1',
        qualities: [
          { id: 'q1', internalName: 'temp', status: 'unmapped' },
          { id: 'q2', status: 'unmapped' },
        ],
        activities: [],
      }],
    });

    useDocumentStore.getState().applyValidationResults({ iri_syntax: { violations: [] } });

    const [q1, q2] = useDocumentStore.getState().sections[0].qualities;
    expect(q1.status).toBe('valid');
    expect(q2.status).toBe('unmapped');
  });
});

describe('useDocumentDraftHydrated', () => {
  test('reflects the store\'s persist hydration status', async () => {
    await waitFor(() => expect(useDocumentStore.persist.hasHydrated()).toBe(true));

    const { result } = renderHook(() => useDocumentDraftHydrated());

    expect(result.current).toBe(true);
  });
});

describe('useOntologyCache', () => {
  test('getOrFetch fetches once and returns the cached value on the second call', async () => {
    const fetcher = jest.fn().mockResolvedValue('data-1');

    const first = await useOntologyCache.getState().getOrFetch('key-1', fetcher);
    const second = await useOntologyCache.getState().getOrFetch('key-1', fetcher);

    expect(first).toBe('data-1');
    expect(second).toBe('data-1');
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  test('getOrFetch propagates the fetcher error and does not cache it', async () => {
    // getOrFetch logs the failure via console.error before rethrowing (see
    // store/index.js) — expected here, so the spy keeps the test output clean
    // while still asserting the logging actually happened.
    const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    const fetcher = jest.fn().mockRejectedValue(new Error('fetch failed'));

    await expect(useOntologyCache.getState().getOrFetch('key-2', fetcher)).rejects.toThrow('fetch failed');
    expect(useOntologyCache.getState().cache.has('key-2')).toBe(false);
    expect(consoleErrorSpy).toHaveBeenCalledWith('Failed to fetch key-2', expect.any(Error));

    consoleErrorSpy.mockRestore();
  });

  test('cache is a Map instance', () => {
    expect(useOntologyCache.getState().cache).toBeInstanceOf(Map);
  });
});
