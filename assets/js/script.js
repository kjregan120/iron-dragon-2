// ============ Iron Dragon — main game ============
const canvas = document.getElementById('canvas')
const c = canvas.getContext('2d')
// The arena is always 1024 x 576. On screens wider than 16:9 the canvas grows sideways and the
// stage scenery fills the margins (up to MAX_SIDE each side), so the game fills the screen while
// the fight itself is the same size everywhere. Game logic uses arena coordinates (0..ARENA_W).
const ARENA_W = 1024
const MAX_SIDE = 240
let SIDE = 0   // scenery currently shown on each side of the arena, in canvas px
canvas.width = ARENA_W
canvas.height = 576
c.imageSmoothingEnabled = false

const ROUND_TIME = 60
const GROUND_LINE = 482   // screen y of the fighters' feet

const $ = id => document.getElementById(id)
const ui = {
  hud: $('hud'), timer: $('timer'), banner: $('banner'),
  p1Health: $('playerHealth'), p2Health: $('enemyHealth'), p2name: $('p2name'),
  p1Special: $('p1Special'), p2Special: $('p2Special'),
  btnPause: $('btnPause'), btnSound: $('btnSound'), btnMusic: $('btnMusic'),
  rotateHint: $('rotateHint'), resultText: $('resultText'), resultSub: $('resultSub'),
  menus: {
    main: $('menuMain'), difficulty: $('menuDifficulty'), stage: $('menuStage'), controls: $('menuControls'),
    pause: $('menuPause'), over: $('menuOver')
  },
  btnNext: $('btnNext')
}

// ---------- Fighters ----------
const player = new Fighter({
  name: 'MACK',
  position: { x: 180, y: 0 },
  imageSrc: './assets/images/samuraiMack/Idle.png',
  framesMax: 8,
  scale: 2.5,
  offset: { x: 215, y: 157 },
  baseFacing: 1,
  hitFrame: 4,
  sprites: {
    idle:    { imageSrc: './assets/images/samuraiMack/Idle.png', framesMax: 8 },
    run:     { imageSrc: './assets/images/samuraiMack/Run.png', framesMax: 8 },
    jump:    { imageSrc: './assets/images/samuraiMack/Jump.png', framesMax: 2 },
    fall:    { imageSrc: './assets/images/samuraiMack/Fall.png', framesMax: 2 },
    attack1: { imageSrc: './assets/images/samuraiMack/Attack1.png', framesMax: 6 },
    attack2: { imageSrc: './assets/images/samuraiMack/Attack2.png', framesMax: 6 },
    takeHit: { imageSrc: './assets/images/samuraiMack/Take Hit - white silhouette.png', framesMax: 4 },
    death:   { imageSrc: './assets/images/samuraiMack/Death.png', framesMax: 6 }
  },
  attackBox: { offset: { x: 100, y: 50 }, width: 150, height: 50 },
  // DRAGON FANG: a lunging low sweep. Hits hard and closes distance, but it's slow to start,
  // has a cooldown and passes under a jumping opponent.
  special: {
    damage: 30, hitFrame: 4, knock: 13, cooldown: 180, sound: 'fang',
    lunge: { frame: 3, speed: 17 },
    attackBox: { offset: { x: 40, y: 40 }, width: 220, height: 100 }
  }
})

let enemy = new Fighter({
  name: 'KENJI',
  position: { x: 790, y: 0 },
  imageSrc: './assets/images/kenji/Idle.png',
  framesMax: 4,
  scale: 2.5,
  offset: { x: 215, y: 168 },
  baseFacing: -1,
  hitFrame: 2,
  sprites: {
    idle:    { imageSrc: './assets/images/kenji/Idle.png', framesMax: 4 },
    run:     { imageSrc: './assets/images/kenji/Run.png', framesMax: 8 },
    jump:    { imageSrc: './assets/images/kenji/Jump.png', framesMax: 2 },
    fall:    { imageSrc: './assets/images/kenji/Fall.png', framesMax: 2 },
    attack1: { imageSrc: './assets/images/kenji/Attack1.png', framesMax: 4 },
    attack2: { imageSrc: './assets/images/kenji/Attack2.png', framesMax: 4 },
    takeHit: { imageSrc: './assets/images/kenji/Take hit.png', framesMax: 3 },
    death:   { imageSrc: './assets/images/kenji/Death.png', framesMax: 7 }
  },
  attackBox: { offset: { x: -125, y: 50 }, width: 175, height: 50 },
  // RISING CRESCENT: a tall arc that also catches opponents in the air
  special: {
    damage: 24, hitFrame: 1, knock: 10, cooldown: 240, sound: 'swing',
    attackBox: { offset: { x: -175, y: -50 }, width: 225, height: 200 }
  }
})

