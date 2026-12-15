// ============ Input: keyboard, touch and gamepad, merged per player ============
const Input = (() => {
  const makeState = () => ({ left: false, right: false, lastDir: 0, jumpQueued: false, attackQueued: false, specialQueued: false, sources: {} })
  const players = { p1: makeState(), p2: makeState() }
  let mode = 'two'           // 'one' (vs CPU) or 'two'
  let onPause = () => {}
  let onToggleSfx = () => {}
  let onToggleMusic = () => {}
  let touchUsed = false
  let specials = { p1: true, p2: true }   // which players' fighters have a special move

  // A "source" (a key, a touch button, a gamepad) holds a direction until released.
  function setHeld(pid, src, action, down) {
    const p = players[pid]
    if (down) p.sources[src] = action
    else delete p.sources[src]
    const held = Object.values(p.sources)
    p.left = held.includes('left')
    p.right = held.includes('right')
    if (down && (action === 'left' || action === 'right')) p.lastDir = action === 'left' ? -1 : 1
  }
  function trigger(pid, action) {
    if (action === 'jump') players[pid].jumpQueued = true
    if (action === 'attack') players[pid].attackQueued = true
    if (action === 'special') players[pid].specialQueued = true
  }
  function press(pid, src, action, down) {
    if (action === 'left' || action === 'right') setHeld(pid, src, action, down)
    else if (down) trigger(pid, action)
  }

  // Direction for a player: most recently pressed of the held directions
  function dir(pid) {
    const p = players[pid]
    if (p.left && p.right) return p.lastDir
    if (p.left) return -1
    if (p.right) return 1
    return 0
  }
  function consume(pid) {
    const p = players[pid]
    const r = { jump: p.jumpQueued, attack: p.attackQueued, special: p.specialQueued }
    p.jumpQueued = p.attackQueued = p.specialQueued = false
    return r
  }
  function clear() {
    for (const pid in players) Object.assign(players[pid], makeState())
  }

  // ---------- Keyboard ----------
  const KEYMAP = {
    KeyA: ['p1', 'left'], KeyD: ['p1', 'right'], KeyW: ['p1', 'jump'], Space: ['p1', 'attack'], KeyS: ['p1', 'attack'], KeyE: ['p1', 'special'],
    ArrowLeft: ['p2', 'left'], ArrowRight: ['p2', 'right'], ArrowUp: ['p2', 'jump'], ArrowDown: ['p2', 'attack'],
    ShiftRight: ['p2', 'special'], Slash: ['p2', 'special']
  }
  function mapKey(code) {
    const m = KEYMAP[code]
    if (!m) return null
    // In 1-player mode the arrow keys drive player one as well
    return mode === 'one' && m[0] === 'p2' ? ['p1', m[1]] : m
  }

  window.addEventListener('keydown', e => {
    if (e.code === 'Escape' || e.code === 'KeyP') { onPause(); return }
    if (e.code === 'KeyM') { onToggleSfx(); return }
    if (e.code === 'KeyN') { onToggleMusic(); return }
    const m = mapKey(e.code)
    if (!m) return
    if (document.activeElement && document.activeElement.tagName === 'BUTTON' && e.code === 'Space') document.activeElement.blur()
    e.preventDefault()
    if (e.repeat) return
    press(m[0], 'key:' + e.code, m[1], true)
  })
  window.addEventListener('keyup', e => {
    const m = mapKey(e.code)
    if (m) press(m[0], 'key:' + e.code, m[1], false)
  })
  window.addEventListener('blur', clear)

  // ---------- Touch buttons ----------
  const touchEl = document.getElementById('touch')
  const LABEL = { left: '◀', right: '▶', jump: '▲', attack: '⚔', special: '龍' }
  const specialBtns = { p1: null, p2: null }

  function button(pid, action, extra = '') {
    const b = document.createElement('button')
    b.className = 'tbtn ' + (action === 'attack' ? 'atk ' : action === 'special' ? 'sp ' : '') + extra
    b.textContent = LABEL[action]
    if (action === 'special') { specialBtns[pid] = b; b.classList.toggle('hidden', !specials[pid]) }
    b.setAttribute('aria-label', `${pid} ${action}`)
    const src = `touch:${pid}:${action}`
    const down = e => { e.preventDefault(); b.classList.add('down'); press(pid, src, action, true); if (navigator.vibrate && action !== 'left' && action !== 'right') navigator.vibrate(action === 'special' ? 20 : 12) }
    const up = e => { e.preventDefault(); b.classList.remove('down'); press(pid, src, action, false) }
    b.addEventListener('pointerdown', down)
    b.addEventListener('pointerup', up)
    b.addEventListener('pointercancel', up)
    b.addEventListener('pointerleave', up)
    b.addEventListener('contextmenu', e => e.preventDefault())
    return b
  }
  function pad(cls, children) {
    const d = document.createElement('div')
    d.className = 'pad ' + cls
    children.forEach(c => d.appendChild(c))
    return d
  }

  const gap = () => { const d = document.createElement('span'); d.className = 'tgap'; return d }

  function buildTouch() {
    touchEl.innerHTML = ''
    if (mode === 'one') {
      touchEl.appendChild(pad('row', [button('p1', 'left'), button('p1', 'right')]))
      // action cluster: special sits above attack, in reach of the same thumb
      touchEl.appendChild(pad('grid2 actions', [gap(), button('p1', 'special'), button('p1', 'jump'), button('p1', 'attack')]))
    } else {
      // two players sharing one screen: each gets a compact cluster on their side
      touchEl.appendChild(pad('grid3 small p1', [button('p1', 'jump'), button('p1', 'attack'), button('p1', 'special'), button('p1', 'left'), button('p1', 'right'), gap()]))
      touchEl.appendChild(pad('grid3 small p2', [button('p2', 'special'), button('p2', 'attack'), button('p2', 'jump'), gap(), button('p2', 'left'), button('p2', 'right')]))
    }
  }

  // show the special button only for fighters that have a special move
  function setSpecials(s) {
    specials = { ...specials, ...s }
    for (const pid in specialBtns) if (specialBtns[pid]) specialBtns[pid].classList.toggle('hidden', !specials[pid])
  }
  // charge: 0 = ready, 1 = just used. locked: not available yet (the boss before phase 2)
  function setSpecialCharge(pid, charge, locked = false) {
    const b = specialBtns[pid]
    if (!b) return
    b.style.setProperty('--cd', charge)
    b.classList.toggle('ready', charge === 0)
    b.classList.toggle('locked', !!locked)
  }

  const isTouchDevice = () => touchUsed || window.matchMedia('(pointer: coarse)').matches
  window.addEventListener('touchstart', () => { touchUsed = true }, { passive: true, once: true })

  function showTouch(show) {
    touchEl.classList.toggle('hidden', !(show && isTouchDevice()))
  }

  // ---------- Gamepads ----------
  const padPrev = [{}, {}]
  function pollGamepads() {
    const pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : []
    pads.slice(0, 2).forEach((gp, i) => {
      const pid = mode === 'one' ? 'p1' : (i === 0 ? 'p1' : 'p2')
      const ax = gp.axes[0] || 0
      const btn = n => !!(gp.buttons[n] && gp.buttons[n].pressed)
      const state = {
        left: ax < -0.4 || btn(14),
        right: ax > 0.4 || btn(15),
        jump: btn(0) || btn(12),
        attack: btn(2) || btn(1) || btn(5),
        special: btn(3) || btn(4)
      }
      const prev = padPrev[i]
      for (const a of ['left', 'right', 'jump', 'attack', 'special']) {
        if (state[a] !== !!prev[a]) press(pid, `pad${i}:${a}`, a, state[a])
      }
      if (btn(9) && !prev.start) onPause()
      state.start = btn(9)
      padPrev[i] = state
    })
  }

  return {
    dir, consume, clear, press, pollGamepads, showTouch, isTouchDevice, setSpecials, setSpecialCharge,
    setMode(m) { mode = m; clear(); buildTouch() },
    onPause(fn) { onPause = fn },
    onToggleSfx(fn) { onToggleSfx = fn },
    onToggleMusic(fn) { onToggleMusic = fn }
  }
})()
