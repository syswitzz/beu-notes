import { UploadForm } from "@/components/upload-form";
import { getMeta } from "@/lib/api";

export const metadata = { title: "Contribute" };

export default async function ContributePage() {
  const meta = await getMeta();
  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <header className="max-w-2xl">
        <p className="text-xs font-semibold uppercase text-teal-800">Contribution</p>
        <h1 className="mt-2 font-[var(--font-serif)] text-3xl font-bold text-stone-950">
          Add to the archive
        </h1>
        <p className="mt-3 text-sm leading-6 text-stone-600">
          Every submission is reviewed before publication. Approved files appear without uploader
          information.
        </p>
      </header>
      <div className="mt-8"><UploadForm meta={meta} /></div>
    </div>
  );
}
