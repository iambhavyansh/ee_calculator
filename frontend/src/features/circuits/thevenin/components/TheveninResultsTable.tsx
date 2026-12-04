import React from "react";
import { TableWrapper } from "@/api/types";

interface TheveninResultsTableProps {
  tables: TableWrapper[];
}

export const TheveninResultsTable: React.FC<TheveninResultsTableProps> = ({ tables }) => {
  if (!tables || tables.length === 0) return null;

  return (
    <div className="space-y-4">
      {tables.map((table) => (
        <div key={table.id} className="rounded-md border overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-muted/40 border-b">
              <tr>
                {table.columns.map((col) => (
                  <th
                    key={col.key}
                    className="text-left px-3 py-2 font-medium text-muted-foreground whitespace-nowrap"
                  >
                    {col.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y">
              {table.rows.map((row, idx) => (
                <tr key={idx} className="hover:bg-muted/20">
                  {table.columns.map((col) => (
                    <td
                      key={col.key}
                      className="px-3 py-2 font-mono text-xs whitespace-nowrap"
                    >
                      {String(row[col.key] ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
};
