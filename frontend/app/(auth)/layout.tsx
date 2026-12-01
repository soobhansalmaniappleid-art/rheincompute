import Link from "next/link";
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <div className="wrap site-header">
        <Link href="/" className="wordmark">
          RHEIN<span>COMPUTE</span>
        </Link>
        <Link href="/" className="text-link">
          ← Back to site
        </Link>
      </div>
      <main>{children}</main>
    </>
  );
}
