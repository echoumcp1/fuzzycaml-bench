(* FLAGS -Oclassic *)
let f x = Int64.sub (Int64.logor 6L (Int64.shift_left x 63)) 0L
let () = Printf.printf "%Ld\n" (f 1L)