// Stage 2 villain: a hulking oni-masked warrior monk with an iron kanabo club.
// Slow, heavy and hard to stagger, but every blow lands like a falling temple bell.
const onimaru = new Fighter({
  name: 'ONIMARU',
  position: { x: 770, y: 0 },
  imageSrc: './assets/images/onimaru/Idle.png',
  framesMax: 6,
  scale: 2.5,
  width: 60,
  offset: { x: 220, y: 168 },
  baseFacing: 1,
  startFacing: -1,
  hitFrame: 3,
  stats: { damage: 34, speed: 3.6, jump: -16.5, maxHealth: 160, weight: 2, heavy: true, armor: true },
  sprites: {
    idle:    { imageSrc: './assets/images/onimaru/Idle.png', framesMax: 6, framesHold: 8 },
    run:     { imageSrc: './assets/images/onimaru/Run.png', framesMax: 8, framesHold: 6 },
    jump:    { imageSrc: './assets/images/onimaru/Jump.png', framesMax: 2 },
    fall:    { imageSrc: './assets/images/onimaru/Fall.png', framesMax: 2 },
    attack1: { imageSrc: './assets/images/onimaru/Attack1.png', framesMax: 6, framesHold: 6 },
    takeHit: { imageSrc: './assets/images/onimaru/Take Hit.png', framesMax: 4 },
    death:   { imageSrc: './assets/images/onimaru/Death.png', framesMax: 8, framesHold: 7 }
  },
  attackBox: { offset: { x: 40, y: -10 }, width: 150, height: 150 }
})

// Stage 3 boss: TETSURYU, the Iron Dragon. An armored warlord with a long naginata.
// Below half health he ignites: faster, harder hitting, and he starts breathing fire.
const tetsuryu = new Fighter({
  name: 'TETSURYU',
  position: { x: 770, y: 0 },
  imageSrc: './assets/images/tetsuryu/Idle.png',
  framesMax: 6,
  scale: 2.5,
  width: 60,
  offset: { x: 220, y: 168 },
  baseFacing: 1,
  startFacing: -1,
  hitFrame: 3,
  // poise: after a stagger he shrugs off further hits for 0.75 s. In phase 2 he is also armored mid-swing.
  stats: { damage: 22, speed: 4.2, jump: -17, maxHealth: 200, weight: 1.6, poise: 45 },
  phase2: { at: 0.5, stats: { damage: 26, speed: 5.4, armor: true }, holdScale: 0.8 },
  sprites: {
    idle:    { imageSrc: './assets/images/tetsuryu/Idle.png', framesMax: 6, framesHold: 8 },
    run:     { imageSrc: './assets/images/tetsuryu/Run.png', framesMax: 8, framesHold: 5 },
    jump:    { imageSrc: './assets/images/tetsuryu/Jump.png', framesMax: 2 },
    fall:    { imageSrc: './assets/images/tetsuryu/Fall.png', framesMax: 2 },
    attack1: { imageSrc: './assets/images/tetsuryu/Attack1.png', framesMax: 6, framesHold: 6 },
    // a long, glowing inhale (the tell) before the flame
    attack2: { imageSrc: './assets/images/tetsuryu/Attack2.png', framesMax: 8, holds: [16, 16, 5, 6, 6, 6, 6, 6] },
    takeHit: { imageSrc: './assets/images/tetsuryu/Take Hit.png', framesMax: 4 },
    death:   { imageSrc: './assets/images/tetsuryu/Death.png', framesMax: 8, framesHold: 7 }
  },
  attackBox: { offset: { x: 50, y: -20 }, width: 180, height: 110 },
  // DRAGON'S BREATH (phase 2 only): a long cone of fire at head height. Jump it or stay out of reach.
  special: {
    damage: 28, hitFrame: 3, knock: 10, cooldown: 200, sound: 'fire', phase2Only: true,
    attackBox: { offset: { x: 80, y: -45 }, width: 320, height: 115 }
  }
})

