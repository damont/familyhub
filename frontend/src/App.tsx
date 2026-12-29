import { useEffect } from 'react'
import { useAuth } from './context/AuthContext'
import { matchPath, useRouter } from './hooks/useRouter'
import ForgotPassword from './components/auth/ForgotPassword'
import Login from './components/auth/Login'
import Register from './components/auth/Register'
import ResetPassword from './components/auth/ResetPassword'
import AddRecipe from './components/import/AddRecipe'
import ImportList from './components/import/ImportList'
import Calendar from './components/calendar/Calendar'
import Camps from './components/camps/Camps'
import Family from './components/family/Family'
import AppLayout, { MORE } from './components/layout/AppLayout'
import Meals from './components/meals/Meals'
import TodayPage from './components/today/TodayPage'
import Trips from './components/trips/Trips'
import Profile from './components/profile/Profile'
import RecipeDetail from './components/recipes/RecipeDetail'
import RecipeForm from './components/recipes/RecipeForm'
import RecipeList from './components/recipes/RecipeList'

const PUBLIC_PATHS = ['/', '/login', '/register', '/forgot-password']

export default function App() {
  const { user, isLoading } = useAuth()
  const { path, search, navigate } = useRouter()

  const resetToken = matchPath('/reset-password/:token', path)?.token ?? null

  // The URL is the source of truth: derive the screen from the path.
  const detail = matchPath('/recipes/:id', path)
  const edit = matchPath('/recipes/:id/edit', path)
  const knownSignedIn =
    ['/today', '/calendar', '/camps', '/meals', '/trips', '/family', '/more', '/recipes', '/recipes/new', '/add', '/imports'].includes(path) || detail || edit

  useEffect(() => {
    if (isLoading) return
    if (user && !knownSignedIn) navigate('/today', true)
    if (!user && !resetToken && !PUBLIC_PATHS.includes(path)) navigate('/login', true)
  }, [isLoading, user, knownSignedIn, resetToken, path, navigate])

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg-main)]">
        <p className="text-[var(--text-secondary)]">Loading…</p>
      </div>
    )
  }

  if (!user) {
    if (resetToken) return <ResetPassword token={resetToken} />
    if (path === '/forgot-password') return <ForgotPassword />
    if (path === '/register') return <Register />
    return <Login />
  }

  let screen
  if (path === '/recipes/new') screen = <RecipeForm navigate={navigate} />
  else if (edit) screen = <RecipeForm id={edit.id} navigate={navigate} />
  else if (detail) screen = <RecipeDetail id={detail.id} navigate={navigate} />
  else if (path === '/add') screen = <AddRecipe navigate={navigate} />
  else if (path === '/imports') screen = <ImportList navigate={navigate} />
  else if (path === '/family') screen = <div className="space-y-5 max-w-2xl mx-auto"><h1 className="text-3xl font-extrabold">Family</h1><Family /><Profile /></div>
  else if (path === '/calendar') screen = <Calendar />
  else if (path === '/camps') screen = <Camps navigate={navigate} />
  else if (path === '/meals') screen = <Meals navigate={navigate} />
  else if (path === '/trips') screen = <Trips />
  else if (path === '/more') screen = (
    <div className="space-y-3">
      {MORE.map(m => (
        <a key={m.href} href={m.href} onClick={e => { e.preventDefault(); navigate(m.href) }} className="flex items-center min-h-[56px] px-4 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-color)] font-bold">{m.label}</a>
      ))}
    </div>
  )
  else if (path === '/today') screen = <TodayPage navigate={navigate} />
  else screen = <RecipeList search={search} navigate={navigate} />

  return (
    <AppLayout path={path} navigate={navigate}>
      {screen}
    </AppLayout>
  )
}
