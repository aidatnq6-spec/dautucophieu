import type { ReactNode } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { AppNav } from "../../components/app-nav";
import { BackToTop, ToBottom } from "../../components/back-to-top";
import { Assistant } from "../../components/assistant";
import { PageJumps } from "../../components/page-jumps";
import { SearchBox, SearchButton } from "../../components/search-box";
import { TableLabels } from "../../components/table-labels";
import { ThemeToggle } from "../../components/theme-toggle";
import { UsageBeacon } from "../../components/usage-view";
import { sessionAuth } from "../../lib/server/firebase-admin";
import { SESSION_COOKIE, sessionConfig, verifyOwnerSession } from "../../lib/server/session";

export const dynamic = "force-dynamic";

export default async function PrivateLayout({ children }: { children: ReactNode }) {
  try {
    await verifyOwnerSession((await cookies()).get(SESSION_COOKIE)?.value, sessionAuth(), sessionConfig());
  } catch {
    redirect("/login");
  }
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">Quản lý<span> Gia Sản</span><small className="brand-sub">Cổ phiếu và toàn bộ tài sản</small></div>
        <SearchButton label="Tìm" />
        <AppNav />
        <ThemeToggle />
      </aside>
      <main className="content" id="main"><SearchBox /><PageJumps />{children}<TableLabels /><UsageBeacon /></main>
      <Assistant />
      <ToBottom />
      <BackToTop />
    </div>
  );
}
