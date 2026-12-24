import type { BbPluginApi } from "@get-bb/plugin-sdk";
import { execFile } from "node:child_process";
import { access, readFile } from "node:fs/promises";
import { constants } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { z } from "zod";

const run = promisify(execFile);
const failure = z.object({
  failedTurn: z
    .object({ turnRequestId: z.string(), retryQueued: z.boolean(), inputAccepted: z.boolean() })
    .nullable(),
});
const diagnostic = z
  .object({
    requestId: z.string(),
    decision: z.object({ kind: z.string(), reason: z.string() }),
  })
  .nullable();
const prefix = "handoff:";
type Job = {
  parent: string;
  child: string;
  request: string;
  notice: string;
  started: number;
  exhausted?: boolean;
  earliest?: number;
};
type Entry = {
  id: string;
  parent_thread: string;
  failover_enabled?: boolean;
  outcome: string;
  failover_from?: string;
};
const dir = join(homedir(), ".local/bin");
const dispatcher = join(dir, "bb-dispatch");
const ledgerPath =
  process.env.BB_DISPATCH_LEDGER_PATH ?? join(homedir(), ".cache/bb-dispatch/ledger.json");

async function ledger(): Promise<{
  entries: Entry[];
  starting?: Record<string, { parent: string; until: number }>;
}> {
  return JSON.parse(await readFile(ledgerPath, "utf8"));
}

