import { Download, LogOut } from 'lucide-react';
import { useNavigate } from 'react-router';
import { useCurrentUser, useLogout } from '../hooks/useAuth';
import { exportDialog } from './ExportDialog';

interface Props {
  selectedImageId?: string | null;
}

export function AppHeader({ selectedImageId = null }: Props) {
  const { data: user } = useCurrentUser();
  const logout = useLogout();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout.mutate(
      {},
      {
        onSettled: () => {
          void navigate('/login', { replace: true });
        },
      },
    );
  };

  const handleExport = () => {
    void exportDialog({ selectedImageId });
  };

  return (
    <header className="flex items-center justify-between border-b border-gray-200 bg-white px-4 py-2">
      <h1 className="text-sm font-semibold text-gray-800">Paddle Annotation Tool</h1>
      <div className="flex items-center gap-3 text-sm">
        <button
          type="button"
          onClick={handleExport}
          className="flex items-center gap-1 rounded border border-gray-300 px-2 py-1 text-gray-700 hover:bg-gray-50"
        >
          <Download size={14} />
          Export
        </button>
        {user && (
          <span className="text-gray-600">
            {user.name || user.email}
          </span>
        )}
        <button
          type="button"
          onClick={handleLogout}
          disabled={logout.isPending}
          className="flex items-center gap-1 rounded border border-gray-300 px-2 py-1 text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          <LogOut size={14} />
          Logout
        </button>
      </div>
    </header>
  );
}
