const variants: Record<string, string> = {
  primary: 'bg-primary-500/10 text-primary-400',
  secondary: 'bg-surface-700 text-gray-300',
  success: 'bg-green-500/10 text-green-400',
  warning: 'bg-yellow-500/10 text-yellow-400',
  danger: 'bg-red-500/10 text-red-400',
  neutral: 'bg-surface-600/30 text-gray-400',
};

export function Badge({
  children,
  variant = 'secondary',
}: {
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'success' | 'warning' | 'danger' | 'neutral';
}) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${variants[variant] || variants.secondary}`}>
      {children}
    </span>
  );
}
