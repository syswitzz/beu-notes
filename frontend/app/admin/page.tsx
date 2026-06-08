import { AdminDashboard } from "@/components/admin-dashboard";

export const metadata = { title: "Admin" };

export default function AdminPage() {
  return (
    <div className="mx-auto min-h-[75vh] max-w-7xl px-4 py-8">
      <p className="text-xs font-semibold uppercase text-teal-800">Administration</p>
      <h1 className="mt-2 text-2xl font-bold text-stone-950">Archive operations</h1>
      <p className="mt-2 text-sm text-stone-500">Moderate quickly, preserve a clean public archive.</p>
      <AdminDashboard />
    </div>
  );
}
