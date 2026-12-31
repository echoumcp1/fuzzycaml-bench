let () =
  let show x = Printf.printf "%h " x in
  show (Float.ldexp 1. (Sys.opaque_identity max_int));
  show (Float.ldexp 1. (Sys.opaque_identity min_int));
  show (Float.ldexp 1. (Sys.opaque_identity (1 lsl 32)))
