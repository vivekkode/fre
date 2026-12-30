import Link from "next/link";

export function Nav() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link href="/" className="flex items-center gap-2 font-semibold">
          <span className="inline-block h-6 w-6 rounded-md bg-brand-600" />
          FreshCast
        </Link>
        <nav className="flex gap-4 text-sm">
          <Link href="/" className="hover:text-brand-700">
            Overview
          </Link>
          <Link href="/dashboard" className="hover:text-brand-700">
            Dashboard
          </Link>
        </nav>
      </div>
    </header>
  );
}
