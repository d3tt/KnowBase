"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Check, Copy, LogOut, MailPlus, Pencil, UserMinus, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { canManage, useOrg } from "@/components/app/org-provider";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useInvitationMutations,
  useInvitations,
  useMemberMutations,
  useMembers,
  useRenameOrganization,
} from "@/hooks/use-manage";
import { ApiError } from "@/lib/api-client";
import { formatDateTime } from "@/lib/format";
import { inviteUrl } from "@/lib/invite";
import type { Member, Role } from "@/lib/types";

export const ROLE_LABEL: Record<Role, string> = {
  owner: "Pemilik",
  admin: "Admin",
  member: "Anggota",
};

const ROLE_HELP: Record<Role, string> = {
  owner: "Semua akses, termasuk mengatur peran.",
  admin: "Kelola dokumen, koleksi, dan undang anggota.",
  member: "Bertanya dan melihat dokumen.",
};

function message(error: unknown): string | null {
  if (!error) return null;
  return error instanceof ApiError ? error.message : "Terjadi kesalahan. Coba lagi.";
}

/** Boleh mengeluarkan anggota ini? (aturan yang sama ditegakkan di server) */
export function canRemove(actor: { role: Role; userId: string }, target: Member): boolean {
  if (actor.userId === target.user_id) return true;
  if (actor.role === "owner") return true;
  return actor.role === "admin" && target.role === "member";
}