export default function routingFailover(bb: BbPluginApi) {
  const kv = bb.storage.kv;
  const active = new Set<string>();

  // Never replay a spawn after a crash or an ambiguous CLI exit. A recorded
  // replacement still has its own native notifications.
  async function settle(key: string, job: Job) {
    const { child, parent, notice } = job;
    const pending = await bb.sdk.threads.queuedMessages.list({ threadId: parent });
    if (
      !pending.some((row) => row.id === notice) &&
      !(await ledger()).entries.some((e) => e.failover_from === child)
    ) {
      const worker = await bb.sdk.threads.get({ threadId: child });
      const failed = failure.parse(worker).failedTurn;
      if (
        worker.status === "error" &&
        failed?.turnRequestId === job.request &&
        !failed.retryQueued
      ) {
        const next = job.earliest
          ? " Earliest probe at " + new Date(job.earliest * 1000).toISOString() + "."
          : "";
        const text = job.exhausted
          ? "Same-tier candidates for " + child + " are unavailable." + next
          : "Automatic same-tier recovery could not confirm a replacement for " +
            child +
            ". Check the failed thread and bb-dispatch history before retrying.";
        await bb.sdk.threads.send({
          threadId: parent,
          senderThreadId: child,
          mode: "steer-if-active",
          input: [{ type: "text", mentions: [], text }],
        });
      }
    }
    await kv.delete(key);
  }

  async function recover(key: string, job: Job) {
    try {
      // A spawn itself traverses message.dispatch. Only start it after the
      // original dispatch checkpoint releases BB's evaluation lock.
      const { stdout } = await run(dispatcher, ["--failover", job.child, job.request], {
        timeout: 180000,
        env: { ...process.env, PATH: dir + ":" + process.env.PATH },
      });
      const receipt = JSON.parse(stdout);
      if (receipt.action === "exhausted") {
        job.exhausted = true;
        job.earliest = receipt.earliest_probe;
        await kv.set(key, job);
        return await settle(key, job);
      }
      if (!receipt.thread_id) throw Error("missing receipt");
      await kv.delete(key);
    } catch {
      bb.log.warn("Check routing recovery for " + job.child);
      await settle(key, job);
    } finally {
      active.delete(key);
    }
  }

  bb.background.schedule("reconcile", "*/5 * * * *", async () => {
    for (const key of await kv.list(prefix)) {
      const job = await kv.get<Job>(key);
      if (job && !active.has(key) && Date.now() - job.started > 180000) {
        try {
          await settle(key, job);
        } catch {
          bb.log.warn("Unsettled routing failure for " + job.child);
        }
      }
    }
  });

  bb.experimental_hooks.on("message.dispatch", async (ctx) => {
    const pass = { action: "proceed" } as const;
    const [row] = ctx.queuedMessages;
    const notice = row?.systemNotice;
    if (
      ctx.initiator !== "system" ||
      ctx.queuedMessages.length !== 1 ||
      row.state !== "claimed" ||
      notice?.kind !== "child-failed" ||
      notice.subject?.kind !== "thread"
    )
      return pass;
    const { threadId: child, outcomes } = notice.subject;
    if (
      outcomes?.length !== 1 ||
      ("directUserInput" in outcomes[0] && outcomes[0].directUserInput) ||
      outcomes[0].threadId !== child ||
      outcomes[0].status !== "failed"
    )
      return pass;
    const parent = ctx.thread.id;
    try {
      const data = await ledger();
      const source = data.entries.find((e) => e.id === child);
      if (
        !source &&
        Date.now() - row.createdAt < 125000 &&
        Object.values(data.starting ?? {}).some(
          (s) => s.parent === parent && s.until * 1000 > Date.now(),
        )
      ) {
        return {
          action: "wait",
          reason: "Waiting for the worker creation receipt",
          recheckAt: Date.now() + 500,
        };
      }
      if (
        !source?.failover_enabled ||
        source.outcome !== "spawned" ||
        source.parent_thread !== parent
      )
        return pass;
      await access(dispatcher, constants.X_OK);
      const worker = await bb.sdk.threads.get({ threadId: child });
      const failed = failure.parse(worker).failedTurn;
      if (
        worker.parentThreadId !== parent ||
        worker.parentNotifications !== "auto" ||
        worker.status !== "error" ||
        worker.archivedAt ||
        worker.deletedAt ||
        !failed ||
        failed.retryQueued ||
        failed.inputAccepted
      )
        return pass;
      const request = failed.turnRequestId;
      // A fresh failure on an old worker must not replay its first prompt.
      const history = await bb.sdk.threads.events.list({
        threadId: child,
        order: "desc",
        limit: "20",
        types: ["client/turn/requested", "turn/input/accepted", "item/started", "item/completed"],
      });
      const requests = history.map((event) =>
        event.type === "client/turn/requested"
          ? z
              .object({
                requestId: z.string(),
                source: z.string(),
                retryOfRequestId: z.string().optional(),
              })
              .parse(event.data)
          : null,
      );
      const first = requests.at(-1);
      if (
        !first ||
        first.source !== "spawn" ||
        requests[0]?.requestId !== request ||
        requests.slice(0, -1).some((r) => r?.retryOfRequestId !== first.requestId)
      )
        return pass;
      const d = await bb.sdk.plugins.callRpc({
        pluginId: "provider-retry",
        method: "decision.get",
        input: { threadId: child },
        outputSchema: diagnostic,
        signal: AbortSignal.timeout(1500),
      });
      if (
        !d ||
        d.requestId !== request ||
        d.decision.kind !== "decline" ||
        ![
          "no-rate-limit-state",
          "not-resettable",
          "beyond-maximum-wait",
          "attempts-exhausted",
          "pool-unavailable",
        ].includes(d.decision.reason)
      )
        return pass;
      const key = prefix + child + ":" + request;
      if (await kv.get(key)) return pass;
      const job = { parent, child, request, notice: row.id, started: Date.now() };
      await kv.set(key, job);
      // Claimed rows cannot absorb a sibling notice. BB checks ownership again
      // before delivery. Losing this claim cancels only the failed outcome.
      await bb.sdk.threads.queuedMessages.delete({ threadId: parent, queuedMessageId: row.id });
      active.add(key);
      setImmediate(
        () => void recover(key, job).catch(() => bb.log.warn("Pending recovery for " + child)),
      );
    } catch (error) {
      if (!(error instanceof Error && "code" in error && error.code === "ENOENT"))
        bb.log.warn("Could not take over failure for " + child);
    }
    return pass;
  });
}
