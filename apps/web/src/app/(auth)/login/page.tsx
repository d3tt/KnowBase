import type { Metadata } from "next";

import { LoginForm } from "@/components/auth/login-form";
import { RedirectIfSignedIn } from "@/components/auth/redirect-if-signed-in";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = { title: "Masuk" };

export default function LoginPage() {
  return (
    <Card className="border-0 bg-transparent py-0 shadow-none">
      <RedirectIfSignedIn />
      <CardHeader className="px-0">
        <CardTitle className="text-2xl font-bold tracking-tight">
          <h1>Masuk ke KnowBase</h1>
        </CardTitle>
        <CardDescription>Gunakan email dan password akun Anda.</CardDescription>
      </CardHeader>
      <CardContent className="px-0">
        <LoginForm />
      </CardContent>
    </Card>
  );
}
