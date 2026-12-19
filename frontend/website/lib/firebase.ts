"use client";

import * as React from "react";
import {
  getApp,
  getApps,
  initializeApp,
  type FirebaseOptions,
} from "firebase/app";
import {
  createUserWithEmailAndPassword,
  getAuth,
  onIdTokenChanged,
  signInWithEmailAndPassword,
  signOut as firebaseSignOut,
  type User,
} from "firebase/auth";

const firebaseConfig: FirebaseOptions = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
  storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
};

/** True only when the required public Firebase web config is present. */
export const firebaseConfigured = Boolean(
  firebaseConfig.apiKey &&
    firebaseConfig.authDomain &&
    firebaseConfig.projectId &&
    firebaseConfig.appId,
);

function auth() {
  if (!firebaseConfigured) {
    throw new Error(
      "Firebase Authentication is not configured for this website deployment.",
    );
  }
  const app = getApps().length > 0 ? getApp() : initializeApp(firebaseConfig);
  return getAuth(app);
}

export interface AccountState {
  uid: string | null;
  email: string | null;
  ready: boolean;
  error: string | null;
}

function describeAuthError(error: unknown): string {
  const code = (error as { code?: string } | null)?.code ?? "";
  switch (code) {
    case "auth/invalid-email":
      return "Enter a valid email address.";
    case "auth/weak-password":
      return "Use a password of at least six characters.";
    case "auth/email-already-in-use":
      return "An account already exists for that email.";
    case "auth/invalid-credential":
    case "auth/wrong-password":
      return "The email or password is incorrect.";
    case "auth/too-many-requests":
      return "Too many attempts. Wait a moment and try again.";
    default:
      return error instanceof Error ? error.message : "Authentication failed.";
  }
}

export function useFirebaseAuth() {
  const [account, setAccount] = React.useState<AccountState>({
    uid: null,
    email: null,
    ready: !firebaseConfigured,
    error: null,
  });

  React.useEffect(() => {
    if (!firebaseConfigured) return;
    let active = true;
    const unsubscribe = onIdTokenChanged(
      auth(),
      (user: User | null) => {
        if (!active) return;
        setAccount({
          uid: user?.uid ?? null,
          email: user?.email ?? null,
          ready: true,
          error: null,
        });
      },
      (error) => {
        if (!active) return;
        setAccount((previous) => ({
          ...previous,
          ready: true,
          error: describeAuthError(error),
        }));
      },
    );
    return () => {
      active = false;
      unsubscribe();
    };
  }, []);

  const signIn = React.useCallback(async (email: string, password: string) => {
    setAccount((previous) => ({ ...previous, error: null }));
    try {
      await signInWithEmailAndPassword(auth(), email.trim(), password);
    } catch (error) {
      setAccount((previous) => ({ ...previous, error: describeAuthError(error) }));
      throw error;
    }
  }, []);

  const register = React.useCallback(async (email: string, password: string) => {
    setAccount((previous) => ({ ...previous, error: null }));
    try {
      await createUserWithEmailAndPassword(auth(), email.trim(), password);
    } catch (error) {
      setAccount((previous) => ({ ...previous, error: describeAuthError(error) }));
      throw error;
    }
  }, []);

  const signOut = React.useCallback(async () => {
    try {
      await firebaseSignOut(auth());
    } catch (error) {
      setAccount((previous) => ({ ...previous, error: describeAuthError(error) }));
    }
  }, []);

  /** Returns a current ID token for authenticated REST calls, never a dummy. */
  const getIdToken = React.useCallback(async (): Promise<string | null> => {
    if (!firebaseConfigured) return null;
    const user = auth().currentUser;
    return user ? await user.getIdToken() : null;
  }, []);

  return {
    configured: firebaseConfigured,
    ...account,
    isSignedIn: Boolean(account.uid),
    signIn,
    register,
    signOut,
    getIdToken,
  };
}

export type UseFirebaseAuthResult = ReturnType<typeof useFirebaseAuth>;
