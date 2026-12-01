"use client";
import { createContext, useContext } from "react";
import type { User } from "@/lib/types";

export const PortalUserContext = createContext<User | null>(null);
export function usePortalUser() {
  return useContext(PortalUserContext);
}
