import { getPublishedContent, getPublishMeta, jsonRes } from "./_lib/blobs.mjs";

export const config = {
  path: "/api/content",
};

export default async function handler(req) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    return jsonRes({ error: "Method not allowed." }, 405);
  }
  try {
    const { data } = await getPublishedContent();
    const meta = await getPublishMeta();
    return jsonRes(data, 200, {
      "X-Published-At": meta.publishedUpdatedAt || "",
    });
  } catch (err) {
    console.error("[public-content] error:", err?.message || err);
    return jsonRes({ error: "Could not load content." }, 500);
  }
}
