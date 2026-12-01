"use client";
import { ReactNode, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, Search } from "lucide-react";
import { useT } from "@/components/tr";

export type Column<T> = {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  /** Enables sorting on this column. */
  sort?: (row: T) => string | number;
  align?: "end";
};

type Props<T> = {
  title: string;
  rows: T[] | null;
  columns: Column<T>[];
  rowKey: (row: T) => string;
  /** Text the filter box matches against. */
  search?: (row: T) => string;
  empty: string;
  toolbar?: ReactNode;
};

/** Console-style resource list: filter, sortable headers, item count. */
export function ResourceTable<T>({ title, rows, columns, rowKey, search, empty, toolbar }: Props<T>) {
  const tr = useT();
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: string; descending: boolean } | null>(null);
  const visible = useMemo(() => {
    let list = Array.isArray(rows) ? rows : [];
    const needle = query.trim().toLowerCase();
    if (needle && search) list = list.filter((row) => search(row).toLowerCase().includes(needle));
    const column = columns.find((item) => item.key === sort?.key);
    if (column?.sort) {
      const value = column.sort;
      list = [...list].sort((a, b) => {
        const order = value(a) < value(b) ? -1 : value(a) > value(b) ? 1 : 0;
        return sort!.descending ? -order : order;
      });
    }
    return list;
  }, [rows, query, search, columns, sort]);

  return (
    <section className="rt-panel" aria-label={tr(title)}>
      <div className="rt-toolbar">
        <h2>{tr(title)}</h2>
        {search && (
          <label className="rt-filter">
            <Search size={15} aria-hidden />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={tr("Filter")}
              aria-label={tr("Filter")}
            />
          </label>
        )}
        {toolbar}
      </div>
      <div className="rt-scroll">
        <table className="rt">
          <thead>
            <tr>
              {columns.map((column) => {
                const active = sort?.key === column.key;
                return (
                  <th
                    key={column.key}
                    scope="col"
                    className={column.align === "end" ? "rt-end" : undefined}
                    aria-sort={active ? (sort!.descending ? "descending" : "ascending") : undefined}
                  >
                    {column.sort ? (
                      <button
                        type="button"
                        onClick={() =>
                          setSort({ key: column.key, descending: active ? !sort!.descending : false })
                        }
                      >
                        {tr(column.header)}
                        {active && (sort!.descending ? <ArrowDown size={13} /> : <ArrowUp size={13} />)}
                      </button>
                    ) : (
                      tr(column.header)
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {rows === null ? (
              <tr>
                <td colSpan={columns.length} className="rt-empty">
                  {tr("Loading…")}
                </td>
              </tr>
            ) : visible.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="rt-empty">
                  {tr(query ? "No rows match the filter." : empty)}
                </td>
              </tr>
            ) : (
              visible.map((row) => (
                <tr key={rowKey(row)}>
                  {columns.map((column) => (
                    <td key={column.key} className={column.align === "end" ? "rt-end" : undefined}>
                      {column.render(row)}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      {rows !== null && (
        <p className="rt-count">
          {visible.length} / {rows.length} {tr("items")}
        </p>
      )}
    </section>
  );
}
