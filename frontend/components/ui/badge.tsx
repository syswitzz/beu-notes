import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export function Badge({ className, ...props }: HTMLAttributes<HTMLSpanElement>) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded border border-stone-200 bg-stone-50 px-2 py-0.5 text-xs font-medium text-stone-600",
        className,
      )}
      {...props}
    />
  );
}