// ---------- Stages ----------
const lantern = x => new Sprite({
  position: { x, y: GROUND_LINE - 128 }, imageSrc: './assets/images/temple/lantern.png', scale: 2, framesMax: 6, framesHold: 8
})
const brazier = x => new Sprite({
  position: { x, y: GROUND_LINE - 144 }, imageSrc: './assets/images/forge/brazier.png', scale: 2, framesMax: 6, framesHold: 6
})
const STAGES = [
  {
    name: 'Forest Road', rival: enemy, music: 0, petals: false,
    background: new Sprite({ position: { x: -MAX_SIDE, y: 0 }, imageSrc: './assets/images/background_wide.png' }),
    props: [new Sprite({ position: { x: 600, y: 128 }, imageSrc: './assets/images/shop.png', scale: 2.75, framesMax: 6 })]
  },
  {
    name: 'Kurayama Temple', rival: onimaru, music: 1, petals: true,
    background: new Sprite({ position: { x: -MAX_SIDE, y: 0 }, imageSrc: './assets/images/temple/background_wide.png' }),
    props: [lantern(300), lantern(640)]
  },
  {
    name: 'Kurogane Forge', rival: tetsuryu, music: 2, embers: true, time: 80,
    outro: 'The Iron Dragon has fallen. His forge, and his name, are yours.',
    background: new Sprite({ position: { x: -MAX_SIDE, y: 0 }, imageSrc: './assets/images/forge/background_wide.png' }),
    props: [
      brazier(250), brazier(700),
      new Sprite({ position: { x: 872, y: 392 }, imageSrc: './assets/images/forge/furnace.png', scale: 2, framesMax: 6, framesHold: 7 })
    ]
  }
]
STAGES[1].props[1].framesElapsed = 3   // keep the flames out of step
STAGES[2].props[1].framesElapsed = 4

let stageIndex = 0
let stage = STAGES[0]

const cpu = new CpuController(enemy, player)

function setStage(i) {
  stageIndex = i
  stage = STAGES[i]
  enemy = stage.rival
  cpu.self = enemy
  enemy.reset()
  game.petals = stage.petals ? makePetals(62) : []
  game.embers = stage.embers ? makeEmbers(54) : []
}

// ---------- Game state ----------
const game = {
  state: 'menu',      // menu | countdown | fight | over
  paused: false,
  mode: 'two',        // 'one' = vs CPU, 'two' = local versus
  pendingMode: 'two', // mode chosen in the menus, before the stage is picked
  level: 'normal',
  timeLeft: ROUND_TIME,
  frame: 0,
  countdownFrames: 0,
  overFrames: 0,
  shake: 0,
  sparks: [],
  petals: [],
  embers: [],   // stage embers rising from the forge
  aura: []      // embers streaming off an enraged boss
}

// ---------- Menus ----------
function showMenu(name) {
  for (const k in ui.menus) ui.menus[k].classList.toggle('hidden', k !== name)
  const firstBtn = name && ui.menus[name].querySelector('button:not(.hidden)')
  if (firstBtn && !Input.isTouchDevice()) firstBtn.focus({ preventScroll: true })
}

