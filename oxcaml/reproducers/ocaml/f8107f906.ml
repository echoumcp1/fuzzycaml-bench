let o = Sys.opaque_identity
let next = ref 0
let[@inline never] tick s = print_string s; incr next; !next
let[@inline never] f () = match tick "a", tick "b" with 1, x -> x | 2, 5 -> 7 | _, _ -> 0
let[@inline never] g () = match tick "c", tick "d" with _, 3 -> 1 | _ -> 2
let[@inline never] h r = match !r, (r := !r + 1; 5) with 0, _ -> "zero" | n, 5 when n > 0 -> "one" | _ -> "other"
let () =
  let a = f () in let b = g () in
  Printf.printf " %d %d %s %d\n" a b (h (o (ref 0))) !next
