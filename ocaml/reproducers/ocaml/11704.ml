(* FLAGS BYTECODE *)
(* FLAGS BYTECODE -runtime-variant d *)
type _ Effect.t += E : int ref -> int Effect.t
let () = Gc.set { (Gc.get ()) with verbose = 0; minor_heap_size = 256 }
let[@inline never] rec deep d i =
  if d = 0 then (try Effect.perform (E (ref i)) with Effect.Unhandled (E r) -> !r)
  else
    let a = ref (i + d) in
    let b = string_of_int (i * d) in
    let r = deep (d - 1) i in
    if !a = i + d && b = string_of_int (i * d) then r else -1
let () =
  let n = ref 0 in
  for i = 1 to 20000 do if deep (i mod 7) i = i then incr n done;
  print_int !n
