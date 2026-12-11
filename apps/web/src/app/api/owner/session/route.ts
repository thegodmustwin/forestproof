import type { NextRequest } from "next/server";
import { ownerSessionGet } from "@/lib/owner-session-proxy";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  return ownerSessionGet(request);
}
