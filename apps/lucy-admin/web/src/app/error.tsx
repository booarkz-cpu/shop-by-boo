"use client";
import {useEffect} from "react";
import {AdminRecovery} from "../admin-recovery";

export default function AdminError({error, reset}: {error: Error & {digest?: string}; reset: () => void}) {
  useEffect(() => {
    console.error("admin panel render failed", error);
  }, [error]);

  return <AdminRecovery retry={reset} />;
}
