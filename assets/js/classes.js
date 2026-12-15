// ============ Sprite: draws (and optionally animates) a sprite sheet ============
class Sprite {
  constructor({ position, imageSrc, scale = 1, framesMax = 1, offset = { x: 0, y: 0 }, framesHold = 5 }) {
    this.position = position
    this.width = 50
    this.height = 150
    this.image = new Image()
    this.image.src = imageSrc
    this.scale = scale
    this.framesMax = framesMax
    this.framesCurrent = 0
    this.framesElapsed = 0
    this.framesHold = framesHold
    this.offset = offset
    this.flipped = false
    this.tint = null   // e.g. 'rgba(255, 90, 20, 0.3)' to wash the sprite in a colour
  }

  draw(c) {
    let img = this.image
    if (!img.complete || !img.naturalWidth) return
    let fw = img.width / this.framesMax
    let sx = this.framesCurrent * fw
    if (this.tint) {
      // copy the current frame to a buffer and wash it in the tint, keeping its alpha
      const buf = Sprite.tintBuffer || (Sprite.tintBuffer = document.createElement('canvas'))
      buf.width = fw; buf.height = img.height
      const b = buf.getContext('2d')
      b.drawImage(img, sx, 0, fw, img.height, 0, 0, fw, img.height)
      b.globalCompositeOperation = 'source-atop'
      b.fillStyle = this.tint
      b.fillRect(0, 0, fw, img.height)
      img = buf; sx = 0
    }
    const dx = this.position.x - this.offset.x
    const dy = this.position.y - this.offset.y
    const w = fw * this.scale
    const h = img.height * this.scale
    if (this.flipped) {
      // Mirror around the centre of the fighter's body
      const cx = this.position.x + this.width / 2
      c.save()
      c.translate(cx, 0)
      c.scale(-1, 1)
      c.drawImage(img, sx, 0, fw, img.height, dx - cx, dy, w, h)
      c.restore()
    } else {
      c.drawImage(img, sx, 0, fw, img.height, dx, dy, w, h)
    }
  }

  animateFrames() {
    this.framesElapsed++
    if (this.frameHolds) {   // per-frame timing, e.g. a long wind-up before a fast strike
      if (this.framesElapsed >= this.frameHolds[this.framesCurrent]) {
        this.framesElapsed = 0
        this.framesCurrent = this.framesCurrent < this.framesMax - 1 ? this.framesCurrent + 1 : 0
      }
      return
    }
    if (this.framesElapsed % this.framesHold === 0) {
      this.framesCurrent = this.framesCurrent < this.framesMax - 1 ? this.framesCurrent + 1 : 0
    }
  }

  step() { this.animateFrames() }
}

// ============ Fighter ============
const GROUND_Y = 330   // y position where a fighter stands on the ground
const GRAVITY = 0.7

class Fighter extends Sprite {
  // special: optional second move on the 'attack2' sprite:
  //   { damage, hitFrame, attackBox, cooldown (frames), lunge: { frame, speed }, knock, sound, phase2Only }
  // phase2: optional boss phase: { at (health share), stats (overrides), holdScale (animation speed) }
  constructor({ name, position, imageSrc, scale = 1, framesMax = 1, offset, sprites, attackBox, baseFacing = 1, startFacing = baseFacing, hitFrame, width = 50, stats = {}, special = null, phase2 = null }) {
    super({ position, imageSrc, scale, framesMax, offset })
    this.name = name
    this.width = width
    this.startFacing = startFacing
    // damage dealt per hit, walk speed, jump impulse, health pool, knockback resistance
    this.baseStats = { damage: 20, speed: 5, jump: -20, maxHealth: 100, weight: 1, ...stats }
    this.stats = { ...this.baseStats }
    this.special = special && sprites.attack2 ? special : null
    this.phase2 = phase2
    this.startPosition = { ...position }
    this.velocity = { x: 0, y: 0 }
    this.sprites = sprites
    this.baseFacing = baseFacing   // which way the artwork faces: 1 = right, -1 = left
    this.facing = baseFacing
    this.hitFrame = hitFrame       // attack frame on which damage lands
    this.mainBox = attackBox
    this.attackBox = {
      position: { x: position.x, y: position.y },
      offset: attackBox.offset,
      width: attackBox.width,
      height: attackBox.height
    }
    for (const key in this.sprites) {
      this.sprites[key].image = new Image()
      this.sprites[key].image.src = this.sprites[key].imageSrc
    }
    this.reset()
  }

