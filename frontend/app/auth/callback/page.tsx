"use client";

import { LoaderCircle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { setAccessToken } from "@/lib/auth";

function Callback() {
  const router = useRouter();
  useEffect(() => {
    const fragment = new URLSearchParams(window.location.hash.slice(1));
    const token = fragment.get("access_token");
    if (token) {
      setAccessToken(token);
      router.replace("/contribute");
    } else {
      router.replace("/");
    }
  }, [router]);
  return (
    <div className="flex min-h-[70vh] items-center justify-center text-sm text-stone-600">
      <LoaderCircle className="mr-2 size-4 animate-spin" /> Completing sign in
    </div>
  );
}

export default function AuthCallback() {
  return <Callback />;
}
