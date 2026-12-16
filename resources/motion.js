// Pure frame-based motion tracks. x/y use normalized viewport coordinates.
// Adjacent segments share the exact pose at their joint frame.
const CineMotion = (() => {
  const names = {
    follow: "主体跟随", glide: "景深滑移", focus: "焦点推进", rush: "加速穿越",
    sweep: "材质掠光", explode: "部件分离", type: "逐字显现", trace: "路径描画", pulse: "节拍起伏"
  }
  const identity = {x: .5, y: .5, scale: 1, angle: 0, opacity: 1}
  const mix = (a, b, t) => a + (b - a) * t

  function sample(name, frame, duration, from = {}, to = {}, strength = 1) {
    if (!Object.hasOwn(names, name) || !Number.isFinite(frame) ||
        !Number.isInteger(duration) || duration < 1 || !Number.isFinite(strength)) {
      throw new RangeError("Invalid motion, frame, strength or duration")
    }
    const t = Math.min(1, Math.max(0, frame / duration))
    const u = t * t * (3 - 2 * t)
    const peak = 16 * t * t * (1 - t) * (1 - t) * strength
    const state = {progress: u, light: 0, depth: 0, separation: 0, reveal: 1}
    for (const [key, fallback] of Object.entries(identity)) {
      const a = from[key] ?? fallback
      const b = to[key] ?? a
      if (!Number.isFinite(a) || !Number.isFinite(b)) throw new RangeError(key)
      state[key] = t === 1 ? b : mix(a, b, u)
    }
    switch (name) {
      case "follow": state.y -= peak * .09; break
      case "glide": state.depth = peak * .24; break
      case "focus": state.scale *= 1 + peak * .31; break
      case "rush": state.scale *= 1 + peak * t * 1.24; break
      case "sweep": state.light = u * 2 - 1; break
      case "explode": state.separation = peak; break
      case "type": state.reveal = Math.min(1, 1.4 * t); break
      case "trace": state.reveal = u; break
      case "pulse": state.scale *= 1 + peak * .23 * Math.sin(3 * Math.PI * t) ** 2; break
    }
    return state
  }
  return {names, sample}
})()
if (typeof module !== "undefined") module.exports = CineMotion
