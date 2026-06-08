import { Archive } from "lucide-react";

import { ResourceCard } from "@/components/resource-card";
import type { Resource } from "@/lib/types";

export function ResourceGrid({ resources }: { resources: Resource[] }) {
  if (!resources.length) {
    return (
      <div className="border-y border-stone-200 py-16 text-center">
        <Archive className="mx-auto size-8 text-stone-400" aria-hidden />
        <h2 className="mt-3 text-sm font-semibold text-stone-800">No resources found</h2>
        <p className="mt-1 text-sm text-stone-500">Try changing the filters or search terms.</p>
      </div>
    );
  }
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {resources.map((resource) => (
        <ResourceCard resource={resource} key={resource.id} />
      ))}
    </div>
  );
}
