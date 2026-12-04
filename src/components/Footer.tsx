import { strings } from "@/lib/strings";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-slate-50">
      <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-6 text-sm text-slate-600">
        <p>{strings.footer.note}</p>
        <p>
          © 2026 {strings.siteName}. {strings.footer.rights}
        </p>
      </div>
    </footer>
  );
}
