import assert from "node:assert/strict";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { comparisonEvidence, withScreenshots } from "../scripts/screenshot-evidence.mjs";

const playwrightFrom = process.argv[2];
if (!playwrightFrom) throw new Error("Usage: node tests/screenshot-evidence-smoke.mjs <playwright-workspace>");
const outputDir = await mkdtemp(join(tmpdir(), "capture-smoke-"));
const posts = [];
const server = createServer((request, response) => {
  if (request.method === "POST") {
    posts.push(request.url);
    response.writeHead(200, { "Set-Cookie": "session=fixture; Path=/" }).end("ok");
    return;
  }
  if (request.url === "/library" && !request.headers.cookie?.includes("session=fixture")) {
    response.writeHead(401).end("Sign in first");
    return;
  }
  response.writeHead(200, { "Content-Type": "text/html" }).end(
    '<main style="height: 200px; overflow: auto"><h1>Albums</h1><div style="height: 800px"></div></main>',
  );
});

try {
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const baseURL = `http://127.0.0.1:${server.address().port}`;
  const result = await withScreenshots(
    { playwrightFrom, baseURL, target: "remote", outputDir },
    async ({ openSession }) => {
      for (const surface of ["desktop", "mobile"]) {
        const { page, capture } = await openSession({
          surface,
          authRequests: [{ url: "/session", method: "POST" }],
          login: async (page) => {
            await page.goto("/");
            assert.equal(await page.evaluate(async () => (await fetch("/session", { method: "POST" })).status), 200);
          },
        });
        assert.equal((await page.goto("/library")).status(), 200);
        for (const path of ["/session", "/change?ignored=value"]) {
          const blocked = await page.evaluate(
            (path) => fetch(path, { method: "POST" }).then(() => false, () => true),
            path,
          );
          assert.equal(blocked, true);
        }
        const ready = page.getByRole("heading", { name: "Albums" });
        await capture({
          id: surface, ready, anchor: ready, sections: true, container: page.locator("main"),
        });
      }
    },
  );
  assert.deepEqual(posts, ["/session", "/session"]);
  assert.deepEqual(result.blockedRequests, [`POST ${baseURL}/change`, `POST ${baseURL}/session`]);
  const manifest = JSON.parse(await readFile(join(outputDir, "captures.json"), "utf8"));
  for (const [surface, width, height] of [["desktop", 1440, 1000], ["mobile", 390, 844]]) {
    const shots = manifest.shots.filter((shot) => shot.surface === surface);
    const [first] = shots;
    assert.equal(first.scroll.container.y, 0);
    assert.ok(shots.at(-1).scroll.container.y > 0);
    const png = await readFile(first.img);
    assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [width, height]);
    assert.equal(comparisonEvidence(manifest, manifest, surface).finding.beforeBox.length, 4);
  }
  assert.throws(() => comparisonEvidence(manifest, { shots: [] }, "desktop"), /Missing/);
  console.log("Screenshot smoke passed: both viewports, nested scrolling, PNGs, annotations and remote interception");
} finally {
  await new Promise((done) => server.close(done));
  await rm(outputDir, { recursive: true, force: true });
}
