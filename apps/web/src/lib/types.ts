export type Role = "owner" | "admin" | "member";

export type OrganizationSummary = {
  id: string;
  name: string;
  slug: string;
  role: Role;
};

export type MeResponse = {
  user: { id: string; email: string | null; full_name: string | null };
  organizations: OrganizationSummary[];
};
