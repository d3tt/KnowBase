import { AppGate } from "@/components/app/app-gate";

export default function AppLayout({ children }: LayoutProps<"/">) {
  return <AppGate>{children}</AppGate>;
}
