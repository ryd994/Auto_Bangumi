export interface SessionSuccess {
  authenticated: true;
}

export interface AuthStatus {
  auth_bypassed: boolean;
}

export type Update = SessionSuccess;

export interface User {
  username: string;
  password: string;
}
