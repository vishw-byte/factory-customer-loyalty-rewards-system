import React from 'react';

export interface Column<T> {
  key: string;
  header: string;
  render?: (item: T) => React.ReactNode;
  className?: string;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  data: T[];
  isLoading?: boolean;
  emptyMessage?: string;
  onRowClick?: (item: T) => void;
  className?: string;
}

export function DataTable<T extends { id?: string | number }>({
  columns,
  data,
  isLoading = false,
  emptyMessage = 'No records found.',
  onRowClick,
  className = '',
}: DataTableProps<T>) {
  if (isLoading) {
    return (
      <div className="w-full bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <div className="p-8 space-y-4">
          <div className="h-4 bg-slate-800 rounded w-1/4 animate-pulse"></div>
          <div className="h-10 bg-slate-800/60 rounded animate-pulse"></div>
          <div className="h-10 bg-slate-800/40 rounded animate-pulse"></div>
          <div className="h-10 bg-slate-800/20 rounded animate-pulse"></div>
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="w-full bg-slate-900 border border-slate-800 rounded-xl p-12 text-center shadow-sm">
        <p className="text-sm text-slate-400">{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div
      className={`w-full overflow-x-auto bg-slate-900 border border-slate-800 rounded-xl shadow-sm ${className}`}
    >
      <table className="w-full text-left text-sm text-slate-200">
        <thead className="bg-slate-950/80 text-xs uppercase font-semibold text-slate-400 border-b border-slate-800 tracking-wider">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={`py-3.5 px-4 ${col.className || ''}`}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/80 font-normal">
          {data.map((item, index) => {
            const rowKey = item.id ? String(item.id) : String(index);
            return (
              <tr
                key={rowKey}
                onClick={() => onRowClick && onRowClick(item)}
                className={`transition-colors ${
                  onRowClick
                    ? 'cursor-pointer hover:bg-slate-800/60'
                    : 'hover:bg-slate-800/30'
                }`}
              >
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className={`py-3.5 px-4 ${col.className || ''}`}
                  >
                    {col.render
                      ? col.render(item)
                      : String(
                          (item as Record<string, unknown>)[col.key] ?? '—'
                        )}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
