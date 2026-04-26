import * as Dialog from '@radix-ui/react-dialog';
import NiceModal, { useModal } from '@ebay/nice-modal-react';

export type ConfirmTone = 'primary' | 'danger';

export interface ConfirmModalProps {
  title: string;
  body: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: ConfirmTone;
}

const TONE_STYLES: Record<ConfirmTone, string> = {
  primary: 'bg-blue-600 hover:bg-blue-700',
  danger: 'bg-red-600 hover:bg-red-700',
};

export const ConfirmModal = NiceModal.create((props: ConfirmModalProps) => {
  const modal = useModal();
  const {
    title,
    body,
    confirmLabel = 'Confirm',
    cancelLabel = 'Cancel',
    tone = 'primary',
  } = props;

  const close = (result: boolean) => {
    modal.resolve(result);
    void modal.hide();
  };

  return (
    <Dialog.Root
      open={modal.visible}
      onOpenChange={(open) => {
        if (!open) close(false);
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40" />
        <Dialog.Content
          className="fixed left-1/2 top-1/2 z-50 w-80 -translate-x-1/2 -translate-y-1/2 rounded bg-white p-4 shadow-lg focus:outline-none"
          onPointerDownOutside={(e) => e.preventDefault()}
        >
          <Dialog.Title className="text-sm font-semibold text-gray-800">
            {title}
          </Dialog.Title>
          <Dialog.Description className="mt-2 text-xs text-gray-600">
            {body}
          </Dialog.Description>
          <div className="mt-4 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => close(false)}
              className="rounded border border-gray-300 px-3 py-1 text-xs text-gray-700 hover:bg-gray-100"
            >
              {cancelLabel}
            </button>
            <button
              type="button"
              onClick={() => close(true)}
              className={`rounded px-3 py-1 text-xs text-white ${TONE_STYLES[tone]}`}
            >
              {confirmLabel}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
});

export async function confirmDialog(props: ConfirmModalProps): Promise<boolean> {
  const result = await NiceModal.show(ConfirmModal, props);
  return result === true;
}
