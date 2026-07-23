import '@testing-library/jest-dom';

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
