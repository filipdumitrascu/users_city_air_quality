import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for adding auth token (M3)
api.interceptors.request.use(
  (config: any) => {
    // TODO M3: Add JWT token from localStorage
    // const token = localStorage.getItem('token');
    // if (token) {
    //   config.headers.Authorization = `Bearer ${token}`;
    // }
    return config;
  },
  (error: any) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response: any) => response,
  (error: { response: { status: number; }; }) => {
    if (error.response?.status === 401) {
      // TODO M3: Redirect to login
      console.error('Unauthorized - redirect to login');
    }
    return Promise.reject(error);
  }
);

export interface User {
  id: string;
  keycloak_id: string;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  role: 'viewer' | 'editor' | 'admin';
  active: boolean;
  email_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login: string | null;
}

export interface UserStats {
  total_users: number;
  active_users: number;
  users_by_role: {
    viewer: number;
    editor: number;
    admin: number;
  };
}

// M2: Mock login (no real Keycloak integration yet)
export const mockLogin = async (email: string, password: string) => {
  // Simulate API call
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  if (password === 'test123') {
    return {
      success: true,
      user: {
        email,
        role: 'viewer',
        name: email.split('@')[0]
      }
    };
  }
  
  throw new Error('Invalid credentials');
};

// Get all users
export const getUsers = async (): Promise<User[]> => {
  const response = await api.get('/users');
  return response.data.users || response.data;
};

// Get user statistics
export const getUserStats = async (): Promise<UserStats> => {
  const response = await api.get('/statistics');
  return response.data.statistics || response.data;
};

// Get user by Keycloak ID
export const getUserByKeycloakId = async (keycloakId: string): Promise<User> => {
  const response = await api.get(`/users/keycloak/${keycloakId}`);
  return response.data.user || response.data;
};

// Health check
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
