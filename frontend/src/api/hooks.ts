import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  acceptAnnotationApiAnnotationsAnnotationIdAcceptPostMutation,
  bulkUploadImagesApiImagesBulkPostMutation,
  createAnnotationApiImagesImageIdAnnotationsPostMutation,
  deleteAnnotationApiAnnotationsAnnotationIdDeleteMutation,
  listAnnotationsApiImagesImageIdAnnotationsGetOptions,
  listAnnotationsApiImagesImageIdAnnotationsGetQueryKey,
  listImagesApiImagesGetOptions,
  listImagesApiImagesGetQueryKey,
  logoutApiAuthLogoutPostMutation,
  magicLinkApiAuthMagicLinkPostMutation,
  meApiAuthMeGetOptions,
  meApiAuthMeGetQueryKey,
  triggerOcrApiImagesImageIdOcrPostMutation,
  updateAnnotationApiAnnotationsAnnotationIdPatchMutation,
  uploadImageApiImagesPostMutation,
  verifyApiAuthVerifyPostMutation,
} from './generated/@tanstack/react-query.gen';
import { createExportApiExportsPost } from './generated/sdk.gen';
import type { ExportRequest } from './generated/types.gen';
import { useToastsStore } from '../store/toastsStore';

function errorToast(fallback: string) {
  return (err: unknown) => {
    let message = fallback;
    if (err && typeof err === 'object') {
      const detail = (err as { detail?: unknown }).detail;
      if (typeof detail === 'string') message = `${fallback}: ${detail}`;
      else if (err instanceof Error && err.message) message = `${fallback}: ${err.message}`;
    }
    useToastsStore.getState().push('error', message);
  };
}

export const imagesQueryOptions = listImagesApiImagesGetOptions;
export const imagesQueryKey = listImagesApiImagesGetQueryKey;

export const annotationsQueryOptions = (imageId: string) =>
  listAnnotationsApiImagesImageIdAnnotationsGetOptions({ path: { image_id: imageId } });
export const annotationsQueryKey = (imageId: string) =>
  listAnnotationsApiImagesImageIdAnnotationsGetQueryKey({ path: { image_id: imageId } });

export const meQueryOptions = meApiAuthMeGetOptions;
export const meQueryKey = meApiAuthMeGetQueryKey;

export function useLogin() {
  return useMutation(magicLinkApiAuthMagicLinkPostMutation());
}

export function useVerify() {
  const qc = useQueryClient();
  return useMutation({
    ...verifyApiAuthVerifyPostMutation(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: meQueryKey() });
    },
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return useMutation({
    ...logoutApiAuthLogoutPostMutation(),
    onSuccess: () => {
      qc.clear();
    },
    onError: errorToast('Logout failed'),
  });
}

function invalidateImages(qc: ReturnType<typeof useQueryClient>) {
  return qc.invalidateQueries({ queryKey: imagesQueryKey() });
}

function invalidateAnnotations(qc: ReturnType<typeof useQueryClient>, imageId: string) {
  return Promise.all([
    qc.invalidateQueries({ queryKey: annotationsQueryKey(imageId) }),
    invalidateImages(qc),
  ]);
}

export function useUploadImage() {
  const qc = useQueryClient();
  return useMutation({
    ...uploadImageApiImagesPostMutation(),
    onSuccess: () => invalidateImages(qc),
    onError: errorToast('Image upload failed'),
  });
}

export function useBulkUploadImages() {
  const qc = useQueryClient();
  return useMutation({
    ...bulkUploadImagesApiImagesBulkPostMutation(),
    onSuccess: () => invalidateImages(qc),
    onError: errorToast('ZIP upload failed'),
  });
}

export function useTriggerOcr() {
  return useMutation({
    ...triggerOcrApiImagesImageIdOcrPostMutation(),
    onError: errorToast('Could not start OCR'),
  });
}

export function useCreateAnnotation(imageId: string) {
  const qc = useQueryClient();
  return useMutation({
    ...createAnnotationApiImagesImageIdAnnotationsPostMutation(),
    onSuccess: () => invalidateAnnotations(qc, imageId),
    onError: errorToast('Could not create annotation'),
  });
}

export function usePatchAnnotation(imageId: string) {
  const qc = useQueryClient();
  return useMutation({
    ...updateAnnotationApiAnnotationsAnnotationIdPatchMutation(),
    onSuccess: () => invalidateAnnotations(qc, imageId),
    onError: errorToast('Could not update annotation'),
  });
}

export function useDeleteAnnotation(imageId: string) {
  const qc = useQueryClient();
  return useMutation({
    ...deleteAnnotationApiAnnotationsAnnotationIdDeleteMutation(),
    onSuccess: () => invalidateAnnotations(qc, imageId),
    onError: errorToast('Could not delete annotation'),
  });
}

export function useCreateExport() {
  return useMutation({
    mutationFn: async (body: ExportRequest): Promise<Blob> => {
      const { data, error } = await createExportApiExportsPost({
        body,
        parseAs: 'blob',
      });
      if (error) {
        throw error instanceof Error ? error : new Error(JSON.stringify(error));
      }
      if (!data) throw new Error('Empty export response');
      return data as Blob;
    },
    onError: errorToast('Export failed'),
  });
}

export function useAcceptAnnotation(imageId: string) {
  const qc = useQueryClient();
  return useMutation({
    ...acceptAnnotationApiAnnotationsAnnotationIdAcceptPostMutation(),
    onSuccess: () => invalidateAnnotations(qc, imageId),
    onError: errorToast('Could not accept annotation'),
  });
}
