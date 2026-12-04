/**
 * This file holds the public demo settings shared by the login page and the wake-up banner.
 * The demo accounts are seeded by the backend when it runs with DEMO_MODE=true.
 */
export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === 'true';
export const DEMO_PASSWORD = process.env.NEXT_PUBLIC_DEMO_PASSWORD || 'coursepro-demo';

export const DEMO_ACCOUNTS = {
  student: { email: 'demo.student@coursepro.app', label: 'Try as a student' },
  instructor: { email: 'demo.instructor@coursepro.app', label: 'Try as an instructor' },
} as const;

export type DemoRole = keyof typeof DEMO_ACCOUNTS;

export const SOURCE_CODE_URL = process.env.NEXT_PUBLIC_SOURCE_CODE_URL || 'https://github.com/Ivank100/SP1_deploy';
