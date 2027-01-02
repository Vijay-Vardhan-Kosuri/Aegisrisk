import React, { createContext, useContext, useEffect, useState } from 'react'
import {
  api,
  STORAGE_ACCESS_TOKEN,
  STORAGE_REFRESH_TOKEN,
  STORAGE_USER,
} from '../services/api'
import type { TokenResponse, UserProfile } from '../types'

interface AuthContextValue {
  user: UserProfile | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshMe: () => Promise<void>
  hasPermission: (permission: string) => boolean
  hasAnyPermission: (...permissions: string[]) => boolean
  hasRole: (role: string) => boolean
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [user, setUser] = useState<UserProfile | null>(() => {
    const raw = localStorage.getItem(STORAGE_USER)
    if (!raw) return null
    try {
      return JSON.parse(raw) as UserProfile
    } catch {
      return null
    }
  })
  const [isLoading, setIsLoading] = useState<boolean>(true)

  const refreshMe = async () => {
    const token = localStorage.getItem(STORAGE_ACCESS_TOKEN)
    if (!token) {
      setUser(null)
      setIsLoading(false)
      return
    }
    try {
      const res = await api.get<UserProfile>('/auth/me')
      setUser(res.data)
      localStorage.setItem(STORAGE_USER, JSON.stringify(res.data))
    } catch {
      localStorage.removeItem(STORAGE_ACCESS_TOKEN)
      localStorage.removeItem(STORAGE_REFRESH_TOKEN)
      localStorage.removeItem(STORAGE_USER)
      setUser(null)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    void refreshMe()
  }, [])

  const login = async (username: string, password: string) => {
    const res = await api.post<TokenResponse>('/auth/login', {
      username,
      password,
    })
    localStorage.setItem(STORAGE_ACCESS_TOKEN, res.data.access_token)
    localStorage.setItem(STORAGE_REFRESH_TOKEN, res.data.refresh_token)
    localStorage.setItem(STORAGE_USER, JSON.stringify(res.data.user))
    setUser(res.data.user)
  }

  const logout = async () => {
    try {
      if (localStorage.getItem(STORAGE_ACCESS_TOKEN)) {
        await api.post('/auth/logout')
      }
    } catch {
      // Ignore logout API errors on expired sessions
    } finally {
      localStorage.removeItem(STORAGE_ACCESS_TOKEN)
      localStorage.removeItem(STORAGE_REFRESH_TOKEN)
      localStorage.removeItem(STORAGE_USER)
      setUser(null)
    }
  }

  const hasPermission = (permission: string): boolean => {
    if (!user) return false
    if (user.is_superuser || user.roles.includes('Super Admin')) return true
    return user.permissions.includes(permission)
  }

  const hasAnyPermission = (...permissions: string[]): boolean => {
    return permissions.some((p) => hasPermission(p))
  }

  const hasRole = (role: string): boolean => {
    if (!user) return false
    return user.roles.includes(role)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        refreshMe,
        hasPermission,
        hasAnyPermission,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
