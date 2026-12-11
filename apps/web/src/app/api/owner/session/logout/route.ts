import type { NextRequest } from "next/server";
import { ownerSessionLogout } from "@/lib/owner-session-proxy";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  return ownerSessionLogout(request);
}
