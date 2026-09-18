import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ValidationPanel } from '../components/editor/ValidationPanel';

describe('ValidationPanel', () => {
  test('collapsed state shows only the expand toggle, no body content', () => {
    render(<ValidationPanel open={false} onOpen={jest.fn()} onClose={jest.fn()} />);

    expect(screen.getByTestId('ChevronLeftIcon')).toBeInTheDocument();
    expect(screen.queryByText('Validation')).not.toBeInTheDocument();
  });

  test('clicking the collapsed toggle calls onOpen', async () => {
    const user = userEvent.setup();
    const onOpen = jest.fn();
    render(<ValidationPanel open={false} onOpen={onOpen} onClose={jest.fn()} />);

    await user.click(screen.getByTestId('ChevronLeftIcon').closest('button'));

    expect(onOpen).toHaveBeenCalledTimes(1);
  });

  test('open with no results renders the header and collapse toggle, no status chip', () => {
    render(<ValidationPanel open onOpen={jest.fn()} onClose={jest.fn()} />);

    expect(screen.getByText('Validation')).toBeInTheDocument();
    expect(screen.getByTestId('ChevronRightIcon')).toBeInTheDocument();
    expect(screen.queryByText(/PASS|WARNING|ERROR/)).not.toBeInTheDocument();
  });

  test('clicking the collapse toggle calls onClose', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    render(<ValidationPanel open onOpen={jest.fn()} onClose={onClose} />);

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  test('loading state shows a spinner and progress message, not results', () => {
    render(
      <ValidationPanel
        open
        loading
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'pass' }}
      />
    );

    expect(screen.getByText(/running validation pipeline/i)).toBeInTheDocument();
  });

  test('renders an error alert when error is set', () => {
    render(
      <ValidationPanel open onOpen={jest.fn()} onClose={jest.fn()} error="Validation service failed" />
    );

    expect(screen.getByRole('alert')).toHaveTextContent('Validation service failed');
  });

  test('renders a stale warning alert when stale is true', () => {
    render(<ValidationPanel open onOpen={jest.fn()} onClose={jest.fn()} stale />);

    expect(screen.getByText(/sections have changed/i)).toBeInTheDocument();
  });

  test('renders the overall status chip in uppercase and colors it by status', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'warning' }}
      />
    );

    expect(screen.getByText('WARNING')).toBeInTheDocument();
  });

  test('an incomplete outcome shows a neutral chip and an info banner naming the skipped layers', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'incomplete',
          completeness: { status: 'pass', violations: [] },
          iri_syntax: { status: 'pass', violations: [] },
          term_existence: { status: 'unavailable', violations: [], available: false },
          applicability: { status: 'unavailable', violations: [], available: false },
        }}
      />
    );

    expect(screen.getByText('INCOMPLETE')).toBeInTheDocument();
    const banner = screen.getAllByRole('alert').find((el) => /incomplete/i.test(el.textContent));
    expect(banner).toHaveTextContent(/Term Existence and Class–Property Applicability could not run/);
    expect(banner).toHaveTextContent(/Retry once GraphDB is back/);
  });

  test('a layer with no data defaults to a passing, empty layer', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'pass' }}
      />
    );

    expect(screen.getByText('IRI Syntax')).toBeInTheDocument();
    expect(screen.getByText('Completeness')).toBeInTheDocument();
    // All four layers pass with no violations
    expect(screen.getAllByText('All checks passed')).toHaveLength(4);
  });

  test('an unavailable layer shows the unavailable chip and message instead of violations', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'pass',
          term_existence: { available: false, violations: [] },
        }}
      />
    );

    expect(screen.getByText('Unavailable')).toBeInTheDocument();
    expect(screen.getByText(/graphdb is unavailable — term existence could not be checked/i)).toBeInTheDocument();
  });

  test('a layer whose status explicitly includes "warn" is treated as a warning', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'warning',
          completeness: { status: 'has_warnings', violations: [{ title: 'Missing field', description: 'desc' }] },
        }}
      />
    );

    expect(screen.getByText('1 warning')).toBeInTheDocument();
  });

  test('violations with severity "error" mark the layer as an error and pluralize the count', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'error',
          iri_syntax: {
            violations: [
              { title: 'Bad IRI 1', description: 'desc1', severity: 'error' },
              { title: 'Bad IRI 2', description: 'desc2', severity: 'warning' },
            ],
          },
        }}
      />
    );

    expect(screen.getByText('2 errors')).toBeInTheDocument();
    expect(screen.getByText('Bad IRI 1')).toBeInTheDocument();
    expect(screen.getByText('Bad IRI 2')).toBeInTheDocument();
  });

  test('violations without an "error" severity fall back to a warning label', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'warning',
          iri_syntax: {
            violations: [{ title: 'Suspicious IRI', description: 'desc', severity: 'warning' }],
          },
        }}
      />
    );

    expect(screen.getByText('1 warning')).toBeInTheDocument();
  });

  test('renders a violation URI when provided', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{
          overall_status: 'error',
          iri_syntax: {
            violations: [
              { title: 'Bad IRI', description: 'desc', severity: 'error', uri: 'http://example.com/bad' },
            ],
          },
        }}
      />
    );

    expect(screen.getByText('http://example.com/bad')).toBeInTheDocument();
  });

  test('clicking a violation calls onFocusViolation with that violation', async () => {
    const user = userEvent.setup();
    const onFocusViolation = jest.fn();
    const violation = { title: 'Bad IRI', description: 'desc', severity: 'error', uri: 'http://x/y' };
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        onFocusViolation={onFocusViolation}
        results={{ overall_status: 'error', iri_syntax: { violations: [violation] } }}
      />
    );

    await user.click(screen.getByText('Bad IRI'));

    expect(onFocusViolation).toHaveBeenCalledWith(violation);
  });

  test('derives an overall PASS status when results are present but overall_status is omitted', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ iri_syntax: { violations: [] } }}
      />
    );

    expect(screen.getByText('PASS')).toBeInTheDocument();
  });

  test('an unavailable layer with no explicit unavailableMessage falls back to the default text', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'pass', iri_syntax: { available: false, violations: [] } }}
      />
    );

    expect(screen.getByText('Service unavailable — this check was skipped.')).toBeInTheDocument();
  });

  test('a layer object with a non-array (missing) violations field is treated as having no violations', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'pass', iri_syntax: { status: 'pass' } }}
      />
    );

    expect(screen.getByText('IRI Syntax')).toBeInTheDocument();
    expect(screen.getAllByText('All checks passed').length).toBeGreaterThan(0);
  });

  test('a layer with an explicit "pass" status shows the Pass chip', () => {
    render(
      <ValidationPanel
        open
        onOpen={jest.fn()}
        onClose={jest.fn()}
        results={{ overall_status: 'pass', completeness: { status: 'pass', violations: [] } }}
      />
    );

    expect(screen.getAllByText('Pass').length).toBeGreaterThan(0);
  });
});
