import axios from 'axios';
import toast from 'react-hot-toast';
import apiClient, {
  authAPI, companiesAPI, usersAPI, documentsAPI, versionsAPI,
  ontologyAPI, validationAPI, comparisonAPI, auditAPI,
} from '../api/client';
import { useAuthStore } from '../store';

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

const okResponse = (config) => Promise.resolve({
  data: {}, status: 200, statusText: 'OK', headers: {}, config,
});

let adapter;

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  useAuthStore.setState({ accessToken: null });
  adapter = jest.fn(okResponse);
  apiClient.defaults.adapter = adapter;
});

describe('request interceptor', () => {
  test('adds an Authorization header when a token is present in the store', async () => {
    useAuthStore.setState({ accessToken: 'abc123' });

    await apiClient.get('/whatever');

    expect(adapter.mock.calls[0][0].headers.Authorization).toBe('Bearer abc123');
  });

  test('does not add an Authorization header when no token is present', async () => {
    await apiClient.get('/whatever');

    expect(adapter.mock.calls[0][0].headers.Authorization).toBeUndefined();
  });

  test('request interceptor rejection handler passes through request-setup errors', async () => {
    // Register a second request interceptor (runs before the app's own, since axios
    // runs request interceptors in reverse-registration order) that always rejects,
    // to exercise the app interceptor's own `(error) => Promise.reject(error)` branch.
    const badInterceptorId = apiClient.interceptors.request.use(
      () => Promise.reject(new Error('bad config'))
    );

    await expect(apiClient.get('/whatever')).rejects.toThrow('bad config');
    expect(adapter).not.toHaveBeenCalled();

    apiClient.interceptors.request.eject(badInterceptorId);
  });
});

describe('response interceptor', () => {
  test('on 401, refreshes the token and retries the original request', async () => {
    sessionStorage.setItem('refresh_token', 'old-refresh');
    jest.spyOn(axios, 'post').mockResolvedValue({
      data: { access_token: 'new-access', refresh_token: 'new-refresh' },
    });

    let calls = 0;
    adapter.mockImplementation((config) => {
      calls += 1;
      if (calls === 1) {
        const error = new Error('Unauthorized');
        error.config = config;
        error.response = { status: 401, data: {} };
        return Promise.reject(error);
      }
      return okResponse(config);
    });

    const response = await apiClient.get('/documents');

    expect(axios.post).toHaveBeenCalledWith(
      expect.stringContaining('/auth/refresh'),
      { current_token: 'old-refresh' }
    );
    expect(adapter).toHaveBeenCalledTimes(2);
    expect(response.status).toBe(200);
    expect(sessionStorage.getItem('refresh_token')).toBe('new-refresh');
  });

  test('on 401 with a failing refresh, logs out and redirects to /login', async () => {
    sessionStorage.setItem('refresh_token', 'old-refresh');
    jest.spyOn(axios, 'post').mockRejectedValue(new Error('refresh failed'));
    const logoutSpy = jest.spyOn(useAuthStore.getState(), 'logout').mockResolvedValue();
    delete window.location;
    window.location = { href: '' };

    adapter.mockImplementation((config) => {
      const error = new Error('Unauthorized');
      error.config = config;
      error.response = { status: 401, data: {} };
      return Promise.reject(error);
    });

    await expect(apiClient.get('/documents')).rejects.toThrow();

    expect(logoutSpy).toHaveBeenCalled();
    expect(window.location.href).toBe('/login');
  });

  test('on 401 with no stored refresh token, logs out and redirects to /login without calling refresh', async () => {
    // sessionStorage has no 'refresh_token' entry at all.
    jest.spyOn(axios, 'post');
    const logoutSpy = jest.spyOn(useAuthStore.getState(), 'logout').mockResolvedValue();
    delete window.location;
    window.location = { href: '' };

    adapter.mockImplementation((config) => {
      const error = new Error('Unauthorized');
      error.config = config;
      error.response = { status: 401, data: {} };
      return Promise.reject(error);
    });

    await expect(apiClient.get('/documents')).rejects.toThrow('No refresh token');

    expect(axios.post).not.toHaveBeenCalled();
    expect(logoutSpy).toHaveBeenCalled();
    expect(window.location.href).toBe('/login');
  });

  test('on 429, shows a rate-limit toast', async () => {
    adapter.mockImplementation((config) => {
      const error = new Error('Too Many Requests');
      error.config = config;
      error.response = { status: 429, data: {} };
      return Promise.reject(error);
    });

    await expect(apiClient.get('/documents')).rejects.toThrow();

    expect(toast.error).toHaveBeenCalledWith('Rate limit exceeded. Please wait a moment and try again.');
  });
});

