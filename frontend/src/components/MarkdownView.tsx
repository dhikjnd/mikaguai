import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

export default function MarkdownView({ content, streaming = false }: { content: string; streaming?: boolean }) {
  return (
    <div className="markdown-body text-sm text-gray-800">
      {content && <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>}
      {streaming && (
        <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse rounded-sm bg-brand align-middle" />
      )}
    </div>
  )
}
