import { useAuthStore, useDocumentStore, useOntologyCache } from '../store/index';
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

  test('applyValidationResults sets section counts and per-row status from violations', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [{ id: 'q1' }], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      owl: { violations: [{ section_id: 's1', row_id: 'q1', severity: 'error' }] },
      shacl: { violations: [] },
      uri: { violations: [] },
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
      owl: { violations: [{ section_id: 's1', severity: 'error' }] },
      shacl: { violations: [{ section_id: 's1', severity: 'warning' }, { section_id: 's2', severity: 'warning' }] },
      uri: { violations: [] },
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
      owl: { violations: [{ section_id: 's1', severity: 'error' }] },
    });

    const section = useDocumentStore.getState().sections[0];
    expect(section.errorCount).toBe(2);
    expect(section.warningCount).toBe(3);
  });

  test('reads violations from a layer "errors" array when "violations" is absent', () => {
    useDocumentStore.setState({
      sections: [{ id: 's1', qualities: [], activities: [] }],
    });

    useDocumentStore.getState().applyValidationResults({
      idoConsistency: { errors: [{ section_id: 's1', severity: 'error' }] },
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
      owl: { violations: [{ section_id: 's1', severity: 'error' }] },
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
