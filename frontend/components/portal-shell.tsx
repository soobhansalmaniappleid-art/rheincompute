"use client";
import { Tr, useT } from "@/components/tr";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, post } from "@/lib/api";
import { useLanguage } from "@/lib/i18n";
import { portalText } from "@/lib/portal-translations";
import type { User } from "@/lib/types";
import { EmailVerification } from "@/components/email-verification";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Boxes,
  BrainCircuit,
  Building2,
  Cpu,
  Gauge,
  Inbox,
  KeyRound,
  LayoutDashboard,
  LifeBuoy,
  type LucideIcon,
  MessageSquare,
  Network,
  Package,
  Receipt,
  Rocket,
  Server,
  Settings,
  Sparkles,
  Users,
  Wallet,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { PortalUserContext } from "@/lib/portal-session";

type NavLink = [href: string, label: string, icon: LucideIcon];
type NavGroup = [label: string, links: NavLink[]];

const customerNav: NavGroup[] = [
  [
    "Monitor",
    [
      ["/dashboard", "Overview", LayoutDashboard],
      ["/dashboard/command-center", "Command Center", Activity],
    ],
  ],
  [
    "Compute",
    [
      ["/dashboard/compute", "GPU instances", Server],
      ["/dashboard/compute/ssh-keys", "SSH keys", KeyRound],
      ["/dashboard/infrastructure", "Infrastructure", Boxes],
      ["/dashboard/infrastructure/nodes", "Nodes", Cpu],
    ],
  ],
  [
    "AI",
    [
      ["/dashboard/ai", "AI API", Sparkles],
      ["/dashboard/models", "Models", BrainCircuit],
      ["/dashboard/playground", "Playground", MessageSquare],
      ["/dashboard/api-keys", "API keys", KeyRound],
      ["/dashboard/usage", "Usage", BarChart3],
    ],
  ],
  [
    "Billing",
    [
      ["/dashboard/credits", "Credits", Wallet],
      ["/dashboard/billing", "Invoices", Receipt],
    ],
  ],
  [
    "Account",
    [
      ["/dashboard/support", "Support", LifeBuoy],
      ["/dashboard/settings", "Settings", Settings],
    ],
  ],
];
const adminNav: NavGroup[] = [
  [
    "Monitor",
    [
      ["/admin", "Overview", LayoutDashboard],
      ["/admin/command-center", "Command Center", Activity],
      ["/admin/monitoring", "Monitoring", Gauge],
      ["/admin/incidents", "Incidents", AlertTriangle],
    ],
  ],
  [
    "Customers",
    [
      ["/admin/customers", "Customers", Users],
      ["/admin/leads", "Leads", Inbox],
      ["/admin/support", "Support", LifeBuoy],
    ],
  ],
  [
    "Compute",
    [
      ["/admin/compute", "Self-service compute", Server],
      ["/admin/infrastructure/nodes", "Nodes", Cpu],
      ["/admin/nodes", "GPU nodes", Network],
      ["/admin/deployments", "Deployments", Rocket],
    ],
  ],
  [
    "Supply and finance",
    [
      ["/admin/providers", "Providers", Building2],
      ["/admin/ai", "Hosted AI API", Sparkles],
      ["/admin/service-packages", "Service packages", Package],
      ["/admin/billing", "Billing", Receipt],
    ],
  ],
  ["System", [["/admin/settings", "Settings", Settings]]],
];

/** The link whose path is the longest prefix of the current route is active. */
function activeHref(groups: NavGroup[], pathname: string) {
  return groups
    .flatMap(([, links]) => links.map(([href]) => href))
    .filter((href) => pathname === href || pathname.startsWith(`${href}/`))
    .sort((a, b) => b.length - a.length)[0];
}

export function PortalShell({ children, admin }: { children: React.ReactNode; admin: boolean }) {
  const tr = useT();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { language } = useLanguage();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [logoutError, setLogoutError] = useState("");
  useEffect(() => {
    api<User>("/auth/me")
      .then((data) => {
        if (admin && !data.is_admin) router.replace("/dashboard");
        else setUser(data);
      })
      .catch(() => router.replace("/login"))
      .finally(() => setLoading(false));
  }, [admin, router, pathname]);
  async function logout() {
    setLogoutError("");
    try {
      await post("/auth/logout", {});
      queryClient.clear();
      setUser(null);
      router.replace("/login");
      router.refresh();
    } catch (cause) {
      setLogoutError(cause instanceof Error ? cause.message : tr("Sign out failed"));
    }
  }
  if (loading || !user || (admin && !user.is_admin))
    return <div className="loading">{portalText(language, "Loading your workspace…")}</div>;
  const nav = admin ? adminNav : customerNav;
  const active = activeHref(nav, pathname);
  return (
    <div className={`portal${admin && user.system_role === "operator" ? " readonly" : ""}`}>
      <aside className="portal-sidebar">
        <Link href={admin ? "/admin" : "/dashboard"} className="wordmark">
          <Tr>RHEIN</Tr>
          <span>
            <Tr>COMPUTE</Tr>
          </span>
        </Link>
        <nav aria-label={admin ? tr("Admin navigation") : tr("Customer navigation")}>
          {nav.map(([group, links]) => (
            <div className="nav-group" key={group}>
              <div className="sidebar-label">{portalText(language, group)}</div>
              {links.map(([href, label, Icon]) => (
                <Link
                  className={href === active ? "active" : ""}
                  aria-current={href === active ? "page" : undefined}
                  href={href}
                  key={href}
                >
                  <Icon size={17} aria-hidden />
                  {portalText(language, label)}
                </Link>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <button onClick={logout}>{portalText(language, "Sign out")} ↗</button>
        </div>
      </aside>
      <main className="portal-main">
        <div className="portal-top">
          <span>{portalText(language, admin ? "OPERATIONS / INTERNAL" : "YOUR INFRASTRUCTURE")}</span>
          <strong>
            {user.full_name} · {user.email}
          </strong>
        </div>
        {admin && user.system_role === "operator" && (
          <p className="form-message" role="status">
            <Tr>Operator access is read only. Ask an administrator to make infrastructure changes.</Tr>
          </p>
        )}
        {!admin && user.email_verified === false && (
          <EmailVerification
            email={user.email}
            onVerified={() => setUser({ ...user, email_verified: true })}
          />
        )}
        {logoutError && (
          <p className="form-message form-error" role="alert">
            {logoutError}
          </p>
        )}
        {!admin && user.organizations.some((org) => org.status && org.status !== "active") && (
          <p className="form-message" role="status">
            {language === "de" ? (
              <Tr>
                {
                  "Einige Organisationen sind gesperrt. Neue API-Schlüssel sind blockiert; Abrechnung und Support bleiben erreichbar."
                }
              </Tr>
            ) : (
              <Tr>
                {
                  "Some organizations are suspended. New API keys are blocked; billing and support remain accessible."
                }
              </Tr>
            )}
          </p>
        )}
        <PortalUserContext.Provider value={user}>{children}</PortalUserContext.Provider>
      </main>
    </div>
  );
}
