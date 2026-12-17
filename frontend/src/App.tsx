import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { LocaleProvider } from './hooks/useLocale';
import { AppLayout } from './layouts/AppLayout';
import { HomePage } from './pages/HomePage';
import { AllDocumentsPage } from './pages/AllDocumentsPage';
import { UploadPage } from './pages/UploadPage';
import { SearchResultsPage } from './pages/SearchResultsPage';
import { DocumentPreviewPage } from './pages/DocumentPreviewPage';
import { TaskReadinessPage } from './pages/TaskReadinessPage';
import { DocumentHealthPage } from './pages/DocumentHealthPage';
import { DuplicatesPage } from './pages/DuplicatesPage';
import { CollectionsPage } from './pages/CollectionsPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { SettingsPage } from './pages/SettingsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15000,
      retry: 1,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <LocaleProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppLayout />}>
              <Route path="/" element={<HomePage />} />
              <Route path="/documents" element={<AllDocumentsPage />} />
              <Route path="/documents/:id" element={<DocumentPreviewPage />} />
              <Route path="/favourites" element={<AllDocumentsPage favouritesOnly />} />
              <Route path="/upload" element={<UploadPage />} />
              <Route path="/search" element={<SearchResultsPage />} />
              <Route path="/collections" element={<CollectionsPage />} />
              <Route path="/readiness" element={<TaskReadinessPage />} />
              <Route path="/health" element={<DocumentHealthPage />} />
              <Route path="/duplicates" element={<DuplicatesPage />} />
              <Route path="/evaluation" element={<EvaluationPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </LocaleProvider>
    </QueryClientProvider>
  );
}

export default App;
