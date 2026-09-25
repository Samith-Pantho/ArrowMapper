# Frontend Test & Coverage Results

```text
PASS src/tests/store.test.js (88.357 s)
PASS src/tests/apiClient.test.js (94.392 s)
PASS src/tests/App.test.jsx (146.337 s)
PASS src/tests/CascadingDropdowns.test.jsx (150.677 s)
PASS src/tests/maskName.test.js (27.273 s)
PASS src/tests/shared.test.jsx (105.767 s)
PASS src/tests/ValidationPanel.test.jsx (704.111 s)
PASS src/tests/SaveConfirmationDialog.test.jsx (558.701 s)
PASS src/tests/VersionHistorySidebar.test.jsx (629.783 s)
PASS src/tests/AppShell.test.jsx (756.071 s)
PASS src/tests/VersionComparisonDialog.test.jsx (761.711 s)
PASS src/tests/MappingTable.test.jsx (766.097 s)
PASS src/tests/OntologyManagement.test.jsx (789.385 s)
PASS src/tests/OntologySection.test.jsx (792.308 s)
  ● Console

    console.error
      Warning: An update to OntologySection inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at OntologySection (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/components/editor/OntologySection.jsx:16:3)

      172 |       .catch((err) => console.error('Failed to load class mappings', err))
      173 |       .finally(() => {
    > 174 |         setLoadingMappings(false);
          |         ^
      175 |         isLoadingRef.current = false;
      176 |       });
      177 |   };

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at setLoadingMappings (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at src/components/editor/OntologySection.jsx:174:9

FAIL src/tests/Login.test.jsx (796.772 s)
  ● LoginPage › a 429 from the signup API shows the rate-limit message

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      141 |   });
      142 |
    > 143 |   test('a 429 from the signup API shows the rate-limit message', async () => {
          |   ^
      144 |     const user = userEvent.setup();
      145 |     authAPI.signup.mockRejectedValue({ response: { status: 429 } });
      146 |     renderLogin();

      at src/tests/Login.test.jsx:143:3
      at Object.<anonymous> (src/tests/Login.test.jsx:58:1)

FAIL src/tests/UserAuditLog.test.jsx (798.411 s)
  ● Console

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      125 |     await waitFor(() => expect(auditAPI.getActions).toHaveBeenCalled());
      126 |
    > 127 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      128 |     expect(await screen.findByRole('option', { name: 'LOGIN' })).toBeInTheDocument();
      129 |     expect(screen.getByRole('option', { name: 'LOGOUT' })).toBeInTheDocument();
      130 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:127:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      125 |     await waitFor(() => expect(auditAPI.getActions).toHaveBeenCalled());
      126 |
    > 127 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      128 |     expect(await screen.findByRole('option', { name: 'LOGIN' })).toBeInTheDocument();
      129 |     expect(screen.getByRole('option', { name: 'LOGOUT' })).toBeInTheDocument();
      130 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:127:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      130 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));
      131 |
    > 132 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      133 |     expect(await screen.findByRole('option', { name: 'success' })).toBeInTheDocument();
      134 |     expect(screen.getByRole('option', { name: 'error' })).toBeInTheDocument();
      135 |     expect(screen.getByRole('option', { name: 'info' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:132:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      130 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));
      131 |
    > 132 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      133 |     expect(await screen.findByRole('option', { name: 'success' })).toBeInTheDocument();
      134 |     expect(screen.getByRole('option', { name: 'error' })).toBeInTheDocument();
      135 |     expect(screen.getByRole('option', { name: 'info' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:132:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      141 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));
      142 |
    > 143 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      144 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      145 |
      146 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:143:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      141 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));
      142 |
    > 143 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      144 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      145 |
      146 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:143:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      144 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      145 |
    > 146 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      147 |     await user.click(await screen.findByRole('option', { name: 'error' }));
      148 |
      149 |     const fromInput = screen.getByLabelText('From');

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:146:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      144 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      145 |
    > 146 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      147 |     await user.click(await screen.findByRole('option', { name: 'error' }));
      148 |
      149 |     const fromInput = screen.getByLabelText('From');

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:146:5)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Button (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Button/Button.js:231:30)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(GridRoot) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(GridPreferencesPanel) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridPreferencesPanel (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/panel/GridPreferencesPanel.js:20:59)
          at GridHeader (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridHeader.js:15:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGridVirtualScroller) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGridVirtualScroller) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:58:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridOverlays inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridOverlays (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridOverlays.js:99:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/rows/useGridRows.js:421:24
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at node_modules/@mui/x-data-grid/node/hooks/features/rows/useGridRows.js:427:24
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:70:20
      at Object.unstable_applyFilters (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:98:5)
      at Object.current (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:332:22)
      at EventManager.enhancedHandler (node_modules/@mui/x-data-grid/node/hooks/utils/useGridApiEventHandler.js:43:31)
      at EventManager.emit (node_modules/@mui/x-data-grid/node/utils/EventManager.js:63:18)
      at Object.publishEvent (node_modules/@mui/x-data-grid/node/hooks/core/useGridApiInitialization.js:97:40)
      at Object.registerStrategyProcessor (node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridStrategyProcessing.js:80:22)
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:13:20
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:23:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at Object.unstable_applyFilters (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:99:20)
      at Object.current (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:332:22)
      at EventManager.enhancedHandler (node_modules/@mui/x-data-grid/node/hooks/utils/useGridApiEventHandler.js:43:31)
      at EventManager.emit (node_modules/@mui/x-data-grid/node/utils/EventManager.js:63:18)
      at Object.publishEvent (node_modules/@mui/x-data-grid/node/hooks/core/useGridApiInitialization.js:97:40)
      at Object.registerStrategyProcessor (node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridStrategyProcessing.js:80:22)
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:13:20
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:23:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserAuditLog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/UserAuditLog.jsx:21:28)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/pagination/useGridPaginationModel.js:174:20
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      302 |     await waitFor(() => expect(auditAPI.getTypes).toHaveBeenCalled());
      303 |
    > 304 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      305 |
      306 |     expect(await screen.findByRole('option', { name: 'other' })).toBeInTheDocument();
      307 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:304:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      302 |     await waitFor(() => expect(auditAPI.getTypes).toHaveBeenCalled());
      303 |
    > 304 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      305 |
      306 |     expect(await screen.findByRole('option', { name: 'other' })).toBeInTheDocument();
      307 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:304:5)

  ● UserAuditLog › applying filters re-fetches logs with the selected action, type, and dates

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      136 |   });
      137 |
    > 138 |   test('applying filters re-fetches logs with the selected action, type, and dates', async () => {
          |   ^
      139 |     const user = userEvent.setup();
      140 |     renderPage();
      141 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

      at src/tests/UserAuditLog.test.jsx:138:3
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:83:1)

FAIL src/tests/UserManagement.test.jsx (801.425 s)
  ● Console

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at td
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableCell (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableCell/TableCell.js:108:59)
          at tr
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableRow/TableRow.js:70:59)
          at UserRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:38:20)
          at tbody
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableBody/TableBody.js:44:59)
          at table
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Table (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Table/Table.js:61:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableContainer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableContainer/TableContainer.js:40:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:155:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at td
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableCell (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableCell/TableCell.js:108:59)
          at tr
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableRow/TableRow.js:70:59)
          at UserRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:38:20)
          at tbody
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableBody/TableBody.js:44:59)
          at table
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Table (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Table/Table.js:61:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableContainer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableContainer/TableContainer.js:40:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:155:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at td
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableCell (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableCell/TableCell.js:108:59)
          at tr
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableRow/TableRow.js:70:59)
          at UserRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:38:20)
          at tbody
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableBody/TableBody.js:44:59)
          at table
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Table (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Table/Table.js:61:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableContainer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableContainer/TableContainer.js:40:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:155:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at td
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableCell (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableCell/TableCell.js:108:59)
          at tr
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableRow/TableRow.js:70:59)
          at UserRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:38:20)
          at tbody
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableBody/TableBody.js:44:59)
          at table
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Table (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Table/Table.js:61:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableContainer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableContainer/TableContainer.js:40:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:155:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at td
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableCell (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableCell/TableCell.js:108:59)
          at tr
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableRow/TableRow.js:70:59)
          at UserRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:38:20)
          at tbody
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableBody/TableBody.js:44:59)
          at table
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Table (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Table/Table.js:61:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TableContainer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/TableContainer/TableContainer.js:40:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at UserManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/UserManagement.jsx:155:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

  ● UserManagement › shows the disabled/saving state while a role update is in flight

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      274 |   });
      275 |
    > 276 |   test('shows the disabled/saving state while a role update is in flight', async () => {
          |   ^
      277 |     const user = userEvent.setup();
      278 |     let resolveUpdate;
      279 |     usersAPI.updateRole.mockReturnValue(new Promise((resolve) => { resolveUpdate = resolve; }));

      at src/tests/UserManagement.test.jsx:276:3
      at Object.<anonymous> (src/tests/UserManagement.test.jsx:67:1)

FAIL src/tests/AuditLogViewer.test.jsx (809.782 s)
  ● Console

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      127 |     await waitFor(() => expect(auditAPI.getUsers).toHaveBeenCalled());
      128 |
    > 129 |     await user.click(screen.getByRole('combobox', { name: 'User' }));
          |     ^
      130 |     expect(await screen.findByRole('option', { name: 'All Users' })).toBeInTheDocument();
      131 |     expect(screen.getByRole('option', { name: 'Jo********oe' })).toBeInTheDocument();
      132 |     expect(screen.getByRole('option', { name: 'Al*******th' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:129:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      127 |     await waitFor(() => expect(auditAPI.getUsers).toHaveBeenCalled());
      128 |
    > 129 |     await user.click(screen.getByRole('combobox', { name: 'User' }));
          |     ^
      130 |     expect(await screen.findByRole('option', { name: 'All Users' })).toBeInTheDocument();
      131 |     expect(screen.getByRole('option', { name: 'Jo********oe' })).toBeInTheDocument();
      132 |     expect(screen.getByRole('option', { name: 'Al*******th' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:129:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      138 |     await waitFor(() => expect(auditAPI.getActions).toHaveBeenCalled());
      139 |
    > 140 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      141 |     expect(await screen.findByRole('option', { name: 'LOGIN' })).toBeInTheDocument();
      142 |     expect(screen.getByRole('option', { name: 'LOGOUT' })).toBeInTheDocument();
      143 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:140:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      138 |     await waitFor(() => expect(auditAPI.getActions).toHaveBeenCalled());
      139 |
    > 140 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      141 |     expect(await screen.findByRole('option', { name: 'LOGIN' })).toBeInTheDocument();
      142 |     expect(screen.getByRole('option', { name: 'LOGOUT' })).toBeInTheDocument();
      143 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:140:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      143 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));
      144 |
    > 145 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      146 |     expect(await screen.findByRole('option', { name: 'success' })).toBeInTheDocument();
      147 |     expect(screen.getByRole('option', { name: 'error' })).toBeInTheDocument();
      148 |     expect(screen.getByRole('option', { name: 'info' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:145:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      143 |     await user.click(screen.getByRole('option', { name: 'LOGIN' }));
      144 |
    > 145 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      146 |     expect(await screen.findByRole('option', { name: 'success' })).toBeInTheDocument();
      147 |     expect(screen.getByRole('option', { name: 'error' })).toBeInTheDocument();
      148 |     expect(screen.getByRole('option', { name: 'info' })).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:145:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      154 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));
      155 |
    > 156 |     await user.click(screen.getByRole('combobox', { name: 'User' }));
          |     ^
      157 |     await user.click(await screen.findByRole('option', { name: 'Al*******th' }));
      158 |
      159 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:156:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      154 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));
      155 |
    > 156 |     await user.click(screen.getByRole('combobox', { name: 'User' }));
          |     ^
      157 |     await user.click(await screen.findByRole('option', { name: 'Al*******th' }));
      158 |
      159 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:156:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      157 |     await user.click(await screen.findByRole('option', { name: 'Al*******th' }));
      158 |
    > 159 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      160 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      161 |
      162 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:159:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      157 |     await user.click(await screen.findByRole('option', { name: 'Al*******th' }));
      158 |
    > 159 |     await user.click(screen.getByRole('combobox', { name: 'Action' }));
          |     ^
      160 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      161 |
      162 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:159:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      160 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      161 |
    > 162 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      163 |     await user.click(await screen.findByRole('option', { name: 'error' }));
      164 |
      165 |     const fromInput = screen.getByLabelText('From');

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:162:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      160 |     await user.click(await screen.findByRole('option', { name: 'LOGIN' }));
      161 |
    > 162 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      163 |     await user.click(await screen.findByRole('option', { name: 'error' }));
      164 |
      165 |     const fromInput = screen.getByLabelText('From');

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:162:5)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Button (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Button/Button.js:231:30)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.componentDidMount (node_modules/react-transition-group/cjs/TransitionGroup.js:76:10)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23349:28)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(GridRoot) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(GridPreferencesPanel) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridPreferencesPanel (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/panel/GridPreferencesPanel.js:20:59)
          at GridHeader (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridHeader.js:15:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridBody inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGridVirtualScroller) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGridVirtualScroller) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:57:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:58:20
      at node_modules/@mui/x-data-grid/node/hooks/features/columns/useGridColumns.js:306:5
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to GridOverlays inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at GridOverlays (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridOverlays.js:99:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/rows/useGridRows.js:421:24
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at node_modules/@mui/x-data-grid/node/hooks/features/rows/useGridRows.js:427:24
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/x-data-grid/node/hooks/utils/useGridSelector.js:50:9
      at node_modules/@mui/x-data-grid/node/utils/Store.js:25:35
          at Set.forEach (<anonymous>)
      at Store.update (node_modules/@mui/x-data-grid/node/utils/Store.js:25:22)
      at Object.setState (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:64:28)
      at node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:70:20
      at Object.unstable_applyFilters (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:98:5)
      at Object.current (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:332:22)
      at EventManager.enhancedHandler (node_modules/@mui/x-data-grid/node/hooks/utils/useGridApiEventHandler.js:43:31)
      at EventManager.emit (node_modules/@mui/x-data-grid/node/utils/EventManager.js:63:18)
      at Object.publishEvent (node_modules/@mui/x-data-grid/node/hooks/core/useGridApiInitialization.js:97:40)
      at Object.registerStrategyProcessor (node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridStrategyProcessing.js:80:22)
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:13:20
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:23:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(DataGrid) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at AuditLogViewer (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/AuditLogViewer.jsx:21:51)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at Object.forceUpdate (node_modules/@mui/x-data-grid/node/hooks/core/useGridStateInitialization.js:97:47)
      at Object.unstable_applyFilters (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:99:20)
      at Object.current (node_modules/@mui/x-data-grid/node/hooks/features/filter/useGridFilter.js:332:22)
      at EventManager.enhancedHandler (node_modules/@mui/x-data-grid/node/hooks/utils/useGridApiEventHandler.js:43:31)
      at EventManager.emit (node_modules/@mui/x-data-grid/node/utils/EventManager.js:63:18)
      at Object.publishEvent (node_modules/@mui/x-data-grid/node/hooks/core/useGridApiInitialization.js:97:40)
      at Object.registerStrategyProcessor (node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridStrategyProcessing.js:80:22)
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:13:20
      at node_modules/@mui/x-data-grid/node/hooks/core/strategyProcessing/useGridRegisterStrategyProcessor.js:23:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      312 |     await waitFor(() => expect(auditAPI.getTypes).toHaveBeenCalled());
      313 |
    > 314 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      315 |
      316 |     expect(await screen.findByRole('option', { name: 'other' })).toBeInTheDocument();
      317 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:314:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      312 |     await waitFor(() => expect(auditAPI.getTypes).toHaveBeenCalled());
      313 |
    > 314 |     await user.click(screen.getByRole('combobox', { name: 'Type' }));
          |     ^
      315 |
      316 |     expect(await screen.findByRole('option', { name: 'other' })).toBeInTheDocument();
      317 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:314:5)

  ● AuditLogViewer › applying filters re-fetches logs with the selected user, action, type, and dates

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      149 |   });
      150 |
    > 151 |   test('applying filters re-fetches logs with the selected user, action, type, and dates', async () => {
          |   ^
      152 |     const user = userEvent.setup();
      153 |     renderPage();
      154 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

      at src/tests/AuditLogViewer.test.jsx:151:3
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:87:1)

  ● AuditLogViewer › changing page triggers a new API call for that page

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      185 |   });
      186 |
    > 187 |   test('changing page triggers a new API call for that page', async () => {
          |   ^
      188 |     const user = userEvent.setup();
      189 |     auditAPI.getLogs.mockResolvedValue({
      190 |       data: { logs: ONE_LOG_RESPONSE.data.logs, total: 200 },

      at src/tests/AuditLogViewer.test.jsx:187:3
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:87:1)

PASS src/tests/pagesIndex.test.js (732.605 s)
PASS src/tests/DocumentWorkspace.test.jsx (930.21 s)
  ● Console

    console.error
      Failed to load document Error: network down
          at Object.<anonymous> (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/tests/DocumentWorkspace.test.jsx:488:48)
          at Promise.then.completed (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

      697 |       baselineRef.current = 'loaded'; // keep non-null so old checks don't break
      698 |     } catch (err) {
    > 699 |       console.error('Failed to load document', err);
          |               ^
      700 |       setLoadError('Unable to load document.');
      701 |     } finally {
      702 |       setLoadingDoc(false);

      at loadDocument (src/pages/DocumentWorkspace.jsx:699:15)

    console.error
      Validation failed Error: boom
          at Object.<anonymous> (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/tests/DocumentWorkspace.test.jsx:710:49)
          at Promise.then.completed (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

      284 |       setValidationOutcome(response.data?.overall_status ?? null);
      285 |     } catch (err) {
    > 286 |       console.error('Validation failed', err);
          |               ^
      287 |       setValidationError('Validation request failed. Please try again.');
      288 |     } finally {
      289 |       setValidationLoading(false);

      at handleValidate (src/pages/DocumentWorkspace.jsx:286:15)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.warn
      No routes matched location "/dashboard"

      1113 |     await screen.findByTestId('ontology-section');
      1114 |
    > 1115 |     await user.click(screen.getByTestId('ArrowBackIcon').closest('button'));
           |     ^
      1116 |     // Navigation itself isn't observable without a dashboard route mounted; the click
      1117 |     // just needs to not throw, exercising the onClick handler.
      1118 |   });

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentWorkspace.test.jsx:1115:5)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

FAIL src/tests/CompanyManagement.test.jsx (930.588 s)
  ● Console

    console.error
      Warning: An update to ForwardRef(Tooltip) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/utils/useControlled/useControlled.js:41:7
      at handleOpen (node_modules/@mui/material/node/Tooltip/Tooltip.js:315:5)
      at node_modules/@mui/material/node/Tooltip/Tooltip.js:351:9
      at node_modules/@mui/utils/useTimeout/useTimeout.js:35:7
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to ForwardRef(Tooltip) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at node_modules/@mui/utils/useControlled/useControlled.js:41:7
      at node_modules/@mui/material/node/Tooltip/Tooltip.js:328:5
      at node_modules/@mui/utils/useEventCallback/useEventCallback.js:25:19
      at node_modules/@mui/material/node/Tooltip/Tooltip.js:360:7
      at node_modules/@mui/utils/useTimeout/useTimeout.js:35:7
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to Transition inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Transition (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/Transition.js:135:30)
          at Grow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Grow/Grow.js:51:7)
          at div
          at PopperTooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Popper/BasePopper.js:63:7)
          at Portal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Portal/Portal.js:34:5)
          at Popper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Popper/BasePopper.js:186:7)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Popper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Popper/Popper.js:43:53)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at Transition.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at Transition.safeSetState (node_modules/react-transition-group/cjs/Transition.js:353:10)
      at node_modules/react-transition-group/cjs/Transition.js:300:16
      at nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.handleExited (node_modules/react-transition-group/cjs/TransitionGroup.js:107:12)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to TransitionGroup inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at TransitionGroup (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/TransitionGroup.js:57:30)
          at span
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at TouchRipple (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/TouchRipple.js:139:59)
          at button
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at ButtonBase (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/ButtonBase/ButtonBase.js:94:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at IconButton (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/IconButton/IconButton.js:113:59)
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/cell/GridCell.js:397:7
          at div
          at GridRow (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/GridRow.js:66:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerRenderZone (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerRenderZone.js:41:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScrollerContent (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScrollerContent.js:33:60)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/virtualization/GridVirtualScroller.js:42:60)
          at DataGridVirtualScroller (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/DataGridVirtualScroller.js:22:7)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridMainContainer.js:39:60
          at GridBody (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/base/GridBody.js:28:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at GridRoot (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/components/containers/GridRoot.js:37:60)
          at GridContextProvider (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/context/GridContextProvider.js:15:3)
          at DataGrid (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/x-data-grid/node/DataGrid/DataGrid.js:21:56)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at TransitionGroup.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at TransitionGroup.handleExited (node_modules/react-transition-group/cjs/TransitionGroup.js:107:12)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to Transition inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Transition (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/Transition.js:135:30)
          at Fade (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Fade/Fade.js:37:39)
          at Backdrop (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Backdrop/Backdrop.js:60:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Portal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Portal/Portal.js:34:5)
          at Modal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Modal/Modal.js:88:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Dialog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Dialog/Dialog.js:161:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at Transition.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at Transition.safeSetState (node_modules/react-transition-group/cjs/Transition.js:353:10)
      at node_modules/react-transition-group/cjs/Transition.js:300:16
      at nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      Warning: An update to Transition inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Transition (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/Transition.js:135:30)
          at Fade (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Fade/Fade.js:37:39)
          at FocusTrap (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Unstable_TrapFocus/FocusTrap.js:86:5)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Portal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Portal/Portal.js:34:5)
          at Modal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Modal/Modal.js:88:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Dialog (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Dialog/Dialog.js:161:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CompanyManagement (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/admin/CompanyManagement.jsx:22:35)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at Transition.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at Transition.safeSetState (node_modules/react-transition-group/cjs/Transition.js:353:10)
      at node_modules/react-transition-group/cjs/Transition.js:300:16
      at nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

  ● CompanyManagement › registers a new company successfully

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      158 |   });
      159 |
    > 160 |   test('registers a new company successfully', async () => {
          |   ^
      161 |     const user = userEvent.setup();
      162 |     companiesAPI.createCompany.mockResolvedValue({
      163 |       data: { company_id: 'c3', company_name: 'Gamma Inc', contact_email: 'hi@gamma.com', contact_phone: '999', status: 'active' },

      at src/tests/CompanyManagement.test.jsx:160:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › shows a saving spinner and disables the dialog while the register request is in flight

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      187 |   });
      188 |
    > 189 |   test('shows a saving spinner and disables the dialog while the register request is in flight', async () => {
          |   ^
      190 |     const user = userEvent.setup();
      191 |     let resolveCreate;
      192 |     companiesAPI.createCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:189:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › clicking the backdrop while saving does not close the register dialog

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      210 |   });
      211 |
    > 212 |   test('clicking the backdrop while saving does not close the register dialog', async () => {
          |   ^
      213 |     const user = userEvent.setup();
      214 |     let resolveCreate;
      215 |     companiesAPI.createCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:212:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › shows a deleting spinner and disables the confirm dialog while the delete request is in flight

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      237 |   });
      238 |
    > 239 |   test('shows a deleting spinner and disables the confirm dialog while the delete request is in flight', async () => {
          |   ^
      240 |     const user = userEvent.setup();
      241 |     let resolveDelete;
      242 |     companiesAPI.deleteCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:239:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

PASS src/tests/OntologyBuilder.test.jsx (942.084 s)
  ● Console

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

FAIL src/tests/DocumentDashboard.test.jsx (962.663 s)
  ● Console

    console.error
      Failed to load documents Error: network down
          at Object.<anonymous> (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/tests/DocumentDashboard.test.jsx:183:53)
          at Promise.then.completed (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/utils.js:316:10)
          at _callCircusTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:218:40)
          at _runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:155:3)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:66:9)
          at _runTestsForDescribeBlock (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:60:9)
          at run (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/run.js:25:3)
          at runAndTransformResultsToJestFormat (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapterInit.js:170:21)
          at jestAdapter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-circus/build/legacy-code-todo-rewrite/jestAdapter.js:82:19)
          at runTestInternal (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:389:16)
          at runTest (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/runTest.js:475:34)
          at Object.worker (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jest-runner/build/testWorker.js:133:12)

      116 |       setTotalRows(response.data.total ?? items.length);
      117 |     } catch (err) {
    > 118 |       console.error('Failed to load documents', err);
          |               ^
      119 |       setError('Unable to load documents.');
      120 |     } finally {
      121 |       setLoading(false);

      at fetchDocuments (src/pages/DocumentDashboard.jsx:118:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      234 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      235 |
    > 236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
      238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      239 |

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:236:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      234 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      235 |
    > 236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
      238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      239 |

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:236:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      235 |
      236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
          |     ^
      238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      239 |
      240 |     await waitFor(() =>

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:237:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      235 |
      236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
          |     ^
      238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      239 |
      240 |     await waitFor(() =>

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:237:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
    > 238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
          |     ^
      239 |
      240 |     await waitFor(() =>
      241 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, 'active', undefined, undefined, undefined)

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:238:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      236 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      237 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
    > 238 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
          |     ^
      239 |
      240 |     await waitFor(() =>
      241 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, 'active', undefined, undefined, undefined)

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:238:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      260 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();
      261 |
    > 262 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      263 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
      264 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      265 |

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:262:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      260 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();
      261 |
    > 262 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      263 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
      264 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      265 |

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:262:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      261 |
      262 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 263 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
          |     ^
      264 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      265 |
      266 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:263:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      261 |
      262 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 263 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
          |     ^
      264 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      265 |
      266 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:74:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:38:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:263:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      262 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      263 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
    > 264 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
          |     ^
      265 |
      266 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();
      267 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:264:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      273 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      274 |
    > 275 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      276 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
      277 |     await waitFor(() =>
      278 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:275:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      273 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      274 |
    > 275 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      276 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
      277 |     await waitFor(() =>
      278 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:275:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      274 |
      275 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 276 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
          |               ^
      277 |     await waitFor(() =>
      278 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)
      279 |     );

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushSync (node_modules/react-dom/cjs/react-dom.development.js:26240:7)
      at finishEventHandler (node_modules/react-dom/cjs/react-dom.development.js:3976:5)
      at batchedUpdates (node_modules/react-dom/cjs/react-dom.development.js:3994:5)
      at dispatchEventForPluginEventSystem (node_modules/react-dom/cjs/react-dom.development.js:9287:3)
      at dispatchEventWithEnableCapturePhaseSelectiveHydrationWithoutDiscreteEventReplay (node_modules/react-dom/cjs/react-dom.development.js:6465:5)
      at dispatchEvent (node_modules/react-dom/cjs/react-dom.development.js:6457:5)
      at dispatchDiscreteEvent (node_modules/react-dom/cjs/react-dom.development.js:6430:5)
      at HTMLBodyElement.callTheUserObjectsOperation (node_modules/jsdom/lib/jsdom/living/generated/EventListener.js:26:30)
      at innerInvokeEventListeners (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:338:25)
      at invokeEventListeners (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:274:3)
      at HTMLInputElementImpl._dispatch (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:221:9)
      at HTMLInputElementImpl.dispatchEvent (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:94:17)
      at HTMLInputElement.dispatchEvent (node_modules/jsdom/lib/jsdom/living/generated/EventTarget.js:231:34)
      at node_modules/@testing-library/dom/dist/events.js:19:20
      at node_modules/@testing-library/react/dist/pure.js:108:16
      at node_modules/@testing-library/react/dist/act-compat.js:48:24
      at act (node_modules/react/cjs/react.development.js:2512:16)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at fireEvent (node_modules/@testing-library/dom/dist/events.js:12:35)
      at Function.fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at Function.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:276:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      274 |
      275 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 276 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
          |               ^
      277 |     await waitFor(() =>
      278 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)
      279 |     );

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at fireEvent (node_modules/@testing-library/dom/dist/events.js:12:35)
      at Function.fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at Function.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:276:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      279 |     );
      280 |
    > 281 |     fireEvent.change(screen.getByLabelText('To'), { target: { value: '2026-01-31' } });
          |               ^
      282 |     await waitFor(() =>
      283 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', '2026-01-31')
      284 |     );

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushSync (node_modules/react-dom/cjs/react-dom.development.js:26240:7)
      at finishEventHandler (node_modules/react-dom/cjs/react-dom.development.js:3976:5)
      at batchedUpdates (node_modules/react-dom/cjs/react-dom.development.js:3994:5)
      at dispatchEventForPluginEventSystem (node_modules/react-dom/cjs/react-dom.development.js:9287:3)
      at dispatchEventWithEnableCapturePhaseSelectiveHydrationWithoutDiscreteEventReplay (node_modules/react-dom/cjs/react-dom.development.js:6465:5)
      at dispatchEvent (node_modules/react-dom/cjs/react-dom.development.js:6457:5)
      at dispatchDiscreteEvent (node_modules/react-dom/cjs/react-dom.development.js:6430:5)
      at HTMLBodyElement.callTheUserObjectsOperation (node_modules/jsdom/lib/jsdom/living/generated/EventListener.js:26:30)
      at innerInvokeEventListeners (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:338:25)
      at invokeEventListeners (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:274:3)
      at HTMLInputElementImpl._dispatch (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:221:9)
      at HTMLInputElementImpl.dispatchEvent (node_modules/jsdom/lib/jsdom/living/events/EventTarget-impl.js:94:17)
      at HTMLInputElement.dispatchEvent (node_modules/jsdom/lib/jsdom/living/generated/EventTarget.js:231:34)
      at node_modules/@testing-library/dom/dist/events.js:19:20
      at node_modules/@testing-library/react/dist/pure.js:108:16
      at node_modules/@testing-library/react/dist/act-compat.js:48:24
      at act (node_modules/react/cjs/react.development.js:2512:16)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at fireEvent (node_modules/@testing-library/dom/dist/events.js:12:35)
      at Function.fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at Function.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:281:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26115:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26998:3)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at finishConcurrentRender (node_modules/react-dom/cjs/react-dom.development.js:26020:9)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25848:7)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      291 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, undefined, undefined)
      292 |     );
    > 293 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      294 |     expect(screen.getByLabelText('From')).toHaveValue('');
      295 |     expect(screen.getByLabelText('To')).toHaveValue('');
      296 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at handleEntering (node_modules/@mui/material/node/Popover/Popover.js:278:5)
      at Object.onEntering (node_modules/@mui/material/node/Grow/Grow.js:81:9)
      at node_modules/react-transition-group/cjs/Transition.js:297:20
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
      at commitLayoutMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24727:9)
      at commitLayoutEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24713:7)
      at commitLayoutEffects (node_modules/react-dom/cjs/react-dom.development.js:24651:3)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26862:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:293:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      291 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, undefined, undefined)
      292 |     );
    > 293 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      294 |     expect(screen.getByLabelText('From')).toHaveValue('');
      295 |     expect(screen.getByLabelText('To')).toHaveValue('');
      296 |   });

      at node_modules/@mui/material/node/Popover/Popover.js:232:17
      at node_modules/@mui/material/node/Popover/Popover.js:258:25
      at node_modules/@mui/material/node/Popover/Popover.js:285:7
      at commitHookEffectListMount (node_modules/react-dom/cjs/react-dom.development.js:23189:26)
      at commitPassiveMountOnFiber (node_modules/react-dom/cjs/react-dom.development.js:24970:11)
      at commitPassiveMountEffects_complete (node_modules/react-dom/cjs/react-dom.development.js:24930:9)
      at commitPassiveMountEffects_begin (node_modules/react-dom/cjs/react-dom.development.js:24917:7)
      at commitPassiveMountEffects (node_modules/react-dom/cjs/react-dom.development.js:24905:3)
      at flushPassiveEffectsImpl (node_modules/react-dom/cjs/react-dom.development.js:27078:3)
      at flushPassiveEffects (node_modules/react-dom/cjs/react-dom.development.js:27023:14)
      at commitRootImpl (node_modules/react-dom/cjs/react-dom.development.js:26974:5)
      at commitRoot (node_modules/react-dom/cjs/react-dom.development.js:26721:5)
      at performSyncWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:26156:3)
      at flushSyncCallbacks (node_modules/react-dom/cjs/react-dom.development.js:12042:22)
      at flushActQueue (node_modules/react/cjs/react.development.js:2667:24)
      at act (node_modules/react/cjs/react.development.js:2582:11)
      at node_modules/@testing-library/react/dist/act-compat.js:47:25
      at Object.eventWrapper (node_modules/@testing-library/react/dist/pure.js:107:28)
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:7:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:98:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:85:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:293:5)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/browser/not-implemented.js:9:17)
          at navigateFetch (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
          at exports.navigate (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
          at Timeout._onTimeout (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:581:17)
          at processTimers (node:internal/timers:519:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

  ● DocumentDashboard › creating a document with a duplicate name shows a 409 error

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      139 |   });
      140 |
    > 141 |   test('creating a document with a duplicate name shows a 409 error', async () => {
          |   ^
      142 |     const user = userEvent.setup();
      143 |     documentsAPI.createDocument.mockRejectedValue({
      144 |       response: { status: 409, data: { detail: 'A document with this name already exists.' } },

      at src/tests/DocumentDashboard.test.jsx:141:3
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:106:1)

  ● DocumentDashboard › row actions (copy / download / archive) › pressing Escape while not archiving closes the confirm dialog via the Dialog onClose

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      478 |     });
      479 |
    > 480 |     test('pressing Escape while not archiving closes the confirm dialog via the Dialog onClose', async () => {
          |     ^
      481 |       const user = userEvent.setup();
      482 |       renderDashboard();
      483 |       await screen.findByText('Doc One');

      at src/tests/DocumentDashboard.test.jsx:480:5
      at src/tests/DocumentDashboard.test.jsx:370:3
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:106:1)

PASS src/tests/CrossCompanyComparison.test.jsx (967.503 s)
  ● Console

    console.error
      Warning: Each child in a list should have a unique "key" prop.
      
      Check the render method of `VersionSelect`. See https://reactjs.org/link/warning-keys for more information.
          at MenuItem (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/MenuItem/MenuItem.js:137:59)
          at VersionSelect (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/CrossCompanyComparison.jsx:251:26)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at AccordionDetails (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/AccordionDetails/AccordionDetails.js:41:59)
          at div
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Transition (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-transition-group/cjs/Transition.js:135:30)
          at Collapse (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Collapse/Collapse.js:104:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Accordion (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Accordion/Accordion.js:132:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at CrossCompanyComparison (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/CrossCompanyComparison.jsx:323:28)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      261 |
      262 |   return (
    > 263 |     <Select
          |     ^
      264 |       size="small"
      265 |       value={value || ''}
      266 |       onChange={(e) => onChange(e.target.value)}

      at printWarning (node_modules/react/cjs/react-jsx-dev-runtime.development.js:87:30)
      at error (node_modules/react/cjs/react-jsx-dev-runtime.development.js:61:7)
      at validateExplicitKey (node_modules/react/cjs/react-jsx-dev-runtime.development.js:1078:5)
      at validateChildKeys (node_modules/react/cjs/react-jsx-dev-runtime.development.js:1105:11)
      at jsxWithValidation (node_modules/react/cjs/react-jsx-dev-runtime.development.js:1277:11)
      at VersionSelect (src/pages/CrossCompanyComparison.jsx:263:5)
      at renderWithHooks (node_modules/react-dom/cjs/react-dom.development.js:15486:18)
      at mountIndeterminateComponent (node_modules/react-dom/cjs/react-dom.development.js:20103:13)
      at beginWork (node_modules/react-dom/cjs/react-dom.development.js:21626:16)
      at beginWork$1 (node_modules/react-dom/cjs/react-dom.development.js:27465:14)
      at performUnitOfWork (node_modules/react-dom/cjs/react-dom.development.js:26599:12)
      at workLoopSync (node_modules/react-dom/cjs/react-dom.development.js:26505:5)
      at renderRootSync (node_modules/react-dom/cjs/react-dom.development.js:26473:7)
      at performConcurrentWorkOnRoot (node_modules/react-dom/cjs/react-dom.development.js:25777:74)
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)


Summary of all failing tests
FAIL src/tests/Login.test.jsx (796.772 s)
  ● LoginPage › a 429 from the signup API shows the rate-limit message

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      141 |   });
      142 |
    > 143 |   test('a 429 from the signup API shows the rate-limit message', async () => {
          |   ^
      144 |     const user = userEvent.setup();
      145 |     authAPI.signup.mockRejectedValue({ response: { status: 429 } });
      146 |     renderLogin();

      at src/tests/Login.test.jsx:143:3
      at Object.<anonymous> (src/tests/Login.test.jsx:58:1)

FAIL src/tests/UserAuditLog.test.jsx (798.411 s)
  ● UserAuditLog › applying filters re-fetches logs with the selected action, type, and dates

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      136 |   });
      137 |
    > 138 |   test('applying filters re-fetches logs with the selected action, type, and dates', async () => {
          |   ^
      139 |     const user = userEvent.setup();
      140 |     renderPage();
      141 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

      at src/tests/UserAuditLog.test.jsx:138:3
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:83:1)

FAIL src/tests/UserManagement.test.jsx (801.425 s)
  ● UserManagement › shows the disabled/saving state while a role update is in flight

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      274 |   });
      275 |
    > 276 |   test('shows the disabled/saving state while a role update is in flight', async () => {
          |   ^
      277 |     const user = userEvent.setup();
      278 |     let resolveUpdate;
      279 |     usersAPI.updateRole.mockReturnValue(new Promise((resolve) => { resolveUpdate = resolve; }));

      at src/tests/UserManagement.test.jsx:276:3
      at Object.<anonymous> (src/tests/UserManagement.test.jsx:67:1)

FAIL src/tests/AuditLogViewer.test.jsx (809.782 s)
  ● AuditLogViewer › applying filters re-fetches logs with the selected user, action, type, and dates

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      149 |   });
      150 |
    > 151 |   test('applying filters re-fetches logs with the selected user, action, type, and dates', async () => {
          |   ^
      152 |     const user = userEvent.setup();
      153 |     renderPage();
      154 |     await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

      at src/tests/AuditLogViewer.test.jsx:151:3
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:87:1)

  ● AuditLogViewer › changing page triggers a new API call for that page

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      185 |   });
      186 |
    > 187 |   test('changing page triggers a new API call for that page', async () => {
          |   ^
      188 |     const user = userEvent.setup();
      189 |     auditAPI.getLogs.mockResolvedValue({
      190 |       data: { logs: ONE_LOG_RESPONSE.data.logs, total: 200 },

      at src/tests/AuditLogViewer.test.jsx:187:3
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:87:1)

FAIL src/tests/CompanyManagement.test.jsx (930.588 s)
  ● CompanyManagement › registers a new company successfully

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      158 |   });
      159 |
    > 160 |   test('registers a new company successfully', async () => {
          |   ^
      161 |     const user = userEvent.setup();
      162 |     companiesAPI.createCompany.mockResolvedValue({
      163 |       data: { company_id: 'c3', company_name: 'Gamma Inc', contact_email: 'hi@gamma.com', contact_phone: '999', status: 'active' },

      at src/tests/CompanyManagement.test.jsx:160:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › shows a saving spinner and disables the dialog while the register request is in flight

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      187 |   });
      188 |
    > 189 |   test('shows a saving spinner and disables the dialog while the register request is in flight', async () => {
          |   ^
      190 |     const user = userEvent.setup();
      191 |     let resolveCreate;
      192 |     companiesAPI.createCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:189:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › clicking the backdrop while saving does not close the register dialog

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      210 |   });
      211 |
    > 212 |   test('clicking the backdrop while saving does not close the register dialog', async () => {
          |   ^
      213 |     const user = userEvent.setup();
      214 |     let resolveCreate;
      215 |     companiesAPI.createCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:212:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

  ● CompanyManagement › shows a deleting spinner and disables the confirm dialog while the delete request is in flight

    thrown: "Exceeded timeout of 30000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      237 |   });
      238 |
    > 239 |   test('shows a deleting spinner and disables the confirm dialog while the delete request is in flight', async () => {
          |   ^
      240 |     const user = userEvent.setup();
      241 |     let resolveDelete;
      242 |     companiesAPI.deleteCompany.mockReturnValue(

      at src/tests/CompanyManagement.test.jsx:239:3
      at Object.<anonymous> (src/tests/CompanyManagement.test.jsx:97:1)

FAIL src/tests/DocumentDashboard.test.jsx (962.663 s)
  ● DocumentDashboard › creating a document with a duplicate name shows a 409 error

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      139 |   });
      140 |
    > 141 |   test('creating a document with a duplicate name shows a 409 error', async () => {
          |   ^
      142 |     const user = userEvent.setup();
      143 |     documentsAPI.createDocument.mockRejectedValue({
      144 |       response: { status: 409, data: { detail: 'A document with this name already exists.' } },

      at src/tests/DocumentDashboard.test.jsx:141:3
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:106:1)

  ● DocumentDashboard › row actions (copy / download / archive) › pressing Escape while not archiving closes the confirm dialog via the Dialog onClose

    thrown: "Exceeded timeout of 20000 ms for a test.
    Use jest.setTimeout(newTimeout) to increase the timeout value, if this is a long-running test."

      478 |     });
      479 |
    > 480 |     test('pressing Escape while not archiving closes the confirm dialog via the Dialog onClose', async () => {
          |     ^
      481 |       const user = userEvent.setup();
      482 |       renderDashboard();
      483 |       await screen.findByText('Doc One');

      at src/tests/DocumentDashboard.test.jsx:480:5
      at src/tests/DocumentDashboard.test.jsx:370:3
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:106:1)


Test Suites: 6 failed, 18 passed, 24 total
Tests:       11 failed, 635 passed, 646 total
Snapshots:   0 total
Time:        1037.391 s
Ran all test suites.
Test results written to: ../Evaluation/Test_coverage/frontend_test_results.json
npm notice
npm notice New major version of npm available! 10.8.2 -> 12.1.0
npm notice Changelog: https://github.com/npm/cli/releases/tag/v12.1.0
npm notice To update run: npm install -g npm@12.1.0
npm notice
```
