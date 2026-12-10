// ============ Iron Dragon — main game ============
const canvas = document.getElementById('canvas')
const c = canvas.getContext('2d')
canvas.width = 1024
canvas.height = 576
c.imageSmoothingEnabled = false

const ROUND_TIME = 60
const DAMAGE = 20
const MOVE_SPEED = 5

const $ = id => document.getElementById(id)
const ui = {
  hud: $('hud'), timer: $('timer'), banner: $('banner'),
  p1Health: $('playerHealth'), p2Health: $('enemyHealth'), p2name: $('p2name'),
  btnPause: $('btnPause'), btnSound: $('btnSound'), btnMusic: $('btnMusic'),
  rotateHint: $('rotateHint'), resultText: $('resultText'), resultSub: $('resultSub'),
  menus: {
    main: $('menuMain'), difficulty: $('menuDifficulty'), controls: $('menuControls'),
    pause: $('menuPause'), over: $('menuOver')
  }
}

// ---------- Scenery ----------
const background = new Sprite({ position: { x: 0, y: 0 }, imageSrc: './assets/images/background.png' })
const shop = new Sprite({ position: { x: 600, y: 128 }, imageSrc: './assets/images/shop.png', scale: 2.75, framesMax: 6 })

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
    takeHit: { imageSrc: './assets/images/samuraiMack/Take Hit - white silhouette.png', framesMax: 4 },
    death:   { imageSrc: './assets/images/samuraiMack/Death.png', framesMax: 6 }
  },
  attackBox: { offset: { x: 100, y: 50 }, width: 150, height: 50 }
})

const enemy = new Fighter({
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
    takeHit: { imageSrc: './assets/images/kenji/Take hit.png', framesMax: 3 },
    death:   { imageSrc: './assets/images/kenji/Death.png', framesMax: 7 }
  },
  attackBox: { offset: { x: -125, y: 50 }, width: 175, height: 50 }
})

const cpu = new CpuController(enemy, player)

// ---------- Game state ----------
const game = {
  state: 'menu',      // menu | countdown | fight | over
  paused: false,
  mode: 'two',        // 'one' = vs CPU, 'two' = local versus
  level: 'normal',
  timeLeft: ROUND_TIME,
  frame: 0,
  countdownFrames: 0,
  overFrames: 0,
  shake: 0,
  sparks: []
}

// ---------- Menus ----------
function showMenu(name) {
  for (const k in ui.menus) ui.menus[k].classList.toggle('hidden', k !== name)
  const firstBtn = name && ui.menus[name].querySelector('button')
  if (firstBtn && !Input.isTouchDevice()) firstBtn.focus({ preventScroll: true })
}

