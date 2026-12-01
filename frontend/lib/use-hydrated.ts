import { useEffect, useState } from "react";

/**
 * False until React has attached event handlers. Forms disable submission until then so a
 * fast click cannot fall back to a native GET submit that would put fields in the URL.
 */
export function useHydrated() {
  const [hydrated, setHydrated] = useState(false);
  useEffect(() => setHydrated(true), []);
  return hydrated;
}