document.querySelectorAll('.overlay button').forEach(btn => {
  btn.addEventListener('click', () => {
    Sound.init()
    Sound.sfx.click()
    const a = btn.dataset.action
    if (a === 'one') { game.pendingMode = 'one'; showMenu('difficulty') }
    else if (a === 'two') { game.pendingMode = 'two'; showMenu('stage') }
    else if (['easy', 'normal', 'hard'].includes(a)) { game.level = a; showMenu('stage') }
    else if (a.startsWith('stage')) { setStage(+a.slice(5)); startMatch(game.pendingMode) }
    else if (a === 'next') { setStage(stageIndex + 1); startMatch('one') }
    else if (a === 'controls') showMenu('controls')
    else if (a === 'back') showMenu('main')
    else if (a === 'resume') togglePause(false)
    else if (a === 'restart') startMatch(game.mode)
    else if (a === 'quit') toMainMenu()
  })
})

function startMatch(mode) {
  game.mode = mode
  Input.setMode(mode)
  cpu.setLevel(game.level)
  cpu.reset()
  player.reset()
  enemy.reset()
  game.timeLeft = stage.time || ROUND_TIME
  game.frame = 0
  game.sparks = []
  game.aura = []
  game.shake = 0
  game.paused = false
  game.state = 'countdown'
  game.countdownFrames = 0
  ui.p1Health.style.width = '100%'
  ui.p2Health.style.width = '100%'
  ui.p2name.textContent = mode === 'one' ? `${enemy.name} · CPU ${game.level.toUpperCase()}` : enemy.name
  ui.timer.textContent = game.timeLeft
  ui.timer.classList.remove('low')
  ui.p1Special.parentElement.classList.toggle('hidden', !player.special)
  ui.p2Special.parentElement.classList.toggle('hidden', !enemy.special)
  Input.setSpecials({ p1: !!player.special, p2: !!enemy.special })
  lastCharge.p1 = lastCharge.p2 = null
  updateSpecialUI()
  ui.hud.classList.remove('hidden')
  ui.btnPause.classList.remove('hidden')
  showMenu(null)
  Input.showTouch(true)
  updateRotateHint()
  Sound.stopMusic()
  Sound.setTempo(1)
  Sound.startMusic(stage.music)
}

function toMainMenu() {
  game.state = 'menu'
  game.paused = false
  player.reset(); enemy.reset()
  ui.hud.classList.add('hidden')
  ui.btnPause.classList.add('hidden')
  ui.banner.textContent = ''
  Input.showTouch(false)
  Sound.stopMusic()
  showMenu('main')
}

function togglePause(force) {
  if (game.state !== 'fight' && game.state !== 'countdown') return
  const want = typeof force === 'boolean' ? force : !game.paused
  if (want === game.paused) return
  game.paused = want
  Input.clear()
  if (want) { Sound.stopMusic(); showMenu('pause') }
  else { Sound.startMusic(stage.music); showMenu(null) }
}
Input.onPause(() => {
  if (['controls', 'difficulty', 'stage'].some(k => !ui.menus[k].classList.contains('hidden'))) { showMenu('main'); return }
  togglePause()
})
ui.btnPause.addEventListener('click', () => { Sound.init(); togglePause() })
document.addEventListener('visibilitychange', () => { if (document.hidden) togglePause(true) })

// ---------- Sound toggles ----------
function refreshSoundButtons() {
  ui.btnSound.classList.toggle('muted', !Sound.sfxOn)
  ui.btnMusic.classList.toggle('muted', !Sound.musicOn)
}
function toggleSfx() { Sound.init(); Sound.setSfx(!Sound.sfxOn); refreshSoundButtons(); Sound.sfx.click() }
function toggleMusic() { Sound.init(); Sound.setMusic(!Sound.musicOn); refreshSoundButtons() }
ui.btnSound.addEventListener('click', toggleSfx)
ui.btnMusic.addEventListener('click', toggleMusic)
Input.onToggleSfx(toggleSfx)
Input.onToggleMusic(toggleMusic)
refreshSoundButtons()

// ---------- Banner ----------
function banner(text, small = false) {
  ui.banner.textContent = text
  ui.banner.classList.toggle('title', small)
  ui.banner.classList.remove('pop')
  void ui.banner.offsetWidth  // restart the CSS animation
  ui.banner.classList.add('pop')
}

