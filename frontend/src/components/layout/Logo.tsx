import flamingo from '../../assets/flamingo.png'

export default function Logo({ className = 'w-10 h-10' }: { className?: string }) {
  return <img src={flamingo} alt="" className={`${className} rounded-full bg-white border-2 border-[var(--accent)] shrink-0`} />
}
