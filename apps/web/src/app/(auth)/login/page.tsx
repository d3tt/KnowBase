import type { Metadata } from "next";

import { LoginForm } from "@/components/auth/login-form";
import { RedirectIfSignedIn } from "@/components/auth/redirect-if-signed-in";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = { title: "Masuk" };

export default function LoginPage() {
  return (
    <Card>
      <RedirectIfSignedIn />
      <CardHeader>
        <CardTitle className="text-xl">
          <h1>Masuk ke KnowBase</h1>
        </CardTitle>
        <CardDescription>Gunakan email dan password akun Anda.</CardDescription>
      </CardHeader>
      <CardContent>
        <LoginForm />
      </CardContent>
    </Card>
  );
}
