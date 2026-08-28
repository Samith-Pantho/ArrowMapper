# Frontend Test & Coverage Results

```text
PASS src/tests/CascadingDropdowns.test.jsx (76.817 s)
PASS src/tests/App.test.jsx (13.449 s)
PASS src/tests/shared.test.jsx (13.29 s)
PASS src/tests/store.test.js (5.618 s)
PASS src/tests/apiClient.test.js
PASS src/tests/maskName.test.js
PASS src/tests/ValidationPanel.test.jsx (284.596 s)
PASS src/tests/SaveConfirmationDialog.test.jsx (286.831 s)
PASS src/tests/VersionHistorySidebar.test.jsx (288.034 s)
PASS src/tests/AppShell.test.jsx (291.753 s)
PASS src/tests/VersionComparisonDialog.test.jsx (295.267 s)
PASS src/tests/OntologySection.test.jsx (296.472 s)
  ● Console

    console.error
      Warning: An update to OntologySection inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at OntologySection (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\components\editor\OntologySection.jsx:16:3)

    [0m [90m 175 |[39m       [33m.[39m[36mcatch[39m((err) [33m=>[39m console[33m.[39merror([32m'Failed to load class mappings'[39m[33m,[39m err))
     [90m 176 |[39m       [33m.[39m[36mfinally[39m(() [33m=>[39m {
    [31m[1m>[22m[39m[90m 177 |[39m         setLoadingMappings([36mfalse[39m)[33m;[39m
     [90m     |[39m         [31m[1m^[22m[39m
     [90m 178 |[39m         isLoadingRef[33m.[39mcurrent [33m=[39m [36mfalse[39m[33m;[39m
     [90m 179 |[39m       })[33m;[39m
     [90m 180 |[39m   }[33m;[39m[0m

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at setLoadingMappings (node_modules/react-dom/cjs/react-dom.development.js:16708:7)
      at src/components/editor/OntologySection.jsx:177:9

PASS src/tests/OntologyManagement.test.jsx (301.518 s)
PASS src/tests/UserManagement.test.jsx (303.424 s)
PASS src/tests/Login.test.jsx (308.117 s)
PASS src/tests/MappingTable.test.jsx (320.522 s)
PASS src/tests/pagesIndex.test.js (323.171 s)
PASS src/tests/UserAuditLog.test.jsx (329.109 s)
  ● Console

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 125 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetActions)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 126 |[39m
    [31m[1m>[22m[39m[90m 127 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 128 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 129 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGOUT'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 130 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:127:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 125 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetActions)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 126 |[39m
    [31m[1m>[22m[39m[90m 127 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 128 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 129 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGOUT'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 130 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:127:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 130 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 131 |[39m
    [31m[1m>[22m[39m[90m 132 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 133 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'success'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 134 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 135 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'info'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:132:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 130 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 131 |[39m
    [31m[1m>[22m[39m[90m 132 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 133 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'success'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 134 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 135 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'info'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:132:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 141 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetLogs)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 142 |[39m
    [31m[1m>[22m[39m[90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 144 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 145 |[39m
     [90m 146 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:143:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 141 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetLogs)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 142 |[39m
    [31m[1m>[22m[39m[90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 144 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 145 |[39m
     [90m 146 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:143:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 144 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 145 |[39m
    [31m[1m>[22m[39m[90m 146 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 147 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m;[39m
     [90m 148 |[39m
     [90m 149 |[39m     [36mconst[39m fromInput [33m=[39m screen[33m.[39mgetByLabelText([32m'From'[39m)[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:146:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 144 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 145 |[39m
    [31m[1m>[22m[39m[90m 146 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 147 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m;[39m
     [90m 148 |[39m
     [90m 149 |[39m     [36mconst[39m fromInput [33m=[39m screen[33m.[39mgetByLabelText([32m'From'[39m)[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:146:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 302 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetTypes)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 303 |[39m
    [31m[1m>[22m[39m[90m 304 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 305 |[39m
     [90m 306 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'other'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 307 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:304:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 302 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetTypes)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 303 |[39m
    [31m[1m>[22m[39m[90m 304 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 305 |[39m
     [90m 306 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'other'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 307 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/UserAuditLog.test.jsx:304:5)

PASS src/tests/AuditLogViewer.test.jsx (330.379 s)
  ● Console

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 127 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetUsers)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 128 |[39m
    [31m[1m>[22m[39m[90m 129 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'User'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 130 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'All Users'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 131 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Jo********oe'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 132 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:129:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 127 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetUsers)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 128 |[39m
    [31m[1m>[22m[39m[90m 129 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'User'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 130 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'All Users'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 131 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Jo********oe'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 132 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:129:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 138 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetActions)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 139 |[39m
    [31m[1m>[22m[39m[90m 140 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 141 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 142 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGOUT'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:140:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 138 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetActions)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 139 |[39m
    [31m[1m>[22m[39m[90m 140 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 141 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 142 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGOUT'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:140:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 144 |[39m
    [31m[1m>[22m[39m[90m 145 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 146 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'success'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 147 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 148 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'info'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:145:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 143 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 144 |[39m
    [31m[1m>[22m[39m[90m 145 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 146 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'success'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 147 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 148 |[39m     expect(screen[33m.[39mgetByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'info'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:145:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 154 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetLogs)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 155 |[39m
    [31m[1m>[22m[39m[90m 156 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'User'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 157 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m;[39m
     [90m 158 |[39m
     [90m 159 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:156:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 154 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetLogs)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 155 |[39m
    [31m[1m>[22m[39m[90m 156 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'User'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 157 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m;[39m
     [90m 158 |[39m
     [90m 159 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:156:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 157 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m;[39m
     [90m 158 |[39m
    [31m[1m>[22m[39m[90m 159 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 160 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 161 |[39m
     [90m 162 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:159:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 157 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Al*******th'[39m }))[33m;[39m
     [90m 158 |[39m
    [31m[1m>[22m[39m[90m 159 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Action'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 160 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 161 |[39m
     [90m 162 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:159:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 160 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 161 |[39m
    [31m[1m>[22m[39m[90m 162 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 163 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m;[39m
     [90m 164 |[39m
     [90m 165 |[39m     [36mconst[39m fromInput [33m=[39m screen[33m.[39mgetByLabelText([32m'From'[39m)[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:162:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 160 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'LOGIN'[39m }))[33m;[39m
     [90m 161 |[39m
    [31m[1m>[22m[39m[90m 162 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 163 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'error'[39m }))[33m;[39m
     [90m 164 |[39m
     [90m 165 |[39m     [36mconst[39m fromInput [33m=[39m screen[33m.[39mgetByLabelText([32m'From'[39m)[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:162:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 312 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetTypes)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 313 |[39m
    [31m[1m>[22m[39m[90m 314 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 315 |[39m
     [90m 316 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'other'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 317 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:314:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 312 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(auditAPI[33m.[39mgetTypes)[33m.[39mtoHaveBeenCalled())[33m;[39m
     [90m 313 |[39m
    [31m[1m>[22m[39m[90m 314 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Type'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 315 |[39m
     [90m 316 |[39m     expect([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'other'[39m }))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 317 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/AuditLogViewer.test.jsx:314:5)

PASS src/tests/DocumentWorkspace.test.jsx (363.174 s)
  ● Console

    console.error
      Failed to load document Error: network down
          at Object.<anonymous> (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\tests\DocumentWorkspace.test.jsx:360:48)
          at Promise.then.completed (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:316:10)
          at _callCircusTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:218:40)
          at _runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:155:3)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:66:9)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:60:9)
          at run (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:25:3)
          at runAndTransformResultsToJestFormat (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapterInit.js:170:21)
          at jestAdapter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapter.js:82:19)
          at runTestInternal (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:389:16)
          at runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:475:34)
          at Object.worker (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\testWorker.js:133:12)

    [0m [90m 721 |[39m       baselineRef[33m.[39mcurrent [33m=[39m [32m'loaded'[39m[33m;[39m [90m// keep non-null so old checks don't break[39m
     [90m 722 |[39m     } [36mcatch[39m (err) {
    [31m[1m>[22m[39m[90m 723 |[39m       console[33m.[39merror([32m'Failed to load document'[39m[33m,[39m err)[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 724 |[39m       setLoadError([32m'Unable to load document.'[39m)[33m;[39m
     [90m 725 |[39m     } [36mfinally[39m {
     [90m 726 |[39m       setLoadingDoc([36mfalse[39m)[33m;[39m[0m

      at loadDocument (src/pages/DocumentWorkspace.jsx:723:15)

    console.error
      Validation failed Error: boom
          at Object.<anonymous> (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\tests\DocumentWorkspace.test.jsx:579:49)
          at Promise.then.completed (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:316:10)
          at _callCircusTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:218:40)
          at _runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:155:3)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:66:9)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:60:9)
          at run (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:25:3)
          at runAndTransformResultsToJestFormat (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapterInit.js:170:21)
          at jestAdapter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapter.js:82:19)
          at runTestInternal (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:389:16)
          at runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:475:34)
          at Object.worker (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\testWorker.js:133:12)

    [0m [90m 253 |[39m       setValidationStale([36mfalse[39m)[33m;[39m
     [90m 254 |[39m     } [36mcatch[39m (err) {
    [31m[1m>[22m[39m[90m 255 |[39m       console[33m.[39merror([32m'Validation failed'[39m[33m,[39m err)[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 256 |[39m       setValidationError([32m'Validation request failed. Please try again.'[39m)[33m;[39m
     [90m 257 |[39m     } [36mfinally[39m {
     [90m 258 |[39m       setValidationLoading([36mfalse[39m)[33m;[39m[0m

      at handleValidate (src/pages/DocumentWorkspace.jsx:255:15)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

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
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\BasePopper.js:186:7)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\Popper.js:43:53)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Tooltip (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Tooltip\Tooltip.js:229:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Toolbar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Toolbar\Toolbar.js:63:59)
          at header
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Paper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Paper\Paper.js:70:59)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at AppBar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\AppBar\AppBar.js:120:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at DocumentWorkspace (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\pages\DocumentWorkspace.jsx:42:31)
          at RenderedRoute (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\hooks.tsx:658:26)
          at Routes (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:512:3)
          at Router (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:421:13)
          at MemoryRouter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:225:3)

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

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.warn
      No routes matched location "/dashboard"

    [0m [90m 959 |[39m     [36mawait[39m screen[33m.[39mfindByTestId([32m'ontology-section'[39m)[33m;[39m
     [90m 960 |[39m
    [31m[1m>[22m[39m[90m 961 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByTestId([32m'ArrowBackIcon'[39m)[33m.[39mclosest([32m'button'[39m))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 962 |[39m     [90m// Navigation itself isn't observable without a dashboard route mounted; the click[39m
     [90m 963 |[39m     [90m// just needs to not throw, exercising the onClick handler.[39m
     [90m 964 |[39m   })[33m;[39m[0m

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
      at Object.<anonymous> (src/tests/DocumentWorkspace.test.jsx:961:5)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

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
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\BasePopper.js:186:7)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\Popper.js:43:53)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Tooltip (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Tooltip\Tooltip.js:229:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Toolbar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Toolbar\Toolbar.js:63:59)
          at header
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Paper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Paper\Paper.js:70:59)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at AppBar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\AppBar\AppBar.js:120:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at DocumentWorkspace (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\pages\DocumentWorkspace.jsx:42:31)
          at RenderedRoute (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\hooks.tsx:658:26)
          at Routes (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:512:3)
          at Router (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:421:13)
          at MemoryRouter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:225:3)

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

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Warning: An update to Transition inside a test was not wrapped in act(...).
      
      When testing, code that causes React state updates should be wrapped into act(...):
      
      act(() => {
        /* fire events that update state */
      });
      /* assert on the output */
      
      This ensures that you're testing the behavior the user would see in the browser. Learn more at https://reactjs.org/link/wrap-tests-with-act
          at Transition (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-transition-group\cjs\Transition.js:135:30)
          at Grow (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Grow\Grow.js:51:7)
          at div
          at PopperTooltip (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\BasePopper.js:63:7)
          at Portal (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Portal\Portal.js:34:5)
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\BasePopper.js:186:7)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Popper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Popper\Popper.js:43:53)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Tooltip (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Tooltip\Tooltip.js:229:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Toolbar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Toolbar\Toolbar.js:63:59)
          at header
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Paper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Paper\Paper.js:70:59)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at AppBar (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\AppBar\AppBar.js:120:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at DocumentWorkspace (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\pages\DocumentWorkspace.jsx:42:31)
          at RenderedRoute (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\hooks.tsx:658:26)
          at Routes (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:512:3)
          at Router (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:421:13)
          at MemoryRouter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:225:3)

      at printWarning (node_modules/react-dom/cjs/react-dom.development.js:86:30)
      at error (node_modules/react-dom/cjs/react-dom.development.js:60:7)
      at warnIfUpdatesNotWrappedWithActDEV (node_modules/react-dom/cjs/react-dom.development.js:27628:9)
      at scheduleUpdateOnFiber (node_modules/react-dom/cjs/react-dom.development.js:25547:5)
      at Object.enqueueSetState (node_modules/react-dom/cjs/react-dom.development.js:17925:7)
      at Transition.Object.<anonymous>.Component.setState (node_modules/react/cjs/react.development.js:354:16)
      at Transition.safeSetState (node_modules/react-transition-group/cjs/Transition.js:353:10)
      at node_modules/react-transition-group/cjs/Transition.js:332:16
      at nextCallback (node_modules/react-transition-group/cjs/Transition.js:365:9)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

PASS src/tests/CompanyManagement.test.jsx (376.964 s)
PASS src/tests/CrossCompanyComparison.test.jsx (380.981 s)
  ● Console

    console.error
      Warning: Each child in a list should have a unique "key" prop.
      
      Check the render method of `VersionSelect`. See https://reactjs.org/link/warning-keys for more information.
          at MenuItem (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\MenuItem\MenuItem.js:137:59)
          at VersionSelect (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\pages\CrossCompanyComparison.jsx:251:26)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at AccordionDetails (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\AccordionDetails\AccordionDetails.js:41:59)
          at div
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Transition (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-transition-group\cjs\Transition.js:135:30)
          at Collapse (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Collapse\Collapse.js:104:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Paper (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Paper\Paper.js:70:59)
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Accordion (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\material\node\Accordion\Accordion.js:132:59)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at div
          at C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@emotion\react\dist\emotion-element-a1829a1e.cjs.js:58:23
          at Box (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\@mui\system\createBox.js:31:41)
          at CrossCompanyComparison (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\pages\CrossCompanyComparison.jsx:323:28)
          at Router (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:421:13)
          at MemoryRouter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\react-router\lib\components.tsx:225:3)

    [0m [90m 261 |[39m
     [90m 262 |[39m   [36mreturn[39m (
    [31m[1m>[22m[39m[90m 263 |[39m     [33m<[39m[33mSelect[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 264 |[39m       size[33m=[39m[32m"small"[39m
     [90m 265 |[39m       value[33m=[39m{value [33m||[39m [32m''[39m}
     [90m 266 |[39m       onChange[33m=[39m{(e) [33m=>[39m onChange(e[33m.[39mtarget[33m.[39mvalue)}[0m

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

PASS src/tests/DocumentDashboard.test.jsx (389.644 s)
  ● Console

    console.error
      Failed to load documents Error: network down
          at Object.<anonymous> (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\src\tests\DocumentDashboard.test.jsx:183:53)
          at Promise.then.completed (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:391:28)
          at new Promise (<anonymous>)
          at callAsyncCircusFn (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\utils.js:316:10)
          at _callCircusTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:218:40)
          at _runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:155:3)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:66:9)
          at _runTestsForDescribeBlock (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:60:9)
          at run (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\run.js:25:3)
          at runAndTransformResultsToJestFormat (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapterInit.js:170:21)
          at jestAdapter (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-circus\build\legacy-code-todo-rewrite\jestAdapter.js:82:19)
          at runTestInternal (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:389:16)
          at runTest (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\runTest.js:475:34)
          at Object.worker (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jest-runner\build\testWorker.js:133:12)

    [0m [90m 116 |[39m       setTotalRows(response[33m.[39mdata[33m.[39mtotal [33m?[39m[33m?[39m items[33m.[39mlength)[33m;[39m
     [90m 117 |[39m     } [36mcatch[39m (err) {
    [31m[1m>[22m[39m[90m 118 |[39m       console[33m.[39merror([32m'Failed to load documents'[39m[33m,[39m err)[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 119 |[39m       setError([32m'Unable to load documents.'[39m)[33m;[39m
     [90m 120 |[39m     } [36mfinally[39m {
     [90m 121 |[39m       setLoading([36mfalse[39m)[33m;[39m[0m

      at fetchDocuments (src/pages/DocumentDashboard.jsx:118:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 234 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 235 |[39m
    [31m[1m>[22m[39m[90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
     [90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m 239 |[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:236:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 234 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 235 |[39m
    [31m[1m>[22m[39m[90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
     [90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m 239 |[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:236:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 235 |[39m
     [90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m 239 |[39m
     [90m 240 |[39m     [36mawait[39m waitFor(() [33m=>[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:237:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 235 |[39m
     [90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m 239 |[39m
     [90m 240 |[39m     [36mawait[39m waitFor(() [33m=>[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:237:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 239 |[39m
     [90m 240 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 241 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m [32m'active'[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined)[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:238:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 236 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m 237 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Status'[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 238 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'Active'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 239 |[39m
     [90m 240 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 241 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m [32m'active'[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined)[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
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
      at node_modules/react-dom/cjs/react-dom.development.js:26808:9
      at workLoop (node_modules/scheduler/cjs/scheduler.development.js:266:34)
      at flushWork (node_modules/scheduler/cjs/scheduler.development.js:239:14)
      at performWorkUntilDeadline (node_modules/scheduler/cjs/scheduler.development.js:533:21)
      at Timeout.task [as _onTimeout] (node_modules/jsdom/lib/jsdom/browser/Window.js:516:19)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 260 |[39m     expect(screen[33m.[39mgetByText([32m'Other Doc'[39m))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 261 |[39m
    [31m[1m>[22m[39m[90m 262 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 263 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Company'[39m }))[33m;[39m
     [90m 264 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'OtherCo'[39m }))[33m;[39m
     [90m 265 |[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:262:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 260 |[39m     expect(screen[33m.[39mgetByText([32m'Other Doc'[39m))[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 261 |[39m
    [31m[1m>[22m[39m[90m 262 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 263 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Company'[39m }))[33m;[39m
     [90m 264 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'OtherCo'[39m }))[33m;[39m
     [90m 265 |[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:262:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 261 |[39m
     [90m 262 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 263 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Company'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 264 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'OtherCo'[39m }))[33m;[39m
     [90m 265 |[39m
     [90m 266 |[39m     expect(screen[33m.[39mqueryByText([32m'Acme Doc'[39m))[33m.[39mnot[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:263:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 261 |[39m
     [90m 262 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 263 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Company'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 264 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'OtherCo'[39m }))[33m;[39m
     [90m 265 |[39m
     [90m 266 |[39m     expect(screen[33m.[39mqueryByText([32m'Acme Doc'[39m))[33m.[39mnot[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.down (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:76:51)
      at PointerHost.press (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:40:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:51:43)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:15)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:263:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 262 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m 263 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'combobox'[39m[33m,[39m { name[33m:[39m [32m'Company'[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 264 |[39m     [36mawait[39m user[33m.[39mclick([36mawait[39m screen[33m.[39mfindByRole([32m'option'[39m[33m,[39m { name[33m:[39m [32m'OtherCo'[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 265 |[39m
     [90m 266 |[39m     expect(screen[33m.[39mqueryByText([32m'Acme Doc'[39m))[33m.[39mnot[33m.[39mtoBeInTheDocument()[33m;[39m
     [90m 267 |[39m     expect(screen[33m.[39mgetByText([32m'Other Doc'[39m))[33m.[39mtoBeInTheDocument()[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:264:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 273 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 274 |[39m
    [31m[1m>[22m[39m[90m 275 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 276 |[39m     fireEvent[33m.[39mchange(screen[33m.[39mgetByLabelText([32m'From'[39m)[33m,[39m { target[33m:[39m { value[33m:[39m [32m'2026-01-01'[39m } })[33m;[39m
     [90m 277 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 278 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m [32m'2026-01-01'[39m[33m,[39m undefined)[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:275:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 273 |[39m     [36mawait[39m waitFor(() [33m=>[39m expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenCalledTimes([35m1[39m))[33m;[39m
     [90m 274 |[39m
    [31m[1m>[22m[39m[90m 275 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 276 |[39m     fireEvent[33m.[39mchange(screen[33m.[39mgetByLabelText([32m'From'[39m)[33m,[39m { target[33m:[39m { value[33m:[39m [32m'2026-01-01'[39m } })[33m;[39m
     [90m 277 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 278 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m [32m'2026-01-01'[39m[33m,[39m undefined)[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:275:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 274 |[39m
     [90m 275 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 276 |[39m     fireEvent[33m.[39mchange(screen[33m.[39mgetByLabelText([32m'From'[39m)[33m,[39m { target[33m:[39m { value[33m:[39m [32m'2026-01-01'[39m } })[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 277 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 278 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m [32m'2026-01-01'[39m[33m,[39m undefined)
     [90m 279 |[39m     )[33m;[39m[0m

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
      at fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at fireEvent.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:276:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 274 |[39m
     [90m 275 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
    [31m[1m>[22m[39m[90m 276 |[39m     fireEvent[33m.[39mchange(screen[33m.[39mgetByLabelText([32m'From'[39m)[33m,[39m { target[33m:[39m { value[33m:[39m [32m'2026-01-01'[39m } })[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 277 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 278 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m [32m'2026-01-01'[39m[33m,[39m undefined)
     [90m 279 |[39m     )[33m;[39m[0m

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
      at fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at fireEvent.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:276:15)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 279 |[39m     )[33m;[39m
     [90m 280 |[39m
    [31m[1m>[22m[39m[90m 281 |[39m     fireEvent[33m.[39mchange(screen[33m.[39mgetByLabelText([32m'To'[39m)[33m,[39m { target[33m:[39m { value[33m:[39m [32m'2026-01-31'[39m } })[33m;[39m
     [90m     |[39m               [31m[1m^[22m[39m
     [90m 282 |[39m     [36mawait[39m waitFor(() [33m=>[39m
     [90m 283 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m [32m'2026-01-01'[39m[33m,[39m [32m'2026-01-31'[39m)
     [90m 284 |[39m     )[33m;[39m[0m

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
      at fireEvent.<computed> [as change] (node_modules/@testing-library/dom/dist/events.js:110:36)
      at fireEvent.change (node_modules/@testing-library/react/dist/fire-event.js:15:52)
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

    [0m [90m 291 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined)
     [90m 292 |[39m     )[33m;[39m
    [31m[1m>[22m[39m[90m 293 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 294 |[39m     expect(screen[33m.[39mgetByLabelText([32m'From'[39m))[33m.[39mtoHaveValue([32m''[39m)[33m;[39m
     [90m 295 |[39m     expect(screen[33m.[39mgetByLabelText([32m'To'[39m))[33m.[39mtoHaveValue([32m''[39m)[33m;[39m
     [90m 296 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:293:5)

    console.error
      MUI: The popover component is too tall.
      Some part of it can not be seen on the screen (48px).
      Please consider adding a `max-height` to improve the user-experience.

    [0m [90m 291 |[39m       expect(documentsAPI[33m.[39mgetDocuments)[33m.[39mtoHaveBeenLastCalledWith([35m0[39m[33m,[39m [35m20[39m[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined[33m,[39m undefined)
     [90m 292 |[39m     )[33m;[39m
    [31m[1m>[22m[39m[90m 293 |[39m     [36mawait[39m user[33m.[39mclick(screen[33m.[39mgetByRole([32m'button'[39m[33m,[39m { name[33m:[39m [35m/filters/i[39m }))[33m;[39m
     [90m     |[39m     [31m[1m^[22m[39m
     [90m 294 |[39m     expect(screen[33m.[39mgetByLabelText([32m'From'[39m))[33m.[39mtoHaveValue([32m''[39m)[33m;[39m
     [90m 295 |[39m     expect(screen[33m.[39mgetByLabelText([32m'To'[39m))[33m.[39mtoHaveValue([32m''[39m)[33m;[39m
     [90m 296 |[39m   })[33m;[39m[0m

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
      at Object.wrapEvent (node_modules/@testing-library/user-event/dist/cjs/event/wrapEvent.js:6:28)
      at Object.dispatchEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:45:22)
      at Object.dispatchUIEvent (node_modules/@testing-library/user-event/dist/cjs/event/dispatchEvent.js:22:26)
      at Mouse.up (node_modules/@testing-library/user-event/dist/cjs/system/pointer/mouse.js:100:30)
      at PointerHost.release (node_modules/@testing-library/user-event/dist/cjs/system/pointer/index.js:87:24)
      at pointerAction (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:54:47)
      at Object.pointer (node_modules/@testing-library/user-event/dist/cjs/pointer/index.js:27:9)
      at Object.asyncWrapper (node_modules/@testing-library/react/dist/pure.js:88:22)
      at Object.<anonymous> (src/tests/DocumentDashboard.test.jsx:293:5)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

PASS src/tests/OntologyBuilder.test.jsx (397.402 s)
  ● Console

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)

    console.error
      Error: Not implemented: navigation (except hash changes)
          at module.exports (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\browser\not-implemented.js:9:17)
          at navigateFetch (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:76:3)
          at exports.navigate (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\window\navigation.js:54:3)
          at Timeout._onTimeout (C:\Users\xsh897\Samith\Development\ArrowMapper\frontend-react\node_modules\jsdom\lib\jsdom\living\nodes\HTMLHyperlinkElementUtils-impl.js:81:7)
          at listOnTimeout (node:internal/timers:605:17)
          at processTimers (node:internal/timers:541:7) undefined

      at VirtualConsole.<anonymous> (node_modules/jsdom/lib/jsdom/virtual-console.js:29:45)
      at module.exports (node_modules/jsdom/lib/jsdom/browser/not-implemented.js:12:26)
      at navigateFetch (node_modules/jsdom/lib/jsdom/living/window/navigation.js:76:3)
      at exports.navigate (node_modules/jsdom/lib/jsdom/living/window/navigation.js:54:3)
      at Timeout._onTimeout (node_modules/jsdom/lib/jsdom/living/nodes/HTMLHyperlinkElementUtils-impl.js:81:7)


Test Suites: 24 passed, 24 total
Tests:       629 passed, 629 total
Snapshots:   0 total
Time:        417.964 s, estimated 779 s
Ran all test suites.
Test results written to: ..\Evaluation\Test_coverage\frontend_test_results.json
```