document.querySelectorAll('.overlay button').forEach(btn => {
  btn.addEventListener('click', () => {
    Sound.init()
    Sound.sfx.click()
    const a = btn.dataset.action
    if (a === 'one') showMenu('difficulty')
    else if (a === 'two') startMatch('two')
    else if (['easy', 'normal', 'hard'].includes(a)) { game.level = a; startMatch('one') }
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
  game.timeLeft = ROUND_TIME
  game.frame = 0
  game.sparks = []
  game.shake = 0
  game.paused = false
  game.state = 'countdown'
  game.countdownFrames = 0
  ui.p1Health.style.width = '100%'
  ui.p2Health.style.width = '100%'
  ui.p2name.textContent = mode === 'one' ? `KENJI · CPU ${game.level.toUpperCase()}` : 'KENJI'
  ui.timer.textContent = ROUND_TIME
  ui.timer.classList.remove('low')
  ui.hud.classList.remove('hidden')
  ui.btnPause.classList.remove('hidden')
  showMenu(null)
  Input.showTouch(true)
  updateRotateHint()
  Sound.stopMusic()
  Sound.startMusic()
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
  else { Sound.startMusic(); showMenu(null) }
}
Input.onPause(() => {
  if (!ui.menus.controls.classList.contains('hidden') || !ui.menus.difficulty.classList.contains('hidden')) { showMenu('main'); return }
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
function banner(text) {
  ui.banner.textContent = text
  ui.banner.classList.remove('pop')
  void ui.banner.offsetWidth  // restart the CSS animation
  ui.banner.classList.add('pop')
}

// ---------- Rules ----------
function controlFighter(f, opp, dir, actions) {
  f.velocity.x = 0
  if (f.busy) return
  // face your opponent (but don't spin around mid-swing)
  if (!f.is('attack1') && Math.abs(opp.center - f.center) > 4) f.facing = Math.sign(opp.center - f.center)

  if (dir) {
    f.velocity.x = dir * MOVE_SPEED
    f.switchSprite('run')
  } else {
    f.switchSprite('idle')
  }
  if (actions.jump && f.jump()) Sound.sfx.jump()
  if (actions.attack && f.attack()) Sound.sfx.swing()

  if (f.velocity.y < 0) f.switchSprite('jump')
  else if (f.velocity.y > 0) f.switchSprite('fall')
}

function resolveAttack(attacker, defender) {
  if (!attacker.isAttacking || !attacker.is('attack1')) { attacker.isAttacking = false; return }
  if (attacker.framesCurrent !== attacker.hitFrame) return
  attacker.isAttacking = false
  if (defender.health <= 0) return
  if (rectangularCollision({ rectangle1: attacker, rectangle2: defender })) {
    defender.takeHit(DAMAGE, Math.sign(defender.center - attacker.center) || attacker.facing)
    const bar = defender === player ? ui.p1Health : ui.p2Health
    bar.style.width = defender.health + '%'
    game.shake = 10
    spawnSparks(defender.center, defender.position.y + 70, attacker.facing)
    if (defender.health <= 0) Sound.sfx.ko()
    else Sound.sfx.hit()
  }
}

// keep fighters from walking through each other while both are standing
function separate() {
  const overlapX = player.width - Math.abs(player.center - enemy.center)
  const verticalOverlap = Math.abs(player.position.y - enemy.position.y) < 100
  if (overlapX > 0 && verticalOverlap && !player.dead && !enemy.dead) {
    const push = overlapX / 2
    const s = Math.sign(player.center - enemy.center) || -1
    player.position.x = clamp(player.position.x + push * s, 10, canvas.width - player.width - 10)
    enemy.position.x = clamp(enemy.position.x - push * s, 10, canvas.width - enemy.width - 10)
  }
}

function spawnSparks(x, y, dir) {
  for (let i = 0; i < 14; i++) {
    game.sparks.push({ x, y, vx: dir * rand(1, 7) + rand(-2, 2), vy: rand(-6, 2), life: rand(14, 26) })
  }
}

function endRound(reason) {
  game.state = 'over'
  game.overFrames = 0
  Input.clear()
  ui.timer.classList.remove('low')
  let text
  if (player.health === enemy.health) text = 'Tie'
  else if (game.mode === 'one') text = player.health > enemy.health ? 'You Win!' : 'You Lose'
  else text = player.health > enemy.health ? 'Player 1 Wins' : 'Player 2 Wins'
  ui.resultText.textContent = text
  ui.resultSub.textContent = reason === 'ko' ? 'K.O.!' : 'Time up!'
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
  shop.step()

  if (game.state === 'menu') {
    // idle attract-mode animation behind the menu
    player.step(canvas.width); enemy.step(canvas.width)
    player.switchSprite('idle'); enemy.switchSprite('idle')
    return
  }

  game.frame++
  let p1Actions = { jump: false, attack: false }, p2Actions = { jump: false, attack: false }
  let p1Dir = 0, p2Dir = 0

  if (game.state === 'countdown') {
    const f = game.countdownFrames++
    const marks = { 0: '3', 45: '2', 90: '1' }
    if (marks[f] !== undefined) { banner(marks[f]); Sound.sfx.beep(false) }
    if (f === 135) { banner('FIGHT!'); Sound.sfx.fight(); game.state = 'fight'; game.frame = 0 }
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
      const winnerExists = player.health !== enemy.health
      if (winnerExists) Sound.sfx.victory()
      showMenu('over')
    }
  }

  const fighting = game.state === 'fight'
  controlFighter(player, enemy, fighting ? p1Dir : 0, p1Actions)
  controlFighter(enemy, player, fighting ? p2Dir : 0, p2Actions)

  const p1Air = !player.onGround, p2Air = !enemy.onGround
  player.step(canvas.width)
  enemy.step(canvas.width)
  if (p1Air && player.onGround) Sound.sfx.land()
  if (p2Air && enemy.onGround) Sound.sfx.land()
  separate()

  if (game.state === 'fight') {
    resolveAttack(player, enemy)
    resolveAttack(enemy, player)
    if (player.health <= 0 || enemy.health <= 0) endRound('ko')
  }

  for (const s of game.sparks) { s.x += s.vx; s.y += s.vy; s.vy += 0.4; s.life-- }
  game.sparks = game.sparks.filter(s => s.life > 0)
  if (game.shake > 0) game.shake--
}

function render() {
  c.save()
  if (game.shake > 0) c.translate(rand(-1, 1) * game.shake * 0.6, rand(-1, 1) * game.shake * 0.4)
  c.fillStyle = '#000'
  c.fillRect(-20, -20, canvas.width + 40, canvas.height + 40)
  background.draw(c)
  shop.draw(c)
  c.fillStyle = 'rgba(255, 255, 255, 0.15)'   // contrast between fighters and background
  c.fillRect(-20, -20, canvas.width + 40, canvas.height + 40)
  // draw the attacker on top so the sword is visible
  if (player.isAttacking) { enemy.draw(c); player.draw(c) } else { player.draw(c); enemy.draw(c) }
  for (const s of game.sparks) {
    c.fillStyle = s.life > 10 ? '#fff7c2' : '#fb923c'
    c.fillRect(s.x, s.y, 4, 4)
  }
  c.restore()
}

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
