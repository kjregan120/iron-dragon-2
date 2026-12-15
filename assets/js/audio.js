// Iron Dragon — synthesized sound effects & music (Web Audio API, no files needed)
const Sound = (() => {
  let ctx = null, master, sfxBus, musicBus, noiseBuf
  const store = (k, v) => { try { localStorage.setItem(k, v) } catch (e) {} }
  const load = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v === '1' } catch (e) { return d } }

  let sfxOn = load('id_sfx', true)
  let musicOn = load('id_music', true)

  function init() {
    if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return }
    const AC = window.AudioContext || window.webkitAudioContext
    if (!AC) return
    ctx = new AC()
    const comp = ctx.createDynamicsCompressor()
    comp.threshold.value = -14
    comp.connect(ctx.destination)
    master = ctx.createGain(); master.gain.value = 0.8; master.connect(comp)
    sfxBus = ctx.createGain(); sfxBus.gain.value = sfxOn ? 1 : 0; sfxBus.connect(master)
    musicBus = ctx.createGain(); musicBus.gain.value = musicOn ? 0.32 : 0; musicBus.connect(master)
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate)
    const d = noiseBuf.getChannelData(0)
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  }

  const ready = () => ctx && ctx.state === 'running'

  function env(g, t, vol, attack, dur) {
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(vol, t + attack)
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur)
  }

  function tone({ type = 'square', f0, f1 = f0, dur = 0.15, vol = 0.3, attack = 0.005, when = 0, dest = sfxBus, lp = 0 }) {
    const t = ctx.currentTime + when
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = type
    o.frequency.setValueAtTime(f0, t)
    if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(1, f1), t + dur)
    env(g, t, vol, attack, dur)
    let node = o
    if (lp) { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = lp; o.connect(f); node = f }
    node.connect(g); g.connect(dest)
    o.start(t); o.stop(t + dur + 0.05)
  }

  function noise({ dur = 0.1, vol = 0.3, type = 'bandpass', f0 = 2000, f1 = f0, q = 1, when = 0, dest = sfxBus, attack = 0.003 }) {
    const t = ctx.currentTime + when
    const s = ctx.createBufferSource(); s.buffer = noiseBuf
    const f = ctx.createBiquadFilter(); f.type = type; f.Q.value = q
    f.frequency.setValueAtTime(f0, t)
    if (f1 !== f0) f.frequency.exponentialRampToValueAtTime(f1, t + dur)
    const g = ctx.createGain(); env(g, t, vol, attack, dur)
    s.connect(f); f.connect(g); g.connect(dest)
    s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.05)
  }

  // ---------- Sound effects ----------
  const sfx = {
    swing() {               // sword whoosh
      if (!ready()) return
      noise({ dur: 0.16, vol: 0.45, f0: 5500, f1: 700, q: 2.5, attack: 0.02 })
      tone({ type: 'sine', f0: 900, f1: 300, dur: 0.12, vol: 0.06 })
    },
    heavySwing() {          // iron club whoosh: lower and slower than a sword
      if (!ready()) return
      noise({ dur: 0.34, vol: 0.5, f0: 1600, f1: 260, q: 1.8, attack: 0.08 })
      tone({ type: 'sine', f0: 260, f1: 90, dur: 0.3, vol: 0.12, attack: 0.05 })
    },
    smash() {               // club hits the ground
      if (!ready()) return
      tone({ type: 'sine', f0: 120, f1: 32, dur: 0.4, vol: 0.9 })
      noise({ dur: 0.25, vol: 0.4, type: 'lowpass', f0: 900, f1: 200, q: 0.8 })
    },
    fang() {                // Dragon Fang: a long low whoosh that rises into the cut
      if (!ready()) return
      noise({ dur: 0.3, vol: 0.55, f0: 6500, f1: 500, q: 2, attack: 0.05 })
      tone({ type: 'sawtooth', f0: 260, f1: 900, dur: 0.18, vol: 0.07, lp: 2400, when: 0.1 })
      taiko(0.02, 0.35)
    },
    fire() {                // fire breath: a rushing roar with crackle on top
      if (!ready()) return
      noise({ dur: 0.9, vol: 0.6, type: 'lowpass', f0: 300, f1: 2400, q: 0.7, attack: 0.12, when: 0.25 })
      noise({ dur: 0.8, vol: 0.18, type: 'highpass', f0: 5000, q: 0.5, attack: 0.05, when: 0.3 })
      tone({ type: 'sawtooth', f0: 110, f1: 70, dur: 0.9, vol: 0.12, lp: 500, attack: 0.1, when: 0.25 })
      tone({ type: 'sine', f0: 200, f1: 420, dur: 0.3, vol: 0.06 })    // the inhale
    },
    roar() {                // the boss enters phase 2
      if (!ready()) return
      tone({ type: 'sawtooth', f0: 92, f1: 52, dur: 1.3, vol: 0.32, lp: 650, attack: 0.06 })
      tone({ type: 'square', f0: 140, f1: 66, dur: 1.1, vol: 0.1, lp: 900, attack: 0.04 })
      noise({ dur: 1.2, vol: 0.45, type: 'lowpass', f0: 800, f1: 180, q: 0.8, attack: 0.05 })
      taiko(0, 1)
      taiko(0.35, 0.8)
    },
    hit() {                 // blade connects
      if (!ready()) return
      tone({ type: 'sine', f0: 190, f1: 45, dur: 0.22, vol: 0.9 })
      noise({ dur: 0.09, vol: 0.7, type: 'highpass', f0: 1800, q: 0.7 })
      tone({ type: 'square', f0: 1400, f1: 600, dur: 0.06, vol: 0.12 })
    },
    jump() {
      if (!ready()) return
      tone({ type: 'square', f0: 220, f1: 520, dur: 0.12, vol: 0.12, lp: 2200 })
    },
    land() {
      if (!ready()) return
      noise({ dur: 0.07, vol: 0.25, type: 'lowpass', f0: 500, q: 0.5 })
    },
    beep(hi = false) {      // countdown / timer warning
      if (!ready()) return
      tone({ type: 'square', f0: hi ? 880 : 440, dur: hi ? 0.45 : 0.14, vol: 0.18, lp: 3000 })
    },
    fight() {
      if (!ready()) return
      tone({ type: 'sawtooth', f0: 440, dur: 0.5, vol: 0.18, lp: 2500 })
      tone({ type: 'sawtooth', f0: 659, dur: 0.5, vol: 0.14, lp: 2500, when: 0.02 })
      noise({ dur: 0.5, vol: 0.4, type: 'lowpass', f0: 3000, f1: 200, q: 0.5 })
      taiko(0, 0.9)
    },
    ko() {
      if (!ready()) return
      tone({ type: 'sine', f0: 120, f1: 30, dur: 0.9, vol: 0.9 })
      noise({ dur: 0.6, vol: 0.5, type: 'lowpass', f0: 2500, f1: 120, q: 0.6 })
      tone({ type: 'sawtooth', f0: 600, f1: 90, dur: 1.0, vol: 0.12, lp: 1800 })
    },
    victory() {             // short fanfare in the game's scale
      if (!ready()) return
      const notes = [62, 67, 69, 74, 70, 74]
      const lens = [0.12, 0.12, 0.12, 0.3, 0.12, 0.7]
      let t = 0.15
      notes.forEach((m, i) => { pluck(midi(m), t, lens[i] + 0.3, 0.22, sfxBus); pluck(midi(m - 12), t, lens[i] + 0.3, 0.1, sfxBus); t += lens[i] })
      taiko(t - 0.7, 0.8)
    },
    click() {
      if (!ready()) return
      tone({ type: 'square', f0: 660, f1: 990, dur: 0.06, vol: 0.08, lp: 3000 })
    }
  }

  // ---------- Music ----------
  const midi = m => 440 * Math.pow(2, (m - 69) / 12)

  function pluck(freq, when, dur, vol, dest) { // koto/shamisen-like pluck
    const t = ctx.currentTime + when
    const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain()
    o.type = 'sawtooth'; o.frequency.value = freq
    f.type = 'lowpass'; f.Q.value = 4
    f.frequency.setValueAtTime(freq * 8, t)
    f.frequency.exponentialRampToValueAtTime(freq * 1.2, t + dur * 0.6)
    env(g, t, vol, 0.004, dur)
    o.connect(f); f.connect(g); g.connect(dest)
    o.start(t); o.stop(t + dur + 0.05)
  }

  function taiko(when, vol = 0.7, dest = sfxBus) {
    const t = ctx.currentTime + when
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = 'sine'
    o.frequency.setValueAtTime(140, t)
    o.frequency.exponentialRampToValueAtTime(48, t + 0.25)
    env(g, t, vol, 0.004, 0.45)
    o.connect(g); g.connect(dest)
    o.start(t); o.stop(t + 0.5)
  }

  function clang(when, vol = 0.12, dest = sfxBus) {   // hammer on an anvil
    tone({ type: 'square', f0: 1760, f1: 1700, dur: 0.22, vol, lp: 4200, when, dest })
    tone({ type: 'sine', f0: 2637, dur: 0.3, vol: vol * 0.6, when, dest })
    noise({ dur: 0.04, vol: vol * 1.5, type: 'highpass', f0: 3000, when, dest })
  }

  // 4-bar loops in the Japanese "In" scale, 16 steps per bar
  const _ = 0
  const SONGS = [
    { // stage 1 - forest road (D Eb G A Bb)
      melody: [
        74,_,_,70, 69,_,67,_, 69,_,70,_, 69,_,_,_,
        67,_,_,63, 62,_,63,_, 67,_,69,_, 70,_,69,_,
        74,_,75,_, 74,_,70,_, 69,_,70,_, 74,_,_,_,
        75,_,74,_, 70,_,69,_, 67,_,63,_, 62,_,_,_
      ],
      roots: [38, 34, 36, 33],   // D, Bb, C, A
      bass: [0, 3, 6, 8, 11, 14], octaveUp: [6, 14],
      taiko: { 0: 0.75, 8: 0.75, 10: 0.45 },
      bpm: 138
    },
    { // stage 2 - Kurayama temple, Onimaru's theme (A Bb D E F): slower, heavier drums
      melody: [
        69,_,_,_, 70,_,69,_, 65,_,64,_, 62,_,_,_,
        64,_,65,_, 64,_,62,_, 58,_,57,_, _,_,_,_,
        69,_,_,74, 70,_,69,_, 70,_,74,_, 76,_,_,_,
        77,_,76,_, 74,_,70,_, 69,_,65,_, 64,_,_,_
      ],
      roots: [33, 34, 38, 40],   // A, Bb, D, E
      bass: [0, 2, 8, 10, 12], octaveUp: [10],
      taiko: { 0: 0.9, 3: 0.4, 6: 0.55, 8: 0.9, 11: 0.4, 12: 0.6, 14: 0.5 },
      bpm: 118
    },
    { // stage 3 - Kurogane Forge, the Iron Dragon's theme (E F A B C): driving bass, anvil on the backbeat
      melody: [
        76,_,_,77, 76,_,72,_, 71,_,72,_, 69,_,_,_,
        71,_,72,_, 71,_,69,_, 65,_,64,_, _,_,64,_,
        76,_,_,81, 77,_,76,_, 77,_,81,_, 83,_,_,_,
        84,_,83,_, 81,_,77,_, 76,_,72,_, 71,_,_,_
      ],
      roots: [40, 41, 36, 35],   // E, F, C, B
      bass: [0, 2, 4, 6, 8, 10, 12, 14], octaveUp: [6, 14],
      taiko: { 0: 1, 3: 0.4, 6: 0.6, 8: 1, 10: 0.4, 11: 0.5, 12: 0.7, 14: 0.6 },
      anvil: [4, 12],
      bpm: 146
    }
  ]
  let song = SONGS[0], STEP = 60 / song.bpm / 4
  let musicTimer = null, nextTime = 0, step = 0, tempo = 1

  function schedule() {
    while (nextTime < ctx.currentTime + 0.12) {
      const when = nextTime - ctx.currentTime
      const s = step % 64, bar = Math.floor(s / 16), inBar = s % 16
      const m = song.melody[s]
      if (m) pluck(midi(m), when, STEP * 3.2, 0.2, musicBus)
      if (song.bass.includes(inBar)) {
        const r = song.roots[bar] + (song.octaveUp.includes(inBar) ? 12 : 0)
        tone({ type: 'triangle', f0: midi(r), dur: STEP * 1.8, vol: 0.5, when, dest: musicBus })
      }
      if (song.taiko[inBar]) taiko(when, song.taiko[inBar], musicBus)
      if (song.anvil && song.anvil.includes(inBar)) clang(when, 0.07, musicBus)
      if (inBar % 4 === 2) noise({ dur: 0.05, vol: 0.12, type: 'highpass', f0: 7000, when, dest: musicBus })
      nextTime += STEP
      step++
    }
  }

  function startMusic(track = 0) {
    if (!ctx || musicTimer) return
    song = SONGS[track] || SONGS[0]
    STEP = 60 / (song.bpm * tempo) / 4
    step = 0
    nextTime = ctx.currentTime + 0.05
    musicTimer = setInterval(schedule, 25)
    schedule()
  }
  // speed the current song up or down (the boss's phase 2 plays faster)
  function setTempo(m) {
    tempo = m
    STEP = 60 / (song.bpm * tempo) / 4
  }
  function stopMusic() {
    clearInterval(musicTimer); musicTimer = null
  }

  function setSfx(on) {
    sfxOn = on; store('id_sfx', on ? '1' : '0')
    if (sfxBus) sfxBus.gain.setTargetAtTime(on ? 1 : 0, ctx.currentTime, 0.02)
  }
  function setMusic(on) {
    musicOn = on; store('id_music', on ? '1' : '0')
    if (musicBus) musicBus.gain.setTargetAtTime(on ? 0.32 : 0, ctx.currentTime, 0.05)
  }

  return {
    init, sfx, startMusic, stopMusic, setTempo, setSfx, setMusic,
    get sfxOn() { return sfxOn }, get musicOn() { return musicOn }
  }
})()
