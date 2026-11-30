/** Fixed-origin proxy exposes only the workbench's API, never arbitrary destinations. */
import { NextRequest } from "next/server";
async function forward(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  if (
    !["health", "runs", "benchmarks"].includes(path[0]) ||
    path.some((x) => x.includes(".."))
  )
    return Response.json({ detail: "Not found" }, { status: 404 });
  try {
    const response = await fetch(
      `${process.env.API_URL || "http://127.0.0.1:8078"}/${path.map(encodeURIComponent).join("/")}`,
      {
        method: request.method,
        headers: { "Content-Type": "application/json" },
        body: request.method === "POST" ? await request.text() : undefined,
        cache: "no-store",
        signal: AbortSignal.timeout(30000),
      },
    );
    return new Response(response.body, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return Response.json(
      { detail: "Backend unavailable. Start the PageForge API." },
      { status: 503 },
    );
  }
}
export { forward as GET, forward as POST };