// ---------- Rules ----------
function controlFighter(f, opp, dir, actions) {
  f.velocity.x = 0
  if (f.busy) return
  // face your opponent (but don't spin around mid-swing)
  if (!f.attacking && Math.abs(opp.center - f.center) > 4) f.facing = Math.sign(opp.center - f.center)

  if (dir) {
    f.velocity.x = dir * f.stats.speed
    f.switchSprite('run')
  } else {
    f.switchSprite('idle')
  }
  if (actions.jump && f.jump()) Sound.sfx.jump()
  if (actions.attack && f.attack()) f.stats.heavy ? Sound.sfx.heavySwing() : Sound.sfx.swing()
  else if (actions.special && f.specialAttack()) Sound.sfx[f.special.sound || 'swing']()

  if (f.velocity.y < 0) f.switchSprite('jump')
  else if (f.velocity.y > 0) f.switchSprite('fall')
}

function resolveAttack(attacker, defender) {
  const move = attacker.move
  if (!attacker.isAttacking || !move) { attacker.isAttacking = false; return }
  if (attacker.framesCurrent !== move.hitFrame) return
  attacker.isAttacking = false
  if (move.heavy) { Sound.sfx.smash(); game.shake = Math.max(game.shake, 5) }   // the club hits the dirt
  if (defender.health <= 0) return
  if (rectangularCollision({ rectangle1: attacker, rectangle2: defender })) {
    const big = move.heavy || attacker.is('attack2')
    defender.takeHit(move.damage, Math.sign(defender.center - attacker.center) || attacker.facing, move.knock)
    const bar = defender === player ? ui.p1Health : ui.p2Health
    bar.style.width = defender.healthPct + '%'
    game.shake = big ? 16 : 10
    spawnSparks(defender.center, defender.position.y + 70, attacker.facing, attacker.special && attacker.special.sound === 'fire' && attacker.is('attack2'))
    if (defender.health <= 0) Sound.sfx.ko()
    else Sound.sfx.hit()
    if (defender.justEnraged) onEnrage(defender)
  }
}

// the boss crosses into phase 2
function onEnrage(f) {
  f.justEnraged = false
  banner('THE DRAGON AWAKENS', true)
  Sound.sfx.roar()
  Sound.setTempo(1.18)
  game.shake = 26
  for (let i = 0; i < 40; i++) game.aura.push(newAuraEmber(f, rand(-6, 6), rand(-9, -2)))
}

// ---------- Special-move meters (HUD) and touch-button cooldown rings ----------
const lastCharge = { p1: null, p2: null }
function updateSpecialUI() {
  for (const [pid, f, bar] of [['p1', player, ui.p1Special], ['p2', enemy, ui.p2Special]]) {
    if (!f.special) continue
    const charge = Math.round(f.specialCharge * 50) / 50   // 0 = ready
    if (charge === lastCharge[pid]) continue
    lastCharge[pid] = charge
    bar.style.width = (1 - charge) * 100 + '%'
    bar.parentElement.classList.toggle('ready', charge === 0)
    const locked = !!f.special.phase2Only && !f.enraged
    bar.parentElement.classList.toggle('locked', locked)
    Input.setSpecialCharge(pid, charge, locked)
  }
}

// keep fighters from walking through each other while both are standing
function separate() {
  const overlapX = (player.width + enemy.width) / 2 - Math.abs(player.center - enemy.center)
  const verticalOverlap = Math.abs(player.position.y - enemy.position.y) < 100
  if (overlapX > 0 && verticalOverlap && !player.dead && !enemy.dead) {
    const push = overlapX / 2
    const s = Math.sign(player.center - enemy.center) || -1
    player.position.x = clamp(player.position.x + push * s, 10, ARENA_W - player.width - 10)
    enemy.position.x = clamp(enemy.position.x - push * s, 10, ARENA_W - enemy.width - 10)
  }
}

function spawnSparks(x, y, dir, fire = false) {
  for (let i = 0; i < (fire ? 22 : 14); i++) {
    game.sparks.push({ x, y, vx: dir * rand(1, 7) + rand(-2, 2), vy: rand(-6, 2), life: rand(14, 26), fire })
  }
}

