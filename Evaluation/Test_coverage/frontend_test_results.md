# Frontend Test & Coverage Results

```text
PASS src/tests/CascadingDropdowns.test.jsx (59.319 s)
PASS src/tests/shared.test.jsx (17.622 s)
PASS src/tests/App.test.jsx (14.716 s)
PASS src/tests/maskName.test.js (5.97 s)
PASS src/tests/store.test.js (6.202 s)
PASS src/tests/apiClient.test.js (6.264 s)
PASS src/tests/SaveConfirmationDialog.test.jsx (370.755 s)
PASS src/tests/ValidationPanel.test.jsx (370.93 s)
PASS src/tests/VersionHistorySidebar.test.jsx (372.831 s)
PASS src/tests/AppShell.test.jsx (380.173 s)
PASS src/tests/VersionComparisonDialog.test.jsx (383.404 s)
PASS src/tests/MappingTable.test.jsx (383.673 s)
PASS src/tests/OntologySection.test.jsx (384.807 s)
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

PASS src/tests/OntologyManagement.test.jsx (385.773 s)
PASS src/tests/UserAuditLog.test.jsx (388.617 s)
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

PASS src/tests/Login.test.jsx (389.275 s)
PASS src/tests/UserManagement.test.jsx (389.882 s)
PASS src/tests/AuditLogViewer.test.jsx (390.983 s)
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

PASS src/tests/pagesIndex.test.js (424.359 s)
PASS src/tests/CompanyManagement.test.jsx (426.206 s)
PASS src/tests/DocumentWorkspace.test.jsx (430.628 s)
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

    console.error
      Warning: An update to ForwardRef(Popper) inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Popper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Popper/BasePopper.js:186:7)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Popper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Popper/Popper.js:43:53)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Tooltip (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Tooltip/Tooltip.js:229:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Toolbar (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Toolbar/Toolbar.js:63:59)
          at header
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Paper (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/Paper/Paper.js:70:59)
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at AppBar (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/material/node/AppBar/AppBar.js:120:59)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at div
          at /mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@emotion/react/dist/emotion-element-a1829a1e.cjs.js:58:23
          at Box (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/@mui/system/createBox.js:31:41)
          at DocumentWorkspace (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/pages/DocumentWorkspace.jsx:43:31)
          at RenderedRoute (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/hooks.tsx:658:26)
          at Routes (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:512:3)
          at Router (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:421:13)
          at MemoryRouter (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/node_modules/react-router/lib/components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at dispatchSetState (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at handleExited (node_modules/@mui/material/node/Popper/BasePopper.js:208:5)
      at Object.onExited (node_modules/@mui/material/node/Grow/Grow.js:79:9)
      at node_modules/react-transition-group/cjs/Transition.js:335:24
      at Transition.nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at callCallback (node_modules/react-dom/cjs/react-dom.development.js:15036:12)
      at commitUpdateQueue (node_modules/react-dom/cjs/react-dom.development.js:15057:9)
      at commitLayoutEffectOnFiber (node_modules/react-dom/cjs/react-dom.development.js:23403:13)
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

PASS src/tests/OntologyBuilder.test.jsx (436.893 s)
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

PASS src/tests/DocumentDashboard.test.jsx (437.659 s)
  ● Console

    console.error
      Failed to load documents Error: network down
          at Object.<anonymous> (/mnt/c/Users/xsh897/Samith/Development/ArrowMapper/frontend-react/src/tests/DocumentDashboard.test.jsx:180:53)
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

      231 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      232 |
    > 233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
      235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      236 |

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:233:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      231 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      232 |
    > 233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
      235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      236 |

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:233:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      232 |
      233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
          |     ^
      235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      236 |
      237 |     await waitFor(() =>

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:234:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      232 |
      233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
          |     ^
      235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
      236 |
      237 |     await waitFor(() =>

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:234:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
    > 235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
          |     ^
      236 |
      237 |     await waitFor(() =>
      238 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, 'active', undefined, undefined, undefined)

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:235:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      233 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      234 |     await user.click(screen.getByRole('combobox', { name: 'Status' }));
    > 235 |     await user.click(await screen.findByRole('option', { name: 'Active' }));
          |     ^
      236 |
      237 |     await waitFor(() =>
      238 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, 'active', undefined, undefined, undefined)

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:235:5)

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
      at node_modules/react-dom/cjs/react-dom.development.js:26808:9
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      257 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();
      258 |
    > 259 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      260 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
      261 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      262 |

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:259:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      257 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();
      258 |
    > 259 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      260 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
      261 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      262 |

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:259:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      258 |
      259 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 260 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
          |     ^
      261 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      262 |
      263 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:260:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      258 |
      259 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 260 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
          |     ^
      261 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
      262 |
      263 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:260:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      259 |     await user.click(screen.getByRole('button', { name: /filters/i }));
      260 |     await user.click(screen.getByRole('combobox', { name: 'Company' }));
    > 261 |     await user.click(await screen.findByRole('option', { name: 'OtherCo' }));
          |     ^
      262 |
      263 |     expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();
      264 |     expect(screen.getByText('Other Doc')).toBeInTheDocument();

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:261:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      270 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      271 |
    > 272 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      273 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
      274 |     await waitFor(() =>
      275 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:272:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      270 |     await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));
      271 |
    > 272 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      273 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
      274 |     await waitFor(() =>
      275 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:272:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      271 |
      272 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 273 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
          |               ^
      274 |     await waitFor(() =>
      275 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)
      276 |     );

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:273:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      271 |
      272 |     await user.click(screen.getByRole('button', { name: /filters/i }));
    > 273 |     fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
          |               ^
      274 |     await waitFor(() =>
      275 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)
      276 |     );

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:273:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      276 |     );
      277 |
    > 278 |     fireEvent.change(screen.getByLabelText('To'), { target: { value: '2026-01-31' } });
          |               ^
      279 |     await waitFor(() =>
      280 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', '2026-01-31')
      281 |     );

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:278:15)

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

      288 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, undefined, undefined)
      289 |     );
    > 290 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      291 |     expect(screen.getByLabelText('From')).toHaveValue('');
      292 |     expect(screen.getByLabelText('To')).toHaveValue('');
      293 |   });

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:290:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

      288 |       expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, undefined, undefined)
      289 |     );
    > 290 |     await user.click(screen.getByRole('button', { name: /filters/i }));
          |     ^
      291 |     expect(screen.getByLabelText('From')).toHaveValue('');
      292 |     expect(screen.getByLabelText('To')).toHaveValue('');
      293 |   });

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
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:290:5)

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

PASS src/tests/CrossCompanyComparison.test.jsx (440.248 s)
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


Test Suites: 24 passed, 24 total
Tests:       646 passed, 646 total
Snapshots:   0 total
Time:        478.417 s, estimated 838 s
Ran all test suites.
Test results written to: ../Evaluation/Test_coverage/frontend_test_results.json
```
