import React from 'react';

interface CardProps {
  children: React.ReactNode;
  className?: string;
}

export const Card: React.FC<CardProps> = ({ children, className = '' }) => {
  return (
    <div className={`bg-slate-800 border border-slate-700/60 rounded-xl p-5 shadow-sm ${className}`}>
      {children}
    </div>
  );
};
