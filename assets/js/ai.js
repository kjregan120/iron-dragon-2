// ============ CPU opponent ============
// Makes a decision every few frames (reaction time), then "holds" that intent.
const DIFFICULTY = {
  easy:   { react: 28, aggression: 0.30, dodge: 0.10, jumpiness: 0.02, spacing: 0.15 },
  normal: { react: 15, aggression: 0.55, dodge: 0.30, jumpiness: 0.03, spacing: 0.30 },
  hard:   { react: 7,  aggression: 0.85, dodge: 0.60, jumpiness: 0.04, spacing: 0.45 }
}

class CpuController {
  constructor(self, opponent, level = 'normal') {
    this.self = self
    this.opp = opponent
    this.setLevel(level)
    this.reset()
  }
  setLevel(level) { this.cfg = DIFFICULTY[level] || DIFFICULTY.normal }
  reset() { this.timer = 30; this.move = 0; this.wantJump = false; this.wantAttack = false }

  // returns { dir, jump, attack } for this frame
  step() {
    const out = { dir: this.move, jump: false, attack: false, special: false }
    if (--this.timer > 0) return out
    const { self: me, opp, cfg } = this
    const react = me.enraged ? Math.ceil(cfg.react * 0.7) : cfg.react   // a raging boss thinks faster
    this.timer = react + Math.floor(Math.random() * react)

    const dx = opp.center - me.center
    const toward = Math.sign(dx) || -1
    const dist = Math.abs(dx)
    const inRange = rectangularCollision({ rectangle1: me, rectangle2: opp })
    const threatened = opp.isAttacking && dist < 260
    // specials: more likely against an airborne opponent (anti-air) or from range (fire breath)
    const specialChance = !me.specialReady || !me.reaches(opp, 'attack2') ? 0
      : (opp.onGround ? (inRange ? 0.3 : 0.55) : 0.8) * cfg.aggression

    if (opp.dead || opp.health <= 0) { this.move = 0; out.dir = 0; return out }

    if (threatened && Math.random() < cfg.dodge) {
      // get out of the way: jump over or back off
      if (Math.random() < 0.5) out.jump = true
      this.move = -toward
      this.timer = Math.ceil(react / 2) + 4
    } else if (Math.random() < specialChance) {
      this.move = 0
      out.special = true
    } else if (inRange && Math.random() < cfg.aggression) {
      this.move = 0
      out.attack = true
    } else if (inRange && Math.random() < cfg.spacing) {
      this.move = -toward  // step back to bait a whiff
      this.timer = 10
    } else if (dist > 120) {
      this.move = toward
      if (Math.random() < cfg.jumpiness * 4) out.jump = true
    } else {
      this.move = Math.random() < 0.5 ? toward : 0
    }
    if (Math.random() < cfg.jumpiness) out.jump = true
    out.dir = this.move
    return out
  }
}
