import {
  FileText,
  FolderOpen,
  LayoutDashboard,
  MessageSquare,
  Users,
  type LucideIcon,
} from "lucide-react";

export type NavItem = { href: string; label: string; icon: LucideIcon };

export const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/documents", label: "Dokumen", icon: FileText },
  { href: "/collections", label: "Koleksi", icon: FolderOpen },
  { href: "/team", label: "Tim", icon: Users },
];
