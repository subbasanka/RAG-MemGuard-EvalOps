import { useEffect } from 'react';
import { useAuth } from '@clerk/clerk-react';
import { setAuthToken } from '../api/client';

/**
 * Hook to sync Clerk auth token with the API client.
 * Call this once in your App component to auto-sync tokens.
 * 
 * @example
 * function App() {
 *   useAuthSetup();
 *   return <YourApp />;
 * }
 */
export function useAuthSetup() {
    const { getToken, isSignedIn } = useAuth();

    useEffect(() => {
        const syncToken = async () => {
            if (isSignedIn) {
                try {
                    const token = await getToken();
                    setAuthToken(token);
                } catch (error) {
                    console.error('Failed to get auth token:', error);
                    setAuthToken(null);
                }
            } else {
                setAuthToken(null);
            }
        };

        syncToken();

        // Re-sync token periodically (tokens expire)
        const interval = setInterval(syncToken, 60000); // Every minute

        return () => clearInterval(interval);
    }, [getToken, isSignedIn]);
}

/**
 * Hook to get the current auth token.
 * Use this if you need manual access to the token.
 */
export function useAuthToken() {
    const { getToken, isSignedIn } = useAuth();

    return async () => {
        if (!isSignedIn) return null;
        try {
            return await getToken();
        } catch {
            return null;
        }
    };
}
