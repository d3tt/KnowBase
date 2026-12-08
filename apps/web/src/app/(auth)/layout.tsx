import { BookOpenText } from "lucide-react";
import Link from "next/link";

export default function AuthLayout({ children }: LayoutProps<"/">) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-8 bg-muted/40 px-4 py-12">
      <header>
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold">
          <BookOpenText className="size-5" aria-hidden />
          KnowBase
        </Link>
      </header>
      <main className="w-full max-w-sm">{children}</main>
    </div>
  );
}
