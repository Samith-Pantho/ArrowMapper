# Frontend Test & Coverage Results

```text
PASS src/tests/CascadingDropdowns.test.jsx (5.4 s)
PASS src/tests/App.test.jsx
PASS src/tests/shared.test.jsx
PASS src/tests/apiClient.test.js
PASS src/tests/store.test.js
PASS src/tests/maskName.test.js
PASS src/tests/MappingTable.test.jsx (10.068 s)
PASS src/tests/SaveConfirmationDialog.test.jsx (10.99 s)
PASS src/tests/pagesIndex.test.js (10.947 s)
PASS src/tests/ValidationPanel.test.jsx (11.212 s)
PASS src/tests/VersionHistorySidebar.test.jsx (12.251 s)
PASS src/tests/AppShell.test.jsx (16.948 s)
PASS src/tests/VersionComparisonDialog.test.jsx (16.198 s)
PASS src/tests/UserAuditLog.test.jsx (17.107 s)
PASS src/tests/OntologySection.test.jsx (18.174 s)
  ● Console

    console.error
      Warning: An update to OntologySection inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at OntologySection (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/src/components/editor/OntologySection.jsx:16:3)

      167 |       .catch((err) => console.error('Failed to load class mappings', err))
      168 |       .finally(() => {
    > 169 |         setLoadingMappings(false);
          |         ^
      170 |         isLoadingRef.current = false;
      171 |       });
      172 |   };

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at setLoadingMappings (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at src/components/editor/OntologySection.jsx:169:9

PASS src/tests/OntologyManagement.test.jsx (18.911 s)
PASS src/tests/AuditLogViewer.test.jsx (19.127 s)
PASS src/tests/Login.test.jsx (21.204 s)
PASS src/tests/UserManagement.test.jsx (21.158 s)
PASS src/tests/DocumentDashboard.test.jsx (26.619 s)
  ● Console

    console.error
      Failed to load documents Error: network down
          at Object.<anonymous> (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/src/tests/DocumentDashboard.test.jsx:137:53)
          at Promise.then.completed (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

       97 |       setTotalRows(response.data.total ?? items.length);
       98 |     } catch (err) {
    >  99 |       console.error('Failed to load documents', err);
          |               ^
      100 |       setError('Unable to load documents.');
      101 |     } finally {
      102 |       setLoading(false);

      at fetchDocuments (src/pages/DocumentDashboard.jsx:99:15)

PASS src/tests/DocumentWorkspace.test.jsx (30.27 s)
  ● Console

    console.error
      Failed to load document Error: network down
          at Object.<anonymous> (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/src/tests/DocumentWorkspace.test.jsx:347:48)
          at Promise.then.completed (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

      709 |       baselineRef.current = 'loaded'; // keep non-null so old checks don't break
      710 |     } catch (err) {
    > 711 |       console.error('Failed to load document', err);
          |               ^
      712 |       setLoadError('Unable to load document.');
      713 |     } finally {
      714 |       setLoadingDoc(false);

      at loadDocument (src/pages/DocumentWorkspace.jsx:711:15)

    console.error
      Validation failed Error: boom
          at Object.<anonymous> (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/src/tests/DocumentWorkspace.test.jsx:566:49)
          at Promise.then.completed (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

      248 |       setValidationStale(false);
      249 |     } catch (err) {
    > 250 |       console.error('Validation failed', err);
          |               ^
      251 |       setValidationError('Validation request failed. Please try again.');
      252 |     } finally {
      253 |       setValidationLoading(false);

      at handleValidate (src/pages/DocumentWorkspace.jsx:250:15)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.warn
      No routes matched location "/dashboard"

      946 |     await screen.findByTestId('ontology-section');
      947 |
    > 948 |     await user.click(screen.getByTestId('ArrowBackIcon').closest('button'));
          |     ^
      949 |     // Navigation itself isn't observable without a dashboard route mounted; the click
      950 |     // just needs to not throw, exercising the onClick handler.
      951 |   });

      at Object.warning [as UNSAFE_warning] (node_modules/@remix-run/router/history.ts:501:49)
      at useRoutesImpl (node_modules/react-router/lib/hooks.tsx:451:5)
      at useRoutes (node_modules/react-router/lib/hooks.tsx:344:10)
      at Routes (node_modules/react-router/lib/components.tsx:515:10)
      at renderWithHooks (node_modules/react-dom/cjs/react-dom.development.js:15486:18)
      at updateFunctionComponent (node_modules/react-dom/cjs/react-dom.development.js:19617:20)
      at beginWork (node_modules/react-dom/cjs/react-dom.development.js:21640:16)
      at beginWork$1 (node_modules/react-dom/cjs/react-dom.development.js:27465:14)
      at performUnitOfWork (node_modules/react-dom/cjs/react-dom.development.js:26599:12)
      at workLoopSync (node_modules/react-dom/cjs/react-dom.development.js:26505:5)
      at renderRootSync (node_modules/react-dom/cjs/react-dom.development.js:26473:7)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25777:74)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentWorkspace.test.jsx:948:5)

PASS src/tests/CrossCompanyComparison.test.jsx (32.646 s)
PASS src/tests/CompanyManagement.test.jsx (39.239 s)
PASS src/tests/OntologyBuilder.test.jsx (42.082 s)
  ● Console

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/home/xsh897/Development/ArrowMapper/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

------------------------------|---------|----------|---------|---------|---------------------------------------------------------------------------------------------------------------
File                          | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s                                                                                             
------------------------------|---------|----------|---------|---------|---------------------------------------------------------------------------------------------------------------
All files                     |   95.51 |    85.96 |      97 |   97.64 |                                                                                                               
 src                          |     100 |      100 |     100 |     100 |                                                                                                               
  App.jsx                     |     100 |      100 |     100 |     100 |                                                                                                               
  theme.js                    |     100 |      100 |     100 |     100 |                                                                                                               
 src/api                      |     100 |      100 |     100 |     100 |                                                                                                               
  client.js                   |     100 |      100 |     100 |     100 |                                                                                                               
 src/components               |     100 |      100 |     100 |     100 |                                                                                                               
  AppShell.jsx                |     100 |      100 |     100 |     100 |                                                                                                               
  shared.jsx                  |     100 |      100 |     100 |     100 |                                                                                                               
 src/components/editor        |    96.7 |    91.62 |   99.31 |     100 |                                                                                                               
  CascadingDropdowns.jsx      |     100 |    82.35 |     100 |     100 | 33-36                                                                                                         
  MappingTable.jsx            |   98.59 |       98 |     100 |     100 | 11-12                                                                                                         
  OntologySection.jsx         |   97.27 |    98.66 |   96.66 |     100 | 62,184                                                                                                        
  SaveConfirmationDialog.jsx  |     100 |      100 |     100 |     100 |                                                                                                               
  ValidationPanel.jsx         |     100 |    95.94 |     100 |     100 | 55-56                                                                                                         
  VersionComparisonDialog.jsx |   94.93 |    84.74 |     100 |     100 | 57,64-70,81,89-99,108-109,113-119,122,136,149-151,170-172,300,306-307,311-314,361,388-466,504-506,570,636-638 
  VersionHistorySidebar.jsx   |     100 |      100 |     100 |     100 |                                                                                                               
 src/pages                    |   93.39 |    79.42 |   94.26 |   95.79 |                                                                                                               
  CrossCompanyComparison.jsx  |   94.29 |    81.94 |   97.18 |   99.48 | 503                                                                                                           
  DocumentDashboard.jsx       |   79.43 |     81.7 |    75.6 |   80.74 | 52-60,64-69,74-78,158-180,430,476-477                                                                         
  DocumentWorkspace.jsx       |   95.67 |     76.8 |   97.47 |   98.19 | 327-333,478                                                                                                   
  Login.jsx                   |     100 |      100 |     100 |     100 |                                                                                                               
  UserAuditLog.jsx            |   98.52 |    73.52 |   95.83 |    98.3 | 121                                                                                                           
  index.js                    |       0 |        0 |       0 |       0 |                                                                                                               
 src/pages/admin              |   95.82 |       90 |   97.16 |   97.39 |                                                                                                               
  AuditLogViewer.jsx          |   97.26 |    71.05 |   92.85 |   96.87 | 115-124                                                                                                       
  CompanyManagement.jsx       |   98.82 |    98.14 |     100 |     100 | 137                                                                                                           
  OntologyBuilder.jsx         |    93.7 |    86.48 |   95.83 |   94.73 | 430-442,475-484                                                                                               
  OntologyManagement.jsx      |    95.8 |    94.04 |     100 |     100 | 184-185,299-313,440                                                                                           
  UserManagement.jsx          |   98.66 |    98.21 |     100 |     100 | 22                                                                                                            
  index.js                    |       0 |        0 |       0 |       0 |                                                                                                               
 src/store                    |   96.94 |    70.87 |     100 |     100 |                                                                                                               
  index.js                    |   96.94 |    70.87 |     100 |     100 | 4-9,23-29,40-44,58,112,142,205-209,219-227                                                                    
 src/utils                    |     100 |      100 |     100 |     100 |                                                                                                               
  maskName.js                 |     100 |      100 |     100 |     100 |                                                                                                               
------------------------------|---------|----------|---------|---------|---------------------------------------------------------------------------------------------------------------

Test Suites: 24 passed, 24 total
Tests:       533 passed, 533 total
Snapshots:   0 total
Time:        43.544 s
Ran all test suites.
```
