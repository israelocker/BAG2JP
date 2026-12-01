// Standing anti-pause rule for BAG2JP (owner 2026-11-21).
// V2 event subscription + durable per-session opt-in; context reminder retained.
import { Plugin } from "@opencode/plugin"
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { createController, doneAllowed, rearmIfWaiting } from "./controller"

const RULE =
  "BAG2JP regla del owner: dentro de lo autorizado no preguntes ni ofrezcas elegir. " +
  "Tras compactar, la última orden del owner en el resumen ('continúa', 'sigue con el plan') sigue vigente: " +
  "ejecuta el paso Next del resumen sin esperar mensaje nuevo y nunca respondas 'no hay mensaje nuevo'. " +
  "Solo pregunta por BAG2JP-win, publicar/subir o alcance nuevo, indicando cuál aplica. " +
  "Un checkpoint, commit o prueba verde NO termina la tarea. Mientras queden pasos autorizados, " +
  "comunica avances en commentary y ejecuta inmediatamente el siguiente paso con herramientas; " +
  "no cierres con una respuesta final que anuncie 'continúo'. Reserva la respuesta final para " +
  "el objetivo terminado, un bloqueo concreto o una petición explícita de detenerse. " +
  "Antes de cualquier texto final comprueba: si existe un siguiente paso autorizado, haz esa llamada de herramienta en su lugar. " +
  "Responder a una queja del owner ('porque pausaste') no cierra el turno: reconoce en una línea y sigue con herramientas."

export default Plugin.define({
  id: "bag2jp.autocontinue",
  async setup(ctx: any) {
    const root = ctx.location?.directory ?? "D:/Dev/Recomp/BAG2JP"
    const dir = join(root, "_work", "autocontinue")
    const flag = join(root, "_work", "autocontinue.flag")
    const log = (entry: object) => {
      try {
        mkdirSync(dir, { recursive: true })
        appendFileSync(join(dir, "log.jsonl"), JSON.stringify({ t: new Date().toISOString(), ...entry }) + "\n")
      } catch {}
    }
    log({ loaded: true, flag: existsSync(flag) })
    const key = (id: string) => `continuation/${id}`
    const load = (id: string) => ctx.storage.get(key(id))
    const save = (id: string, value: object) => ctx.storage.set(key(id), value)
    const eligible = async (sessionID: string) => {
      const session = await ctx.session.get({ sessionID })
      if (session.parentID) {
        log({ sessionID, skipped: "native-child-lifecycle" })
        return false
      }
      let page = await ctx.session.list({ parentID: sessionID, limit: 100 })
      while (page.data.length) {
        if (page.data.some((child: any) => !child.outcome || (child.time.busy ?? 0) > (child.time.idle ?? 0))) {
          log({ sessionID, skipped: "pending-children" })
          return false
        }
        if (!page.cursor.next) break
        page = await ctx.session.list({ cursor: page.cursor.next, limit: 100 })
      }
      return true
    }
    const nextAction = async () => {
      const state = JSON.parse(readFileSync(join(root, "_work", "current-state.json"), "utf-8").replace(/^﻿/, ""))
      return String(state?.active_task?.next_action ?? "")
    }
    const completed = createController({ load, save, prompt: (input: object) => ctx.session.prompt(input), log, enabled: () => existsSync(flag), eligible, maxResumes: 20, nextAction })
    await ctx.tool.transform((editor: any) => {
      editor.add({
        name: "continuation_state",
        description: "Arm continuation only for an owner-authorized task in this session; mark done or blocked before closing it. Never arm to bypass permission or an owner stop.",
        input: { type: "object", properties: { action: { type: "string", enum: ["arm", "wait", "done", "blocked"] }, task: { type: "string" } }, required: ["action"], additionalProperties: false },
        execute: async (input: { action: string; task?: string }, context: { sessionID: string }) => {
          const id = context.sessionID
          const previous = await load(id)
          if (input.action === "arm" && (!input.task?.trim() || previous?.status === "armed" || previous?.status === "capped")) {
            throw new Error("A new nonempty authorized task is required; do not reset an active/capped continuation budget.")
          }
          if (input.action === "wait" && previous?.status !== "armed") {
            throw new Error("wait requires an armed continuation.")
          }
          if (input.action === "done") {
            let next = ""
            try { next = await nextAction() } catch {}
            if (!doneAllowed(next)) throw new Error(`done refused: next_action still names pending work (${next.slice(0, 160)}). Continue it, or use blocked if it needs the owner.`)
          }
          const status = input.action === "arm" ? "armed" : input.action === "wait" ? "waiting" : input.action
          const value = { status, task: input.task ?? previous?.task ?? "", count: input.action === "arm" ? 0 : previous?.count ?? 0, since: Date.now() }
          await save(id, value)
          log({ sessionID: id, state: value.status })
          return { content: JSON.stringify(value) }
        },
      })
    })
    const controller = new AbortController()
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ types: ["session.execution.succeeded"], signal: controller.signal })) {
          await completed(event.data.sessionID)
        }
      } catch (error) {
        if (!controller.signal.aborted) log({ subscriptionError: String(error) })
      }
    })()
    await ctx.session.hook("context", (event: any) => {
      try {
        if (!existsSync(flag)) return
        void rearmIfWaiting(event.sessionID, { load, save, log }).catch((error) => log({ rearmError: String(error) }))
        event.system.push({ type: "text", text: RULE + " Para tareas autorizadas de varios pasos usa continuation_state action=arm con la tarea concreta antes de trabajar; una sola tarea para toda la fase o el objetivo completo, no por subtarea; action=wait mientras esperas un comando o subagente en segundo plano (no gasta el límite); action=done solo al terminar el objetivo entero (se rechaza si next_action de _work/current-state.json sigue nombrando trabajo pendiente) o action=blocked antes de pedir una decisión o detenerte por petición del owner. No rearmes para eludir el límite de reanudaciones." })
        log({ injected: true, session: event.sessionID })
      } catch (error) {
        log({ error: String(error) })
      }
    })
    return () => controller.abort()
  },
})
