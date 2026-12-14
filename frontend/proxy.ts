// The hosted app is for invited reviewers, because every answer costs money.
// With ACCESS_CODE set, the browser asks for it once (any user name, the code as password).
// It then sends it with every request, and the backend checks it too.
import { NextResponse, type NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const code = process.env.ACCESS_CODE;
  if (!code) return NextResponse.next(); // on your own computer

  const sent = request.headers.get("authorization") ?? "";
  try {
    const [, password] = atob(sent.replace(/^Basic /, "")).split(/:(.*)/s);
    if (password === code) return NextResponse.next();
  } catch {} // not readable: ask again
  return new NextResponse("Access code needed", { status: 401, headers: { "WWW-Authenticate": 'Basic realm="Mama Guide"' } });
}
