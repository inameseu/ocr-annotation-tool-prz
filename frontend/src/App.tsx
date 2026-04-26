import { Route, Routes } from 'react-router';
import { AuthGuard } from './components/AuthGuard';
import { LoginPage } from './pages/LoginPage';
import { VerifyPage } from './pages/VerifyPage';
import { MainPage } from './pages/MainPage';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/auth/verify" element={<VerifyPage />} />
      <Route element={<AuthGuard />}>
        <Route path="/" element={<MainPage />} />
      </Route>
    </Routes>
  );
}
