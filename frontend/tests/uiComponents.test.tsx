import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import {
  Avatar,
  Badge,
  Breadcrumb,
  Button,
  Checkbox,
  ConfirmationDialog,
  Dialog,
  Dropdown,
  EmptyState,
  ErrorState,
  IconButton,
  Pagination,
  PasswordInput,
  RadioGroup,
  Select,
  Switch,
  Tabs,
  Textarea,
  ToastProvider,
  Tooltip,
  useToast,
} from '../src/components/ui';

describe('VEER AI design system components', () => {
  it('supports Button loading state and IconButton accessible label', async () => {
    const onClick = vi.fn();
    render(
      <div>
        <Button loading onClick={onClick}>
          Save
        </Button>
        <IconButton label="Close panel" icon={<span>X</span>} onClick={onClick} />
      </div>,
    );

    const saveBtn = screen.getByRole('button', { name: /save/i });
    expect(saveBtn).toBeDisabled();
    expect(saveBtn).toHaveAttribute('aria-busy', 'true');

    await userEvent.click(screen.getByRole('button', { name: /close panel/i }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('toggles PasswordInput visibility safely', async () => {
    const user = userEvent.setup();
    render(<PasswordInput label="Secret" defaultValue="TestPass!2026" />);

    const input = screen.getByLabelText(/^secret$/i);
    expect(input).toHaveAttribute('type', 'password');

    await user.click(screen.getByRole('button', { name: /show password/i }));
    expect(input).toHaveAttribute('type', 'text');

    await user.click(screen.getByRole('button', { name: /hide password/i }));
    expect(input).toHaveAttribute('type', 'password');
  });

  it('renders Select, Textarea, Checkbox, RadioGroup, and Switch with accessible semantics', async () => {
    const user = userEvent.setup();
    const onRadio = vi.fn();
    const onSwitch = vi.fn();

    render(
      <div>
        <Select
          label="Language"
          defaultValue="en"
          options={[
            { value: 'en', label: 'English' },
            { value: 'hi', label: 'Hindi' },
          ]}
        />
        <Textarea label="Notes" placeholder="Enter notes" />
        <Checkbox label="Accept policy" />
        <RadioGroup
          name="density"
          legend="Density"
          value="a"
          onChange={onRadio}
          options={[
            { value: 'a', label: 'Option A' },
            { value: 'b', label: 'Option B' },
          ]}
        />
        <Switch label="Alerts" checked={false} onChange={onSwitch} />
      </div>,
    );

    await user.selectOptions(screen.getByLabelText(/language/i), 'hi');
    expect(screen.getByLabelText(/language/i)).toHaveValue('hi');

    await user.click(screen.getByLabelText(/option b/i));
    expect(onRadio).toHaveBeenCalledWith('b');

    await user.click(screen.getByRole('switch', { name: /alerts/i }));
    expect(onSwitch).toHaveBeenCalledWith(true);
  });

  it('supports keyboard navigation on Tabs and Dropdown', async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();

    function TabsDemo() {
      const [active, setActive] = useState('one');
      return (
        <Tabs
          label="Demo tabs"
          activeId={active}
          onChange={setActive}
          items={[
            { id: 'one', label: 'First', content: <p>First panel</p> },
            { id: 'two', label: 'Second', content: <p>Second panel</p> },
          ]}
        />
      );
    }

    render(
      <div>
        <TabsDemo />
        <Dropdown
          triggerLabel="Menu trigger"
          trigger={<span>Actions</span>}
          items={[
            { id: 'a', label: 'Open item', onSelect },
            { id: 'b', label: 'Disabled item', disabled: true, onSelect: vi.fn() },
          ]}
        />
      </div>,
    );

    const firstTab = screen.getByRole('tab', { name: /first/i });
    firstTab.focus();
    await user.keyboard('{ArrowRight}');
    expect(screen.getByText(/second panel/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /menu trigger/i }));
    await user.click(screen.getByRole('menuitem', { name: /open item/i }));
    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  it('supports Dialog Escape dismissal and ConfirmationDialog confirm', async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    const onConfirm = vi.fn();

    render(
      <div>
        <Dialog open onClose={onClose} title="Info modal">
          <p>Modal content</p>
        </Dialog>
        <ConfirmationDialog
          open
          onClose={vi.fn()}
          onConfirm={onConfirm}
          title="Delete?"
          description="Confirm action"
          confirmLabel="Yes, proceed"
        />
      </div>,
    );

    expect(screen.getByRole('dialog', { name: /info modal/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /yes, proceed/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);

    await user.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalled();
  });

  it('announces Toasts and renders Avatar, Badge, Breadcrumb, Pagination, Tooltip, Empty/Error states', async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    const onPage = vi.fn();

    function ToastTrigger() {
      const { showToast } = useToast();
      return (
        <Button onClick={() => showToast({ title: 'Saved cleanly', variant: 'success' })}>
          Notify
        </Button>
      );
    }

    render(
      <MemoryRouter>
        <ToastProvider>
          <ToastTrigger />
          <Avatar name="Harika Melapu" />
          <Badge variant="blue">Active</Badge>
          <Breadcrumb items={[{ label: 'Home', to: '/' }, { label: 'Current' }]} />
          <Tooltip content="Helpful detail">
            <span>Hover target</span>
          </Tooltip>
          <EmptyState title="Empty" description="Nothing here yet." />
          <ErrorState description="Network offline" onRetry={onRetry} />
          <Pagination currentPage={1} totalItems={20} pageSize={8} onPageChange={onPage} />
        </ToastProvider>
      </MemoryRouter>,
    );

    expect(screen.getByRole('img', { name: /avatar for harika melapu/i })).toHaveTextContent('HM');
    await user.click(screen.getByRole('button', { name: /notify/i }));
    expect(await screen.findByText(/saved cleanly/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /try again/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole('button', { name: /next/i }));
    expect(onPage).toHaveBeenCalledWith(2);
  });
});