function OrgNameCard() {
  const { org } = useOrg();
  const rename = useRenameOrganization(org.id);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(org.name);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    rename.mutate(name.trim(), { onSuccess: () => setEditing(false) });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Organisasi</CardTitle>
        <CardDescription>Nama workspace yang terlihat oleh semua anggota.</CardDescription>
      </CardHeader>
      <CardContent>
        {editing ? (
          <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
            <div className="flex min-w-60 flex-1 flex-col gap-2">
              <Label htmlFor="org-name">Nama organisasi</Label>
              <Input
                id="org-name"
                value={name}
                maxLength={120}
                onChange={(e) => setName(e.target.value)}
                autoFocus
              />
            </div>
            <Button type="submit" disabled={!name.trim() || rename.isPending}>
              Simpan
            </Button>
            <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
              Batal
            </Button>
            {rename.error ? (
              <p role="alert" className="w-full text-sm text-destructive">
                {message(rename.error)}
              </p>
            ) : null}
          </form>
        ) : (
          <div className="flex items-center justify-between gap-2">
            <p className="font-medium">{org.name}</p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setName(org.name);
                setEditing(true);
              }}
            >
              <Pencil aria-hidden />
              Ganti nama
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function InviteCard() {
  const { org } = useOrg();
  const { create, revoke } = useInvitationMutations(org.id);
  const invitations = useInvitations(org.id, true);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"admin" | "member">("member");
  const [link, setLink] = useState<{ url: string; email: string } | null>(null);
  const [copied, setCopied] = useState(false);

  function submit(event: FormEvent) {
    event.preventDefault();
    setLink(null);
    create.mutate(
      { email: email.trim(), role },
      {
        onSuccess: (inv) => {
          setLink({ url: inviteUrl(window.location.origin, inv.token), email: inv.email });
          setEmail("");
          setCopied(false);
        },
      },
    );
  }

  async function copy() {
    if (!link) return;
    await navigator.clipboard.writeText(link.url);
    setCopied(true);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Undang anggota</CardTitle>
        <CardDescription>
          Buat tautan undangan untuk email tertentu, lalu bagikan secara pribadi. Tautan berlaku 7
          hari dan hanya bisa dipakai oleh pemilik email tersebut.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
          <div className="flex min-w-60 flex-1 flex-col gap-2">
            <Label htmlFor="invite-email">Email</Label>
            <Input
              id="invite-email"
              type="email"
              value={email}
              placeholder="nama@perusahaan.com"
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label id="invite-role-label">Peran</Label>
            <Select value={role} onValueChange={(v) => setRole(v as "admin" | "member")}>
              <SelectTrigger className="w-36" aria-labelledby="invite-role-label">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="member">Anggota</SelectItem>
                {org.role === "owner" ? <SelectItem value="admin">Admin</SelectItem> : null}
              </SelectContent>
            </Select>
          </div>
          <Button type="submit" disabled={!email.trim() || create.isPending}>
            <MailPlus aria-hidden />
            Buat undangan
          </Button>
        </form>
        {create.error ? (
          <p role="alert" className="text-sm text-destructive">
            {message(create.error)}
          </p>
        ) : null}
        {link ? (
          <Alert>
            <Check aria-hidden />
            <AlertTitle>Undangan untuk {link.email} siap</AlertTitle>
            <AlertDescription>
              <span>Salin tautan ini sekarang. Demi keamanan, tautan tidak ditampilkan lagi.</span>
              <div className="mt-2 flex w-full gap-2">
                <Input
                  readOnly
                  value={link.url}
                  aria-label="Tautan undangan"
                  onFocus={(e) => e.currentTarget.select()}
                />
                <Button type="button" variant="outline" onClick={copy}>
                  {copied ? <Check aria-hidden /> : <Copy aria-hidden />}
                  {copied ? "Tersalin" : "Salin"}
                </Button>
              </div>
            </AlertDescription>
          </Alert>
        ) : null}

        <div className="flex flex-col gap-2">
          <h2 className="text-sm font-medium">Undangan tertunda</h2>
          {invitations.isPending ? (
            <Skeleton className="h-10" />
          ) : !invitations.data?.length ? (
            <p className="text-sm text-muted-foreground">Tidak ada undangan tertunda.</p>
          ) : (
            <ul className="divide-y rounded-md border">
              {invitations.data.map((inv) => (
                <li key={inv.id} className="flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
                  <span className="min-w-0 flex-1 truncate">{inv.email}</span>
                  <Badge variant="secondary">{ROLE_LABEL[inv.role]}</Badge>
                  <span className={inv.expired ? "text-destructive" : "text-muted-foreground"}>
                    {inv.expired ? "Kedaluwarsa" : `Berlaku s.d. ${formatDateTime(inv.expires_at)}`}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => revoke.mutate(inv.id)}
                    aria-label={`Batalkan undangan ${inv.email}`}
                  >
                    <X aria-hidden />
                    Batalkan
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

export function MembersView() {
  const { me, org, setOrgId } = useOrg();
  const router = useRouter();
  const queryClient = useQueryClient();
  const members = useMembers(org.id);
  const { changeRole, remove } = useMemberMutations(org.id);
  const [removing, setRemoving] = useState<Member | null>(null);
  const actor = { role: org.role, userId: me.user.id };
  const isOwner = org.role === "owner";
  const error = message(changeRole.error) ?? message(remove.error);

  function confirmRemove() {
    if (!removing) return;
    const self = removing.user_id === me.user.id;
    remove.mutate(removing.user_id, {
      onSuccess: () => {
        if (self) {
          const next = me.organizations.find((o) => o.id !== org.id);
          if (next) setOrgId(next.id);
          void queryClient.invalidateQueries({ queryKey: ["me"] });
          router.replace("/dashboard");
        }
      },
    });
  }

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-ink dark:text-foreground">Tim</h1>
        <p className="text-muted-foreground">Anggota organisasi, peran, dan undangan.</p>
      </div>

      {canManage(org.role) ? <OrgNameCard /> : null}
      {canManage(org.role) ? <InviteCard /> : null}

      <Card>
        <CardHeader>
          <CardTitle>Anggota</CardTitle>
          <CardDescription>
            {(Object.keys(ROLE_LABEL) as Role[])
              .map((r) => `${ROLE_LABEL[r]}: ${ROLE_HELP[r]}`)
              .join(" · ")}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {error ? (
            <Alert variant="destructive" role="alert">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}
          {members.isPending ? (
            <Skeleton className="h-24" />
          ) : members.isError ? (
            <p className="text-sm text-destructive">{message(members.error)}</p>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Nama</TableHead>
                    <TableHead>Peran</TableHead>
                    <TableHead className="hidden md:table-cell">Bergabung</TableHead>
                    <TableHead className="w-12">
                      <span className="sr-only">Aksi</span>
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {members.data.map((m) => {
                    const self = m.user_id === me.user.id;
                    const label = m.full_name ?? m.email ?? "Tanpa nama";
                    return (
                      <TableRow key={m.user_id}>
                        <TableCell>
                          <p className="font-medium">
                            {label}
                            {self ? <span className="text-muted-foreground"> (Anda)</span> : null}
                          </p>
                          <p className="text-xs text-muted-foreground">{m.email}</p>
                        </TableCell>
                        <TableCell>
                          {isOwner ? (
                            <Select
                              value={m.role}
                              onValueChange={(role) =>
                                changeRole.mutate({ userId: m.user_id, role: role as Role })
                              }
                            >
                              <SelectTrigger
                                size="sm"
                                className="w-32"
                                aria-label={`Peran ${label}`}
                              >
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                {(Object.keys(ROLE_LABEL) as Role[]).map((r) => (
                                  <SelectItem key={r} value={r}>
                                    {ROLE_LABEL[r]}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          ) : (
                            <Badge variant={m.role === "member" ? "secondary" : "default"}>
                              {ROLE_LABEL[m.role]}
                            </Badge>
                          )}
                        </TableCell>
                        <TableCell className="hidden text-sm text-muted-foreground md:table-cell">
                          {formatDateTime(m.joined_at)}
                        </TableCell>
                        <TableCell>
                          {canRemove(actor, m) ? (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => {
                                remove.reset();
                                setRemoving(m);
                              }}
                              aria-label={self ? "Keluar dari organisasi" : `Keluarkan ${label}`}
                            >
                              {self ? <LogOut /> : <UserMinus />}
                            </Button>
                          ) : null}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={removing !== null} onOpenChange={(open) => !open && setRemoving(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {removing?.user_id === me.user.id ? "Keluar dari organisasi?" : "Keluarkan anggota?"}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {removing?.user_id === me.user.id
                ? `Anda tidak akan bisa mengakses dokumen ${org.name} lagi. Riwayat chat Anda di organisasi ini akan dihapus.`
                : `${removing?.full_name ?? removing?.email} tidak akan bisa mengakses dokumen ${org.name} lagi. Riwayat chat-nya di organisasi ini akan dihapus.`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={confirmRemove}
            >
              {removing?.user_id === me.user.id ? "Keluar" : "Keluarkan"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
