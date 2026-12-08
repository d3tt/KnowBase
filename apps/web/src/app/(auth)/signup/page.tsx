import type { Metadata } from "next";

import { RedirectIfSignedIn } from "@/components/auth/redirect-if-signed-in";
import { SignupForm } from "@/components/auth/signup-form";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = { title: "Daftar" };

export default function SignupPage() {
  return (
    <Card>
      <RedirectIfSignedIn />
      <CardHeader>
        <CardTitle className="text-xl">
          <h1>Buat akun KnowBase</h1>
        </CardTitle>
        <CardDescription>
          Workspace organisasi Anda dibuat otomatis setelah mendaftar.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <SignupForm />
      </CardContent>
    </Card>
  );
}
