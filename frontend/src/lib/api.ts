export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8000';

const TOKEN_KEY = 'medops_token';
const USER_KEY = 'medops_user';

export interface AuthUser {
  id?: string;
  email: string;
  name: string;
  role: string;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: string;
}

export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  if (typeof window === 'undefined') return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function setAuthSession(token: string, user: AuthUser): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  localStorage.removeItem('user');
}

export function clearAuthSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem('user');
}

type ApiFetchOptions = RequestInit & {
  skipAuthRedirect?: boolean;
};

export async function apiFetch<T>(
  path: string,
  options: ApiFetchOptions = {}
): Promise<T> {
  const { skipAuthRedirect, ...init } = options;
  const headers = new Headers(init.headers);

  const token = getAuthToken();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  if (
    init.body &&
    typeof init.body === 'string' &&
    !headers.has('Content-Type')
  ) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (response.status === 401 && !skipAuthRedirect) {
    clearAuthSession();
    if (typeof window !== 'undefined') {
      window.location.href = '/login';
    }
    throw new Error('Session expired');
  }

  if (!response.ok) {
    let detail = 'Request failed';
    try {
      const errorBody = await response.json();
      detail =
        typeof errorBody.detail === 'string'
          ? errorBody.detail
          : JSON.stringify(errorBody.detail ?? errorBody);
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export async function getCurrentUser(): Promise<AuthUser | null> {
  const token = getAuthToken();
  if (!token) return null;

  try {
    const profile = await apiFetch<UserProfile>('/api/v1/auth/me', {
      skipAuthRedirect: true,
    });
    const user: AuthUser = {
      id: profile.id,
      email: profile.email,
      name: profile.full_name,
      role: profile.role,
    };
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    return user;
  } catch {
    return null;
  }
}

export async function loginWithCredentials(
  email: string,
  password: string
): Promise<void> {
  const body = new URLSearchParams();
  body.set('username', email);
  body.set('password', password);

  const response = await fetch(`${API_BASE_URL}/api/v1/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  });

  if (!response.ok) {
    let detail = 'Incorrect email or password';
    try {
      const errorBody = await response.json();
      if (typeof errorBody.detail === 'string') {
        detail = errorBody.detail;
      }
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(detail);
  }

  const data = await response.json();
  setAuthSession(data.access_token, {
    email: data.user_email,
    name: data.user_name,
    role: data.role,
  });
}

export async function startRegistration(email: string): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/api/v1/auth/start-registration', {
    method: 'POST',
    body: JSON.stringify({ email }),
    skipAuthRedirect: true,
  });
}

export async function verifyRegistrationOtp(input: {
  email: string;
  otp: string;
}): Promise<{ message: string; registration_token: string }> {
  return apiFetch<{ message: string; registration_token: string }>('/api/v1/auth/verify-registration-otp', {
    method: 'POST',
    body: JSON.stringify(input),
    skipAuthRedirect: true,
  });
}

export async function completeRegistration(input: {
  registration_token: string;
  full_name: string;
  password: string;
  confirm_password: string;
}): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/api/v1/auth/complete-registration', {
    method: 'POST',
    body: JSON.stringify(input),
    skipAuthRedirect: true,
  });
}