// ---------- Rising embers (forge stage) and the enraged boss's aura ----------
function makeEmbers(n) {
  return Array.from({ length: n }, (_, i) => respawnEmber({ front: i % 4 === 0 }, true))
}
function respawnEmber(e, anywhere = false) {
  const fromForge = Math.random() < 0.45
  e.x = fromForge ? rand(840, 960) : rand(-MAX_SIDE, ARENA_W + MAX_SIDE)
  e.y = anywhere ? rand(80, GROUND_LINE) : fromForge ? rand(380, 440) : rand(GROUND_LINE - 30, GROUND_LINE + 10)
  e.vx = rand(-0.6, 0.15); e.vy = rand(-1.3, -0.45)
  e.ph = rand(0, Math.PI * 2)
  e.top = rand(40, 260)
  return e
}
function updateEmbers() {
  for (const e of game.embers) {
    e.ph += 0.12
    e.x += e.vx + Math.sin(e.ph) * 0.4
    e.y += e.vy
    if (e.y < e.top || e.x < -MAX_SIDE - 10) respawnEmber(e)
  }
  for (const a of game.aura) { a.x += a.vx; a.y += a.vy; a.vy *= 0.98; a.life-- }
  game.aura = game.aura.filter(a => a.life > 0)
  if (game.state !== 'menu' && enemy.enraged && !enemy.dead && game.frame % 2 === 0) game.aura.push(newAuraEmber(enemy))
}
function newAuraEmber(f, vx = rand(-0.6, 0.6), vy = rand(-2.6, -1.2)) {
  return { x: f.center + rand(-28, 28), y: f.position.y + rand(10, 150), vx, vy, life: rand(18, 34) }
}
function drawEmbers(front) {
  for (const e of game.embers) {
    if (e.front !== front) continue
    const hot = Math.sin(e.ph * 1.7) > 0.2
    c.fillStyle = hot ? '#ffc95a' : '#f06a24'
    const s = front ? 3 : 2
    c.fillRect(Math.round(e.x), Math.round(e.y), s, s)
  }
}
function drawAura() {
  for (const a of game.aura) {
    c.fillStyle = a.life > 22 ? '#ffe08a' : a.life > 10 ? '#ff8a2a' : '#c0361c'
    c.fillRect(Math.round(a.x), Math.round(a.y), 3, 3)
  }
}

// ---------- Falling sakura petals (temple stage) ----------
function makePetals(n) {
  return Array.from({ length: n }, (_, i) => respawnPetal({ front: i % 4 === 0 }, true))
}
function respawnPetal(p, anywhere = false) {
  const fromTree = Math.random() < 0.6
  p.x = anywhere ? rand(-MAX_SIDE, ARENA_W + MAX_SIDE) : fromTree ? rand(-80, 240) : rand(-MAX_SIDE - 60, ARENA_W * 0.7)
  p.y = anywhere ? rand(0, GROUND_LINE) : fromTree ? rand(60, 240) : rand(-30, -5)
  p.vx = rand(0.5, 1.4); p.vy = rand(0.45, 1.0)
  p.ph = rand(0, Math.PI * 2); p.spin = rand(0.04, 0.09)
  p.color = Math.random() < 0.5 ? '#f4cde4' : Math.random() < 0.6 ? '#e2a6cf' : '#c27aab'
  return p
}
function updatePetals() {
  for (const p of game.petals) {
    p.ph += p.spin
    p.x += p.vx + Math.sin(p.ph) * 0.7
    p.y += p.vy + Math.cos(p.ph * 0.7) * 0.25
    if (p.y > GROUND_LINE + 4 || p.x > ARENA_W + MAX_SIDE + 10) respawnPetal(p)
  }
}
function drawPetals(front) {
  for (const p of game.petals) {
    if (p.front !== front) continue
    c.fillStyle = p.color
    const flat = Math.sin(p.ph) > 0   // flutter: alternate between a wide and a tall petal
    const s = p.front ? 2 : 1
    c.fillRect(Math.round(p.x), Math.round(p.y), (flat ? 4 : 2) * s, (flat ? 2 : 4) * s)
  }
}

