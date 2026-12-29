import { GoogleLogin } from '@react-oauth/google'
import { useAuth } from '../../context/AuthContext'

export const googleEnabled = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID)

interface Props {
  onError: (message: string) => void
}

export default function GoogleButton({ onError }: Props) {
  const { loginWithGoogle } = useAuth()
  if (!googleEnabled) return null
  return (
    <div className="flex justify-center">
      <GoogleLogin
        theme="outline"
        onSuccess={async res => {
          try {
            if (!res.credential) throw new Error('No credential')
            await loginWithGoogle(res.credential)
          } catch {
            onError('Google sign-in failed. Try again, or use your email.')
          }
        }}
        onError={() => onError('Google sign-in failed. Try again, or use your email.')}
      />
    </div>
  )
}
