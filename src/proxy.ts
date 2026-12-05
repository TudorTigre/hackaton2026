import { NextResponse, type NextRequest } from "next/server";

// Quick check only: no session cookie means not logged in, so go to /login.
// Every page and Server Action still checks the user and role on the server.
export function proxy(request: NextRequest) {
  if (!request.cookies.has("sid")) {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/cont/:path*", "/rezervari/:path*", "/admin/:path*", "/antrenori/:id/rezerva"],
};
