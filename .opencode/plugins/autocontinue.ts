// Auto-continue (owner 2026-11-21): when the agent stops with an offer/question
// although the owner already authorized the work (AGENTS.md "Continuación sin
// autorización"), send one "continúa" nudge. Active only while
// _work/autocontinue.flag exists. Capped; resets on a real owner message.
import type { Plugin } from "@opencode-ai/plugin"
import { existsSync, appendFileSync, mkdirSync } from "fs"
import { join } from "path"

const MAX_CONSECUTIVE = 3
const COOLDOWN_MS = 15_000
const NUDGE =
  "continúa según el paso Next del resumen/plan (regla AGENTS.md: dentro de lo autorizado no se pregunta). " +
  "Si de verdad necesitas al owner (BAG2JP-win, publicar o alcance nuevo), dilo indicando la causa y para."
// Cliffhanger-style offers/questions that the owner has forbidden.
const OFFER = /(¿\s*(sigo|contin[uú]o|quieres|prefieres|te parece|procedo|lo hago)|si no me dices|quieres que|want me to|shall i|should i continue|let me know if)/i
// Explicit owner-only causes: never auto-continue past them.
const OWNER_ONLY = /(BAG2JP-win|publicar|alcance nuevo|requiere al owner)/i

export const AutoContinue: Plugin = async ({ client, directory }) => {
  const flag = join(directory, "_work", "autocontinue.flag")
  const logDir = join(directory, "_work", "autocontinue")
  const state = new Map<string, { count: number; last: number; busy: boolean }>()
  const log = (entry: Record<string, unknown>) => {
    try {
      mkdirSync(logDir, { recursive: true })
      appendFileSync(join(logDir, "log.jsonl"), JSON.stringify({ t: new Date().toISOString(), ...entry }) + "\n")
    } catch {}
  }
  log({ loaded: true, flag: existsSync(flag) })

  async function maybeContinue(sessionID: string, reason: string) {
    if (!existsSync(flag)) return
    const s = state.get(sessionID) ?? { count: 0, last: 0, busy: false }
    state.set(sessionID, s)
    if (s.busy || Date.now() - s.last < COOLDOWN_MS) return
    if (s.count >= MAX_CONSECUTIVE) return log({ sessionID, skip: "cap", reason })
    s.busy = true
    try {
      const res: any = await client.session.messages({ path: { id: sessionID } })
      const msgs: any[] = res?.data ?? []
      const last = msgs[msgs.length - 1]
      if (!last || last.info?.role !== "assistant") return
      const text = (last.parts ?? []).filter((p: any) => p.type === "text").map((p: any) => p.text).join("\n")
      const tail = text.slice(-800)
      const finish = last.info?.finish ?? "unknown"
      const truncated = ["length", "unknown", "tool-calls"].includes(finish)
      const offered = OFFER.test(tail) && !OWNER_ONLY.test(tail)
      const compactionFailed = reason.startsWith("compaction")
      if (!(truncated || offered || compactionFailed)) return log({ sessionID, skip: "finished", finish })
      s.count++
      s.last = Date.now()
      log({ sessionID, nudge: s.count, reason, finish, offered })
      await client.session.prompt({
        path: { id: sessionID },
        body: { parts: [{ type: "text", text: NUDGE, synthetic: true } as any] },
      })
    } catch (e) {
      log({ sessionID, error: String(e) })
    } finally {
      s.busy = false
    }
  }

  return {
    event: async ({ event }: any) => {
      const p = event.properties ?? {}
      const sessionID = p.sessionID ?? p.info?.sessionID
      if (!sessionID) return
      // A real owner message resets the counter.
      if (event.type === "message.updated" && p.info?.role === "user") {
        const parts = p.parts ?? []
        if (!parts.some?.((x: any) => x.synthetic)) state.set(sessionID, { count: 0, last: 0, busy: false })
        return
      }
      if (event.type === "session.idle" || event.type === "session.execution.succeeded") {
        await maybeContinue(sessionID, event.type)
      } else if (event.type === "session.error" || event.type === "session.execution.failed") {
        const kind = String(p.error?.type ?? p.error?.name ?? "")
        if (kind.startsWith("compaction")) await maybeContinue(sessionID, "compaction-failed")
      }
    },
  }
}
