// node --test server.test.mjs (Node 24). The child process is an isolated CLI fixture.
import test from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, writeFile, mkdir, rm, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

test("native notices and recovery", async (t) => {
  const home = await mkdtemp(join(tmpdir(), "routing-plugin-"));
  t.after(() => rm(home, { recursive: true, force: true }));
  process.env.HOME = home;
  process.env.BB_DISPATCH_LEDGER_PATH = join(home, "ledger");
  const bin = join(home, ".local/bin");
  await mkdir(bin, { recursive: true });
  const fixture = async (reply) =>
    writeFile(
      join(bin, "bb-dispatch"),
      `#!/bin/sh
echo "$@" >> "$HOME/calls"
echo '${JSON.stringify(reply)}'
`,
      { mode: 0o700 },
    );
  await fixture({ thread_id: "replacement" });
  const source = {
    id: "child",
    parent_thread: "parent",
    outcome: "spawned",
    failover_enabled: true,
  };
  await writeFile(join(home, "ledger"), JSON.stringify({ entries: [source] }));
  const { default: plugin } = await import("./server.ts");
  let checkpoint, reconcile;
  const storage = new Map(),
    cancelled = [],
    sent = [];
  const worker = {
    parentThreadId: "parent",
    parentNotifications: "auto",
    status: "error",
    failedTurn: { turnRequestId: "req", retryQueued: false, inputAccepted: false },
  };
  let diagnostic = {
    requestId: "req",
    decision: { kind: "decline", reason: "beyond-maximum-wait" },
  };
  plugin({
    storage: {
      kv: {
        set: (k, v) => storage.set(k, v),
        get: (k) => storage.get(k),
        delete: (k) => storage.delete(k),
        list: () => [...storage.keys()],
      },
    },
    log: { warn() {} },
    background: { schedule: (_name, _cron, f) => (reconcile = f) },
    experimental_hooks: { on: (_name, f) => (checkpoint = f) },
    sdk: {
      plugins: { callRpc: async (a) => a.outputSchema.parse(diagnostic) },
      threads: {
        get: async () => worker,
        events: {
          list: async () => [
            { type: "client/turn/requested", data: { source: "spawn", requestId: "req" } },
          ],
        },
        queuedMessages: {
          list: async () => [],
          delete: async (args) => cancelled.push(args.queuedMessageId),
        },
        send: async (args) => sent.push(args.input[0].text),
      },
    },
  });
  const row = {
    id: "notice",
    state: "claimed",
    systemNotice: {
      kind: "child-failed",
      subject: {
        kind: "thread",
        threadId: "child",
        outcomes: [{ threadId: "child", status: "failed" }],
      },
    },
  };
  const attempt = async (rows = [row]) =>
    assert.deepEqual(
      await checkpoint({ initiator: "system", thread: { id: "parent" }, queuedMessages: rows }),
      { action: "proceed" },
    );
  const drain = async () => {
    for (let i = 0; i < 100 && storage.size; i++) await sleep(10);
    assert.equal(storage.size, 0);
  };
  await t.test(
    "preserves successes, batches, active retries and stale or accepted turns",
    async () => {
      await attempt([{ ...row, systemNotice: { kind: "child-completed" } }]);
      await attempt([row, row]);
      await attempt([{ ...row, state: "scheduled" }]);
      worker.failedTurn.retryQueued = true;
      await attempt();
      worker.failedTurn.retryQueued = false;
      worker.failedTurn.inputAccepted = true;
      await attempt();
      worker.failedTurn.inputAccepted = false;
      diagnostic.requestId = "other";
      await attempt();
      diagnostic.requestId = "req";
      diagnostic.decision.kind = "retry";
      await attempt();
      diagnostic.decision.kind = "decline";
      assert.deepEqual(cancelled, []);
      assert.deepEqual(sent, []);
    },
  );
  await t.test("a fast failure waits for its parent’s outstanding spawn receipt", async () => {
    const pending = { parent: "parent", until: Date.now() / 1000 + 120 };
    await writeFile(
      join(home, "ledger"),
      JSON.stringify({ entries: [], starting: { ticket: pending } }),
    );
    const decision = await checkpoint({
      initiator: "system",
      thread: { id: "parent" },
      queuedMessages: [{ ...row, createdAt: Date.now() }],
    });
    assert.equal(decision.action, "wait");
    await attempt([{ ...row, createdAt: Date.now() - 130000 }]);
    await writeFile(join(home, "ledger"), JSON.stringify({ entries: [source] }));
  });
  await t.test("only consumes the isolated failure and dispatches once", async () => {
    await attempt();
    await attempt();
    await drain();
    assert.deepEqual(cancelled, ["notice"]);
    assert.deepEqual(sent, []);
    assert.equal(await readFile(join(home, "calls"), "utf8"), "--failover child req\n");
  });
  await t.test("reports exhaustion with a known reset", async () => {
    await fixture({ action: "exhausted", earliest_probe: 4000 });
    await attempt();
    await drain();
    assert.equal(sent.length, 1);
    assert.match(sent[0], /1970-01-01T01:06:40/);
  });
  await t.test("after restart a recorded replacement keeps its own notification", async () => {
    const job = { parent: "parent", child: "child", request: "req", notice: "notice", started: 1 };
    storage.set("handoff:child:req", job);
    await writeFile(
      join(home, "ledger"),
      JSON.stringify({ entries: [source, { failover_from: "child" }] }),
    );
    await reconcile();
    assert.equal(sent.length, 1);
    assert.equal(storage.size, 0);
    await writeFile(join(home, "ledger"), JSON.stringify({ entries: [source] }));
    storage.set("handoff:child:req", job);
    await reconcile();
    await reconcile();
    assert.equal(sent.length, 2);
    assert.equal((await readFile(join(home, "calls"), "utf8")).trim().split("\n").length, 2);
  });
});