describe('API modules build the expected requests', () => {
  test('authAPI.login posts to /auth/login with email and password', async () => {
    await authAPI.login('user@example.com', 'secret');

    const config = adapter.mock.calls[0][0];
    expect(config.url).toBe('/auth/login');
    expect(config.method).toBe('post');
    expect(JSON.parse(config.data)).toEqual({ email: 'user@example.com', password: 'secret' });
  });

  test('documentsAPI.getDocuments builds pagination and filter params', async () => {
    await documentsAPI.getDocuments(2, 10, 'active', 'foo', '2026-01-01', '2026-02-01', 'company-1');

    const config = adapter.mock.calls[0][0];
    expect(config.url).toBe('/documents');
    expect(config.params).toEqual({
      skip: 20, limit: 10, status: 'active', q: 'foo',
      from_date: '2026-01-01', to_date: '2026-02-01', company_id: 'company-1',
    });
  });

  test('documentsAPI.getDocuments omits optional filters when not provided', async () => {
    await documentsAPI.getDocuments();

    const config = adapter.mock.calls[0][0];
    expect(config.params).toEqual({ skip: 0, limit: 20 });
  });

  test('ontologyAPI.loadOntology overrides the default JSON Content-Type for a multipart upload', async () => {
    // In this jsdom test environment axios's Node-adapter FormData detection doesn't
    // recognize jsdom's native FormData (that only works reliably in a real browser),
    // so the resolved header isn't literally undefined here — but it proves the point
    // that matters: our explicit override replaces the apiClient default of
    // 'application/json', which would otherwise corrupt a multipart upload.
    const formData = new FormData();
    formData.append('pca_file', new Blob(['data']), 'file.ttl');

    await ontologyAPI.loadOntology(formData, {});

    const config = adapter.mock.calls[0][0];
    expect(config.headers['Content-Type']).not.toBe('application/json');
  });
});