  reset() {
    this.position.x = this.startPosition.x
    this.position.y = this.startPosition.y
    this.velocity.x = 0
    this.velocity.y = 0
    this.health = this.stats.maxHealth
    this.dead = false
    this.isAttacking = false
    this.knockback = 0
    this.dash = 0
    this.lunged = false
    this.cooldown = 0
    this.enraged = false
    this.justEnraged = false
    this.poiseTimer = 0
    this.flash = 0
    this.stats = { ...this.baseStats }
    this.tint = null
    this.wasAirborne = false
    this.facing = this.startFacing
    this.flipped = this.facing !== this.baseFacing
    this.image = this.sprites.idle.image
    this.framesMax = this.sprites.idle.framesMax
    this.framesHold = this.sprites.idle.framesHold || 5
    this.frameHolds = null
    this.framesCurrent = 0
    this.framesElapsed = 0
  }

  get healthPct() { return (this.health / this.stats.maxHealth) * 100 }
  get onGround() { return this.position.y >= GROUND_Y }
  get center() { return this.position.x + this.width / 2 }
  is(name) { return !!this.sprites[name] && this.image === this.sprites[name].image }
  get attacking() { return this.is('attack1') || this.is('attack2') }
  // the move being swung right now, or null
  get move() {
    if (this.is('attack1')) return { hitFrame: this.hitFrame, damage: this.stats.damage, box: this.mainBox, heavy: this.stats.heavy }
    if (this.is('attack2') && this.special) return { ...this.special, box: this.special.attackBox }
    return null
  }
  get specialReady() { return !!this.special && this.cooldown <= 0 && (!this.special.phase2Only || this.enraged) }
  // 0 = ready, 1 = just used (or locked until phase 2)
  get specialCharge() {
    if (!this.special) return 1
    if (this.special.phase2Only && !this.enraged) return 1
    return this.cooldown / this.special.cooldown
  }
  // would this move's box touch the opponent from where we stand? (lunging moves reach further)
  reaches(opp, which = 'attack1') {
    const box = which === 'attack2' ? this.special && this.special.attackBox : this.mainBox
    if (!box) return false
    const extra = which === 'attack2' && this.special.lunge ? this.special.lunge.speed * 4 : 0
    const ox = this.facing === this.baseFacing ? box.offset.x : this.width - box.offset.x - box.width
    const x = this.position.x + ox - (this.facing < 0 ? extra : 0)
    const w = box.width + extra
    const y = this.position.y + box.offset.y
    return x + w >= opp.position.x && x <= opp.position.x + opp.width &&
      y + box.height >= opp.position.y && y <= opp.position.y + opp.height
  }
  get busy() {  // locked into an animation that movement can't interrupt
    return this.dead || this.is('death') ||
      (this.is('takeHit') && this.framesCurrent < this.sprites.takeHit.framesMax - 1)
  }

  updateAttackBox() {
    const ab = this.attackBox
    const box = this.is('attack2') && this.special ? this.special.attackBox : this.mainBox
    ab.offset = box.offset; ab.width = box.width; ab.height = box.height
    const ox = this.facing === this.baseFacing ? ab.offset.x : this.width - ab.offset.x - ab.width
    ab.position.x = this.position.x + ox
    ab.position.y = this.position.y + ab.offset.y
  }

