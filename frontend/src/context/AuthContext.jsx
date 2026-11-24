
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import { apiRequest } from "../services/api";
import { loginUser } from "../services/auth";
import {
  getToken,
  setToken,
  clearToken,
} from "../services/token";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      const token = getToken();

      if (!token) {
        if (active) setLoading(false);
        return;
      }

      try {
        const userData = await apiRequest("/auth/me");

        if (active) setUser(userData);
      } catch {
        clearToken();

        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }

    restoreSession();

    return () => {
      active = false;
    };
  }, []);

  async function login(email, password) {
    const tokenData = await loginUser(email, password);

    setToken(tokenData.access_token);

    try {
      const userData = await apiRequest("/auth/me");
      setUser(userData);
      return userData;
    } catch (error) {
      clearToken();
      setUser(null);
      throw error;
    }
  }

  function logout() {
    clearToken();
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }

  return context;
}
