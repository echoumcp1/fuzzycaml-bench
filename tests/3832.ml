type 'a g = { g : 'a @@ global }
let[@inline never] make n = String.make n 'x'
let[@inline never] f n =
  let { g = r } = stack_ { g = make n } in
  let rec loop k = if k = 0 then String.length r else loop (k - 1) in
  loop
let[@inline never] clobber x = let l = stack_ [ x; x; x; x ] in match l with a :: _ -> a + 1 | [] -> 0
let () =
  let h = f 5 in
  ignore (Sys.opaque_identity (clobber 12345));
  Gc.full_major ();
  Printf.printf "%d\n" (h 3)
