type 'a box = { v : 'a }
let[@inline] mk (x : 'a) : 'a lazy_t = lazy x
let one = mk 1
let two = mk (Sys.opaque_identity 2)
let force l = Lazy.force l
let () =
  Gc.compact ();
  let l = mk (Sys.opaque_identity 3) in
  Gc.minor ();
  print_int (Lazy.force one + force two + Lazy.force l);
  let s = mk (Sys.opaque_identity "a") in
  Gc.full_major ();
  print_string (Lazy.force s);
  Printf.printf " %b %b" (Lazy.is_val one) (Lazy.is_val s)
