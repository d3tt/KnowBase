"use client";

import { LogOut, Menu } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import { useAuth } from "@/components/auth/auth-provider";
import { Logo } from "@/components/brand/logo";
import { NAV_ITEMS } from "@/components/app/nav";
import { useOrg } from "@/components/app/org-provider";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { cn } from "@/lib/utils";

const ROLE_LABEL: Record<string, string> = { owner: "Pemilik", admin: "Admin", member: "Anggota" };

function initials(name: string | null, email: string | null): string {
  const source = name || email || "?";
  return source
    .split(/[\s@.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");
}

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Navigasi utama" className="flex flex-col gap-1">
      {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
        const active = pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              "relative flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-ink-muted transition-colors hover:bg-ink-accent hover:text-ink-foreground focus-visible:ring-2 focus-visible:ring-mark focus-visible:outline-none",
              active &&
                "bg-ink-accent text-ink-foreground before:absolute before:inset-y-1.5 before:left-0 before:w-1 before:rounded-full before:bg-mark",
            )}
          >
            <Icon className="size-4" aria-hidden />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

function Brand() {
  const { org } = useOrg();
  return (
    <div className="flex flex-col gap-3 px-3">
      <Link
        href="/dashboard"
        className="self-start rounded-md focus-visible:ring-2 focus-visible:ring-mark focus-visible:outline-none"
      >
        <Logo />
      </Link>
      <div className="rounded-md border border-white/10 px-3 py-2">
        <p className="text-[11px] text-ink-muted">Organisasi</p>
        <p className="truncate text-sm font-semibold" title={org.name}>
          {org.name}
        </p>
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { me, org, setOrgId } = useOrg();
  const { signOut } = useAuth();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  async function handleSignOut() {
    await signOut();
    router.replace("/login");
  }

  return (
    <div className="flex min-h-svh w-full">
      <aside
        aria-label="Navigasi samping"
        className="sticky top-0 hidden h-svh w-64 shrink-0 flex-col gap-8 bg-ink py-6 text-ink-foreground [--logo-line:var(--ink)] md:flex"
      >
        <Brand />
        <div className="px-2">
          <NavLinks />
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-2 border-b bg-background/85 px-4 backdrop-blur md:px-8">
          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon" className="md:hidden" aria-label="Buka menu">
                <Menu />
              </Button>
            </SheetTrigger>
            <SheetContent
              side="left"
              className="w-72 gap-8 border-0 bg-ink py-6 text-ink-foreground [--logo-line:var(--ink)]"
            >
              <SheetTitle className="sr-only">Menu</SheetTitle>
              <Brand />
              <div className="px-2">
                <NavLinks onNavigate={() => setMobileOpen(false)} />
              </div>
            </SheetContent>
          </Sheet>
          <div className="flex-1" />
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="h-9 gap-2 px-2">
                <Avatar className="size-7" aria-hidden>
                  <AvatarFallback className="bg-primary text-xs font-semibold text-primary-foreground">
                    {initials(me.user.full_name, me.user.email)}
                  </AvatarFallback>
                </Avatar>
                <span className="sr-only max-w-40 truncate text-sm sm:not-sr-only">
                  {me.user.full_name ?? me.user.email}
                </span>
                <span className="sr-only">, menu akun</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel className="flex flex-col gap-0.5">
                <span className="truncate">{me.user.full_name ?? "Akun"}</span>
                <span className="truncate text-xs font-normal text-muted-foreground">
                  {me.user.email}
                </span>
                <span className="text-xs font-normal text-muted-foreground">
                  {ROLE_LABEL[org.role] ?? org.role} · {org.name}
                </span>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              {me.organizations.length > 1 ? (
                <>
                  <DropdownMenuLabel className="text-xs font-normal text-muted-foreground">
                    Ganti organisasi
                  </DropdownMenuLabel>
                  <DropdownMenuRadioGroup
                    value={org.id}
                    onValueChange={(id) => {
                      setOrgId(id);
                      router.push("/dashboard");
                    }}
                  >
                    {me.organizations.map((o) => (
                      <DropdownMenuRadioItem key={o.id} value={o.id}>
                        <span className="truncate">{o.name}</span>
                      </DropdownMenuRadioItem>
                    ))}
                  </DropdownMenuRadioGroup>
                  <DropdownMenuSeparator />
                </>
              ) : null}
              <DropdownMenuItem onSelect={handleSignOut}>
                <LogOut aria-hidden />
                Keluar
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </header>
        <main className="flex-1 px-4 py-6 md:px-8">{children}</main>
      </div>
    </div>
  );
}
