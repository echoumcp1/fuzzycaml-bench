module type S = sig val a : int val b : string val c : float end
module type T = sig val c : float val b : string end
let[@inline never] unpack (m : (module S)) =
  let module M : T = (val m) in
  M.b, M.c
module Whole : T = (val (Sys.opaque_identity (module struct let a = 1 let b = "b" let c = 2.5 end : S)))
let () =
  let b, c = unpack (module struct let a = 1 let b = "b" let c = 2.5 end) in
  Printf.printf "%s %g %s %g\n" b c Whole.b Whole.c
