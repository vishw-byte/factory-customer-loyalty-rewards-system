import React from 'react';

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  disabled,
  className = '',
  ...props
}) => {
  const baseClasses =
    'inline-flex items-center justify-center font-medium rounded-lg transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-slate-900 disabled:opacity-50 disabled:cursor-not-allowed select-none';

  const sizes = {
    sm: 'px-2.5 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-base',
  };

  const variants = {
    primary:
      'bg-blue-600 text-white hover:bg-blue-500 focus:ring-blue-500 shadow-sm shadow-blue-500/20',
    secondary:
      'bg-slate-800 text-slate-100 hover:bg-slate-700 border border-slate-700/80 focus:ring-slate-500',
    outline:
      'border border-slate-700 text-slate-300 hover:text-white hover:bg-slate-800 focus:ring-slate-500',
    danger:
      'bg-red-600 text-white hover:bg-red-500 focus:ring-red-500 shadow-sm shadow-red-500/20',
    ghost:
      'text-slate-400 hover:text-slate-100 hover:bg-slate-800 focus:ring-slate-500',
  };

  return (
    <button
      className={`${baseClasses} ${sizes[size]} ${variants[variant]} ${className}`}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <span className="inline-flex items-center gap-2">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
          <span>{children}</span>
        </span>
      ) : (
        children
      )}
    </button>
  );
};