describe('authAPI', () => {
  test.each([
    ['signup', () => authAPI.signup('new@example.com', 'secret123', 'Full Name', 'c1'), (c) => {
      expect(c.url).toBe('/auth/signup');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({
        email: 'new@example.com', password: 'secret123', full_name: 'Full Name', company_id: 'c1',
      });
    }],
    ['refresh', () => authAPI.refresh('old-refresh'), (c) => {
      expect(c.url).toBe('/auth/refresh');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({ current_token: 'old-refresh' });
    }],
    ['logout', () => authAPI.logout(), (c) => {
      expect(c.url).toBe('/auth/logout');
      expect(c.method).toBe('post');
    }],
    ['getMe', () => authAPI.getMe(), (c) => {
      expect(c.url).toBe('/auth/me');
      expect(c.method).toBe('get');
    }],
    ['getCompaniesPublic', () => authAPI.getCompaniesPublic(), (c) => {
      expect(c.url).toBe('/auth/companies');
      expect(c.method).toBe('get');
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('companiesAPI', () => {
  test.each([
    ['getCompanies', () => companiesAPI.getCompanies(), (c) => {
      expect(c.url).toBe('/companies');
      expect(c.method).toBe('get');
    }],
    ['getCompany', () => companiesAPI.getCompany('c1'), (c) => {
      expect(c.url).toBe('/companies/c1');
      expect(c.method).toBe('get');
    }],
    ['createCompany', () => companiesAPI.createCompany({ name: 'Acme' }), (c) => {
      expect(c.url).toBe('/companies');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({ name: 'Acme' });
    }],
    ['updateCompany', () => companiesAPI.updateCompany('c1', { name: 'New' }), (c) => {
      expect(c.url).toBe('/companies/c1');
      expect(c.method).toBe('put');
      expect(JSON.parse(c.data)).toEqual({ name: 'New' });
    }],
    ['deleteCompany', () => companiesAPI.deleteCompany('c1'), (c) => {
      expect(c.url).toBe('/companies/c1');
      expect(c.method).toBe('delete');
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('usersAPI', () => {
  test.each([
    ['getUsers', () => usersAPI.getUsers({ role: 'admin' }), (c) => {
      expect(c.url).toBe('/users');
      expect(c.method).toBe('get');
      expect(c.params).toEqual({ role: 'admin' });
    }],
    ['updateRole', () => usersAPI.updateRole('u1', 'admin'), (c) => {
      expect(c.url).toBe('/users/u1/role');
      expect(c.method).toBe('patch');
      expect(JSON.parse(c.data)).toEqual({ role: 'admin' });
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('documentsAPI (remaining wrappers)', () => {
  test.each([
    ['getArchived', () => documentsAPI.getArchived(), (c) => {
      expect(c.url).toBe('/documents');
      expect(c.method).toBe('get');
      expect(c.params).toEqual({ status: 'archived' });
    }],
    ['getDocument', () => documentsAPI.getDocument('d1'), (c) => {
      expect(c.url).toBe('/documents/d1');
      expect(c.method).toBe('get');
    }],
    ['createDocument', () => documentsAPI.createDocument({ name: 'doc' }), (c) => {
      expect(c.url).toBe('/documents');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({ name: 'doc' });
    }],
    ['deleteDocument', () => documentsAPI.deleteDocument('d1'), (c) => {
      expect(c.url).toBe('/documents/d1');
      expect(c.method).toBe('delete');
    }],
    ['exportDocument without a versionId', () => documentsAPI.exportDocument('d1'), (c) => {
      expect(c.url).toBe('/documents/d1/export');
      expect(c.method).toBe('get');
      expect(c.params).toEqual({});
    }],
    ['exportDocument with a versionId', () => documentsAPI.exportDocument('d1', 'v1'), (c) => {
      expect(c.url).toBe('/documents/d1/export');
      expect(c.params).toEqual({ version_id: 'v1' });
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('versionsAPI', () => {
  test.each([
    ['getVersions', () => versionsAPI.getVersions('d1'), (c) => {
      expect(c.url).toBe('/documents/d1/versions');
      expect(c.method).toBe('get');
    }],
    ['getVersion', () => versionsAPI.getVersion('d1', 'v1'), (c) => {
      expect(c.url).toBe('/documents/d1/versions/v1');
      expect(c.method).toBe('get');
    }],
    ['getLatestVersion', () => versionsAPI.getLatestVersion('d1'), (c) => {
      expect(c.url).toBe('/documents/d1/versions/latest');
      expect(c.method).toBe('get');
    }],
    ['saveVersion', () => versionsAPI.saveVersion('d1', { a: 1 }), (c) => {
      expect(c.url).toBe('/documents/d1/versions');
      expect(c.method).toBe('put');
      expect(JSON.parse(c.data)).toEqual({ a: 1 });
    }],
    ['createVersion', () => versionsAPI.createVersion('d1', { a: 1 }), (c) => {
      expect(c.url).toBe('/documents/d1/versions');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({ a: 1 });
    }],
    ['getResponseJson', () => versionsAPI.getResponseJson('d1', 'v1'), (c) => {
      expect(c.url).toBe('/documents/d1/versions/v1/response');
      expect(c.method).toBe('get');
    }],
    ['exportVersion', () => versionsAPI.exportVersion('d1', 'v1'), (c) => {
      expect(c.url).toBe('/documents/d1/versions/v1/export');
      expect(c.method).toBe('get');
      expect(c.responseType).toBe('blob');
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('ontologyAPI (remaining wrappers)', () => {
  test.each([
    ['getStatus', () => ontologyAPI.getStatus(), (c) => {
      expect(c.url).toBe('/ontology/status');
      expect(c.method).toBe('get');
    }],
    ['getPcaClasses', () => ontologyAPI.getPcaClasses(), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/classes');
    }],
    ['getPcaQualities', () => ontologyAPI.getPcaQualities('cls1'), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/qualities');
      expect(c.params).toEqual({ pca_class_uri: 'cls1' });
    }],
    ['getPcaActivities', () => ontologyAPI.getPcaActivities('cls1'), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/activities');
      expect(c.params).toEqual({ pca_class_uri: 'cls1' });
    }],
    ['getAllQualities', () => ontologyAPI.getAllQualities(), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/all-qualities');
    }],
    ['getAllActivities', () => ontologyAPI.getAllActivities(), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/all-activities');
    }],
    ['getNamedGraphs', () => ontologyAPI.getNamedGraphs(), (c) => {
      expect(c.url).toBe('/ontology/named-graphs');
    }],
    ['getCustomStatus without a repository', () => ontologyAPI.getCustomStatus('ng1'), (c) => {
      expect(c.url).toBe('/ontology/custom-status');
      expect(c.params).toEqual({ named_graph: 'ng1' });
    }],
    ['getCustomStatus with a repository', () => ontologyAPI.getCustomStatus('ng1', 'repo1'), (c) => {
      expect(c.params).toEqual({ named_graph: 'ng1', repository: 'repo1' });
    }],
    ['generateOntology', () => ontologyAPI.generateOntology({ a: 1 }), (c) => {
      expect(c.url).toBe('/ontology/generate');
      expect(c.method).toBe('post');
      expect(JSON.parse(c.data)).toEqual({ a: 1 });
    }],
    ['downloadOntologyFile', () => ontologyAPI.downloadOntologyFile('f1'), (c) => {
      expect(c.url).toBe('/ontology/download/f1');
      expect(c.responseType).toBe('blob');
    }],
    ['getMappedClasses', () => ontologyAPI.getMappedClasses(), (c) => {
      expect(c.url).toBe('/ontology/mapped-classes');
    }],
    ['getMappedClassesWithLabels', () => ontologyAPI.getMappedClassesWithLabels(), (c) => {
      expect(c.url).toBe('/ontology/mapped-classes-with-labels');
    }],
    ['getClassMappings', () => ontologyAPI.getClassMappings('cls1'), (c) => {
      expect(c.url).toBe('/ontology/class-mappings');
      expect(c.params).toEqual({ class_uri: 'cls1' });
    }],
    ['listFiles', () => ontologyAPI.listFiles(0, 10), (c) => {
      expect(c.url).toBe('/ontology/files');
      expect(c.params).toEqual({ skip: 0, limit: 10 });
    }],
    ['getPcaRdlVersion', () => ontologyAPI.getPcaRdlVersion(), (c) => {
      expect(c.url).toBe('/ontology/pca-rdl/version');
    }],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});

describe('validationAPI', () => {
  test.each([
    ['validateInline', () => validationAPI.validateInline({ a: 1 }), '/validation/inline'],
    ['validateOwl', () => validationAPI.validateOwl({ a: 1 }), '/validation/owl'],
    ['validateShacl', () => validationAPI.validateShacl({ a: 1 }), '/validation/shacl'],
    ['verifyUris', () => validationAPI.verifyUris({ a: 1 }), '/validation/uri-verify'],
    ['checkIdoConsistency', () => validationAPI.checkIdoConsistency({ a: 1 }), '/validation/ido-consistency'],
    ['validateAll', () => validationAPI.validateAll({ a: 1 }), '/validation/validate'],
    ['autoCorrect', () => validationAPI.autoCorrect({ a: 1 }), '/validation/auto-correct'],
  ])('%s posts to %s with the given payload', async (_name, callFn, expectedUrl) => {
    await callFn();
    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe(expectedUrl);
    expect(c.method).toBe('post');
    expect(JSON.parse(c.data)).toEqual({ a: 1 });
  });

  test('getCorrections fetches corrections for a document', async () => {
    await validationAPI.getCorrections('d1');

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/validation/corrections/d1');
    expect(c.method).toBe('get');
  });
});

describe('comparisonAPI', () => {
  test('getComparison builds a query string with repeated company_ids and a mapping_type', async () => {
    await comparisonAPI.getComparison(['c1', 'c2'], 'activity');

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/?company_ids=c1&company_ids=c2&mapping_type=activity');
    expect(c.method).toBe('get');
  });

  test('getComparison defaults mapping_type to "quality"', async () => {
    await comparisonAPI.getComparison(['c1']);

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/?company_ids=c1&mapping_type=quality');
  });

  test('getComparison tolerates an undefined companyIds list', async () => {
    await comparisonAPI.getComparison();

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/?mapping_type=quality');
  });

  test('exportComparison builds a query string and requests a blob', async () => {
    await comparisonAPI.exportComparison(['c1', 'c2']);

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/export?company_ids=c1&company_ids=c2');
    expect(c.responseType).toBe('blob');
  });

  test('exportComparison tolerates an undefined companyIds list', async () => {
    await comparisonAPI.exportComparison();

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/export?');
  });

  test('getMyClasses fetches the current company classes', async () => {
    await comparisonAPI.getMyClasses();

    expect(adapter.mock.calls[0][0].url).toBe('/comparison/my-classes');
  });

  test('getClassVersions builds class_uri/company_id params', async () => {
    await comparisonAPI.getClassVersions('cls1', 'c1');

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/class-versions');
    expect(c.params).toEqual({ class_uri: 'cls1', company_id: 'c1' });
  });

  test('getVersionClassData builds version_id/class_uri params', async () => {
    await comparisonAPI.getVersionClassData('v1', 'cls1');

    const c = adapter.mock.calls[0][0];
    expect(c.url).toBe('/comparison/version-class-data');
    expect(c.params).toEqual({ version_id: 'v1', class_uri: 'cls1' });
  });
});

describe('auditAPI', () => {
  test.each([
    ['getLogs', () => auditAPI.getLogs({ page: 1 }), (c) => {
      expect(c.url).toBe('/audit');
      expect(c.params).toEqual({ page: 1 });
    }],
    ['getActions', () => auditAPI.getActions(), (c) => expect(c.url).toBe('/audit/actions')],
    ['getTypes', () => auditAPI.getTypes(), (c) => expect(c.url).toBe('/audit/types')],
    ['getUsers', () => auditAPI.getUsers(), (c) => expect(c.url).toBe('/audit/users')],
  ])('%s builds the expected request', async (_name, callFn, assertFn) => {
    await callFn();
    assertFn(adapter.mock.calls[0][0]);
  });
});
