'use client';

/**
 * This hook manages state and actions for the login page workflow.
 * It loads data, tracks UI state, and returns handlers used by page components.
 */
import { useState } from 'react';
import { apiClient } from '@/lib/api';
import { DEMO_ACCOUNTS, DEMO_PASSWORD, type DemoRole } from '@/lib/demo';

type RouterLike = {
  push: (href: string) => void;
};

export function useLoginPage(router: RouterLike) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const signIn = async (signInEmail: string, signInPassword: string) => {
    setError(null);
    setLoading(true);

    try {
      await apiClient.login(signInEmail, signInPassword);
      router.push('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    await signIn(email, password);
  };

  const signInAsDemo = async (role: DemoRole) => {
    const account = DEMO_ACCOUNTS[role];
    setEmail(account.email);
    setPassword(DEMO_PASSWORD);
    await signIn(account.email, DEMO_PASSWORD);
  };

  return {
    email,
    error,
    handleSubmit,
    loading,
    password,
    setEmail,
    setPassword,
    signInAsDemo,
  };
}
