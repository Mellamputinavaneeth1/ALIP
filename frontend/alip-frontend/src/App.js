import React, { lazy, Suspense } from 'react';
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { SearchX } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import { PreferencesProvider } from './context/PreferencesContext';
import AppShell, { homeOf, OnlyFor, PageGuard } from './components/AppShell';
import { Empty, Page } from './components/ui';

// Each page is loaded when it is opened, so the first one appears sooner on a weak connection
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const FarmerDashboard = lazy(() => import('./pages/FarmerDashboard'));
const WeatherAdvisory = lazy(() => import('./pages/WeatherAdvisory'));
const DiseaseDetection = lazy(() => import('./pages/DiseaseDetection'));
const CropRecommendation = lazy(() => import('./pages/CropRecommendation'));
const CropListing = lazy(() => import('./pages/CropListing'));
const MyListings = lazy(() => import('./pages/MyListings'));
const BrokerDashboard = lazy(() => import('./pages/BrokerDashboard'));
const AllListings = lazy(() => import('./pages/AllListings'));
const DemandAnalysis = lazy(() => import('./pages/DemandAnalysis'));
const MyShipments = lazy(() => import('./pages/MyShipments'));
const RegionalSupply = lazy(() => import('./pages/RegionalSupply'));
const Notifications = lazy(() => import('./pages/Notifications'));
const UserProfile = lazy(() => import('./pages/UserProfile'));

function Visitor({ children }) {
  const { user } = useAuth();
  const { state } = useLocation();
  return user ? <Navigate to={state?.next || homeOf(user)} replace /> : <PageGuard><Suspense fallback={null}>{children}</Suspense></PageGuard>;
}

const NotFound = () => (
  <Page title="Page not found">
    <Empty icon={SearchX} title="This address does not exist in ALIP">
      <p>It may have been typed wrongly, or the page has moved.</p>
      <Link className="btn btn-main" to="/">Go to the home page</Link>
    </Empty>
  </Page>
);

export default function App() {
  return (
    <PreferencesProvider>
      <AuthProvider>
        <NotificationProvider>
          <BrowserRouter>
            <Toaster
              position="top-center" containerStyle={{ top: 64 }}
              toastOptions={{ className: 'toast', success: { iconTheme: { primary: '#1b7a43', secondary: '#fff' } }, error: { duration: 7000, iconTheme: { primary: '#b3261e', secondary: '#fff' } } }}
            />
            <Routes>
              <Route path="/" element={<Navigate to="/login" replace />} />
              <Route path="/login" element={<Visitor><Login /></Visitor>} />
              <Route path="/register" element={<Visitor><Register /></Visitor>} />

              <Route element={<AppShell />}>
                <Route element={<OnlyFor role="farmer" />}>
                  <Route path="/farmer" element={<FarmerDashboard />} />
                  <Route path="/weather" element={<WeatherAdvisory />} />
                  <Route path="/disease" element={<DiseaseDetection />} />
                  <Route path="/crop" element={<CropRecommendation />} />
                  <Route path="/listing" element={<CropListing />} />
                  <Route path="/my-listings" element={<MyListings />} />
                </Route>
                <Route element={<OnlyFor role="broker" />}>
                  <Route path="/broker" element={<BrokerDashboard />} />
                  <Route path="/listings" element={<AllListings />} />
                  <Route path="/demand" element={<DemandAnalysis />} />
                  <Route path="/shipments" element={<MyShipments />} />
                  <Route path="/supply" element={<RegionalSupply />} />
                </Route>
                <Route path="/notifications" element={<Notifications />} />
                <Route path="/profile" element={<UserProfile />} />
                <Route path="*" element={<NotFound />} />
              </Route>

              {/* Older addresses */}
              <Route path="/farmer/disease" element={<Navigate to="/disease" replace />} />
              <Route path="/farmer/weather" element={<Navigate to="/weather" replace />} />
              <Route path="/farmer/crop" element={<Navigate to="/crop" replace />} />
            </Routes>
          </BrowserRouter>
        </NotificationProvider>
      </AuthProvider>
    </PreferencesProvider>
  );
}