function endRound(reason) {
  game.state = 'over'
  game.overFrames = 0
  Input.clear()
  ui.timer.classList.remove('low')
  // compare health as a share of each fighter's pool (Onimaru has more health than Mack)
  const p1Won = player.healthPct > enemy.healthPct
  const cleared = game.mode === 'one' && p1Won && stageIndex === STAGES.length - 1
  const hasNext = game.mode === 'one' && p1Won && !cleared
  let text
  if (player.healthPct === enemy.healthPct) text = 'Tie'
  else if (game.mode === 'one') text = cleared ? 'Victory!' : p1Won ? 'You Win!' : 'You Lose'
  else text = p1Won ? 'Player 1 Wins' : 'Player 2 Wins'
  ui.resultText.textContent = text
  ui.resultSub.textContent = (reason === 'ko' ? 'K.O.!' : 'Time up!') +
    (cleared ? ' ' + (stage.outro || `${enemy.name} has fallen.`) : '')
  ui.btnNext.classList.toggle('hidden', !hasNext)
  if (hasNext) ui.btnNext.textContent = `Next: ${STAGES[stageIndex + 1].name}`
  banner(reason === 'ko' ? 'K.O.' : 'TIME')
  Sound.stopMusic()
}

// ---------- Fixed-timestep loop (same speed on 60Hz and 120Hz+ screens) ----------
const STEP_MS = 1000 / 60
let last = performance.now()
let acc = 0

function tick(now) {
  requestAnimationFrame(tick)
  acc += Math.min(now - last, 250)
  last = now
  let steps = 0
  while (acc >= STEP_MS && steps < 5) { update(); acc -= STEP_MS; steps++ }
  if (steps === 5) acc = 0
  render()
}

function update() {
  Input.pollGamepads()
  if (game.paused) return
  for (const p of stage.props) p.step()
  updatePetals()
  updateEmbers()

  if (game.state === 'menu') {
    // idle attract-mode animation behind the menu
    player.step(ARENA_W); enemy.step(ARENA_W)
    player.switchSprite('idle'); enemy.switchSprite('idle')
    return
  }

  game.frame++
  let p1Actions = { jump: false, attack: false, special: false }, p2Actions = { jump: false, attack: false, special: false }
  let p1Dir = 0, p2Dir = 0

  if (game.state === 'countdown') {
    const f = game.countdownFrames++
    if (f === 0) banner(stage.name, true)
    const marks = { 50: '3', 95: '2', 140: '1' }
    if (marks[f] !== undefined) { banner(marks[f]); Sound.sfx.beep(false) }
    if (f === 185) { banner('FIGHT!'); Sound.sfx.fight(); game.state = 'fight'; game.frame = 0 }
    Input.consume('p1'); Input.consume('p2')
  } else if (game.state === 'fight') {
    p1Actions = Input.consume('p1'); p1Dir = Input.dir('p1')
    if (game.mode === 'one') {
      Input.consume('p2')
      const ai = cpu.step()
      p2Dir = ai.dir; p2Actions = ai
    } else {
      p2Actions = Input.consume('p2'); p2Dir = Input.dir('p2')
    }
    // round clock
    if (game.frame % 60 === 0) {
      game.timeLeft--
      ui.timer.textContent = game.timeLeft
      if (game.timeLeft <= 10 && game.timeLeft > 0) { ui.timer.classList.add('low'); Sound.sfx.beep(game.timeLeft <= 3) }
      if (game.timeLeft <= 0) endRound('time')
    }
  } else if (game.state === 'over') {
    game.overFrames++
    if (game.overFrames === 90) {
      const winnerExists = player.healthPct !== enemy.healthPct
      if (winnerExists) Sound.sfx.victory()
      showMenu('over')
    }
  }

  const fighting = game.state === 'fight'
  controlFighter(player, enemy, fighting ? p1Dir : 0, p1Actions)
  controlFighter(enemy, player, fighting ? p2Dir : 0, p2Actions)

  const p1Air = !player.onGround, p2Air = !enemy.onGround
  player.step(ARENA_W)
  enemy.step(ARENA_W)
  if (p1Air && player.onGround) Sound.sfx.land()
  if (p2Air && enemy.onGround) Sound.sfx.land()
  separate()

  if (game.state === 'fight') {
    resolveAttack(player, enemy)
    resolveAttack(enemy, player)
    if (player.health <= 0 || enemy.health <= 0) endRound('ko')
  }

  // a white flash for hits that don't stagger; the enraged boss smoulders
  for (const f of [player, enemy]) {
    f.tint = f.flash > 0 ? 'rgba(255, 255, 255, 0.75)'
      : f.enraged && !f.dead ? `rgba(255, 86, 24, ${(0.2 + 0.1 * Math.sin(game.frame * 0.15)).toFixed(3)})` : null
  }
  updateSpecialUI()

  for (const s of game.sparks) { s.x += s.vx; s.y += s.vy; s.vy += 0.4; s.life-- }
  game.sparks = game.sparks.filter(s => s.life > 0)
  if (game.shake > 0) game.shake--
}

