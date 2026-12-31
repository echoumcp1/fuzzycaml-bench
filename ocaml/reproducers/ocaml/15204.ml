type ab = A | B
type t = { a : ab; mutable b : [ `X of int | `Y of int ] }

let f x =
  match x with
  | { a = A; b = `Y _ } when (x.b <- `X 42; false) -> -1
  | { a = A; b = `X n } -> n
  | { a = B; b = _ } -> 0
  | { a = _; b = `Y s } -> 1000 + s

let () =
  match f (Sys.opaque_identity { a = A; b = `Y 0 }) with
  | n -> print_int n
  | exception Match_failure _ -> print_string "Match_failure"
