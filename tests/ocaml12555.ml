type t = { a : bool; mutable b : int option }
let[@inline never] f x =
  match x with
  | { a = false; b = _ } -> 0
  | { a = _; b = None } -> 1
  | { a = _; b = _ } when (x.b <- None; false) -> 2
  | { a = true; b = Some y } -> y
let () = print_int (try f { a = true; b = Some 5 } with Match_failure _ -> -1)
