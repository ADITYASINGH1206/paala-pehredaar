import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { LanguageProvider } from './i18n/LanguageContext';
import { AwsPage } from './pages/AwsPage';
import { ConsolePage } from './pages/ConsolePage';
import { FarmerPage } from './pages/FarmerPage';
import { JudgePage } from './pages/JudgePage';
import { LandingPage } from './pages/LandingPage';
import { ReplayPage } from './pages/ReplayPage';
import { TonightPage } from './pages/TonightPage';
import { ThemeProvider } from './theme/ThemeContext';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/app" element={<Layout />}>
        <Route index element={<TonightPage />} />
        <Route path="farmer" element={<FarmerPage />} />
        <Route path="replay" element={<ReplayPage />} />
        <Route path="console" element={<ConsolePage />} />
        <Route path="aws" element={<AwsPage />} />
        <Route path="judge" element={<JudgePage />} />
      </Route>
      <Route path="/replay" element={<Navigate to="/app/replay" replace />} />
      <Route path="/console" element={<Navigate to="/app/console" replace />} />
      <Route path="/judge" element={<Navigate to="/app/judge" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ThemeProvider>
      <LanguageProvider>{children}</LanguageProvider>
    </ThemeProvider>
  );
}

export function App() {
  return (
    <Providers>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </Providers>
  );
}

export default App;
