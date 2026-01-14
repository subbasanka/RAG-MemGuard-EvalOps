import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import {
  SignedIn,
  SignedOut,
  SignInButton,
  SignUpButton,
} from '@clerk/clerk-react';
import { ThemeProvider } from './contexts/ThemeContext';
import { Layout } from './components/Layout';
import { ChatPage, DocumentsPage, SettingsPage } from './pages';
import { useAuthSetup } from './hooks/useAuth';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60, // 1 minute
      retry: 1,
    },
  },
});

// Check if Clerk is configured
const isClerkConfigured = !!import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;

// Sign-in page shown when user is not authenticated
function SignInPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-white">
      <div className="max-w-md w-full space-y-8 p-8 bg-slate-50 rounded-2xl border border-slate-200 shadow-xl">
        <div className="text-center">
          <h1 className="text-4xl font-bold text-black mb-2">🤖 MemGuard AI</h1>
          <p className="text-slate-600 mb-8">
            RAG Assistant with Guardrails
          </p>
        </div>

        <div className="space-y-4">
          <SignInButton mode="modal">
            <button className="w-full py-3 px-4 bg-black hover:bg-slate-800 text-white font-medium rounded-lg transition-colors">
              Sign In
            </button>
          </SignInButton>

          <SignUpButton mode="modal">
            <button className="w-full py-3 px-4 bg-white hover:bg-slate-100 text-black font-medium rounded-lg border border-slate-300 transition-colors">
              Create Account
            </button>
          </SignUpButton>
        </div>

        <p className="text-center text-slate-400 text-sm">
          Secure authentication powered by Clerk
        </p>
      </div>
    </div>
  );
}

function AuthenticatedApp() {
  // Sync Clerk auth token with API client
  useAuthSetup();

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route path="/" element={<ChatPage />} />
              <Route path="/documents" element={<DocumentsPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

function App() {
  // If Clerk is not configured, show app without auth
  if (!isClerkConfigured) {
    return <AuthenticatedApp />;
  }

  // With Clerk: require sign-in
  return (
    <>
      <SignedOut>
        <SignInPage />
      </SignedOut>
      <SignedIn>
        <AuthenticatedApp />
      </SignedIn>
    </>
  );
}

export default App;
