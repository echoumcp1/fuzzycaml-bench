(* FLAGS -extension layouts_beta *)
open Stdlib_stable
let[@inline never] show (x : float32) = Printf.printf "%lx\n" (Float32.to_bits x)
let () = show (Float32.of_bits 0x7f800001l); show (Float32.of_bits 0xff812345l)
