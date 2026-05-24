export function Button({
  children,
  variant = 'primary',
  className = '',
  disabled,
  onClick,
}: {
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'ghost';
  className?: string;
  disabled?: boolean;
  onClick?: () => void;
}) {
  const base = 'inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed';
  const styles = {
    primary: 'bg-primary-500 text-white hover:bg-primary-400',
    secondary: 'bg-surface-700 text-gray-200 hover:bg-surface-600 border border-surface-600',
    ghost: 'text-gray-400 hover:text-gray-200 hover:bg-surface-800',
  };
  return (
    <button className={`${base} ${styles[variant]} ${className}`} disabled={disabled} onClick={onClick}>
      {children}
    </button>
  );
}
