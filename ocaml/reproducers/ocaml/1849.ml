(* A dead young value and a live value of the major heap, both with a finaliser. *)
let ran = Array.make 3 0
let count i () = ran.(i) <- ran.(i) + 1
let[@inline never] dead i = Gc.finalise_last (count i) (ref i)
let show s = Printf.printf "%s: %d %d %d\n" s ran.(0) ran.(1) ran.(2)
let () =
  let big = Array.make 1000 0 in
  Gc.minor ();
  dead 0;
  Gc.finalise_last (count 1) big;
  dead 2;
  Gc.minor ();
  show "minor";
  print_int (Array.length (Sys.opaque_identity big))
