"use client";
import { Tr } from "@/components/tr";
import { useState } from "react";
import { useResource } from "@/components/portal-ui";
import { Button } from "@/components/ui/button";

export function useAdminCollection<T>(base: string, initialSort = "created_at") {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState(initialSort);
  const [offset, setOffset] = useState(0);
  const limit = 20;
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
    sort_by: sort,
    q: query,
  });
  if (status) params.set("status_filter", status);
  const resource = useResource<T[]>(`${base}?${params}`);
  return {
    ...resource,
    controls: {
      query,
      status,
      sort,
      offset,
      limit,
      count: resource.data?.length ?? 0,
      setQuery: (value: string) => {
        setQuery(value);
        setOffset(0);
      },
      setStatus: (value: string) => {
        setStatus(value);
        setOffset(0);
      },
      setSort: (value: string) => {
        setSort(value);
        setOffset(0);
      },
      setOffset,
    },
  };
}

export function CollectionControls({
  controls,
  statuses = [],
  sorts = ["created_at", "name"],
  id = "collection",
}: {
  controls: ReturnType<typeof useAdminCollection>["controls"];
  statuses?: string[];
  sorts?: string[];
  id?: string;
}) {
  return (
    <section className="panel">
      <div className="portal-form">
        <div className="field">
          <label htmlFor={id + "_search"}>
            <Tr>Search</Tr>
          </label>
          <input
            id={id + "_search"}
            value={controls.query}
            onChange={(event) => controls.setQuery(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor={id + "_sort"}>
            <Tr>Sort by</Tr>
          </label>
          <select
            id={id + "_sort"}
            value={controls.sort}
            onChange={(event) => controls.setSort(event.target.value)}
          >
            {sorts.map((value) => (
              <option key={value} value={value}>
                {value.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </div>
        {statuses.length > 0 && (
          <div className="field">
            <label htmlFor={id + "_status"}>
              <Tr>Status</Tr>
            </label>
            <select
              id={id + "_status"}
              value={controls.status}
              onChange={(event) => controls.setStatus(event.target.value)}
            >
              <option value="">
                <Tr>All</Tr>
              </option>
              {statuses.map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </div>
        )}
      </div>
      <div className="form-links">
        <Button
          variant="outline"
          disabled={controls.offset === 0}
          onClick={() => controls.setOffset(Math.max(0, controls.offset - controls.limit))}
        >
          <Tr>Previous</Tr>
        </Button>
        <span>
          <Tr>Page</Tr> {Math.floor(controls.offset / controls.limit) + 1}
        </span>
        <Button
          variant="outline"
          disabled={controls.count < controls.limit}
          onClick={() => controls.setOffset(controls.offset + controls.limit)}
        >
          <Tr>Next</Tr>
        </Button>
      </div>
    </section>
  );
}
