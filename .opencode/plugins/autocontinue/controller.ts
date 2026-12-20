// Session-scoped continuation; never infer authorization from assistant prose.
// status: armed (resume on idle), waiting (legitimate background wait: no resume, no budget),
// done/blocked (stop), capped (budget exhausted; never reset).
export function createController({ load, save, prompt, log, enabled, eligible = async () => true, maxResumes = 3, nextAction = async () => "" }) {
  const busy = new Set()
  return async function completed(sessionID) {
    if (!enabled() || busy.has(sessionID)) return
    busy.add(sessionID)
    try {
      const state = await load(sessionID)
      if (state?.status === "waiting") {
        log({ sessionID, skipped: "waiting-background" })
        return
      }
      if (state?.status !== "armed") return
      if (!await eligible(sessionID)) return
      if (state.count >= maxResumes) {
        await save(sessionID, { ...state, status: "capped" })
        log({ sessionID, capped: true })
        return
      }
      // Persist before admission so duplicate events cannot create an endless loop.
      await save(sessionID, { ...state, count: state.count + 1 })
      let next = ""
      try { next = (await nextAction()) || "" } catch {}
      const step = next ? ` Siguiente paso registrado (next_action): ${next}` : ""
      await prompt({ sessionID, text: `Continúa la tarea autorizada: ${state.task}.${step} No solicites permiso para pasos ya autorizados. Ejecuta herramientas ya; no respondas solo con texto ni anuncies que continuarás. Si esperas un comando o subagente en segundo plano usa continuation_state action=wait. Al terminar la tarea completa usa action=done; si necesitas una decisión del owner usa action=blocked antes de preguntar.`, delivery: "queue" })
      log({ sessionID, resumed: true, count: state.count + 1 })
    } catch (error) {
      log({ sessionID, error: String(error) })
    } finally {
      busy.delete(sessionID)
    }
  }
}

// A waiting session becomes armed again when the model runs in a later turn (OpenCode resumed it).
// Steps of the same turn that set the wait run within seconds; they must not rearm it.
export async function rearmIfWaiting(sessionID, { load, save, log, now = Date.now, minAgeMs = 20000 }) {
  const state = await load(sessionID)
  if (state?.status !== "waiting") return false
  if (typeof state.since === "number" && now() - state.since < minAgeMs) return false
  await save(sessionID, { ...state, status: "armed" })
  log({ sessionID, state: "armed", from: "waiting" })
  return true
}

// done only when the canonical next_action no longer names pending work.
export function doneAllowed(nextAction) {
  const text = (nextAction ?? "").trim()
  return !text || /^(ninguno|none|done|terminad[oa]|complet[oa]|bloquead[oa]|blocked)\b/i.test(text)
}
