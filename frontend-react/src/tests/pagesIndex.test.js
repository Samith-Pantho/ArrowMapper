import * as pages from '../pages';
import * as adminPages from '../pages/admin';

describe('pages barrel exports', () => {
  test('re-exports every top-level page component', () => {
    expect(pages.LoginPage).toBeDefined();
    expect(pages.DocumentDashboard).toBeDefined();
    expect(pages.DocumentWorkspace).toBeDefined();
    expect(pages.CrossCompanyComparison).toBeDefined();
    expect(pages.UserAuditLog).toBeDefined();
  });
});

describe('pages/admin barrel exports', () => {
  test('re-exports every admin page component', () => {
    expect(adminPages.OntologyManagement).toBeDefined();
    expect(adminPages.OntologyBuilder).toBeDefined();
    expect(adminPages.AuditLogViewer).toBeDefined();
    expect(adminPages.CompanyManagement).toBeDefined();
    expect(adminPages.UserManagement).toBeDefined();
  });
});
