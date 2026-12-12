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
  }

  draw(c) {
    const img = this.image
    if (!img.complete || !img.naturalWidth) return
    const fw = img.width / this.framesMax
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
      c.drawImage(img, this.framesCurrent * fw, 0, fw, img.height, dx - cx, dy, w, h)
      c.restore()
    } else {
      c.drawImage(img, this.framesCurrent * fw, 0, fw, img.height, dx, dy, w, h)
    }
  }

  animateFrames() {
    this.framesElapsed++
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
  constructor({ name, position, imageSrc, scale = 1, framesMax = 1, offset, sprites, attackBox, baseFacing = 1, startFacing = baseFacing, hitFrame, width = 50, stats = {} }) {
    super({ position, imageSrc, scale, framesMax, offset })
    this.name = name
    this.width = width
    this.startFacing = startFacing
    // damage dealt per hit, walk speed, jump impulse, health pool, knockback resistance
    this.stats = { damage: 20, speed: 5, jump: -20, maxHealth: 100, weight: 1, ...stats }
    this.startPosition = { ...position }
    this.velocity = { x: 0, y: 0 }
    this.sprites = sprites
    this.baseFacing = baseFacing   // which way the artwork faces: 1 = right, -1 = left
    this.facing = baseFacing
    this.hitFrame = hitFrame       // attack frame on which damage lands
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
    this.wasAirborne = false
    this.facing = this.startFacing
    this.flipped = this.facing !== this.baseFacing
    this.image = this.sprites.idle.image
    this.framesMax = this.sprites.idle.framesMax
    this.framesHold = this.sprites.idle.framesHold || 5
    this.framesCurrent = 0
    this.framesElapsed = 0
  }

  get healthPct() { return (this.health / this.stats.maxHealth) * 100 }
  get onGround() { return this.position.y >= GROUND_Y }
  get center() { return this.position.x + this.width / 2 }
  is(name) { return this.image === this.sprites[name].image }
  get busy() {  // locked into an animation that movement can't interrupt
    return this.dead || this.is('death') ||
      (this.is('takeHit') && this.framesCurrent < this.sprites.takeHit.framesMax - 1)
  }

  updateAttackBox() {
    const ab = this.attackBox
    const ox = this.facing === this.baseFacing ? ab.offset.x : this.width - ab.offset.x - ab.width
    ab.position.x = this.position.x + ox
    ab.position.y = this.position.y + ab.offset.y
  }

  step(arenaWidth) {
    if (!this.dead) this.animateFrames()
    if (this.is('death') && this.framesCurrent === this.sprites.death.framesMax - 1) this.dead = true

    this.flipped = this.facing !== this.baseFacing

    this.position.x += this.velocity.x + this.knockback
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
    if (this.busy || this.is('attack1')) return false
    this.switchSprite('attack1')
    this.isAttacking = true
    return true
  }

  takeHit(damage, fromDir) {
    this.health = Math.max(0, this.health - damage)
    this.knockback = (7 / this.stats.weight) * fromDir
    // armored fighters keep swinging through hits during their wind-up
    if (this.stats.armor && this.health > 0 && this.isAttacking && this.is('attack1') && this.framesCurrent < this.hitFrame) return
    this.isAttacking = false
    if (this.health <= 0) this.switchSprite('death', true)
    else this.switchSprite('takeHit', true)
  }

  switchSprite(sprite, force = false) {
    if (this.is('death')) return
    if (!force) {
      // let attack and hit-reaction animations finish before anything else plays
      if (this.is('attack1') && this.framesCurrent < this.sprites.attack1.framesMax - 1) return
      if (this.is('takeHit') && this.framesCurrent < this.sprites.takeHit.framesMax - 1) return
    }
    const s = this.sprites[sprite]
    if (!s || this.image === s.image) return
    this.image = s.image
    this.framesMax = s.framesMax
    this.framesHold = s.framesHold || 5
    this.framesCurrent = 0
    this.framesElapsed = 0
  }
}
