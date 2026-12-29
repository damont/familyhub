import { useLoad } from '../../hooks/useLoad'
import { shortDate } from '../../lib/dates'
import { Dialog, ErrorText } from '../layout/ui'

export default function WeekPage({ start, onClose }: { start: string; onClose: () => void }) {
  const { data, error } = useLoad<{ html: string }>(`/api/weeks/${start}T00:00:00/page`)
  return (
    <Dialog title={`Week of ${shortDate(start)}`} onClose={onClose}>
      <ErrorText message={error} />
      {data && (
        // No allow-same-origin: the page is agent-written, so it can't reach this app or its sign-in token.
        <iframe title="Week page" srcDoc={data.html} sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox" className="w-full h-[70vh] border-0 bg-white" />
      )}
    </Dialog>
  )
}
