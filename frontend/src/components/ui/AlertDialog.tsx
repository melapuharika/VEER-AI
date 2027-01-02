import { Dialog, type DialogProps } from './Dialog';

export type AlertDialogProps = Omit<DialogProps, 'role'>;

export function AlertDialog(props: AlertDialogProps) {
  return <Dialog {...props} role="alertdialog" size={props.size ?? 'sm'} />;
}
