import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from './features/auth/AuthContext';
import { ProtectedRoute } from './features/auth/ProtectedRoute';
import { LoginPage } from './features/auth/LoginPage';
import { ToastProvider } from './components/ui/Toast';
import { AdminLayout } from './components/layout/AdminLayout';

// Feature Pages
import { DashboardPage } from './features/dashboard/DashboardPage';
import { ProductsPage } from './features/products/ProductsPage';
import { ProductDetailPage } from './features/products/ProductDetailPage';
import { BatchesPage } from './features/batches/BatchesPage';
import { BatchDetailPage } from './features/batches/BatchDetailPage';
import { CodesPage } from './features/codes/CodesPage';
import { RewardsPage } from './features/rewards/RewardsPage';
import { RewardDetailPage } from './features/rewards/RewardDetailPage';
import { RedemptionsPage } from './features/redemptions/RedemptionsPage';
import { RedemptionDetailPage } from './features/redemptions/RedemptionDetailPage';
import { CustomersPage } from './features/customers/CustomersPage';
import { AuditLogsPage } from './features/audit_logs/AuditLogsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 30, // 30 seconds
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Login Route */}
              <Route path="/login" element={<LoginPage />} />

              {/* Protected Admin Routes */}
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AdminLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DashboardPage />} />

                {/* Products */}
                <Route path="products" element={<ProductsPage />} />
                <Route path="products/:id" element={<ProductDetailPage />} />

                {/* Batches & Code Generation */}
                <Route path="batches" element={<BatchesPage />} />
                <Route path="batches/:id" element={<BatchDetailPage />} />

                {/* Product Codes Explorer */}
                <Route path="codes" element={<CodesPage />} />

                {/* Rewards Catalog */}
                <Route path="rewards" element={<RewardsPage />} />
                <Route path="rewards/:id" element={<RewardDetailPage />} />

                {/* Redemptions & Order Fulfillment */}
                <Route path="redemptions" element={<RedemptionsPage />} />
                <Route path="redemptions/:id" element={<RedemptionDetailPage />} />

                {/* Customer Management */}
                <Route path="customers" element={<CustomersPage />} />

                {/* Security & Audit Logs */}
                <Route path="audit-logs" element={<AuditLogsPage />} />

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
};

export default App;
