let o = Sys.opaque_identity
let[@inline never] use (u : unit#) x = match u with #() -> x + 1
let[@inline never] f x (u : unit#) =
  let #(a, v) = if x > 3 then #(x, u) else if x > 1 then #(x * 2, #()) else #(0, u) in
  use v a
let[@inline never] g x (u : unit#) =
  match x, u with
  | (Some n, (_ as v)) when n > 100 -> use v n
  | ((None as y), v | y, v) -> use v (match y with None -> 0 | Some n -> n)
let () = Printf.printf "%d %d\n" (f (o 3) #()) (g (o (Some 5)) #())
