(* FLAGS -Oclassic *)
let b = Sys.opaque_identity true
let v = fst (if b then ('a', 1) else ('a', 1))
let () = print_char v
