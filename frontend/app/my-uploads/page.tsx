import { MyUploads } from "@/components/my-uploads";

export const metadata = { title: "My uploads" };

export default function MyUploadsPage() {
  return (
    <div className="mx-auto min-h-[70vh] max-w-4xl px-4 py-10">
      <h1 className="font-[var(--font-serif)] text-3xl font-bold text-stone-950">My uploads</h1>
      <p className="mb-7 mt-2 text-sm text-stone-500">Track moderation status for your submissions.</p>
      <MyUploads />
    </div>
  );
}
