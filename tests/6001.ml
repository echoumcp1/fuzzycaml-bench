open Effect
open Effect.Deep
type _ Effect.t += Ask : int -> int Effect.t
let[@inline never] sum n =
  let l = stack_ (Some (n, n + 1)) in
  match Sys.opaque_identity l with Some (a, b) -> a + b | None -> 0
let[@inline never] f n =
  match perform (Ask n) + sum n with
  | v ->
    let p = stack_ (v, v + 1) in
    let (a, b) = Sys.opaque_identity p in a + b
  | exception Not_found ->
    let p = stack_ (n, n) in
    let (a, b) = Sys.opaque_identity p in a + b
  | effect (Ask x), k ->
    let p = stack_ (x, x + 1) in
    let (a, b) = Sys.opaque_identity p in continue k (a + b)
let () = print_int (f 3)
