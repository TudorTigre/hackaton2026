import Link from "next/link";
import { PageShell } from "@/components/ui";

const LINKS = [
  ["/admin", "Rezumat"],
  ["/admin/antrenori", "Aprobare antrenori"],
  ["/admin/abonamente", "Abonamente"],
  ["/admin/rapoarte", "Rapoarte"],
] as const;

export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return (
    <PageShell>
      <p className="text-sm font-semibold uppercase tracking-wide text-emerald-800">Administrare</p>
      <nav aria-label="Administrare" className="mt-2 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {LINKS.map(([href, text]) => (
          <Link key={href} href={href} className="rounded-lg px-3 py-2 text-slate-700 hover:bg-slate-100">{text}</Link>
        ))}
      </nav>
      <div className="mt-6">{children}</div>
    </PageShell>
  );
}
