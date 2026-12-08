"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { CircleAlert, LoaderCircle, MailCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { FormField } from "@/components/auth/form-field";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { authErrorMessage } from "@/lib/auth-errors";
import { safeNextPath, signupSchema, type SignupValues } from "@/lib/auth-schemas";
import { getSupabase } from "@/lib/supabase";

export function SignupForm() {
  const router = useRouter();
  const [formError, setFormError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SignupValues>({ resolver: zodResolver(signupSchema) });

  async function onSubmit(values: SignupValues) {
    setFormError(null);
    const supabase = getSupabase();
    if (!supabase) {
      setFormError("Pendaftaran belum dikonfigurasi (NEXT_PUBLIC_SUPABASE_* kosong).");
      return;
    }
    const { data, error } = await supabase.auth.signUp({
      email: values.email,
      password: values.password,
      options: {
        data: { full_name: values.fullName },
        emailRedirectTo: `${window.location.origin}/auth/callback`,
      },
    });
    if (error) {
      setFormError(authErrorMessage(error));
      return;
    }
    if (data.session) {
      router.replace(safeNextPath(new URLSearchParams(window.location.search).get("next")));
    } else {
      setSentTo(values.email);
    }
  }

  if (sentTo) {
    return (
      <Alert>
        <MailCheck aria-hidden />
        <AlertTitle>Cek email Anda</AlertTitle>
        <AlertDescription>
          Kami mengirim tautan konfirmasi ke <strong>{sentTo}</strong>. Klik tautan itu untuk
          mengaktifkan akun, lalu masuk.
        </AlertDescription>
      </Alert>
    );
  }

  const field = (name: keyof SignupValues) => ({
    "aria-invalid": Boolean(errors[name]),
    "aria-describedby": errors[name] ? `${name}-error` : undefined,
  });

  return (
    <form
      method="post"
      onSubmit={handleSubmit(onSubmit)}
      noValidate
      className="flex flex-col gap-4"
    >
      {formError ? (
        <Alert variant="destructive">
          <CircleAlert aria-hidden />
          <AlertDescription>{formError}</AlertDescription>
        </Alert>
      ) : null}
      <FormField id="fullName" label="Nama lengkap" error={errors.fullName}>
        <Input id="fullName" autoComplete="name" {...field("fullName")} {...register("fullName")} />
      </FormField>
      <FormField id="email" label="Email kerja" error={errors.email}>
        <Input
          id="email"
          type="email"
          autoComplete="email"
          {...field("email")}
          {...register("email")}
        />
      </FormField>
      <FormField id="password" label="Password" error={errors.password}>
        <Input
          id="password"
          type="password"
          autoComplete="new-password"
          {...field("password")}
          {...register("password")}
        />
      </FormField>
      <FormField id="confirmPassword" label="Ulangi password" error={errors.confirmPassword}>
        <Input
          id="confirmPassword"
          type="password"
          autoComplete="new-password"
          {...field("confirmPassword")}
          {...register("confirmPassword")}
        />
      </FormField>
      <Button type="submit" disabled={isSubmitting}>
        {isSubmitting ? <LoaderCircle className="animate-spin" aria-hidden /> : null}
        Buat akun
      </Button>
      <p className="text-center text-sm text-muted-foreground">
        Sudah punya akun?{" "}
        <Link href="/login" className="font-medium text-foreground underline underline-offset-4">
          Masuk
        </Link>
      </p>
    </form>
  );
}
