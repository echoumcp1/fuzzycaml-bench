(* FLAGS -O3 -g -flambda2-expert-phantom-lets -flambda2-match-in-match *)
let[@inline never] g x = Sys.opaque_identity x
let[@inline always] h x c2 (z : int) =
  let dbg = z + 1 in
  let y = match x with Some v -> if c2 then Some (g v) else None | None -> Some (g z) in
  let dbg2 = dbg + 2 in
  let w = match y with Some u -> g (u + 1) | None -> g (z + 2) in
  let _dbg3 = dbg2 + dbg in
  g (w * 2)
let[@inline never] f c1 c2 z =
  let x = if c1 then Some z else None in
  g (h x c2 z) + 1
let () = Printf.printf "%d %d %d" (f true true 5) (f true false 6) (f false false 7)
