import { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [organizations, setOrganizations] = useState([])
  const [activeOrgId, setActiveOrgId] = useState(() => {
    const saved = localStorage.getItem('smarte_org_id')
    return saved ? Number(saved) : null
  })
  const [loading, setLoading] = useState(true)

  const loadSession = async () => {
    const token = localStorage.getItem('smarte_access_token')
    if (!token) {
      setLoading(false)
      return
    }
    try {
      const me = await api.me()
      setUser(me)
      if (!localStorage.getItem('smarte_org_id') && me.organization_id) {
        localStorage.setItem('smarte_org_id', String(me.organization_id))
        setActiveOrgId(me.organization_id)
      }
      const orgs = await api.getMyOrgs().catch(() => [])
      setOrganizations(orgs)
    } catch {
      localStorage.removeItem('smarte_access_token')
      localStorage.removeItem('smarte_refresh_token')
      localStorage.removeItem('smarte_org_id')
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSession()
    const handleUnauthorized = () => {
      setUser(null)
      setOrganizations([])
      setActiveOrgId(null)
    }
    window.addEventListener('smarte:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('smarte:unauthorized', handleUnauthorized)
  }, [])

  const login = async (email, password) => {
    const data = await api.login({ email, password })
    localStorage.setItem('smarte_access_token', data.access_token)
    localStorage.setItem('smarte_refresh_token', data.refresh_token)
    if (data.user?.organization_id) {
      localStorage.setItem('smarte_org_id', String(data.user.organization_id))
      setActiveOrgId(data.user.organization_id)
    }
    setUser(data.user)
    const orgs = await api.getMyOrgs().catch(() => [])
    setOrganizations(orgs)
    return data.user
  }

  const register = async (payload) => {
    const data = await api.register(payload)
    localStorage.setItem('smarte_access_token', data.access_token)
    localStorage.setItem('smarte_refresh_token', data.refresh_token)
    if (data.user?.organization_id) {
      localStorage.setItem('smarte_org_id', String(data.user.organization_id))
      setActiveOrgId(data.user.organization_id)
    }
    setUser(data.user)
    const orgs = await api.getMyOrgs().catch(() => [])
    setOrganizations(orgs)
    return data.user
  }

  const logout = async () => {
    try {
      await api.logout()
    } catch {
      // Ignore logout network error
    }
    localStorage.removeItem('smarte_access_token')
    localStorage.removeItem('smarte_refresh_token')
    localStorage.removeItem('smarte_org_id')
    setUser(null)
    setOrganizations([])
    setActiveOrgId(null)
  }

  const switchOrganization = (orgId) => {
    localStorage.setItem('smarte_org_id', String(orgId))
    setActiveOrgId(Number(orgId))
    window.location.reload()
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        setUser,
        organizations,
        activeOrgId,
        loading,
        login,
        register,
        logout,
        switchOrganization,
        refreshUser: loadSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
