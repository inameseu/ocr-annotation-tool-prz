import { useQuery } from '@tanstack/react-query';
import { meQueryOptions } from '../api/hooks';

export function useCurrentUser() {
  return useQuery({
    ...meQueryOptions(),
    retry: false,
    staleTime: 5 * 60 * 1000,
  });
}

export { useLogin, useLogout, useVerify } from '../api/hooks';
