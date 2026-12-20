import { test } from "node:test"
import assert from "node:assert/strict"
import { createController } from "./controller.ts"

test("children and waiting parents do not consume continuation budget", async () => {
  let saved = 0
  let sent = 0
  const run = createController({ load: async () => ({ status: 'armed', task: 'test', count: 0 }), save: async () => { saved++ }, prompt: async () => { sent++ }, log: () => {}, enabled: () => true, eligible: async () => false })
  await run('child')
  await run('waiting-parent')
  assert.equal(sent, 0)
  assert.equal(saved, 0)
})

test("configured cap is honored and never reset", async () => {
  let state = { status: 'armed', task: 'test', count: 0 }
  let sent = 0
  const run = createController({ load: async () => state, save: async (_id, value) => { state = value }, prompt: async () => { sent++ }, log: () => {}, enabled: () => true, maxResumes: 8 })
  for (let i = 0; i < 12; i++) await run('s')
  assert.equal(sent, 8)
  assert.equal(state.status, 'capped')
})

test("only armed sessions resume; persist budget and stop at three", async () => {
  const states = new Map([['yes', { status: 'armed', task: 'test', count: 0 }], ['done', { status: 'done', count: 0 }], ['blocked', { status: 'blocked', count: 0 }]])
  const sent = []
  const run = createController({ load: async id => states.get(id), save: async (id, value) => states.set(id, value), prompt: async input => sent.push(input), log: () => {}, enabled: () => true })
  for (const id of ['missing', 'done', 'blocked']) await run(id)
  assert.equal(sent.length, 0)
  for (let i = 0; i < 5; i++) await run('yes')
  assert.equal(sent.length, 3)
  assert.equal(states.get('yes').status, 'capped')
  assert.equal(sent[0].delivery, 'queue')
})

test("disabled and concurrent events cannot duplicate admission", async () => {
  let count = 0
  let sent = 0
  let enabled = false
  const run = createController({ load: async () => ({ status: 'armed', task: 'test', count }), save: async (_, value) => { count = value.count }, prompt: async () => { sent++ }, log: () => {}, enabled: () => enabled })
  await run('test')
  assert.equal(sent, 0)
  enabled = true
  await Promise.all([run('test'), run('test')])
  assert.equal(sent, 1)
  assert.equal(count, 1)
})

test("state read failure admits nothing and preserves budget", async () => {
  const errors = []
  let sent = 0
  let saved = 0
  const run = createController({ load: async () => { throw new Error('storage unavailable') }, save: async () => { saved++ }, prompt: async () => { sent++ }, log: x => errors.push(x), enabled: () => true })
  await run('test')
  assert.equal(sent, 0)
  assert.equal(saved, 0)
  assert.match(errors[0].error, /storage unavailable/)
})

test("child inventory failure is fail-closed", async () => {
  let sent = 0
  let saved = 0
  const errors = []
  const run = createController({ load: async () => ({ status: 'armed', count: 0 }), save: async () => { saved++ }, prompt: async () => { sent++ }, log: x => errors.push(x), enabled: () => true, eligible: async () => { throw new Error('inventory unavailable') } })
  await run('test')
  assert.equal(sent, 0)
  assert.equal(saved, 0)
  assert.match(errors[0].error, /inventory unavailable/)
})

test("failed prompt admission consumes budget without retrying indefinitely", async () => {
  let state = { status: 'armed', count: 0, task: 'test' }
  let attempts = 0
  const run = createController({ load: async () => state, save: async (_, value) => { state = value }, prompt: async () => { attempts++; throw new Error('provider/admission failure') }, log: () => {}, enabled: () => true })
  for (let i = 0; i < 6; i++) await run('test')
  assert.equal(attempts, 3)
  assert.equal(state.count, 3)
  assert.equal(state.status, 'capped')
})

import { rearmIfWaiting, doneAllowed } from "./controller.ts"

test("waiting sessions are not resumed nor charged, and rearm on activity", async () => {
  let state = { status: 'waiting', task: 't', count: 2 }
  let sent = 0
  const deps = { load: async () => state, save: async (_id, v) => { state = v }, log: () => {} }
  const run = createController({ ...deps, prompt: async () => { sent++ }, enabled: () => true })
  await run('s')
  assert.equal(sent, 0)
  assert.equal(state.count, 2)
  assert.equal(await rearmIfWaiting('s', deps), true)
  assert.equal(state.status, 'armed')
  assert.equal(state.count, 2)
})

test("a fresh wait is not rearmed within the same turn", async () => {
  let state = { status: 'waiting', task: 't', count: 2, since: 1000 }
  const deps = { load: async () => state, save: async (_id, v) => { state = v }, log: () => {} }
  assert.equal(await rearmIfWaiting('s', { ...deps, now: () => 5000 }), false)
  assert.equal(state.status, 'waiting')
  assert.equal(await rearmIfWaiting('s', { ...deps, now: () => 30000 }), true)
  assert.equal(state.status, 'armed')
})

test("resume prompt carries next_action", async () => {
  const sent = []
  const run = createController({ load: async () => ({ status: 'armed', task: 't', count: 0 }), save: async () => {}, prompt: async x => sent.push(x), log: () => {}, enabled: () => true, nextAction: async () => 'reubicar BAG1' })
  await run('s')
  assert.match(sent[0].text, /next_action\): reubicar BAG1/)
})

test("done refused while next_action names pending work", () => {
  assert.equal(doneAllowed('Reubicar entradas BAG1'), false)
  assert.equal(doneAllowed(''), true)
  assert.equal(doneAllowed('Ninguno: F3 completa'), true)
  assert.equal(doneAllowed('Bloqueado: decisión owner'), true)
})
