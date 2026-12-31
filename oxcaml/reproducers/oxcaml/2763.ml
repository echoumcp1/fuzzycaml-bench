type t = { a : float32_u; b : float32_u; c : int64_u }
type u = { s : string; x : float32_u; y : float# }
external box : float32_u -> float32 = "%box_float32"
external box64 : int64_u -> int64 = "%box_int64"
external box_f : float# -> float = "%box_float"
let p x = Stdlib_stable.Float32.to_float (box x)
let r = Sys.opaque_identity { a = #1.5s; b = #2.5s; c = #7L }
let s = Sys.opaque_identity { s = "s"; x = #4.5s; y = #8.25 }
let () = Printf.printf "%g %g %Ld %s %g %g\n" (p r.a) (p r.b) (box64 r.c) s.s (p s.x) (box_f s.y)
