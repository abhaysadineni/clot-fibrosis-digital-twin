import ReactMarkdown from 'react-markdown';

interface Props {
  text: string;
}

export default function MechanismPanel({ text }: Props) {
  if (!text) return null;

  return (
    <div className="gradient-border p-6">
      <h3 className="text-sm font-semibold text-slate-300 mb-4 flex items-center gap-2">
        <svg width="16" height="16" fill="none" stroke="#a855f7" strokeWidth="2" viewBox="0 0 24 24">
          <path d="M12 2a10 10 0 1010 10A10 10 0 0012 2zm0 4v4l3 3"/>
        </svg>
        Mechanism Explanation
      </h3>
      <div className="mechanism-text prose prose-sm prose-invert max-w-none">
        <ReactMarkdown>{text}</ReactMarkdown>
      </div>
    </div>
  );
}
