---
name: screenshot-evidence
description: Capture real browser before/after screenshots for an interface change or perform a requested read-only screenshot patrol of a deployed site. Use when the task or its delivery workflow calls for visual evidence.
---

# Screenshot evidence

1. Resolve the entry points, login, versions and representative data from the task, repository docs, Git and running services. Prefer a controlled local environment. Reuse a running instance only after checking its version and state. For a comparison, isolate the two versions with equivalent data and fix the clock where time affects the UI. When only a deployed version is available, capture what it can prove and record the missing coverage.
2. Write the scenario in a temporary directory outside the target repository. Keep login, navigation, actions and readiness locators in that scenario. Reuse the same scenario, stable shot IDs, role, viewport and scroll position for both versions. Wait for the visible result of the action, such as a selected tab or a populated list. For long pages identify the actual scrolling element. Use automatic sections for patrols, and reuse measured offsets for comparisons.
3. On a remote site inspect known read-only actions and enable request interception before navigation. Confirm that the selected reads are side-effect free. Use existing authenticated state when available, or scope any login request exception to its exact origin, path and method during the login callback. The helper blocks other non-read HTTP requests, service workers and WebSockets in remote contexts. Review the intercepted requests and disclose any resulting coverage limits. Keep credentials and authenticated state out of evidence.
4. Open every PNG and check that the intended state is loaded, the relevant area is visible and each pair shows the same location. Keep PNGs and their manifest in separate version directories under one evidence batch. Record the observed version, states and coverage limits for a patrol.
5. For an HTML comparison, load `review-html-report` by name. Use `comparisonEvidence(before, after, id)` to supply its page images and finding boxes. Add the actual observations and a `lookHere` for each change. When an element was added, mark its corresponding location in the before image. For a patrol, deliver the manifest and the observed findings alongside the images.

## Capture helper

Import [scripts/screenshot-evidence.mjs](scripts/screenshot-evidence.mjs) from this skill's resolved directory. `playwrightFrom` points to the directory that can resolve the installed Playwright package, such as a test workspace within the target repository.

```js
import { withScreenshots } from "/resolved/skill/scripts/screenshot-evidence.mjs";

await withScreenshots({
  playwrightFrom: "/workspace/browser-tests",
  baseURL: "http://127.0.0.1:3000",
  outputDir: "/artifacts/batch/before",
  version: "baseline",
}, async ({ openSession }) => {
  const { page, capture } = await openSession({ surface: "desktop" });
  await page.goto("/library");
  const grid = page.getByRole("list", { name: "Albums" });
  await capture({ id: "library", ready: grid, anchor: grid, offsets: [0] });
});
```

- `openSession` accepts `surface` (`desktop` 1440 × 1000 or `mobile` 390 × 844), `role`, `login(page)` and Playwright `contextOptions` for a custom viewport, locale or authenticated state. Reuse the returned session for multiple captures. `clock` fixes browser time. Set the server clock separately when needed.
- Use `target: "remote"` for shared environments, including forwarded local URLs. Non-loopback URLs automatically use remote mode. When login needs a non-read request, pass `authRequests: [{ url, method }]` to `openSession`. The helper records blocked requests without query strings in `captures.json`.
- `capture` accepts a `ready` locator, a `waitForReady(page)` callback for custom readiness, and an `anchor` locator for the first image's clipped red box. For nested scrolling pass a `container` locator. Use `sections: true` for overlapping viewports through the end, or `offsets` for matched positions. By default it preserves the current scroll position.
- Each run writes PNGs and `captures.json` to a fresh output directory. The manifest records version and optional data label, viewport, actual scroll position, page pathname and box in image pixels. For a project with Playwright installed, run `node scripts/smoke.mjs <playwright-workspace>` from the skill root to exercise both viewports and remote interception against a local fixture.
