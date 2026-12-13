import Link from "next/link";

export default function NotFound() {
  return (
    <div className="card mx-auto max-w-md p-6 text-center">
      <h1 className="text-xl font-bold">Station not found</h1>
      <p className="mt-2 text-muted">It may have been renamed or its data is not available right now.</p>
      <p className="mt-4">
        <Link href="/">See all stations</Link>
      </p>
    </div>
  );
}