function render() {
  c.save()
  if (game.shake > 0) c.translate(rand(-1, 1) * game.shake * 0.6, rand(-1, 1) * game.shake * 0.4)
  c.translate(SIDE, 0)   // arena coordinates from here on
  const fullX = -SIDE - 20, fullW = canvas.width + 40
  c.fillStyle = '#000'
  c.fillRect(fullX, -20, fullW, canvas.height + 40)
  stage.background.draw(c)
  for (const p of stage.props) p.draw(c)
  drawPetals(false)
  drawEmbers(false)
  c.fillStyle = 'rgba(255, 255, 255, 0.15)'   // contrast between fighters and background
  c.fillRect(fullX, -20, fullW, canvas.height + 40)
  // draw the attacker on top so the weapon is visible
  if (player.attacking && !enemy.attacking) { enemy.draw(c); player.draw(c) } else { player.draw(c); enemy.draw(c) }
  drawAura()
  drawPetals(true)
  drawEmbers(true)
  for (const s of game.sparks) {
    c.fillStyle = s.life > 10 ? (s.fire ? '#ffc95a' : '#fff7c2') : (s.fire ? '#e0461c' : '#fb923c')
    c.fillRect(s.x, s.y, 4, 4)
  }
  c.restore()
}

// ---------- Fill wide screens ----------
// #game stays the 16:9 arena box (HUD and menus are laid out on it). The canvas reaches past it
// on both sides, up to MAX_SIDE of scenery, and --side tells the CSS how far (in CSS px).
function fitScreen() {
  const box = document.getElementById('game').getBoundingClientRect()
  if (!box.width) return
  const viewW = document.documentElement.clientWidth
  const perCss = ARENA_W / box.width                      // canvas px per CSS px
  const side = Math.max(0, Math.min(MAX_SIDE, Math.floor(((viewW - box.width) / 2) * perCss)))
  if (side !== SIDE || canvas.width !== ARENA_W + 2 * side) {
    SIDE = side
    canvas.width = ARENA_W + 2 * side    // resizing clears the context's settings
    c.imageSmoothingEnabled = false
  }
  const sideCss = SIDE / perCss
  document.documentElement.style.setProperty('--side', sideCss.toFixed(2) + 'px')
  document.body.classList.toggle('wide', SIDE > 0)
}
new ResizeObserver(fitScreen).observe(document.getElementById('game'))
window.addEventListener('resize', fitScreen)
window.addEventListener('orientationchange', () => setTimeout(fitScreen, 250))
fitScreen()

// ---------- Mobile niceties ----------
function updateRotateHint() {
  const portraitPhone = window.matchMedia('(orientation: portrait) and (pointer: coarse)').matches
  ui.rotateHint.classList.toggle('hidden', !(portraitPhone && game.state !== 'menu'))
}
window.addEventListener('resize', updateRotateHint)
document.addEventListener('gesturestart', e => e.preventDefault())   // stop iOS pinch-zoom
document.addEventListener('dblclick', e => e.preventDefault())

// ---------- Go ----------
showMenu('main')
requestAnimationFrame(tick)
