import type { Metadata } from "next";

import { RedirectIfSignedIn } from "@/components/auth/redirect-if-signed-in";
import { SignupForm } from "@/components/auth/signup-form";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = { title: "Daftar" };

export default function SignupPage() {
  return (
    <Card className="border-0 bg-transparent py-0 shadow-none">
      <RedirectIfSignedIn />
      <CardHeader className="px-0">
        <CardTitle className="text-2xl font-bold tracking-tight">
          <h1>Buat akun KnowBase</h1>
        </CardTitle>
        <CardDescription>
          Workspace organisasi Anda dibuat otomatis setelah mendaftar.
        </CardDescription>
      </CardHeader>
      <CardContent className="px-0">
        <SignupForm />
      </CardContent>
    </Card>
  );
}
