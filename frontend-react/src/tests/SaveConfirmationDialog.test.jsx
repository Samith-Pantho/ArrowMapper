import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SaveConfirmationDialog } from '../components/editor/SaveConfirmationDialog';

describe('SaveConfirmationDialog', () => {
  test('renders nothing meaningful when closed', () => {
    render(
      <SaveConfirmationDialog
        open={false}
        onClose={jest.fn()}
        version={null}
        savedAt={null}
        onViewHistory={jest.fn()}
        onExport={jest.fn()}
      />
    );

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('shows the versioned title and provided saved-at time when open', () => {
    render(
      <SaveConfirmationDialog
        open
        onClose={jest.fn()}
        version="2.0"
        savedAt="July 22, 2026 10:00 AM"
        onViewHistory={jest.fn()}
        onExport={jest.fn()}
      />
    );

    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('Version 2.0 saved successfully')).toBeInTheDocument();
    expect(screen.getByText(/saved at july 22, 2026 10:00 am/i)).toBeInTheDocument();
  });

  test('falls back to the generic title when no version is given', () => {
    render(
      <SaveConfirmationDialog
        open
        onClose={jest.fn()}
        version={null}
        savedAt="now"
        onViewHistory={jest.fn()}
        onExport={jest.fn()}
      />
    );

    expect(screen.getByText('Saved successfully')).toBeInTheDocument();
  });

  test('"Continue Editing" calls onClose', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    render(
      <SaveConfirmationDialog
        open
        onClose={onClose}
        version="1.0"
        savedAt="now"
        onViewHistory={jest.fn()}
        onExport={jest.fn()}
      />
    );

    await user.click(screen.getByRole('button', { name: /continue editing/i }));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  test('"View History" calls onViewHistory and does not call onClose', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    const onViewHistory = jest.fn();
    render(
      <SaveConfirmationDialog
        open
        onClose={onClose}
        version="1.0"
        savedAt="now"
        onViewHistory={onViewHistory}
        onExport={jest.fn()}
      />
    );

    await user.click(screen.getByRole('button', { name: /view history/i }));

    expect(onViewHistory).toHaveBeenCalledTimes(1);
    expect(onClose).not.toHaveBeenCalled();
  });

  test('"Export Response JSON" calls onExport then onClose', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    const onExport = jest.fn();
    render(
      <SaveConfirmationDialog
        open
        onClose={onClose}
        version="1.0"
        savedAt="now"
        onViewHistory={jest.fn()}
        onExport={onExport}
      />
    );

    await user.click(screen.getByRole('button', { name: /export response json/i }));

    expect(onExport).toHaveBeenCalledTimes(1);
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  test('"Export Response JSON" is safe to click when onExport is not provided', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    render(
      <SaveConfirmationDialog
        open
        onClose={onClose}
        version="1.0"
        savedAt="now"
        onViewHistory={jest.fn()}
      />
    );

    await user.click(screen.getByRole('button', { name: /export response json/i }));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  test('falls back to the current time when savedAt is not provided', () => {
    render(
      <SaveConfirmationDialog
        open
        onClose={jest.fn()}
        version="1.0"
        savedAt={null}
        onViewHistory={jest.fn()}
        onExport={jest.fn()}
      />
    );

    expect(screen.getByText(/saved at/i)).toBeInTheDocument();
  });
});
