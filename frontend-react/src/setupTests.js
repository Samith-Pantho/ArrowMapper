import '@testing-library/jest-dom';
import { configure } from '@testing-library/react';

// Default 5000ms is too tight for suites with several userEvent interactions
// (each dropdown open/select is a real, non-fake-timer round trip) on slower
// machines/CI runners — bump it so legitimately-passing tests don't get
// flagged as failures purely from wall-clock pressure.
jest.setTimeout(20000);

// RTL's findBy*/waitFor default to a 1000ms internal timeout, independent of
// jest.setTimeout above. Under the full 24-suite run (heavy CPU contention
// from several DataGrid-heavy files running back to back), that 1000ms
// window is occasionally too tight even for a findBy that resolves near-
// instantly in isolation — bump it in step with the overall test timeout.
configure({ asyncUtilTimeout: 5000 });

// jsdom doesn't implement IndexedDB, but useDocumentStore (src/store/index.js) opens
// one via idb-keyval at module load for its draft-persistence layer — polyfill it so
// importing the store doesn't throw in every test that touches it.
//
// fake-indexeddb clones stored values with structuredClone, which Node provides as a
// real global but jest-environment-jsdom's sandboxed global doesn't inherit. Everything
// this app stores is JSON-safe already (idbStorage.js stores JSON strings), so a
// JSON round-trip is an equivalent clone for test purposes.
if (typeof global.structuredClone === 'undefined') {
  global.structuredClone = (value) => JSON.parse(JSON.stringify(value));
}
import 'fake-indexeddb/auto';

// MUI's DataGrid observes element sizing; jsdom doesn't implement ResizeObserver.
if (typeof global.ResizeObserver === 'undefined') {
  global.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

// @hello-pangea/dnd measures real layout (getBoundingClientRect, etc.) to find
// drag handles, which jsdom doesn't implement — it logs "Unable to find drag
// handles" / invariant warnings in every test that renders a drag-and-drop
// tree even though the markup is correct. Real drag interactions can't be
// meaningfully simulated in jsdom anyway, so replace it with a pass-through
// mock that renders the same tree shape without the drag machinery.
jest.mock('@hello-pangea/dnd', () => ({
  DragDropContext: ({ children }) => children,
  Droppable: ({ children }) =>
    children(
      { innerRef: () => {}, droppableProps: {}, placeholder: null },
      { isDraggingOver: false }
    ),
  Draggable: ({ children }) =>
    children(
      { innerRef: () => {}, draggableProps: {}, dragHandleProps: {} },
      { isDragging: false }
    ),
}));
