export function Card({
  children,
  className = '',
  hoverable = false,
}: {
  children: React.ReactNode;
  className?: string;
  hoverable?: boolean;
}) {
  const h = hoverable ? 'hover:border-primary-400/50 transition-colors cursor-pointer' : '';
  return (
    <div className={`rounded-xl border border-surface-700 bg-surface-800 p-5 ${h} ${className}`}>
      {children}
    </div>
  );
}
