import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import { SESSION_EXPIRED } from '../services/api';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('user');
    return saved ? JSON.parse(saved) : null;
  });
  const [leftByChoice, setLeftByChoice] = useState(false);

  const login = (userData, token) => {
    localStorage.setItem('token', token);
    localStorage.setItem('user', JSON.stringify(userData));
    setUser(userData);
    setLeftByChoice(false);
  };

  const updateUser = (updates) => {
    const updatedUser = { ...user, ...updates };
    localStorage.setItem('user', JSON.stringify(updatedUser));
    setUser(updatedUser);
  };

  const endSession = useCallback(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    // Disease scans belong to this user, not to the next person on this computer
    localStorage.removeItem('alip_active_disease_scans');
    setUser(null);
  }, []);

  const logout = () => {
    endSession();
    setLeftByChoice(true);
  };

  // Protected pages go back to the login page by themselves once user is null
  useEffect(() => {
    const handleExpired = () => {
      if (!localStorage.getItem('token')) return; // already handled
      endSession();
      toast.error('Your session has expired. Please log in again.');
    };
    window.addEventListener(SESSION_EXPIRED, handleExpired);
    return () => window.removeEventListener(SESSION_EXPIRED, handleExpired);
  }, [endSession]);

  return (
    <AuthContext.Provider value={{ user, login, logout, leftByChoice, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);