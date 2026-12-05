import Link from "next/link";
import { Suspense } from "react";
import { getCurrentUser } from "@/lib/auth";
import { logout } from "@/lib/actions/auth";
import { countPendingRequests } from "@/lib/data";
import { strings } from "@/lib/strings";

const link = "rounded-md px-1 py-2 text-slate-700 hover:text-emerald-800";

async function Nav() {
  const user = await getCurrentUser();

  if (!user) {
    return (
      <>
        <Link href="/antrenori" className={link}>Găsește un antrenor</Link>
        <Link href="/login" className={link}>Intră în cont</Link>
        <Link href="/signup" className="inline-flex min-h-10 items-center rounded-lg bg-emerald-700 px-3 font-semibold text-white hover:bg-emerald-800">
          Creează cont
        </Link>
      </>
    );
  }

  const pending = user.role === "coach" ? countPendingRequests(user.id) : 0;

  return (
    <>
      {user.role === "athlete" && (
        <>
          <Link href="/antrenori" className={link}>Găsește un antrenor</Link>
          <Link href="/rezervari" className={link}>Rezervările mele</Link>
        </>
      )}
      {user.role === "coach" && (
        <>
          <Link href="/cont/profil" className={link}>Profil</Link>
          <Link href="/cont/calendar" className={link}>Calendar</Link>
          <Link href="/rezervari" className={link}>
            Rezervări
            {pending > 0 && (
              <span className="ml-1 rounded-full bg-emerald-700 px-1.5 py-0.5 text-xs font-semibold text-white">{pending}</span>
            )}
          </Link>
          <Link href="/cont/abonament" className={link}>Abonament</Link>
        </>
      )}
      {user.role === "admin" && (
        <>
          <Link href="/admin/antrenori" className={link}>Antrenori</Link>
          <Link href="/admin/abonamente" className={link}>Abonamente</Link>
          <Link href="/admin/rapoarte" className={link}>Rapoarte</Link>
        </>
      )}
      <span className="text-slate-500" title={user.email}>{user.full_name}</span>
      <form action={logout}>
        <button type="submit" className="min-h-10 rounded-lg border border-slate-300 px-3 text-slate-700 hover:bg-slate-50">
          Ieși
        </button>
      </form>
    </>
  );
}

export function Header() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 text-slate-900">
          <span aria-hidden="true" className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-700 font-bold text-white">
            A
          </span>
          <span className="text-xl font-bold tracking-tight">{strings.siteName}</span>
        </Link>
        <nav aria-label="Principal" className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[15px]">
          <Suspense fallback={null}>
            <Nav />
          </Suspense>
        </nav>
      </div>
    </header>
  );
}
