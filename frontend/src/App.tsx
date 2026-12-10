import { lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import LandingPage from './pages/LandingPage';
import CmdK from './components/CmdK';
import DashboardPage from './pages/DashboardPage';
import SMSAnalyzerPage from './pages/SMSAnalyzerPage';
import URLAnalyzerPage from './pages/URLAnalyzerPage';
import ScreenshotAnalyzerPage from './pages/ScreenshotAnalyzerPage';
import HistoryPage from './pages/HistoryPage';
import ThreatIntelPage from './pages/ThreatIntelPage';
import SettingsPage from './pages/SettingsPage';
import QRScannerPage from './pages/QRScannerPage';
import CyberCopilotPage from './pages/CyberCopilotPage';

const HowItWorksPage = lazy(() => import('./pages/HowItWorksPage'));
const SafetyCenterPage = lazy(() => import('./pages/SafetyCenterPage'));
const AboutPage = lazy(() => import('./pages/AboutPage'));
const ReportsPage = lazy(() => import('./pages/ReportsPage'));
const PasswordCheckerPage = lazy(() => import('./pages/PasswordCheckerPage'));
const PortScannerPage = lazy(() => import('./pages/PortScannerPage'));
const HoneypotPage = lazy(() => import('./pages/HoneypotPage'));
const SecureVaultPage = lazy(() => import('./pages/SecureVaultPage'));
const EmailAnalyzerPage = lazy(() => import('./pages/EmailAnalyzerPage'));
const DarkWebMonitorPage = lazy(() => import('./pages/DarkWebMonitorPage'));

function PageLoader() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 rounded-full border-2 border-primary/20 border-t-primary animate-spin" />
    </div>
  );
}

function App() {
  return (
    <>
      <CmdK />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/how-it-works" element={<Suspense fallback={<PageLoader />}><HowItWorksPage /></Suspense>} />
        <Route path="/safety-center" element={<Suspense fallback={<PageLoader />}><SafetyCenterPage /></Suspense>} />
        <Route path="/about" element={<Suspense fallback={<PageLoader />}><AboutPage /></Suspense>} />

        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/analyze" element={<Navigate to="/scan/sms" replace />} />
          <Route path="/scan/sms" element={<SMSAnalyzerPage />} />
          <Route path="/scan/url" element={<URLAnalyzerPage />} />
          <Route path="/scan/image" element={<ScreenshotAnalyzerPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/threat-intel" element={<ThreatIntelPage />} />
          <Route path="/reports" element={<Suspense fallback={<PageLoader />}><ReportsPage /></Suspense>} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/password-checker" element={<Suspense fallback={<PageLoader />}><PasswordCheckerPage /></Suspense>} />
          <Route path="/scanner" element={<Suspense fallback={<PageLoader />}><PortScannerPage /></Suspense>} />
          <Route path="/honeypot" element={<Suspense fallback={<PageLoader />}><HoneypotPage /></Suspense>} />
          <Route path="/vault" element={<Suspense fallback={<PageLoader />}><SecureVaultPage /></Suspense>} />
          {/* Pro Labs */}
          <Route path="/analyze/email" element={<Suspense fallback={<PageLoader />}><EmailAnalyzerPage /></Suspense>} />
          <Route path="/analyze/qr" element={<QRScannerPage />} />
          <Route path="/monitor/darkweb" element={<Suspense fallback={<PageLoader />}><DarkWebMonitorPage /></Suspense>} />
          <Route path="/copilot" element={<CyberCopilotPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </>
  );
}

export default App;