  step(arenaWidth) {
    if (!this.dead) this.animateFrames()
    if (this.is('death') && this.framesCurrent === this.sprites.death.framesMax - 1) this.dead = true

    this.flipped = this.facing !== this.baseFacing
    if (this.cooldown > 0) this.cooldown--
    if (this.poiseTimer > 0) this.poiseTimer--
    if (this.flash > 0) this.flash--

    // lunging special: burst forward on the chosen frame
    const lunge = this.special && this.special.lunge
    if (lunge && this.is('attack2') && this.framesCurrent === lunge.frame && !this.lunged) {
      this.lunged = true
      this.dash = this.facing * lunge.speed
    }
    this.position.x += this.velocity.x + this.knockback + this.dash
    this.dash *= 0.8
    if (Math.abs(this.dash) < 0.3) this.dash = 0
    this.knockback *= 0.8
    if (Math.abs(this.knockback) < 0.1) this.knockback = 0
    this.position.x = clamp(this.position.x, 10, arenaWidth - this.width - 10)

    this.position.y += this.velocity.y
    if (this.position.y >= GROUND_Y) {
      this.position.y = GROUND_Y
      this.velocity.y = 0
    } else {
      this.velocity.y += GRAVITY
    }
    this.updateAttackBox()
  }

  jump() {
    if (!this.onGround || this.busy) return false
    this.velocity.y = this.stats.jump
    return true
  }

  attack() {
    if (this.busy || this.attacking) return false
    this.switchSprite('attack1')
    this.isAttacking = true
    return true
  }

  specialAttack() {
    if (this.busy || this.attacking || !this.specialReady) return false
    this.switchSprite('attack2')
    this.isAttacking = true
    this.lunged = false
    this.cooldown = this.special.cooldown
    return true
  }

  enrage() {
    this.enraged = true
    this.justEnraged = true
    Object.assign(this.stats, this.phase2.stats || {})
    this.cooldown = 0
  }

  takeHit(damage, fromDir, knock = 7) {
    this.health = Math.max(0, this.health - damage)
    this.knockback = (knock / this.stats.weight) * fromDir
    this.dash = 0
    if (this.phase2 && !this.enraged && this.health > 0 && this.health <= this.stats.maxHealth * this.phase2.at) this.enrage()
    // armored fighters keep swinging through hits during their wind-up
    const windingUp = this.isAttacking && this.move && this.framesCurrent < this.move.hitFrame
    if (this.stats.armor && this.health > 0 && windingUp) { this.flash = 6; return }
    // poise: after one stagger, further hits for a moment don't interrupt (no stun-locking a boss)
    if (this.health > 0 && this.poiseTimer > 0) { this.flash = 6; return }
    if (this.stats.poise) this.poiseTimer = this.stats.poise
    this.isAttacking = false
    if (this.health <= 0) this.switchSprite('death', true)
    else this.switchSprite('takeHit', true)
  }

  switchSprite(sprite, force = false) {
    if (this.is('death')) return
    if (!force) {
      // let attack and hit-reaction animations finish before anything else plays
      if (this.attacking && this.framesCurrent < this.framesMax - 1) return
      if (this.is('takeHit') && this.framesCurrent < this.sprites.takeHit.framesMax - 1) return
    }
    const s = this.sprites[sprite]
    if (!s || this.image === s.image) return
    this.image = s.image
    this.framesMax = s.framesMax
    const scale = this.enraged && this.phase2 ? this.phase2.holdScale || 1 : 1
    this.framesHold = Math.max(2, Math.round((s.framesHold || 5) * scale))
    // holds: optional per-frame timing; wind-ups keep their length so tells stay readable
    this.frameHolds = s.holds ? s.holds.map(h => Math.max(2, Math.round(h * (h > 10 ? 1 : scale)))) : null
    this.framesCurrent = 0
    this.framesElapsed = 0
  }
}
