(* Gc.counters allocates three floats. A minor GC during the last one moves the others. *)
let () =
  Gc.set { (Gc.get ()) with minor_heap_size = 256 };
  let bad = ref 0 in
  for i = 1 to 20_000 do
    ignore (Sys.opaque_identity (Array.make (i mod 13) i));
    let a, b, c as t = Gc.counters () in
    let a = Sys.opaque_identity (a +. 0.) and b = b +. 0. and c = c +. 0. in
    for j = 1 to 100 do ignore (Sys.opaque_identity (Array.make 5 j)) done;
    let a', b', c' = Sys.opaque_identity t in
    if not (a = a' && b = b' && c = c') then incr bad
  done;
  print_string (if !bad = 0 then "ok" else "wrong counters")
